import {BookOpen,Globe2} from 'lucide-react'
import {num,pct,type WebResearch} from './core'
import {External} from './ui'

const amount=(n:number)=>num(n/100,2)+' 亿'
const kind:Record<string,string>={filing:'定期报告',release:'业绩公告',forecast:'业绩预告',call:'管理层交流',operating:'经营数据'}

export function WebSources({web}:{web:WebResearch}){
  return <div className="web-sources">
    {web.documents.map(d=><div key={d.url+d.kind}>
      <small>{d.filed} · {kind[d.kind]}</small>
      <External href={d.url}>{d.title}</External>
    </div>)}
    {web.local&&<div><small>{web.local.day} · 本地同行</small>
      <External href={web.local.url}>{web.local.title} · {web.local.node?'新浪财经':'东方财富'}</External></div>}
    {web.relative&&<div><small>{web.relative.day} · 历史估值</small>
      <External href={web.relative.url}>估值倍数与回报率 · Stock Analysis</External></div>}
    {web.overview&&<div><small>{web.overview.end} · {web.overview.period}</small>
      <External href={web.overview.url}>利润表 · {web.overview.currency}</External></div>}
    {web.industry&&<div><small>{web.industry.checked} · 行业样本</small>
      <External href={web.industry.url}>{web.industry.title} · Stock Analysis</External></div>}
  </div>
}

export function OnlineResearch({web}:{web:WebResearch}){
  const {industry:s,local,overview:o,comparison:c,guidance,documents,relative:v}=web
  const multiple=local?.node?'市净率':'滚动市盈率'
  const value=local?.node?local.pb:local?.pe
  const sourceCount=documents.length+[s,local,v,o].filter(Boolean).length
  const latest=documents.find(d=>['filing','release'].includes(d.kind))
  const release=documents.find(d=>d.kind==='release')
  const official=documents.find(d=>d.sales)
  const call=documents.find(d=>d.remarks?.length)
  const conflict=c&&c.predicted>c.high
  return <section className="panel section-pad web-research">
    <div className="spread flex-wrap gap-2">
      <h2><Globe2 size={20}/>联网研究</h2>
      <small>核对时间 {web.checked} · 北京时间</small>
    </div>
    {latest&&<div className="latest-file"><span>{web.priorDocuments?'上次记录':'最近查到'} · {latest.filed}</span><External href={latest.url}>{latest.title}</External></div>}
    {web.alternate&&<p>通过{web.alternate.matched}匹配到同一发行人的 <External href={web.alternate.url}>{web.alternate.symbol}</External>，只补充公告和业绩会材料，股价及股数仍按当前上市证券核对。</p>}
    {official?.sales&&<div className="web-block">
      <div className="spread flex-wrap gap-2"><h3>公告原表核对</h3><External href={official.url+'#page='+official.sales.page}>原件第 {official.sales.page} 页</External></div>
      <p>{official.sales.end} 单季营收 <b>{amount(official.sales.value)}人民币</b>，同比 {pct(official.sales.yoy,true,2)}。{web.crossCheck}</p>
    </div>}
    {o&&<div className="web-block">
      <div className="spread flex-wrap gap-2"><h3>{web.specialty&&web.specialty+' · '}财务摘要</h3><External href={o.url}>{o.end} · {o.period} · {o.currency}</External></div>
      <div className={'web-figures'+(o.rows.length>=5?' many-values':'')}>{o.rows.map(x=><div key={x.label}><small>{x.label}</small><b>{amount(x.value)}</b>
        {x.yoy!=null&&<small>同比 {pct(x.yoy,true)}</small>}</div>)}</div>
      <p>{o.note}</p>
    </div>}
    {v&&<div className="web-block historical-multiples">
      <div className="spread flex-wrap gap-2"><h3>估值倍数与资本回报</h3><External href={v.url}>{v.day} · 历史对照</External></div>
      <div className="web-figures">{v.metrics.map(x=><div key={x.label}><small>{x.label}</small>
        <b>{num(x.value)}{x.unit}</b>
        <small>{x.median!=null?x.history.length+' 期中位 '+num(x.median)+x.unit:'可比年末不足 3 期'}</small>
      </div>)}</div>
      {v.text&&<p>{v.text}</p>}
      <details><summary>核对历史数值与口径</summary>
        {v.metrics.filter(x=>x.history.length>0).map(x=><p key={x.label}><strong>{x.label}</strong>　{x.history.map(([day,n])=>day+'　'+num(n)+x.unit).join('　/　')}</p>)}
        <small>取当前快照与同一证券最近五个可比财年末比较。估值倍数只比较正值。历史中位数用于观察估值变化，不能直接换算为买入价。</small>
      </details>
    </div>}
    <div className="web-block">
      <div className="spread flex-wrap gap-2"><h3>管理层指引{web.priorDocuments?' · 上次记录':''}</h3><small>公司预期，需用后续实绩验证</small></div>
      {c&&<div className={'web-compare'+(conflict?' caution':'')}>
        <b>{c.period}营收 · {conflict?'模型高于指引上限':c.predicted<c.low?'模型低于指引下限':'模型在指引区间内'}</b>
        <p>以上一财年（{c.base}）为基准，公司指引折合同比 {pct(c.low,true)} 至 {pct(c.high,true)}，历史模型预估 {pct(c.predicted,true)}。{conflict?'先核实增长假设，再看价格是否有吸引力。':'营收目标不直接代入现金流估值。'}</p>
      </div>}
      {!guidance.length&&<p>尚未提取到可核实的管理层目标。保留原文供查证，不用市场预测补空缺。</p>}
      {call&&<details><summary>管理层答问 · 仅作经营背景</summary>
        {call.remarks?.map((x,i)=><div key={i} className="web-guidance"><small>{x.speaker}</small><p>{x.excerpt}</p></div>)}
        <External href={call.url}>{call.filed} · 业绩会实录</External>
      </details>}
      {guidance.map((g,i)=><div className="web-guidance" key={i}>
        <div className="spread gap-2 flex-wrap"><b>{g.period||'期间待核对'} · {g.metric}{!g.numeric?'（定性）':''}
          {g.salesRange&&'　'+num(g.salesRange[0]/100)+' – '+amount(g.salesRange[1])+'美元'}
          {g.epsRange&&'　'+num(g.epsRange[0])+' – '+num(g.epsRange[1])+' 美元'}
          {g.estimate&&'　约 '+amount(g.estimate[0])+'美元 ± '+pct(g.estimate[1],false,1)}</b>
          <External href={g.url}>{g.filed} 原文{g.page?' · 第 '+g.page+' 页':''}</External></div>
        {g.speaker&&<small>{g.speaker}</small>}
        {g.salesRange||g.estimate||g.epsRange?<details><summary>核对原句</summary><p>{g.heading} {g.excerpt}</p></details>:<p>{g.heading} {g.excerpt}</p>}
      </div>)}
    </div>
    {local&&<div className="web-block">
      <div className="spread flex-wrap gap-2"><h3>{local.market}同行 · {local.title}{local.cached?' · 上次行情':''}</h3><External href={local.url}>{local.day} · {local.node?'新浪财经采集':'东方财富'}</External></div>
      <div className="web-figures">
        <div><small>本公司{multiple}</small><b>{value?num(value)+' 倍':'不可比'}</b></div>
        <div><small>同行{multiple}中位数</small><b>{num(local.median)} 倍</b></div>
        <div><small>相对中位数</small><b>{value?pct(100*(value/local.median-1),true):'—'}</b></div>
      </div>
      <details><summary>查看同业样本 · 共 {local.count} 家</summary>
        {local.peers.map(x=><div key={x.symbol} className="web-peer"><span>{x.name} · {x.symbol}</span><b>{num(x.pb??x.pe)} 倍</b></div>)}
      </details>
      <small>{local.node?'取同一行业市值靠前的 80 个标的中市净率为正的同行。采集日期不代表逐股交易日，可能存在时间差。':'按市值从高到低，在'+(local.market==='港股'?'港股':'本板块')+'前 300 个标的中选取同行，仅纳入同日正市盈率。'}排除本公司，列示前 {local.peers.length} 家。倍数差距不能单独证明低估。</small>
      {local.count<5&&<small>可比公司少于 5 家，个别公司的业绩波动可能显著影响比较结果。</small>}
    </div>}
    {s&&<div className="web-block">
      <div className="spread flex-wrap gap-2"><h3>行业对比{web.priorIndustry?' · 历史样本':''}</h3><External href={s.url}>{s.title}</External></div>
      <div className="web-figures">
        <div><small>美股上市样本</small><b>{num(s.count,0)} 家</b></div>
        <div><small>行业整体净利率</small><b>{s.metrics['Profit Margin']||'—'}</b></div>
        <div><small>行业市盈率</small><b>{s.metrics['PE Ratio']||'—'}</b></div>
      </div>
      {web.analysis?.map(line=><p key={line}>{line}</p>)}
      {!!s.peers.length&&<details><summary>可比公司 · {s.peers.map(x=>x.symbol).join(' / ')}</summary>
        {s.peers.map(x=><div key={x.symbol} className="web-peer"><span>{x.name} · {x.symbol}</span><b>{amount(x.revenue)}美元</b></div>)}
        <small>按页面中含营收的 {s.sample} 家公司排序，仅列前 {s.peers.length} 家。{s.median!=null?'样本营收中位数 '+amount(s.median)+'美元。':''}</small>
      </details>}
      <small>按美股上市公司的行业分类汇总，含境外发行人。各公司报告期可能不同，不能代表当地市场份额。</small>
    </div>}
    {!s&&web.analysis?.map(line=><p key={line}>{line}</p>)}
    {release&&web.facts.length>0&&<details className="web-block"><summary>业绩公告中的经营变化</summary>
      {web.facts.map(line=><p key={line}>{line}</p>)}<External href={release.url}>{release.title}</External></details>}
    {web.gaps.length>0&&<div className="web-gaps">{web.gaps.filter(x=>guidance.length||!x.includes('量化指引')).map(g=><p key={g}>{g}</p>)}</div>}
    {sourceCount>0&&<details className="web-docs"><summary><BookOpen size={15}/>查看资料来源 · {sourceCount}</summary>
      <WebSources web={web}/></details>}
  </section>
}
