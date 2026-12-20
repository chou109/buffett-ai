"""Reproducible equity cash-flow scenarios. Rates in API payloads are percentages."""
from statistics import median
from math import floor
from pydantic import BaseModel, Field, ConfigDict, model_validator

from .learning import features, predict, clamp
from .market import gap, point, today, visible_reports
from .fundamentals import assess
from .insight import SPECIAL


class Assumptions(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False)
    growth: float | None = Field(None,ge=-25,le=40)
    discount: float = Field(10,ge=5,le=25)
    terminal: float = Field(2,ge=-2,le=4)
    safety: float = Field(25,ge=0,le=60)
    maintenance: float = Field(100,ge=30,le=100)
    price: float | None = Field(None,gt=0,le=1e8)

    @model_validator(mode='after')
    def verify(self):
        if self.discount-self.terminal<2:
            raise ValueError('折现率至少高于永续增速 2 个百分点')
        return self


def discounted(cash,g,r,terminal,trace=None):
    """After-interest operating cash less reinvestment, assuming no net borrowing."""
    if r<=terminal or cash<=0:
        return None
    flows=[]
    if trace is not None:
        trace['years']=[]
    for year in range(1,11):
        rate=g if year<=5 else g+(terminal-g)*(year-5)/5
        cash*=1+rate
        flows.append(cash/(1+r)**year)
        if trace is not None:
            trace['years'].append(dict(growth=rate*100,cash=cash,pv=flows[-1]))
    terminal_at_ten=cash*(1+terminal)/(r-terminal)
    tail=terminal_at_ten/(1+r)**10
    pv=sum(flows)
    if trace is not None:
        trace.update(pvSum=pv,terminalAtTen=terminal_at_ten)
    return {'value':pv+tail,'pv':flows,'terminalValue':tail}


def implied(cash,price,r,terminal):
    low,high=-.6,1.0
    if cash<=0 or not discounted(cash,low,r,terminal)['value']<=price<=discounted(cash,high,r,terminal)['value']:
        return None
    for _ in range(48):
        mid=(low+high)/2
        if discounted(cash,mid,r,terminal)['value']<price:
            low=mid
        else:
            high=mid
    return (low+high)*50


def cash_basis(rows,current,maintenance):
    # Include the latest TTM only once. Ignore annual observations less than nine months older.
    history=[r for r in rows if gap(current['end'],r['end'])>=270 and 'capex' in r and 'ocf' in r][-2:]
    detail=[{'end':y['end'],'ocf':y['ocf'],'capex':y['capex'],
             'owner':y['ocf']-maintenance*y['capex']} for y in history+[current]]
    center=median(r['owner'] for r in detail)
    return detail,center,(detail[-1]['owner']+center)/2


def classify(price,fair,buy,conservative,warnings):
    if price<=buy and not warnings and price<=conservative:
        return '买入候选','股价未超过估值参考价和保守估值，当前未发现阻碍买入的风险。'
    if price<=buy:
        return '重点核查','暂不买入。'+('股价仍高于保守估值。' if price>conservative else warnings[0])
    if price<=fair:
        return '继续观察','价格低于基准价值，但安全边际尚未达到设定要求。'
    return '等待价格','当前价格超过基准内在价值。需要更低的价格或更强的持续现金流来支撑。'


def price_limit(amount):
    return floor(amount*100+1e-9)/100


def decision(r):
    """Explain the same thresholds used by classify, including how the verdict can change."""
    p,f,b=r['price'],r['fair'],r['buy']
    c=r['current']
    prefix={'USD':'$','CNY':'¥','HKD':'HK$','JPY':'JP¥'}.get(r['currency'],r['currency']+' ')
    def money(v):
        return f'{prefix}{v:,.2f}'
    if not f:
        if r.get('specialty'):
            title='暂不买入，'+r['specialty']+'需单独评估'
            reason,trigger=SPECIAL[r['specialty']]
            if a:=r['checks'].get('online',{}).get('assessment'):
                title,reason,trigger=a['title'],a['reason'],a['check']
        elif c['fcf']<=0:
            title='先不买，自由现金流尚未转正'
            reason=(f'截至 {c["end"]}，经营现金流 {c["ocf"]/100:,.1f} 亿，'
                    f'资本开支 {c["capex"]/100:,.1f} 亿，自由现金流为 {c["fcf"]/100:,.1f} 亿 {r["base"]}。')
            trigger='等近十二个月自由现金流和净利润都转正，再区分维持性支出和扩张投资，重新估值。'
        elif c['profit']<=0:
            title='先不买，公司仍处于亏损期'
            reason=f'本期净利润为 {c["profit"]/100:,.1f} 亿 {r["base"]}，尚未证明可以稳定盈利。'
            trigger='最新一期净利润转正且自由现金流为正时，再核查利润是否可持续。'
        elif r['normal']<=0 or r['basis'][-1]['owner']<=0:
            title='先不买，常态现金流不足'
            reason=f'按当前资本开支假设，常态现金流为 {r["normal"]/100:,.1f} 亿 {r["base"]}，无法支撑正现金流估值。'
            trigger='等持续盈利与常态现金流均恢复为正，再重新核算。'
        else:
            title='不出买入价，先补齐资料'
            reason=r['why']
            trigger=f'当前财报期末为 {c["end"]}，行情日为 {r["priceDate"]}。先更新数据，再核对估值条件。'
        return dict(action='暂不估值',title=title,reason=reason,trigger=trigger,required=None,gap=None,entry=None)
    low,_,high=[s['value'] for s in r['scenarios']]
    minimum=price_limit(min(b,low))
    gap=100*(1-b/p)
    safety=r['options']['safety']
    target=p/(1-safety/100)
    required=implied(r['cashPerShare'],target,r['options']['discount']/100,r['options']['terminal']/100)
    if p>b:
        action='暂不买入'
        title='暂不买入，'+('价格高于乐观估值' if p>high else '价格高于基准估值' if p>f else '安全边际不足')
        if p>high:
            reason=f'即使按乐观情景估值 {money(high)}，股价仍高出 {(p/high-1)*100:.1f}%。'
        elif p>f:
            reason=f'股价比基准价值高 {(p/f-1)*100:.1f}%，只有更乐观的经营表现才能支撑。'
        else:
            reason=f'目前折价 {r["margin"]:.1f}%，未达到设定的 {safety:g}% 安全边际。'
        reason+=f'若经营假设不变，价格还需下跌 {gap:.1f}% 才能满足折价要求。'
        trigger=f'股价回落至 {money(b)} 附近再评估。'
        if low<b:
            trigger+=f'要同时通过保守情景，价格还需不高于 {money(minimum)}。'
        if r['warnings']:
            trigger+='即使到价，也要先核查下列风险。'
    elif r['warnings'] or p>low:
        action='暂不买入'
        checks=r.get('checks',{})
        forecast=checks.get('online',{}).get('comparison')
        if p>low:
            title='暂不买入，股价仍高于保守估值'
            reason=(f'股价 {money(p)} 满足基准折价要求，但比保守估值 {money(low)} 仍高 {(p/low-1)*100:.1f}%。'
                    '一旦增长放缓，当前价格留下的余地可能不足。')
            trigger=f'假设不变时，股价降至 {money(minimum)} 或以下再评估。'
            if r['warnings']:
                trigger+='还需先排除下列风险。'
        else:
            if forecast and forecast['predicted']>forecast['high']:
                title='暂不买入，增长假设偏乐观'
                reason=(f'历史模型预计营收同比 {forecast["predicted"]:+.1f}%，公司指引折合同比 '
                        f'{forecast["low"]:+.1f}% 至 {forecast["high"]:+.1f}%。若增长不及预期，估值参考价 {money(b)} 也可能偏高。')
            else:
                title='暂不买入，'+('最新业绩尚未计入' if checks.get('pending') else '经营与财务风险待核实')
                reason=r['warnings'][0]
            trigger=checks.get('review') or '先核实下列风险，再用更新后的数据复算。股价继续下跌本身无法消除这些风险。'
            flat=r.get('stress',{}).get('flat')
            if flat and p>flat['buy']:
                reason+=f'若每股现金流长期不增长，同样折价下的参考价只有 {money(flat["buy"])}，低于股价 {money(p)}。'
    else:
        action='买入候选'
        title='可考虑买入，价格和经营核查均通过'
        reason=(f'股价低于基准价值 {r["margin"]:.1f}%，也未超过保守估值 {money(low)}。'
                f'模型要求至少留出 {safety:g}% 安全边际。')
        trigger=f'若股价超过 {money(minimum)}，或后续财报使估值下降到不再满足门槛，取消买入候选。'
    return dict(action=action,title=title,reason=reason,trigger=trigger,required=required,target=target,gap=gap,entry=minimum)


def evaluate(data,asof,options,model):
    rows=visible_reports(data,asof)
    years,c,prices,source=point(data,asof,rows)
    x=features(years)
    # A version promoted today is ineligible in an earlier replay, even if its training cut predates it.
    trained=asof==today() and data['pointInTime'] and model and model['id'] and x
    weights=model['state']['weights'] if trained else None
    predicted=predict(x,weights)
    cagr=(years[-1]['revenue']/years[-4]['revenue'])**(1/3)-1 if x else None
    baseline=clamp((cagr*.5+predicted*.5)*100,-8,15) if x else 0
    g=round(baseline,1) if options.growth is None else options.growth
    r,t=options.discount/100,options.terminal/100
    price=options.price or prices[-1][1]
    detail,center,normal=cash_basis(years,c,options.maintenance/100)
    value_per_share=normal*data['fx']/c['shares'] if c['shares'] else None
    warnings=[]
    blockers=[]
    if len(years)<4 or x is None:
        blockers.append('连续四年年报不足，无法判断一个完整的经营趋势。')
    if not c['shares']:
        blockers.append('当期股数缺失，保留经营数据，暂停每股估值。')
    if gap(asof,c['end'])>210:
        blockers.append('财报期末距离分析日超过 210 天，先核对新的披露。')
    if gap(asof,prices[-1][0])>10 and not options.price:
        blockers.append('最近可用行情距分析日超过 10 天，需更新报价。')
    if data['fxdate'] and gap(asof,data['fxdate'])>10:
        blockers.append('汇率快照已过期。')
    if not data.get('financial') and (c['fcf']<=0 or normal<=0 or detail[-1]['owner']<=0):
        blockers.append('本期自由现金流或常态现金流非正，正现金流折现法不适用。')
    if c['profit']<=0:
        blockers.append('最近一期亏损，需先确认正常盈利水平。')
    specialty=data.get('financial')
    if specialty:
        specialty=specialty if specialty in SPECIAL else '金融服务'
        blockers.append(SPECIAL[specialty][0])
    if data.get('shareChange'):
        blockers.append('财报期后股本已发生变化，待核实最新股数后重新估值。')
    if data.get('unverifiedIndustry'):
        blockers.append('公司行业尚未确认，无法判断是否适用现金流模型。')
    if data.get('secondary') or data['symbol'].endswith('.OTC'):
        blockers.append('只取得二手报表，尚未核实普通股与上市证券的换算关系，暂停每股估值。')
    if abs(normal-c['fcf'])>max(abs(c['fcf']),1)*.35:
        warnings.append('本期现金流与常态基数相差较大，请对照现金流量表核对大额支出。')
    if options.maintenance<100:
        warnings.append('仅扣除估计的维持性资本开支。增长若依赖额外投入，估值可能偏高。')
    if c.get('debt',0)>max(c['fcf'],0)*6:
        warnings.append('长期债务超过本期自由现金流的六倍，需进一步核实利率和到期结构。')
    if not data['pointInTime']:
        warnings.append('这是当前财务快照，未提供历史披露版本，历史回测已关闭。')
    if data.get('issuerQuote'):
        warnings.append(f'合并报表与总股数取自同一发行人的 {data["issuerQuote"]} 页面。使用 {data["symbol"]} 的行情与报价币种。')
    if 'shareDate' in c:
        warnings.append('合并口径稀释股数取自 Stock Analysis 当期快照。')
    if '百万股' in c.get('tags',{}).get('shares',''):
        warnings.append('该申报的加权股数以百万股呈列，已与同份申报的流通股数校核。')
    positive=sum(y.get('fcf',0)>0 for y in years[-5:])
    margin=c['profit']/c['revenue']*100
    conversion=c['fcf']/c['profit']*100 if c['profit']>0 else None
    capex=c['capex']/c['ocf']*100 if c['ocf']>0 else None
    metrics={'margin':margin,'conversion':conversion,'capexRatio':capex,'positive':positive,
        'years':min(len(years),5),'cagr':cagr*100 if x else None,
        'predicted':predicted*100 if predicted is not None else None,
        'forecast':years[-1]['revenue']*(1+predicted) if predicted is not None else None,
        'fiscal':years[-1]['end'],'yield':100*c['fcf']*data['fx']/c['shares']/price if c['shares'] else None}
    if positive<min(4,len(years)):
        warnings.append('近年自由现金流不够稳定，先识别资本开支周期。')
    checks=assess(data,asof,rows,years,c,metrics)
    if checks.get('sourceMismatch'):
        blockers.append(checks['sourceMismatch'])
    if checks.get('mismatch'):
        blockers.append('季度合计与当前报表的'+ '、'.join(checks['mismatch'])+'不符，核对原始报表后再估值。')
    if specialty:
        # Cash generation by deposits or underwriting is not an industrial company's free cash flow.
        metrics.update(conversion=None,capexRatio=None,forecast=None,predicted=None,**{'yield':None})
        warnings=[]
    warnings=checks['issues']+warnings
    common={'symbol':data['symbol'],'company':data['company'],'currency':data['currency'],'base':data['base'],
        'fx':data['fx'],'fxdate':data['fxdate'],'asof':asof,'updated':data['updated'],'pointInTime':data['pointInTime'],
        'price':price,'close':prices[-1][1],'priceDate':prices[-1][0],'quoteUrl':data['quoteUrl'],
        'change':(prices[-1][1]/prices[-2][1]-1)*100 if len(prices)>1 else None,
        'history':years[-10:],'current':c,'sources':source,'urls':data['urls'],'normal':normal,
        'basis':detail,'cashPerShare':value_per_share,'metrics':metrics,
        'model':model['id'] if trained else 0,'growth':g,'defaultGrowth':round(baseline,1),
        'options':options.model_dump(),'warnings':warnings,'blockers':blockers,'checks':checks,
        'specialty':specialty,'priceBasis':data.get('priceBasis'),
        'trend':prices[-120:],'spark':[p[1] for p in prices[-32:]]}
    empty={'fair':None,'buy':None,'margin':None,'implied':None,'matrix':[],'scenarios':[],
           'verdict':'暂不估值','why':' '.join(blockers)}
    if blockers:
        return {**common,**empty}
    # Trace only the base case. Reverse DCF and the sensitivity grid use the same calculation.
    trace=dict(median=center,inputs=[1,*x],weights=weights)
    scenarios=[]
    for label,delta in [('保守',-3),('基准',0),('乐观',3)]:
        rate=(g+delta)/100
        d=r-delta/300
        result=discounted(value_per_share,rate,d,t,trace if delta==0 else None)
        raw=result['value']*(1-options.safety/100)
        if delta==0:
            trace['rawBuy']=raw
        threshold=price_limit(raw)
        scenarios.append({**result,'label':label,'growth':g+delta,'discount':round(d*100,2),'buy':threshold})
    middle=scenarios[1]
    fair=middle['value']
    safety=(1-price/fair)*100
    matrix=[{'discount':round(d*100,2),
             'values':[discounted(value_per_share,(g+dg)/100,d,t)['value'] for dg in [-4,-2,0,2,4]]}
            for d in [r-.01,r-.005,r,r+.005,r+.01]]
    check=matrix[0] if options.discount-1>=max(5,options.terminal+2) else matrix[-1]
    trace['discountCheck']=dict(rate=check['discount'],value=check['values'][2],
                                buy=price_limit(check['values'][2]*(1-options.safety/100)))
    verdict,why=classify(price,fair,middle['buy'],scenarios[0]['value'],warnings)
    # With zero growth in both stages, the perpetual value is cash per share / r.
    stress={}
    for key,cost in [('flat',0),('afterSbc',c.get('sbc'))]:
        if cost is None or cost>=normal or (key=='afterSbc' and cost<=0):
            continue
        cash=(normal-cost)*data['fx']/c['shares']
        stress[key]=dict(cash=cash,value=cash/r,buy=price_limit(cash/r*(1-options.safety/100)))
    return {**common,'scenarios':scenarios,'fair':fair,'margin':safety,'buy':middle['buy'],'derivation':trace,'stress':stress,
        'implied':implied(value_per_share,price,r,t),'matrix':matrix,'verdict':verdict,'why':why}
