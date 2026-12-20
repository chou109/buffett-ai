"""Operating evidence. Monetary amounts are millions in the reporting currency."""
from .market import gap, supplement

FLOWS=('revenue','profit','operating','ocf','capex','fcf')
PREVIOUS={'Q2':'Q1','Q3':'Q2','FY':'Q3'}


def change(value,prior):
    return 100*(value/prior-1) if value is not None and prior is not None and prior>0 else None


def quarters(rows,cumulative=True):
    """Convert cumulative SEC values before comparing the same fiscal quarter."""
    result=[]
    for i,row in enumerate(rows):
        if row['period']=='TTM':
            continue
        prior=rows[i-1] if i else None
        expected=PREVIOUS.get(row['period']) if cumulative else None
        if expected and (not prior or prior['period']!=expected or not 69<=gap(row['end'],prior['end'])<=122):
            continue
        q=dict(end=row['end'],filed=row['filed'],period='Q4' if expected=='Q3' else row['period'])
        q['inputs']=[{k:t[k] for k in ('end','url','form','filed')} for t in ([row,prior] if expected else [row])]
        if not cumulative:
            q['inputs'].append({**q['inputs'][0],'url':row['cashUrl']})
        for k in FLOWS[:-1]:
            if k in row and (not expected or k in prior):
                q[k]=row[k]-(prior[k] if expected else 0)
        if 'ocf' in q and 'capex' in q:
            q['fcf']=q['ocf']-q['capex']
        if q.get('revenue',0)>0 and 'operating' in q:
            q['operatingMargin']=100*q['operating']/q['revenue']
        other=next((s for s in reversed(result) if s['period']==q['period'] and 350<=gap(q['end'],s['end'])<=380),{})
        q['yoy']={k:change(q.get(k),other.get(k)) for k in FLOWS}
        if other:
            q['prior']={k:other[k] for k in (*FLOWS,'inputs','end') if k in other}
            if 'operatingMargin' in q and 'operatingMargin' in other:
                q['marginDelta']=q['operatingMargin']-other['operatingMargin']
        result.append(q)
    return result[-4:]


def release_details(item,c):
    guide=item['guide']
    low,high=guide['revenue']
    mid=(low+high)/2
    outlook=(f'{guide["year"]} 财年公司指引为营收 {low/100:g}–{high/100:g} 亿美元，中点同比约 {change(mid,c["revenue"]):+.1f}%。'
             f'减去第 53 周预计贡献的 {guide["extraWeek"]/100:g} 亿，按 52 周粗算约 {change(mid-guide["extraWeek"],c["revenue"]):+.1f}%。'
             f'管理层预计总 ARR 增长约 {guide["arr"]}%，经营现金流约 {guide["ocf"]/100:g} 亿美元。'+guide['segment'])
    business=[]
    for line in item['business']:
        yoy=line.get('reported') or [change(a,b) for a,b in zip(line['current'],line['prior'])]
        business.append(dict(title=line['title'],values=line['current'],prior=line['prior'],yoy=yoy))
    bridge=[dict(title=k,value=a,prior=b,delta=a-b) for k,(a,b) in item['cashBridge'].items()]
    note=(f'第四季经营现金流同比变动 {sum(x["delta"] for x in bridge)/100:+.2f} 亿美元。'
          f'其中递延收入变动少贡献 {-bridge[0]["delta"]/100:.2f} 亿，其他经营资产和负债变动少贡献 {-bridge[1]["delta"]/100:.2f} 亿。'
          '收款时点可能影响单季表现，不能据此认定客户流失。')
    return dict(business=business,basis=item['basis'],missing=item['missing'],outlook=outlook,
                guidance=guide,upper=change(high,c['revenue']),bridge=bridge,cashNote=note,
                url=item['url'],sheet=item['sheet'],filed=item['filed'])


def assess(data,asof,rows,years,c,metrics):
    extra=supplement(data['symbol'])
    notices=data.get('notices') or extra.get('notices',{})
    pending=next((n for n in notices.get('items',[]) if c['filed']<n['filed']<=asof),None)
    release=extra.get('release')
    issues=[]
    review=''
    out={'quarters':[], 'issues':issues}
    if pending:
        if extra.get('partial',{}).get('acc')==pending.get('acc') and 'partial' in extra:
            pending={**pending,**extra['partial']}
        out['pending']=pending
        issues.append(f'{pending["filed"]} 已有更新的 {pending["form"]} 业绩披露，尚未纳入本次估值。')
        review='先核对新公告，等财务数字纳入计算后再评估。'
    if data['pointInTime']:
        checked=notices.get('checked')
        if checked and checked<=asof:
            out['checked']=checked
        if data.get('noticeFailure','9999-12-31')<=asof or not checked or gap(asof,checked)>7:
            issues.append('近期公告清单未核实，可能有更新的业绩未计入，请刷新后核对。')
        qs=quarters(rows[-10:])
    elif data.get('cumulative'):
        qs=quarters(rows[-10:])
    else:
        single=data.get('quarterRows',extra.get('quarterRows',[]))
        qs=quarters([q for q in single if q['filed']<=asof and q['end']<=c['end']],False)
    out['quarters']=qs
    if len(qs)==4 and qs[-1]['end']==c['end'] and 255<=gap(qs[-1]['end'],qs[0]['end'])<=300:
        names={'revenue':'收入','profit':'净利润','ocf':'经营现金流','capex':'资本开支'}
        # Tolerate rounding of four separately reported quarters (in millions).
        totals={names[k]:[sum(q[k] for q in qs),c[k]] for k in names if all(k in q for q in qs)}
        diff=[k for k,(total,reference) in totals.items() if abs(total-reference)>max(3,abs(reference)*.005)]
        if diff:
            out['mismatch']=diff
            out['differences']={key:totals[key] for key in diff}
            issues.append('、'.join(diff)+'的四季合计与全年或近十二个月金额不符，需核对期间或重述。')
    continuous=(len(qs)>=2 and qs[-1]['end']==rows[-1]['end']==c['end']
                and 69<=gap(qs[-1]['end'],qs[-2]['end'])<=122)
    if data.get('financial'):
        out['review']=review
        online_checks(out,data,asof,years,c,metrics)
        return out
    if not continuous or any(q['yoy']['ocf'] is None for q in qs[-2:]):
        issues.append('近两季经营现金流缺少可比数据，暂时无法核实趋势。')
    else:
        a,b=qs[-2:]
        down=all(q['yoy']['ocf']<0 for q in (a,b))
        out['trend']=(f'{a["period"]}、{b["period"]} 单季经营现金流同比分别为 {a["yoy"]["ocf"]:+.1f}%、'
                      f'{b["yoy"]["ocf"]:+.1f}%，'+('已连续两季下降。' if down else '未连续两季下降。'))
        if down:
            issues.append('经营现金流已连续两季同比下降，需核实回款和营运资金变化。')
            review=review or '等下一季经营现金流同比止跌，并核实回款改善是否可持续。'
        elif b['yoy']['ocf']<0 and (b['yoy']['fcf'] or 0)<0 and c.get('preliminary'):
            issues.append(f'{b["period"]} 经营现金流同比下降 {-b["yoy"]["ocf"]:.1f}%，自由现金流下降 {-b["yoy"]["fcf"]:.1f}%。')
    if continuous and any(q.get(k) is None or k not in q.get('prior',{}) for q in qs[-2:] for k in ('revenue','fcf')):
        issues.append('近两季营收或自由现金流缺少同期对照，需补充季报。')
    if c.get('preliminary'):
        issues.append(f'{c["filed"]} 的 8-K 全年业绩未经审计，需与正式 10-K 核对。')
        review=review or '等 10-K 核对全年现金流，再看下一季经营现金流同比能否止跌。'
    if release and release['filed']<=asof and release['end']==c['end'] and not pending:
        details=out['release']=release_details(release,c)
        if metrics['predicted'] is not None and metrics['predicted']>details['upper']:
            issues.append(f'历史模型预计下一财年营收增长 {metrics["predicted"]:.1f}%，高于公司指引上限对应的 {details["upper"]:.1f}%。')
        issues.append('数字媒体净新增 ARR 未核实，无法据此确认续费和新增需求。')
    if len(years)>1 and 345<=gap(years[-1]['end'],years[-2]['end'])<=385:
        a,b=years[-2:]
        annual={k:change(b.get(k),a.get(k)) for k in ('revenue','profit','fcf','shares')}
        if not data.get('priceBasis') and a.get('shares') and b.get('shares') and 'fcf' in a and 'fcf' in b:
            annual['perShare']=change(b['fcf']/b['shares'],a['fcf']/a['shares'])
        out['annual']=annual
    if c['fcf']>0:
        for k in ('sbc','buyback'):
            if k in c:
                out[k+'Ratio']=100*c[k]/c['fcf']
    out['review']=review
    online_checks(out,data,asof,years,c,metrics)
    return out


def online_checks(out,data,asof,years,c,metrics):
    web=data.get('online')
    if not web or web['day']>asof:
        return
    issues=out['issues']
    notes=[]
    out['online']={**web,'analysis':notes}
    if not web['financial'] or web['day']!=asof:
        issues.append('最新财务数据或行情未核实，先更新后再考虑买入。')
    if web.get('priorDocuments') or not any(x['kind'] in ('filing','release') for x in web['documents']):
        issues.append('最新业绩披露日期尚未核实，当前估值可能遗漏新公告。')
    latest=next((x for x in web['documents'] if x['kind'] in ('filing','release')),None)
    if latest and (gap(asof,latest['filed'])>210 or 'stockanalysis.com' in latest['url']):
        issues.append('未核实近期交易所原始文件，不能只凭财务快照判断买入。')
    if (data['pointInTime'] and latest and latest['filed']>c['filed']
            and not out.get('pending') and 'stockanalysis.com' not in latest['url']):
        issues.append('找到较新的披露，尚未计入现金流模型。')
    if (not web.get('local') or web['local'].get('cached')) and (not web.get('industry') or web.get('priorIndustry')):
        issues.append('未核实最新行业数据，需先核查竞争环境与利润率是否可持续。')
    elif not web.get('priorIndustry') and (sector:=web.get('industry')):
        margin=sector['metrics'].get('Profit Margin','')
        if margin.endswith('%') and margin[:-1].replace(',','').lstrip('-').replace('.','',1).isdigit():
            spread=metrics['margin']-float(margin[:-1].replace(',',''))
            notes.append(f'本公司净利率 {metrics["margin"]:.1f}%，较该行业样本整体{("高" if spread>=0 else "低")} {abs(spread):.1f} 个百分点。'
                         +('需核对优势来自主营定价还是一次性收益。' if spread>=0 else '核查毛利、费用和业务组合能否改善。'))
    qs=out['quarters']
    for doc in web['documents']:
        raw=doc.get('sales')
        if not raw or raw['currency']!=data['base'] or web.get('priorDocuments'):
            continue
        quarter=next((q for q in qs if q['end']==raw['end'] and q.get('revenue') is not None),None)
        if quarter:
            matched=abs(raw['value']-quarter['revenue'])<=max(1,abs(raw['value'])*.005)
            out['online']['crossCheck']='与单季财务表一致' if matched else '与单季财务表不符'
            if not matched:
                out['sourceMismatch']=f'{raw["end"]} 公告单季营收与财务表不符，核对口径前暂停估值。'
                issues.insert(0,out['sourceMismatch'])
        elif raw['end']>c['end']:
            issues.insert(0,'公告已有更新一期单季收入，当前估值仍使用此前的现金流。')
        break
    if data.get('financial'):
        return
    if qs and qs[-1]['end']==c['end']:
        q=qs[-1]
        sales,flow=q['yoy']['revenue'],q['yoy']['ocf']
        if sales is not None and flow is not None:
            reason=('收入增长尚未转成更多现金，先查回款和存货。' if sales>0>flow else
                    '收入和现金流同步收缩，需先核实需求。' if max(sales,flow)<0 else
                    '两项均有增长，继续核对现金增量是否来自主营。' if min(sales,flow)>0 else
                    '收入与回款变化不同步，需排除收付时点影响。')
            notes.append(f'截至 {q["end"]} 的单季收入同比 {sales:+.1f}%，经营现金流同比 {flow:+.1f}%。'+reason)
        if q.get('marginDelta') is not None:
            delta=q['marginDelta']
            notes.append(f'单季营业利润率 {q["operatingMargin"]:.1f}%，同比变化 {delta:+.1f} 个百分点。'
                         +('收入收缩且利润率下降，需检查销量、折扣和固定成本。' if (sales or 0)<0 and delta<0 else
                           '核对利润率改善能否在下季延续。' if delta>0 else '关注定价和费用对盈利的影响。'))
            if (sales or 0)<0 and delta<0:
                issues.append('最近一季收入与营业利润率同时同比下降，不能只按过去增速判断便宜。')
    if web.get('priorDocuments') or not web['financial'] or web['day']!=asof:
        return
    last=years[-1]
    # A range comparison requires a next-quarter and full-year target in the same issuer release.
    # Some January year-ends are named after the prior calendar year.
    for item in web['guidance']:
        if not (item.get('salesRange') and item['period'].endswith(' 财年') and data['base']=='USD'
                and item['url'].startswith('https://www.sec.gov/Archives/') and last['revenue']>0
                and last['end']<=item['filed']<=asof and gap(asof,item['filed'])<=140):
            continue
        year=int(item['period'][:4])
        lag=year-int(last['end'][:4])
        if lag!=1 and not (lag==0 and last['end'][5:7]<='02'):
            continue
        if not any(g['url']==item['url'] and g['period'].startswith(str(year)+' Q') and g.get('salesRange')
                   for g in web['guidance']):
            continue
        low,high=[change(n,last['revenue']) for n in item['salesRange']]
        projected=metrics['predicted']
        if projected is None:
            break
        out['online']['comparison']=dict(period=item['period'],base=last['end'],low=low,high=high,predicted=projected)
        if projected>high and not out.get('release'):
            issues.insert(0,f'模型预计营收同比 {projected:+.1f}%，高于管理层指引上限对应的 {high:+.1f}%，需复核增长假设。')
            out['review']=out.get('review') or '等下一次财报核对实际营收和经营现金流。若增长不及预期，先下调假设，再复算估值。'
        break
