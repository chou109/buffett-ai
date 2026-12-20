import {useState} from 'react'
import {ArrowRight} from 'lucide-react'
import {money,num,pct,yi,type Report,type SingleQuarter} from './core'
import {External} from './ui'

const amount=(n?:number)=>n==null?'—':num(n/100)
const lines=[['revenue','营收'],['profit','净利润'],['ocf','经营现金流'],['fcf','自由现金流']] as const
const expanded=[...lines,['operating','营业利润'],['capex','资本开支']] as const

function PeriodDate({day}:{day?:string}){
  return <small title={day}>{day?<><span>{day.slice(0,2)}</span>{day.slice(2,7)}<span>{day.slice(7)}</span></>:'—'}</small>
}

function Movement({n}:{n?:number|null}){
  return <small className={n==null?'':n<0?'red':'green'}>{pct(n,true)}</small>
}

function QuarterSources({q}:{q:SingleQuarter}){
  const sources=[...q.inputs,...q.prior?.inputs||[]]
  const unique=[...new Map(sources.map(s=>[s.url,s])).values()]
  return <div><b>{q.end} · {q.period}</b>{unique.map(s=>
    <External href={s.url} key={s.url}>{s.url.includes('stockanalysis.com')?s.url.includes('cash-flow')?'现金流量表':'利润表':s.form+' · '+s.end}</External>)}</div>
}

export function Operations({r,tab}:{r:Report;tab?:(s:string)=>void}){
  const [prior,setPrior]=useState(false)
  const z=r.checks
  if(!z)return null
  const qs=z.quarters,a=z.annual,info=z.release
  const detailed=!tab
  return <section className="panel section-pad operating-check">
    <div className="spread flex-wrap gap-2"><h2>{detailed?'单季财务数据':'经营核验'}</h2>
      {tab?<button className="text-action" onClick={()=>tab('financials')}>查单季原表 <ArrowRight size={15}/></button>:
        <small>{r.pointInTime?'按披露日筛选':'当前快照，无法历史回测'}</small>}</div>
    {z.pending&&<div className="notice">{z.pending.note||'有新披露尚未计入。'}<External href={z.pending.url}>{z.pending.filed} · {z.pending.form}</External></div>}
    {z.differences&&<div className="notice">四季合计与当期报表不符，暂不估值。
      {Object.entries(z.differences).map(([key,[sum,total]])=><div key={key}>{key}四季合计 {amount(sum)} 亿，报表为 {amount(total)} 亿 {r.base}。</div>)}
      <div>本站在差额同时超过 300 万 {r.base} 和报表金额的 0.5% 时提示核查。</div></div>}
    {qs.length>0?<>
      <p className="reading">{z.trend||'最新两季缺少连续可比的经营现金流数据，暂不判断同比趋势。'}</p>
      <div className="spread quarter-tools"><small>单位为亿 {r.base}{prior?' · 上年同期':'，下行为同比'}</small>
        <button className="text-action" aria-pressed={prior} onClick={()=>setPrior(!prior)}>{prior?'返回本期':'看上年同期'}</button></div>
      <div className="table-scroll quarter-grid"><table aria-label="单季金额与同比">
        <thead><tr><th>{prior?'上年同期':'财季'}</th>{qs.map(q=><th key={q.end}>{q.period}<PeriodDate day={prior?q.prior?.end:q.end}/></th>)}</tr></thead>
        <tbody>{(detailed?expanded:lines).map(([k,title])=><tr key={k}><th>{title}</th>{qs.map(q=>
          <td key={q.end}>{amount(prior?q.prior?.[k]:q[k])}{!prior&&<Movement n={q.yoy[k]}/>}</td>)}</tr>)}
          {detailed&&!prior&&<tr><th>营业利润率</th>{qs.map(q=><td key={q.end}>{pct(q.operatingMargin)}<small>{q.marginDelta==null?'—':(q.marginDelta>0?'+':'')+num(q.marginDelta,1)+' 个百分点'}</small></td>)}</tr>}
        </tbody></table></div>
      {detailed&&<>
        <p className="subtext">{r.pointInTime?'一季度取原值，二、三季度用累计数减前一期累计数，四季度用全年减前三季度。':'来自 Stock Analysis 单季表，使用原始披露币种。'}上年同期缺失或基数非正时不列同比百分比。自由现金流为经营现金流减资本开支。</p>
        <details className="check-details"><summary>查看单季及同期来源</summary>
          <div className="period-links">{(r.pointInTime?qs:qs.slice(-1)).map(q=><QuarterSources q={q} key={q.end}/>)}</div></details>
      </>}
    </>:<p className="subtext">没有可核对的单季资料，不能用全年数代替季度趋势。</p>}
    {info&&<div className="cash-bridge">
      <p className="reading">{info.cashNote}</p>
      <details className="check-details"><summary>核对经营现金流变动</summary>
        <div className="table-scroll quarter-grid"><table aria-label="现金流变动明细"><thead><tr><th>项目 · 亿 {r.base}</th><th>本季</th><th>上年同期</th><th>差额</th></tr></thead>
          <tbody>{info.bridge.map(x=><tr key={x.title}><th>{x.title}</th><td>{amount(x.value)}</td><td>{amount(x.prior)}</td><td>{amount(x.delta)}</td></tr>)}
            <tr><th>经营现金流</th>{(['value','prior','delta'] as const).map(k=><td key={k}>{amount(info.bridge.reduce((sum,x)=>sum+x[k],0))}</td>)}</tr>
          </tbody></table></div>
        <External href={info.url}>8-K 附件 · 现金流量表</External>
      </details>
    </div>}
    {a&&<div className="annual-check">
      <h3>公司现金流与每股表现</h3>
      <p className="reading">{r.history.at(-1)?.end} 财年营收同比 {pct(a.revenue,true)}，净利润 {pct(a.profit,true)}，自由现金流 {pct(a.fcf,true)}。
        {a.shares!=null&&a.perShare!=null&&<>同期股数 {pct(a.shares,true)}，每股自由现金流 {pct(a.perShare,true)}。
          {a.fcf!=null&&Math.abs(a.perShare-a.fcf)>=.05&&<>与股数不变的情况相比，股数变化使每股增速{a.perShare>a.fcf?'提高':'降低'}了约 {num(Math.abs(a.perShare-a.fcf),1)} 个百分点。</>}</>}</p>
      {(z.sbcRatio!=null||z.buybackRatio!=null)&&<p className="reading">{r.current.period==='TTM'?'近十二个月':'该财年'}
        {z.buybackRatio!=null&&<>回购 {yi(r.current.buyback)} {r.base}，相当于自由现金流的 {pct(z.buybackRatio)}。</>}
        {z.sbcRatio!=null&&<>股权激励 {yi(r.current.sbc)} {r.base}，相当于自由现金流的 {pct(z.sbcRatio)}。</>}</p>}
    </div>}
  </section>
}

export function BusinessEvidence({r}:{r:Report}){
  const info=r.checks?.release
  if(!info)return null
  return <section className="panel section-pad operating-check business-check">
    <div className="spread flex-wrap gap-2"><h2>订阅业务与增长预期</h2><External href={info.sheet}>公司指标表 · {info.filed}</External></div>
    <p className="reading">公司总 ARR 衡量期末订阅合同的年化经常性收入。下表将其与各项订阅收入分开核对。</p>
    <div className="table-scroll quarter-grid"><table aria-label="经营指标与同比">
      <thead><tr><th>亿 {r.base} · 同比</th>{[1,2,3,4].map(i=><th key={i}>Q{i}</th>)}</tr></thead>
      <tbody>{info.business.map(line=><tr key={line.title}><th>{line.title}</th>{line.values.map((v,i)=>
        <td key={i} title={'上年同期 '+amount(line.prior[i])}>{amount(v)}<Movement n={line.yoy[i]}/></td>)}</tr>)}</tbody>
    </table></div>
    <p className="subtext">{info.basis}</p>
    <div className="notice">{info.missing}</div>
    <div className="annual-check">
      <div className="spread"><h3>管理层指引</h3><External href={info.url}>业绩公告</External></div>
      <p className="reading">{info.outlook}</p>
      <p className="reading">历史模型估计下一财年营收增速为 {pct(r.metrics.predicted)}。估值使用的前五年每股现金流增速为 {pct(r.growth)}。两项口径和期限不同，需要分别验证。</p>
    </div>
  </section>
}

export function StressTest({r}:{r:Report}){
  if(!r.stress)return null
  const {flat,afterSbc}=r.stress
  const rows=[{label:'长期零增长',...flat},...(afterSbc?[{label:'零增长并扣除股权激励',...afterSbc}]:[])]
  return <section className="panel section-pad operating-check stress-check">
    <div className="spread flex-wrap gap-2"><h2>如果现金流不再增长</h2><small>压力测试 · 非预测</small></div>
    <p className="reading">从第一年到永续期都按零增长测算{r.options.terminal!==0?'，取消原先 '+pct(r.options.terminal)+' 的永续增长假设':''}。折现率 {pct(r.options.discount)}，安全边际 {pct(r.options.safety)}。股价 {money(r.price,r.currency)} {r.price>flat.buy?'高于':'未超过'}零增长下的价格上限。</p>
    <div className="table-scroll quarter-grid"><table aria-label="零增长压力测试"><thead><tr><th>假设</th><th>每股现金流</th><th>每股价值</th><th>折价后上限</th></tr></thead>
      <tbody>{rows.map(x=><tr key={x.label}><th>{x.label}</th><td>{money(x.cash,r.currency)}</td><td>{money(x.value,r.currency)}</td><td><b>{money(x.buy,r.currency)}</b></td></tr>)}</tbody>
    </table></div>
    <p className="subtext">每股常态现金流 ÷ 折现率 ×（1 − 安全边际），用完整精度计算，向下保留两位小数。
      {afterSbc?'第二行从常态现金流中再扣去本期股权激励，模拟股东承担的成本。它并非现金支出，不能再重复扣除同一笔稀释。':''}</p>
  </section>
}
