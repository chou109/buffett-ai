import {useEffect,useState} from 'react'
import {ArrowRight,ArrowUpRight,ChevronLeft,ChevronRight,History,Search,Sparkles} from 'lucide-react'
import {api,err,kinds,money,num,tone,yi,type UI,type Source,type Quarter,type Decision,type BuffettCase} from './core'
import {Busy,CompanySearch,Empty,External,Mark,Problem,SourceCard} from './ui'

function Holdings({ui}:{ui:UI}){
  const [items,setItems]=useState<Quarter[]>(),[at,setAt]=useState(0),[error,setError]=useState('')
  useEffect(()=>{api<Quarter[]>('holdings').then(setItems).catch(e=>setError(err(e)))},[])
  if(error)return <Problem error={error}/>
  if(!items)return <Busy/>
  if(!items.length)return <Empty title="尚未收录 13F"/>
  const q=items[at]
  return <section className="panel section-pad">
    <div className="spread flex-wrap gap-3"><h2>伯克希尔季度持仓</h2>
      <select aria-label="选择申报季度" value={at} onChange={e=>setAt(Number(e.target.value))}>{items.map((i,k)=><option key={i.period} value={k}>{i.period}</option>)}</select></div>
    <p className="subtext">报告期末 {q.period} · 实际申报 {q.filed} · {q.positions.length} 项匹配持仓</p>
    <p className="notice">仅显示原始 13F 中有代码的股票记录，未合并修订披露。持仓不等于买入理由，也不能确认巴菲特本人做了决策。</p>
    <div className="table-scroll"><table className="holding-table"><thead><tr><th>公司</th><th>股票代码</th><th>股数</th><th>组合占比</th><th>研究</th></tr></thead>
      <tbody>{q.positions.map((p,i)=><tr key={p.ticker+i}><td>{p.issuer}</td><td>{p.ticker}</td><td>{num(p.shares,0)}</td><td>{p.weight}</td>
        <td><button className="text-action" onClick={()=>ui.open(p.ticker.replace('.','-'),q.filed)}>按披露日 <ArrowUpRight size={14}/></button></td></tr>)}</tbody></table></div>
    <div className="row-actions"><External href={q.source}>SEC 原始申报</External><External href={q.url}>13f.info 数据表</External></div>
  </section>
}

export function LibraryPage({ui,section}:{ui:UI;section:string}){
  const [q,setQ]=useState(''),[keyword,setKeyword]=useState(''),[author,setAuthor]=useState(''),[year,setYear]=useState('')
  const [offset,setOffset]=useState(0),[items,setItems]=useState<Source[]>([]),[busy,setBusy]=useState(false),[more,setMore]=useState(false)
  const [error,setError]=useState('')
  const category=section||'all'
  const kindsList:Record<string,string>={all:'全部资料',...kinds,holdings:'机构持仓'}
  useEffect(()=>{
    if(category==='holdings')return
    setBusy(true);setError('')
    const ctrl=new AbortController()
    const params=new URLSearchParams({q:keyword,kind:section,year:year||'0',author,offset:String(offset)})
    api<{items:Source[];more:boolean}>('library?'+params,undefined,'GET',ctrl.signal)
      .then(r=>{setItems(r.items);setMore(r.more)})
      .catch(e=>{if(!ctrl.signal.aborted)setError(err(e))})
      .finally(()=>{if(!ctrl.signal.aborted)setBusy(false)})
    return ()=>ctrl.abort()
  },[section,keyword,author,year,offset,category])
  function query(value:string){setOffset(0);setQ(value);setKeyword(value.trim())}
  return <main className="wrap content">
    <div className="page-title">
      <div><div className="eyebrow"><i/>PRIMARY SOURCES</div><h1>研究知识库</h1>
      <p>{num(ui.home.library.total,0)} 段可检索资料 · 股东信、合伙人信件、股东大会、访谈主题与机构披露</p></div>
      <button className="secondary" onClick={()=>ui.go('documents')}><Sparkles size={17}/>向档案提问</button>
    </div>
    <div className="section-tabs archive-tabs">{Object.entries(kindsList).map(([key,title])=><button key={key} className={category===key?'active':''} onClick={()=>ui.go(key==='all'?'library':'library/'+key)}>{title}</button>)}</div>
    {category==='holdings'?<Holdings ui={ui}/>:<>
      <section className="library-filters panel section-pad">
        <form className="library-form" onSubmit={e=>{e.preventDefault();query(q)}}>
          <label><Search size={19}/><input aria-label="搜索历史资料" value={q} type="search" placeholder="检索观点、公司、英文原文…" onChange={e=>setQ(e.target.value)}/></label>
          <select value={year} aria-label="资料年份" onChange={e=>{setOffset(0);setYear(e.target.value)}}><option value="">全部年份</option>
            {Array.from({length:Math.max(1,Number(ui.home.date.slice(0,4))-1956)},(_,i)=>Number(ui.home.date.slice(0,4))-i).map(v=><option key={v} value={v}>{v}</option>)}</select>
          <select value={author} aria-label="来源人物" onChange={e=>{setOffset(0);setAuthor(e.target.value)}}><option value="">全部来源</option><option>沃伦·巴菲特</option><option>查理·芒格</option></select>
          <button type="submit" className="primary">检索</button>
        </form>
        <div className="popular-tags">{['护城河','股东盈余','资本配置','安全边际','苹果 回购','可口可乐','能力圈'].map(k=><button key={k} onClick={()=>query(k)}>{k}</button>)}
          {(keyword||author||year)&&<button className="clear" onClick={()=>{query('');setAuthor('');setYear('')}}>清空筛选</button>}</div>
      </section>
      {error?<Problem error={error}/>:busy?<Busy text="检索原始资料…"/>:items.length?<><div className="source-grid">
        {items.map(i=><SourceCard key={i.id} item={i} ui={ui}/>)}</div>
        <div className="pagination"><button className="secondary" disabled={offset===0} onClick={()=>{setOffset(offset-8);window.scrollTo(0,190)}}><ChevronLeft size={15}/>上一页</button>
          <span>第 {offset/8+1} 页</span><button className="secondary" disabled={!more} onClick={()=>{setOffset(offset+8);window.scrollTo(0,190)}}>下一页<ChevronRight size={15}/></button></div>
      </>:<Empty title="没有找到匹配的资料"><p>试试其他关键词或年份。</p></Empty>}
    </>}
    <p className="subtext mt-5">巴菲特与芒格发言分别索引。早期信件为第三方档案，扫描页可能存在识别误差。无可靠说话人标签的访谈仅供查找视频。查看原文可核实上下文。</p>
  </main>
}

function HistoricalCases(){
  const [cases,setCases]=useState<BuffettCase[]>([]),[error,setError]=useState('')
  useEffect(()=>{api<BuffettCase[]>('cases').then(setCases).catch(e=>setError(err(e)))},[])
  if(error)return <Problem error={error}/>
  return <section className="case-notes">
    <div className="spread list-title"><h2>从历史决策中学习</h2><small>巴菲特致股东信 · 案例摘读</small></div>
    <div>{cases.map(c=><article key={c.key} className="panel section-pad">
      <div className="spread flex-wrap gap-2"><h3>{c.title}</h3>
        <External href={c.url}>{c.year} 年股东信 · {c.location}</External></div>
      <p className="reading">{c.text}</p><p className="question">{c.question}</p>
    </article>)}</div>
  </section>
}

export function ReviewPage({ui}:{ui:UI}){
  const [items,setItems]=useState<Decision[]>(),[error,setError]=useState('')
  const [symbol,setSymbol]=useState('AAPL'),[day,setDay]=useState('2016-04-28')
  useEffect(()=>{api<Decision[]>('decisions').then(setItems).catch(e=>setError(err(e)))},[])
  const complete=items?.filter(x=>x.actual!==null).length||0
  return <main className="wrap content">
    <div className="page-title"><div><div className="eyebrow"><i/>DECISION JOURNAL</div><h1>决策复盘</h1>
      <p>先锁定当时的判断，再把营收预测与下一财年的实际结果对照。</p></div>
      <CompanySearch ui={ui} compact/>
    </div>
    <section className="replay panel section-pad">
      <div><h2><History size={19}/>历史推演</h2><p>选择当时已披露的财报，按当日或此前最近一次收盘价重新估值。</p></div>
      <div className="row-actions">
        <select aria-label="回测公司" value={symbol} onChange={e=>setSymbol(e.target.value)}>
          {ui.home.items.filter(i=>i.pointInTime).map(i=><option value={i.symbol} key={i.symbol}>{i.name} · {i.symbol}</option>)}
        </select>
        <input type="date" aria-label="回测日期" min="2009-01-01" max={ui.home.date} value={day} onChange={e=>setDay(e.target.value)}/>
        <button className="primary" disabled={!day||day>ui.home.date} onClick={()=>ui.open(symbol,day)}>开始推演 <ArrowRight size={16}/></button>
      </div>
    </section>
    <div className="spread list-title"><h2>已保存的判断</h2><small>{items?.length||0} 份报告 · {complete} 份有后续披露</small></div>
    {error?<Problem error={error}/>:!items?<Busy/>:!items.length?
      <div className="panel"><Empty title="还没有保存过判断"><p>在公司报告里点击「保存判断」，保留当时的估值、理由和预测。</p>
        <button className="secondary" onClick={()=>ui.go('companies')}>研究一家公司 <ArrowRight size={15}/></button></Empty></div>:
      <div className="journal">{items.map(d=><article key={d.id} className="panel section-pad">
        <div className="spread"><div className="stock-name"><Mark item={d.snapshot}/><div><strong>{d.snapshot.name}</strong><small>{d.ticker} · {d.asof}</small></div></div>
          <span className={'status '+tone(d.snapshot.verdict)}>{d.snapshot.verdict}</span></div>
        <div className="key-figures">
          <div><small>分析时股价</small><b>{money(d.snapshot.price,d.snapshot.currency)}</b></div>
          <div><small>内在价值</small><b>{money(d.snapshot.fair,d.snapshot.currency)}</b></div>
          <div><small>下财年预测 · {d.snapshot.base}</small><b>{yi(d.forecast)}</b></div>
          <div><small>实际收入 · {d.snapshot.base}</small><b>{yi(d.actual)}</b></div>
        </div>
        <p className="reading">{d.why}</p>{d.note&&<p className="journal-note">{d.note}</p>}
        <div className="notice">{d.error!=null&&<b>预测 − 实际 {d.error>0?'+':''}{num(d.error,2)} 个百分点。 </b>}{d.detail}</div>
        <div className="row-actions"><button className="text-action" onClick={()=>ui.go('snapshot/'+d.id)}>原始快照 <ArrowUpRight size={14}/></button>
          <button className="text-action" onClick={()=>ui.open(d.ticker)}>当前报告 <ArrowUpRight size={14}/></button>
          {d.filing&&<External href={d.filing}>后续财报</External>}</div>
      </article>)}</div>}
    <HistoricalCases/>
  </main>
}
