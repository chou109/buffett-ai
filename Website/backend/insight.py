"""Derive a research question and a falsifiable operating thesis from the issuer's own figures."""
import re

from .market import gap


SPECIAL={
    '银行':('存款和贷款本身就是银行业务，经营现金流减资本开支不能代表可分配利润。',
          '核对净息差、信用成本和核心一级资本充足率。若利息收入增长却伴随拨备负担上升，先查贷款质量。'),
    '保险':('保费先收、赔款后付，当期现金净流入并不等于承保利润。',
          '分开核对承保损益和投资收益。若赔付与费用增长快于保费，还需检查准备金是否充足。'),
    '地产信托':('地产折旧和物业处置会扭曲净利润，需结合每股运营资金和可持续分红判断。',
          '核对同店租金、出租率、利息支出和分红覆盖。若每股 AFFO 下降或分红超过可持续现金流，重新评估。'),
    '金融服务':('资金成本、监管资本和资产质量都会限制可分配利润，普通企业现金流折现依据不足。',
            '核实杠杆、融资成本、监管资本和经常性回报，确认利润中可持续分配给股东的部分。')}


def relative(web):
    """Select like-for-like historical multiples. These observations never create a target price."""
    data=web.get('ratios') or {}
    metrics=data.get('metrics',{})
    specialty=web.get('specialty')
    if specialty=='地产信托':
        fields=['市价 / FFO','市价 / AFFO','净债务 / EBITDA']
    elif specialty:
        fields=['市净率','净资产收益率','总资产收益率','市盈率']
    else:
        fields=['市盈率' if '市盈率' in metrics else '市销率','投入资本回报率','净资产收益率','净债务 / EBITDA']
    selected=[dict(label=k,**metrics[k]) for k in fields if k in metrics]
    if not selected:
        return None
    text=''
    first=selected[0]
    middle=first['median']
    if first['label'].startswith('市') and middle and middle>0:
        spread=100*(first['value']/middle-1)
        relation=f'{"高" if spread>0 else "低"} {abs(spread):.1f}%' if abs(spread)>=.05 else '基本持平'
        text=f'{first["label"]}较自身过去 {len(first["history"])} 个可比财年末的中位数 {middle:.2f} 倍{relation}。'
        quality=next((m for m in selected if m['unit']=='%' and m['median'] is not None),None)
        if quality:
            delta=quality['value']-quality['median']
            text+=f'{quality["label"]}较自身历史中位数变化 {delta:+.1f} 个百分点。'
            if spread<0 and delta<0:
                text+='估值倍数和资本回报同时走低，需确认盈利能力能否修复。'
            elif spread>0 and delta<=0:
                text+='估值溢价暂时缺少回报率改善的支持。'
    return dict(url=data['url'],day=data['day'],metrics=selected,text=text)


def limited(web):
    """A usable conclusion even without per-share cash flow, including recently listed companies."""
    kind=web.get('specialty')
    overview=web.get('overview')
    title='暂不买入，'+(kind+'需单独评估' if kind else '每股价值依据不足')
    reason,check=SPECIAL.get(kind,('尚未核实完整的现金流、股本和价格，无法计算可靠的每股估值。',
                                   '核对最新现金流量表、上市股数和收盘价，再重新判断折价。'))
    relative=web.get('relative')
    if kind and relative and relative['text']:
        first=relative['metrics'][0]
        label=first['label']
        if first['value']>first['median']:
            title=f'暂不买入，{label}高于自身历史中位数'
        elif first['value']<first['median']:
            risk={'银行':'资产质量','保险':'承保质量','地产信托':'分红覆盖','金融服务':'资本回报'}[kind]
            title=f'暂不买入，{label}低于历史中位数，先核实{risk}'
        reason=relative['text']+reason
    evidence=''
    if overview:
        rows=overview['rows']
        focus={'银行':('interest','provision','creditLoss','profit'),'保险':('premiums','benefits','profit'),
               '地产信托':('rent','ffo','affo'),'金融服务':('fees','interest','revenue','profit')}.get(kind,())
        selected=[x for x in rows if x.get('key') in focus and x['yoy'] is not None]
        compared=[f'{x["label"]}同比 {x["yoy"]:+.1f}%' for x in (selected if len(selected)>=2 else rows) if x['yoy'] is not None]
        facts=compared if len(compared)<=3 else [*compared[:2],compared[-1]]
        if facts:
            evidence=f'{overview["end"]} {overview["period"]}，'+'，'.join(facts)+'。'
        elif rows:
            metric=rows[-1]
            evidence=f'{overview["end"]} {overview["period"]}，{metric["label"]} {metric["value"]/100:.2f} 亿 {overview["currency"]}。'
        if kind!='地产信托' and rows and rows[-1].get('key')=='profit' and rows[-1]['value']<0:
            title='暂不买入，最近一期仍亏损'
    return dict(title=title,reason=reason,signal=evidence,check=check)


def drivers(r):
    """Use comparable annual statements for balances and standalone quarters for demand and collections."""
    latest=r['history'][-1]
    prior=r['history'][-2] if len(r['history'])>1 and 345<=gap(latest['end'],r['history'][-2]['end'])<=385 else {}
    qs=r['checks'].get('quarters',[])
    q=qs[-1] if qs and qs[-1]['end']==r['current']['end'] else {}
    industry=r['profile'].get('industry') or (r['checks'].get('online',{}).get('local') or {}).get('title','')
    sales,flow=(q.get('yoy',{}).get(k) for k in ('revenue','ocf'))
    c=r['current']
    if c['profit']<0:
        direction='当前仍亏损，中期价值取决于新增收入能否覆盖固定成本，先验证盈利拐点。'
        watch='下一期核对经营亏损是否收窄、自由现金流是否转正，以及增发带来的稀释。'
    elif c['fcf']<=0 or (r['metrics']['capexRatio'] or 0)>60:
        direction='新增投资占用了较多现金。中期增长需要现有项目投产后带来持续回款。'
        watch='若资本开支持续快于经营现金流增长，或新增产能没有带来利润率改善，下调现金回报预期。'
    elif sales is not None and flow is not None and flow<0:
        direction=('收入增长还没有转化为更多经营现金，先检查回款速度和营运资金占用。' if sales>0 else
                   '最近一季收入与经营现金流都未增长，恢复需求和控制成本比外推过去增速更关键。')
        watch='若下一季经营现金流继续同比下降，需复核长期增长假设。营收和现金流同步恢复后再重新评估。'
    elif q.get('marginDelta',0)<0:
        direction='最新单季营业利润率承压，收入扩大能否摊薄成本是中期利润增长的关键。'
        watch='若下季营业利润率继续同比下降且现金流没有改善，下调盈利预期。'
    elif sales is not None and flow is not None and min(sales,flow)>0:
        direction='最近一季收入与经营现金流同步增长。未来能否延续取决于利润率和再投资后剩余的现金。'
        watch='若收入仍增长，但经营现金流连续两季同比下降，应复核增长质量。'
    else:
        direction='缺少连续可比的单季增长证据，中期先核实利润能否持续转成股东可支配的现金。'
        watch='将下期每股自由现金流与去年同期对照。若收入上升而每股现金流下降，检查资本开支和股数变化。'
    details=[]
    if sales is not None and flow is not None:
        details.append(f'{q["end"]} 单季营收同比 {sales:+.1f}%，经营现金流同比 {flow:+.1f}%。')
    if prior.get('revenue',0)>0 and 'revenue' in latest:
        growth=100*(latest['revenue']/prior['revenue']-1)
        for key,label in [('inventory','存货'),('receivables','应收账款')]:
            if prior.get(key,0)>0 and key in latest:
                change=100*(latest[key]/prior[key]-1)
                if change>max(growth,0):
                    details.append(f'{latest["end"]} 财年营收同比 {growth:+.1f}%，期末{label}同比 {change:+.1f}%。')
                    watch=f'下期核对{label}增速是否回落至营收增速以下，并检查经营回款。'+watch
                    break
        if not details:
            details.append(f'截至 {latest["end"]} 财年，营收同比 {growth:+.1f}%，净利润率 {100*latest["profit"]/latest["revenue"]:.1f}%。')
    if not details:
        details.append(f'截至 {c["end"]}，自由现金流为 {c["fcf"]/100:.2f} 亿 {r["base"]}，尚缺可比趋势。')
    for pattern,question in [
        ('Software|Information Technology Services','软件业务要区分续费、客户扩张和新增获客，核对增量毛利能否覆盖研发与销售投入。'),
        ('Semiconductor|Electronic Components|电子|半导体','区分终端需求和客户提前备货，跟踪库存、产能利用率与毛利率。'),
        ('Retail|Apparel|Restaurants|Luxury|Beverage|Food|消费|食品','区分提价、销量和渠道扩张，检验毛利率能否在减少折扣后维持。'),
        ('Drug Manufacturers|Biotechnology|Medical|制药|医药','将已上市产品和研发管线分开，核查专利到期与新产品回款。'),
        ('Oil & Gas|Mining|Steel|Metals|煤炭|钢铁','拆分商品价格和产量的贡献，用跨周期利润率核查现金流。'),
        ('Machinery|Industrial|Auto |设备|零部件|汽车','对照订单交付、产能利用率和存货周转，判断扩产能否摊薄单位成本。')]:
        if re.search(pattern,industry,re.I):
            direction+=question
            break
    return direction,''.join(details),watch
