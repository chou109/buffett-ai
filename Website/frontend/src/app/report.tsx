import {useEffect,useRef,useState} from 'react'
import {ArrowLeft,ArrowRight,Bookmark,BookOpen,ChevronRight,FileText,MessageSquare,RefreshCw} from 'lucide-react'
import {api,DEFAULT,err,marketName,money,num,pct,yi,tone,type Report,type Fiscal,type Holding,type Option,type Source,type UI,type ResearchStatus,type WebResearch} from './core'
import {Busy,Dialog,Empty,External,Mark,PriceChart,Problem,SourceCard,StarButton} from './ui'
import {CalculatorPanel} from './calculator'
import {DerivationPanel} from './derivation'
import {BusinessEvidence,Operations,StressTest} from './earnings'
import {OnlineResearch,WebSources} from './online'
import Chat from './chat'

export function FileStudy({ui,document}:{ui:UI;document:string}){
  return <main className="wrap content narrow">
    <div className="page-title"><div><div className="eyebrow"><i/>RESEARCH NOTES</div><h1>档案研读</h1><p>解读导入的资料，或对照原始档案追问巴菲特的投资方法。</p></div>
      <button className="secondary" onClick={()=>ui.upload()}><FileText size={16}/>导入新资料</button></div>
    <Chat ui={ui} full initial={document}/>
  </main>
}

function BuffettNote({r}:{r:Report}){
  const l=r.lens
  if(!l)return null
  return <section className="panel section-pad buffett-note">
    <div className="spread flex-wrap gap-2"><h2>未来三到五年怎么看</h2><small>巴菲特框架推演 · 非本人意见</small></div>
    <div className="reading"><p><b>发展判断</b>{l.outlook}</p>
      {l.signal&&<p><b>经营证据</b>{l.signal}</p>}
      <p className="negative-test"><b>什么会推翻判断</b>{l.check}</p>
    </div>
    <div className="precedent">
      <div className="spread flex-wrap gap-2">
        <strong><BookOpen size={16}/>{l.title} <i>·</i> {l.relation}</strong>
        <External href={l.url}>{l.year} 年致股东信 · {l.location}</External>
      </div>
      <p>{l.text}</p>
    </div>
  </section>
}

function SectorReview({web,r}:{web?:WebResearch;r?:Report}){
  const a=web?.assessment,d=r?.decision
  const profile=r?.profile||web?.profile
  return <>
    <section className="panel section-pad decision-summary quiet">
      <div className="spread flex-wrap gap-2"><span className="decision-label"><i/>{web?.specialty||r?.specialty||'经营'}研究</span>
        {r&&<small>收盘价 {money(r.close,r.currency)} · {r.priceDate}</small>}</div>
      <h2 className="call-title">{d?.title||a?.title||'暂不买入，估值依据不足'}</h2>
      <p className="call-reason">{d?.reason||a?.reason||'尚未取得可比的财务报表与行情。'}</p>
      <div className="call-next">
        {a?.signal&&<p><b>经营证据</b>{a.signal}</p>}
        <p><b>下一步看什么</b>{d?.trigger||a?.check||'等新一期报表披露后核对。'}</p>
      </div>
      {r?.blockers.filter(line=>!d?.reason.includes(line)).map(line=><p className="subtext" key={line}>{line}</p>)}
      {!!r?.warnings.length&&<details className="risk-list"><summary>需核查 {r.warnings.length} 项风险</summary>{r.warnings.map(line=><p key={line}>{line}</p>)}</details>}
      {profile?.description&&<details className="risk-list"><summary>主营业务{profile.industry?' · '+profile.industry:''}</summary>
        <p>{profile.description}</p>{profile.url&&<External href={profile.url}>公司资料</External>}</details>}
    </section>
    {web&&<OnlineResearch web={web}/>}
    {r&&<section className="panel section-pad"><h2>历史股价</h2><PriceChart r={r}/></section>}
  </>
}

function Investment({r,tab,simulate}:{r:Report;tab:(s:string)=>void;simulate?:(price:number|null)=>void}){
  if(r.specialty)return <SectorReview r={r} web={r.checks?.online}/>
  const m=r.metrics,c=r.current
  const d=r.decision
  const checks=r.fair!=null&&r.buy!=null?[
    {name:'折价要求',value:pct(r.options.safety,false,0),ok:r.price<=r.buy},
    {name:'保守估值',value:money(r.scenarios[0].value,r.currency),ok:r.price<=r.scenarios[0].value},
    {name:'经营与财务',value:'',ok:!r.warnings.length}
  ]:[]
  const old=r.history.at(-2),last=r.history.at(-1)!
  const historical=!r.business&&!r.profile?.description
  const topics=[
    ['能力圈',historical?'本次只看当时的披露，不使用今天的业务画像。仅凭数字无法判断是否真正看懂。':'先验证客户的购买动机、替代选择和再投资需求。仅凭财务比率无法确认能力圈。'],
    ['商业模式',r.business||r.profile?.description?.slice(0,380)||'需回看当时的业务分部、客户结构和收入来源。'],
    ['护城河假设',(r.moat?r.moat+'可能构成竞争壁垒。':'竞争优势需要结合行业资料核实。')+'近 '+m.years+' 年有 '+m.positive+' 年自由现金流为正，正现金流本身不能证明壁垒。'],
    ['定价权',old&&old.revenue>0?'最近两个财年的净利率从 '+pct(old.profit/old.revenue*100)+' 变为 '+pct(last.profit/last.revenue*100)+'。仍需把提价、成本、销量与产品组合分开核查。':'需核对提价后的销量、客户留存和份额，不能只看收入增速。'],
    ['管理层与资本配置',(c.buyback!=null?'本期回购支出 '+yi(c.buyback)+' '+r.base+'。':'本期资料未单列可比回购支出。')+(c.dividend!=null?'现金分红 '+yi(c.dividend)+' '+r.base+'。':'')+'需结合回购时的估值和历史承诺评估，暂不对诚信打分。'],
    ['财务质量','本期经营现金流 '+yi(c.ocf)+'，资本开支 '+yi(c.capex)+'，剩余自由现金流 '+yi(c.fcf)+' '+r.base+'。'+(m.conversion!=null?'自由现金流相当于净利润的 '+pct(m.conversion)+'。':'利润非正，现金转化率没有可比性。')],
    ['长期发展',r.risk||'跟踪下一期营收、现金转化与资本开支是否同步。若现金回报持续恶化，降低增长假设。'],
    ['内在价值',r.fair?'以每股常态现金流 '+money(r.cashPerShare,r.currency)+' 为起点，前五年增速 '+pct(r.growth)+'，三档估值范围为 '+money(r.scenarios[0].value,r.currency)+' – '+money(r.scenarios[2].value,r.currency)+'。':r.why],
    ['安全边际',r.buy?'预留 '+pct(r.options.safety,false,0)+' 安全边际后，估值参考价为 '+money(r.buy,r.currency)+'。若盈利或现金流预期下调，参考价也会随之变化。':'现金流折现不适用，暂不提供价格门槛。']
  ]
  return <>
    <section className={'panel section-pad decision-summary '+tone(r.verdict)}>
      <div className="spread"><span className="decision-label"><i/>{r.options.price?'模拟结果':'模型结论'}</span>
        <small>{r.options.price?'实际收盘 '+money(r.close,r.currency):'收盘价'} · {r.priceDate} · {r.currency}</small></div>
      <h2 className="call-title">{d?.title||r.verdict}</h2>
      <p className="call-reason">{d?.reason||r.why}</p>
      {r.checks&&<div className="report-dates">
        <span>财报期末 {c.end}</span>
        <External href={c.url}>{c.form}{c.preliminary?' · 未审计':''} · {c.published||c.filed} {r.pointInTime||c.published?'披露':'采集'}</External>
        {r.checks.checked&&<span>公告核对至 {r.checks.checked}</span>}
      </div>}
      {r.checks?.pending&&<div className="notice"><External href={r.checks.pending.url}>{r.checks.pending.filed} · {r.checks.pending.form}</External> 尚未计入，估值沿用上期数据。</div>}
      <div className="key-figures">
        {(r.fair!=null?[[r.options.price?'模拟股价':'收盘价',money(r.price,r.currency)],['基准内在价值',money(r.fair,r.currency)],
          ['当前安全边际',pct(r.margin,true)],['估值参考价',money(r.buy,r.currency)]]:
          [[r.options.price?'模拟股价':'收盘价',money(r.price,r.currency)],['净利润 · '+r.base,yi(c.profit)],['自由现金流 · '+r.base,yi(c.fcf)],['估值参考价','暂不报价']]).map(([k,v],i)=>
          <div key={k}><small>{k}{i===3&&r.fair!=null&&<button className="trace-link" onClick={()=>tab('derivation')}>看推导<ChevronRight size={12}/></button>}</small>
            <b className={i===2&&(r.margin??c.fcf)<0?'red':i>=2&&d?.action==='买入候选'?'green':''}>{v}</b></div>)}
      </div>
      {checks.length>0&&<>
        <div className="decision-checks">{checks.map(({name,value,ok},i)=>
          <div className={ok?'':'pending'} key={name}>
            <span>{name} {value}</span><b>{i===2?(ok?'未见阻碍':r.warnings.length+' 项待核查'):ok?'满足':i===1?'股价偏高':'折价不足'}</b>
          </div>)}
        </div>
        <p className="decision-explain">估值参考价按基准内在价值预留 {pct(r.options.safety,false,0)} 折价计算。股价还要不高于保守估值，并通过经营与财务核查，才列为买入候选。</p>
      </>}
      {d&&<div className="call-next">
        {r.fair!=null&&r.lens&&<p><b>增长门槛</b>{r.lens.reason}</p>}
        <p><b>{r.fair==null?'何时重估':d.action==='买入候选'?'失效条件':'何时再看'}</b>{d.trigger}</p>
      </div>}
      {!r.fair&&r.blockers.filter(b=>!d?.reason.includes(b)).map(b=><p className="subtext" key={b}>{b}</p>)}
      {!!r.warnings.length&&<details className="risk-list" open={r.verdict==='重点核查'}><summary>需核查 {r.warnings.length} 项风险</summary>{r.warnings.map(w=><p key={w}>{w}</p>)}</details>}
      {r.fair!=null&&<div className="decision-tools">
        {simulate&&r.options.price!=null?<button className="text-action" onClick={()=>simulate(null)}>恢复收盘价</button>:
          simulate&&d?.entry!=null&&d.entry>=.01&&<button className="text-action" title="取估值参考价和保守估值中的较低值，向下取到分" onClick={()=>simulate(d.entry)}>按 {money(d.entry,r.currency)} 试算</button>}
        <button className="text-action" onClick={()=>tab('calculator')}>调整估值假设 <ArrowRight size={14}/></button>
      </div>}
    </section>
    {r.checks?.online&&<OnlineResearch web={r.checks.online}/>}
    {!r.specialty&&<Operations r={r} tab={tab}/>} 
    <BusinessEvidence r={r}/>
    <StressTest r={r}/>
    <BuffettNote r={r}/>
    <section className="panel section-pad">
      <div className="spread"><h2>增长与现金流</h2><button className="text-action" onClick={()=>tab('financials')}>查阅财报 <ArrowRight size={15}/></button></div>
      <div className="metric-strip">
        <div><small>三年营收复合增速</small><b>{pct(m.cagr)}</b></div><div><small>下一财年营收增速预测</small><b>{pct(m.predicted)}</b></div><div><small>自由现金流收益率</small><b>{pct(m.yield)}</b></div>
      </div>
      <p className="reading">{m.forecast!=null?'以截至 '+m.fiscal+' 的财年为基准，'+(r.model?'营收模型 V'+r.model:'历史增速基线')+' 估计下一财年收入为 '+yi(m.forecast)+' '+r.base+'。':''}请跟踪收入增长能否转化为股东可以支配的现金。</p>
      {r.priceBasis&&<small>{r.priceBasis}，股本变化可能造成价格跳空。</small>}<PriceChart r={r}/>
    </section>
    <section className="panel section-pad">
      <h2>九项投资判断</h2><p className="subtext">按公开投资原则推演。竞争壁垒和发展方向是待验证的研究假设。</p>
      <dl className="topics">{topics.map(([key,val],i)=><div key={key}><dt><span>{String(i+1).padStart(2,'0')}</span>{key}</dt><dd>{val}</dd></div>)}</dl>
      <button className="text-action" onClick={()=>tab('evidence')}>查看依据和历史档案 <ArrowRight size={15}/></button>
    </section>
  </>
}

function Financials({r}:{r:Report}){
  const c=r.current
  const rows=c.period==='TTM'?[c,...r.history.slice().reverse()]:r.history.slice().reverse()
  const fields:[keyof Fiscal,string][]=[['revenue','营业收入'],['profit','净利润'],['operating','营业利润'],['ocf','经营现金流'],['capex','资本开支'],['fcf','自由现金流'],['cash','现金及等价物'],['debt','长期债务'],['equity','股东权益'],['shares','股数（亿股）']]
  fields.push(['gross','毛利润'],['rd','研发费用'],['inventory','存货'],['receivables','应收账款'],['debtDue','流动债务'],['buyback','回购支出'],['sbc','股权激励'],['dividend','现金分红'])
  return <>{!r.specialty&&<Operations r={r}/>}<section className="panel section-pad"><h2>历史财报</h2>
    <p className="subtext">单位为亿 {r.base}，横向滚动查看各期披露。股数按拆股调整，空值表示未匹配到可比字段。</p>
    <div className="table-scroll financial-table"><table>
      <thead><tr><th>项目</th>{rows.map(y=><th key={y.end}>{y.period==='TTM'?'近十二个月':y.end.slice(0,4)+' 财年'}<small>{y.end}{y.preliminary?' · 未审计':''}</small></th>)}</tr></thead>
      <tbody>{fields.map(([key,title])=><tr key={key}><th>{title}</th>{rows.map(y=><td key={y.end}>{y[key]==null?'—':num(Number(y[key])/100)}</td>)}</tr>)}</tbody>
    </table></div>
    <div className="notice">自由现金流 = 经营现金流 − 资本开支。{r.specialty?'该差额不能直接代表可分配利润，未用于本次估值。':c.preliminary?'全年现金流采用 10-Q 前三季累计加 8-K 第四季单季，见下方原始字段。':(r.pointInTime||r.priceBasis)&&c.period==='TTM'?'最近十二个月金额用上一财年数加本年累计数，再减上年同期数。':'使用数据源披露的当期数。'}</div>
    </section>
    <section className="panel section-pad"><h2>原始字段</h2>
      <p className="subtext">最近一期财报字段映射，可据此核对原表。下方列出基准期末和数据来源。</p>
      <div className="tag-table">{fields.map(([key,name])=>c.tags[key]&&<div key={key}><span>{name}</span><code>{c.tags[key]}</code></div>)}</div>
    </section><Sources r={r} />
  </>
}
function Sources({r}:{r:Report}){
  return <section className="panel section-pad">
    <h2>数据出处</h2>
    {r.checks?.online&&<WebSources web={r.checks.online}/>}
    <div className="data-links">{r.sources.map(y=><div key={y.url+y.end}>
      <External href={y.url}>{y.form} · {y.end}</External><small>{r.pointInTime?'披露日':'采集日'} {y.filed}</small>
    </div>)}
    {r.checks?.release&&<div><External href={r.checks.release.sheet}>公司季度经营指标表 · 订阅与 ARR</External><small>披露日 {r.checks.release.filed}</small></div>}
    {r.checks?.pending&&<div><External href={r.checks.pending.url}>尚未计入 · {r.checks.pending.form}</External><small>披露日 {r.checks.pending.filed}</small></div>}
    {r.urls.map(url=><div key={url}><External href={url}>{url.includes('sec.gov')?'SEC · Company Facts':url.includes('yahoo')?'汇率历史':url.includes('StockStructure')?'股本结构':url.includes('source=lrb')?'利润表':url.includes('income-statement')?'利润表及股数':/balance|source=fzb/.test(url)?'资产负债表':'现金流量表'}</External><small>{new URL(url).hostname}</small></div>)}
    <div><External href={r.quoteUrl}>历史行情 · {r.symbol}</External><small>{r.priceDate}</small></div>
    {r.profile.url&&<div><External href={r.profile.url}>公司业务概况</External><small>{r.profile.industry}</small></div>}
    </div>
  </section>
}
function Evidence({r,ui}:{r:Report;ui:UI}){
  const [info,setInfo]=useState<{items:Source[];holding?:Holding&{period:string;filed:string;url:string}}>()
  const [error,setError]=useState('')
  useEffect(()=>{
    api<NonNullable<typeof info>>('evidence/'+r.symbol+'?asof='+r.asof).then(setInfo).catch(e=>setError(err(e)))
  },[r.symbol,r.asof])
  return <><Sources r={r}/><section className="panel section-pad">
    <h2>巴菲特历史档案</h2><p className="subtext">检索到的相近案例和方法，不代表他对这家公司的当前看法。</p>
    {!info&&!error&&<Busy text="正在检索历史资料…"/>}{error&&<Problem error={error}/>}
    {info&&<>
      {info.holding&&<div className="notice">伯克希尔在 {info.holding.period} 的原始 13F 披露持有 {num(info.holding.shares,0)} 股，占披露组合 {info.holding.weight}。无法据此确认具体决策人。<External href={info.holding.url}>核查申报</External></div>}
      {info.items.length?info.items.map((s,i)=><SourceCard key={s.id} ui={ui} item={s} index={i+1}/>):<Empty title="未检索到可靠的关联资料"/>}
    </>}
  </section></>
}
const sections=[['','投资判断'],['derivation','参考价推导'],['calculator','估值推演'],['financials','财务数据'],['evidence','证据来源']]
export function CompanyPage({ui,ticker,day,doc,snapshot,tab,setTab}:{ui:UI;ticker:string;day:string;doc:string;snapshot:boolean;tab:string;setTab:(s:string)=>void}){
  const [r,setR]=useState<Report>(),[loading,setLoading]=useState(true)
  const showCalculation=()=>setTab('derivation')
  const [error,setError]=useState(''),[saving,setSaving]=useState(false),[note,setNote]=useState(''),[modal,setModal]=useState(false)
  const [date,setDate]=useState(day||ui.home.date),[phase,setPhase]=useState('')
  const [partial,setPartial]=useState<WebResearch|null>(null)
  const request=useRef<AbortController|null>(null)
  const updating=!!phase
  const past=!!day&&day!==ui.home.date
  const [chatVisible,setChatVisible]=useState(false)
  useEffect(()=>{
    const chat=document.getElementById('chatbox')
    if(!chat||snapshot)return
    const observer=new IntersectionObserver(([entry])=>setChatVisible(entry.isIntersecting))
    observer.observe(chat)
    return ()=>observer.disconnect()
  },[!!r,!!partial,snapshot,loading])
  async function run(options:Option=DEFAULT,check?:'open'|'refresh'){
    request.current?.abort()
    const ctrl=request.current=new AbortController(),signal=ctrl.signal
    setLoading(true);setError('')
    try{
      if(check&&!past&&!snapshot){
        const url='research/'+encodeURIComponent(ticker)
        setPhase('正在联网核对公司资料')
        let state=await api<ResearchStatus>(url+(check==='refresh'?'?force=true':''),{},'POST',signal)
        const deadline=Date.now()+240000
        while(state.phase&&!signal.aborted){
          setPhase(state.phase)
          if(Date.now()>deadline)throw new Error('资料仍在后台核对，请稍后重试。')
          await new Promise(resolve=>setTimeout(resolve,1100))
          state=await api<ResearchStatus>(url,undefined,'GET',signal)
        }
        if(signal.aborted)return
        if(!state.available){
          if(!state.result)throw new Error('未读取到核对结果，请重新查询。')
          setPartial(state.result);setR(undefined)
          return
        }
        setPhase('正在计算估值并核对假设')
      }
      const result=await (snapshot?api<Report>('decisions/'+ticker,undefined,'GET',signal):
        api<Report>('report',{symbol:ticker,asof:day,options},'POST',signal))
      if(signal.aborted)return
      setR(result);setPartial(null)
      if(!snapshot&&check){
        api('visit/'+ticker,{}).then(()=>ui.reload()).catch(()=>{})
      }
    }catch(e){if(!signal.aborted)setError(err(e))}
    finally{if(!signal.aborted){setLoading(false);setPhase('')}}
  }
  useEffect(()=>{
    void run(DEFAULT,'open')
    return ()=>request.current?.abort()
  },[ticker,day,snapshot])
  const refresh=()=>run(r?.options||DEFAULT,'refresh')
  async function save(){
    if(!r)return
    setSaving(true)
    try{
      await api('decisions',{symbol:r.symbol,asof:r.asof,options:r.options,priceDate:r.priceDate,version:r.model,note})
      setModal(false);setNote('');setSaving(false);ui.toast('已保存，可在决策复盘查看');void ui.reload()
    }catch(e){setSaving(false);ui.toast(err(e))}
  }
  return <main className="wrap content report">
    <div className="breadcrumbs"><button onClick={()=>ui.go(snapshot?'review':'home')}><ArrowLeft size={15}/> {snapshot?'返回复盘':'研究首页'}</button><ChevronRight size={14}/>{snapshot?'已存档报告':'公司研究'}</div>
    {error&&<Problem error={error} retry={refresh}/>}
    {!r&&loading&&(phase?<section className="panel section-pad web-loading">
      <h2>{ticker} · 联网研究</h2>
      <Busy text={phase+'…'}/>
      <p>首次查询需要读取公开资料。完成后可查看披露日期、原文和未核实的项目。</p>
    </section>:<Busy text={snapshot?'正在读取历史报告…':ticker+' · 正在核对财报和行情…'}/>)}
    {!r&&!loading&&(partial?<div className="limited-research">
      <div className="spread flex-wrap gap-2"><h1>{partial.name&&partial.name!==ticker?partial.name+' · ':''}{ticker} · {marketName(ticker)}</h1>
        <button className="secondary" onClick={refresh}><RefreshCw size={16}/>重新核对</button></div>
      <div className="report-layout">
        <div className="report-left"><SectorReview web={partial}/></div>
        <Chat ui={ui} limited={{symbol:ticker,checked:partial.checked}}/>
      </div>
      {!chatVisible&&<a className="mobile-chat" href="#chatbox" onClick={e=>{e.preventDefault();document.getElementById('chatbox')?.scrollIntoView({behavior:'smooth'})}}><MessageSquare size={16}/>追问</a>}
    </div>:<Empty title="未能生成这份报告"><button className="secondary" onClick={()=>ui.go('companies')}>重新选择公司</button></Empty>)}
    {r&&<>
      {phase&&<div className="notice" role="status">{phase}，下方仍显示上次结果。</div>}
      <div className="report-title">
        <div className="identity"><Mark item={r}/><div><h1>{r.name}</h1><p>{r.symbol} · {marketName(r.symbol)} · {r.currency}</p></div><StarButton ui={ui} item={r}/></div>
        {!snapshot&&<div className="report-actions">
          {!past&&<button onClick={refresh} disabled={updating||loading} className="icon refresh" aria-label="更新财报和行情" title="更新财报、指引、行业数据和行情"><RefreshCw className={updating?'spin':''} size={17}/></button>}
          {r.pointInTime&&<div className="date-input"><input aria-label="分析截止日期" type="date" max={ui.home.date} min="2009-01-01" value={date} onChange={e=>setDate(e.target.value)}/>
            <button disabled={!date||date===r.asof} onClick={()=>ui.open(ticker,date)}>{date===r.asof?'截止日':'推演'}</button></div>}
          <button className="primary" onClick={()=>setModal(true)} disabled={loading||updating}><Bookmark size={16}/>保存判断</button>
        </div>}
      </div>
      {(past||snapshot)&&<div className="notice spread"><span>{snapshot?'只读快照':'历史推演'} · 截至 {r.asof}。{past?'只取当日已披露财报和当时价格，使用历史增长基线。':''}</span>
        <button className="text-action" onClick={()=>ui.open(r.symbol)}>回到当前 <ArrowRight size={15}/></button></div>}
      <div className={'report-layout '+(snapshot?'readonly':'')}>
        <div className="report-left">
          <div className="section-tabs">{sections.filter(([id])=>!r.specialty||!['derivation','calculator'].includes(id)).map(([id,s])=><button key={id} className={tab===id?'active':''} aria-current={tab===id?'page':undefined} onClick={()=>setTab(id)}>{s}</button>)}</div>
          {r.specialty&&['derivation','calculator'].includes(tab)?<SectorReview r={r} web={r.checks?.online}/>:
          tab==='derivation'?<DerivationPanel r={r} tab={setTab} readonly={snapshot}/>:
            tab==='calculator'?<CalculatorPanel r={r} run={run} readonly={snapshot} busy={loading||updating} showCalculation={showCalculation}/>:
            tab==='financials'?<Financials r={r}/>:tab==='evidence'?<Evidence r={r} ui={ui}/>:
            <Investment r={r} tab={setTab} simulate={snapshot||loading||updating?undefined:price=>run({...r.options,price})}/>}
        </div>
        {!snapshot&&<Chat ui={ui} report={r} initial={doc} showCalculation={showCalculation}/>}
      </div>
      {!snapshot&&!chatVisible&&<a className="mobile-chat" href="#chatbox" onClick={e=>{e.preventDefault();document.getElementById('chatbox')?.scrollIntoView({behavior:'smooth'})}}><MessageSquare size={16}/>追问</a>}
      {modal&&<Dialog title="保存本次判断" close={()=>setModal(false)}>
        <p className="reading">{r.name} · {r.asof} · {r.verdict}</p>
        <p className="subtext">保存当前价格、假设、估值及营收预测。下一份年报可用后，可在决策复盘比较实际结果。</p>
        <textarea className="save-note" aria-label="研究笔记" value={note} maxLength={1600} placeholder="记录你在意的风险、需要验证的假设或改变判断的条件（选填）" onChange={e=>setNote(e.target.value)}/>
        <div className="modal-actions"><button className="secondary" onClick={()=>setModal(false)}>取消</button>
          <button className="primary" disabled={saving} onClick={save}>{saving?'保存中…':'确认保存'}</button></div>
      </Dialog>}
    </>}
  </main>
}
