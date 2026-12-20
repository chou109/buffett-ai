import { useEffect,useRef,useState,useId,type ReactNode } from 'react'
import { AlertCircle,ArrowRight,ChevronRight,ExternalLink,FileSearch,LoaderCircle,Search,Star,X } from 'lucide-react'
import {api,err,num,pct,money,kinds,marketName,type UI,type Company,type Source} from './core'

export function Dialog({title,close,children,wide=false}:{title:string;close:()=>void;children:ReactNode;wide?:boolean}){
  const ref=useRef<HTMLDialogElement>(null)
  useEffect(()=>{
    const d=ref.current!;d.showModal()
    const overflow=document.body.style.overflow
    document.body.style.overflow='hidden'
    return ()=>{d.close(); document.body.style.overflow=overflow}
  },[])
  return <dialog ref={ref} className={wide?'modal wide':'modal'} aria-label={title} onCancel={close}
    onClick={e=>{if(e.target===ref.current)close()}}>
    <div><header><h2>{title}</h2><button className="icon" aria-label="关闭" onClick={close}><X size={20}/></button></header>
    <div className="modal-in">{children}</div></div></dialog>
}
export const Busy=({text='正在整理研究数据…'}:{text?:string})=><div role="status" className="busy"><LoaderCircle size={21} className="spin"/>{text}</div>
export function Problem({error,retry}:{error:string;retry?:()=>void}){
  return <div className="problem" role="alert"><AlertCircle size={18}/><span>{error}</span>{retry&&<button onClick={retry}>重试</button>}</div>
}
export function Empty({title,children}:{title:string;children?:ReactNode}){
  return <div className="empty"><FileSearch size={30}/><strong>{title}</strong>{children}</div>
}
export const External=({href,children}:{href:string;children:ReactNode})=><a className="outside" target="_blank" rel="noopener noreferrer" href={href}>{children} <ExternalLink size={13}/></a>
export function Mark({item,small=false}:{item:Partial<Company>;small?:boolean}){
  const v=item.name||item.symbol||''
  return <span className={'mark '+(small?'small ':'')+(item.logo?'logo':'letters')} data-symbol={item.symbol}>
    {item.logo?<img src={item.logo} alt=""/>:v.slice(0,1)}
  </span>
}
export function StarButton({ui,item}:{ui:UI;item:Company}){
  const active=ui.home.watch.includes(item.symbol)
  const text=(active?'取消自选 ':'加入自选 ')+item.name
  return <button className={'icon star '+(active?'selected':'')} type="button" aria-label={text} aria-pressed={active} title={text} onClick={e=>{e.stopPropagation();ui.toggle(item.symbol)}}><Star size={17} fill={active?'currentColor':'none'} /></button>
}
export function Spark({values}:{values:number[]}){
  const id=useId().replaceAll(':','')
  if(!values?.length)return <>—</>
  const min=Math.min(...values),range=Math.max(...values)-min||1
  const points=values.map((v,i)=>(i*114/(values.length-1||1)).toFixed(1)+','+(29-26*(v-min)/range).toFixed(1)).join(' ')
  const color=values.at(-1)!>=values[0]?'#218364':'#c46953'
  return <svg className="spark" viewBox="0 0 114 36" preserveAspectRatio="none" aria-label="近 32 个交易日走势" role="img">
    <defs><linearGradient id={id} x1="0" x2="0" y1="0" y2="1"><stop stopColor={color} stopOpacity=".16"/><stop offset="1" stopColor={color} stopOpacity="0"/></linearGradient></defs>
    <polygon fill={'url(#'+id+')'} points={'0,36 '+points+' 114,36'}/>
    <polyline vectorEffect="non-scaling-stroke" points={points} fill="none" stroke={color} strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round"/>
  </svg>
}

type Match=Partial<Company>&{symbol:string;company:string}
export function CompanySearch({ui,compact=false,select}:{ui:UI;compact?:boolean;select?:(symbol:string)=>void}){
  const [query,setQuery]=useState(''),[show,setShow]=useState(false),[remote,setRemote]=useState<Match[]>([])
  const [narrow,setNarrow]=useState(false)
  useEffect(()=>{
    const media=window.matchMedia('(max-width: 600px)')
    const update=()=>setNarrow(media.matches)
    update();media.addEventListener('change',update)
    return ()=>media.removeEventListener('change',update)
  },[])
  const [cursor,setCursor]=useState(0),[pending,setPending]=useState(false),[confirmMarket,setConfirmMarket]=useState(false)
  const box=useRef<HTMLDivElement>(null)
  const lookup=useRef<{q:string;result:Promise<Match[]>}|null>(null)
  function search(q:string,signal?:AbortSignal){
    if(lookup.current?.q===q)return lookup.current.result
    const result=api<Match[]>('find?q='+encodeURIComponent(q),undefined,'GET',signal).catch(()=>[])
    lookup.current={q,result}
    return result
  }
  const q=query.trim().toLowerCase()
  const frequent=['AAPL','KO','0700.HK','600519.SS','MSFT']
  const known=q?ui.home.items.filter(i=>(i.symbol+' '+i.name+' '+i.alias+' '+i.company).toLowerCase().includes(q)):
    frequent.flatMap(key=>ui.home.items.filter(c=>c.symbol===key))
  function matches(rows:Match[]){
    const items:Match[]=[...known,...rows.filter(x=>!known.some(y=>y.symbol===x.symbol))]
    const rank=(v:Match)=>v.symbol===q.toUpperCase()?0:v.name?.toLowerCase()===q||v.company.toLowerCase()===q?1:
      rows.some(x=>x.symbol===v.symbol)?2:3
    return items.filter(item=>!/^\d+$/.test(q)||rows.some(x=>x.symbol===item.symbol)||(!rows.length&&pending))
      .sort((a,b)=>rank(a)-rank(b)).slice(0,8)
  }
  const hits=matches(remote)
  useEffect(()=>{
    const outside=(e:MouseEvent)=>{if(!box.current?.contains(e.target as Node))setShow(false)}
    document.addEventListener('pointerdown',outside)
    return ()=>document.removeEventListener('pointerdown',outside)
  },[])
  useEffect(()=>{
    setRemote([]);setCursor(0);setConfirmMarket(false)
    if(!q){setPending(false);return}
    const c=new AbortController()
    setPending(true)
    const timer=setTimeout(()=>search(q,c.signal).then(rows=>{
      if(!c.signal.aborted){setRemote(rows);setPending(false)}
    }),220)
    return ()=>{c.abort();clearTimeout(timer);lookup.current=null}
  },[q])
  const choose=(ticker:string)=>{setQuery('');setShow(false);(select||ui.open)(ticker)}
  async function submit(){
    if(!q){setShow(true);box.current?.querySelector('input')?.focus();return}
    const choices=pending&&!cursor&&hits[0]?.symbol!==q.toUpperCase()?matches(await search(q)):hits
    if(box.current?.querySelector('input')?.value.trim().toLowerCase()!==q)return
    if(!cursor&&!confirmMarket&&/^\d+$/.test(q)&&choices.length>1){
      setShow(true);setConfirmMarket(true);box.current?.querySelector('input')?.focus();return
    }
    if(choices[cursor])choose(choices[cursor].symbol)
    else setShow(true)
  }
  return <div className={'company-search '+(compact?'compact':'')} ref={box}
    onBlur={e=>{if(!e.currentTarget.contains(e.relatedTarget))setShow(false)}}>
    <form className="search-form" onSubmit={e=>{e.preventDefault();submit()}}>
      <Search size={compact?18:23} strokeWidth={1.8}/>
      <input aria-label="搜索公司" type="search" value={query} onFocus={()=>setShow(true)} onClick={()=>setShow(true)} autoComplete="off"
        onChange={e=>{setQuery(e.target.value);setShow(true)}} placeholder={compact||narrow?'搜索公司名称或代码':'输入公司名称或股票代码，如 AAPL、腾讯'}
        onKeyDown={e=>{
          if(e.nativeEvent.isComposing)return
          if(e.key==='Escape'){e.preventDefault();setShow(false)}
          if(e.key==='ArrowDown'||e.key==='ArrowUp'){
            e.preventDefault();setShow(true)
            const next=Math.max(0,Math.min(hits.length-1,cursor+(e.key==='ArrowDown'?1:-1)))
            setCursor(next)
            box.current?.querySelectorAll('.suggestions button')[next]?.scrollIntoView({block:'nearest'})
          }
        }}/>
      {!compact&&<button type="submit" className="primary">开始研究 <ArrowRight size={18}/></button>}
    </form>
    {show&&<div className="suggestions">
      <small>{confirmMarket?'代码对应多个市场，请选择上市公司':q?'匹配结果':'常用公司'}{!narrow&&<span>↑ ↓ 选择　Enter 确认　Esc 收起</span>}</small>
      {hits.map((x,i)=><button type="button" className={i===cursor?'hovered':''} key={x.symbol} onMouseMove={()=>setCursor(i)} onClick={()=>choose(x.symbol)}>
        <Mark item={x} small/><span>{x.name||x.company}</span><em>{x.symbol}</em><span className="market-name">{marketName(x.symbol)}</span><ChevronRight size={15}/></button>)}
      {!hits.length&&<p>{pending?'正在查找…':'未匹配到上市公司，请试试英文名称或带交易所后缀的代码。'}</p>}
    </div>}
  </div>
}
export function CompanyTable({items,ui}:{items:Company[];ui:UI}){
  return <div className="company-grid">
    <div className="company-row column-labels"><span>公司</span><span>收盘价</span><span>日涨跌</span><span title="近 32 个交易日的收盘价">32 日走势</span><span>内在价值</span><span>自选</span></div>
    {items.map(i=><div className="company-row stock" key={i.symbol} onClick={()=>ui.open(i.symbol)}>
      <button className="stock-name" title={'研究 '+i.name}><Mark item={i}/><span><strong>{i.name}</strong><small>{i.symbol}</small></span></button>
      <span title={i.priceDate} className="num price">{money(i.price,i.currency)}</span>
      <span className={'num variation '+((i.change||0)<0?'red':'green')}>{pct(i.change,true,2)}</span>
      <span><Spark values={i.spark}/></span>
      <span className="num valuation">{i.fair?money(i.fair,i.currency):<small>暂不估值</small>}</span>
      <StarButton ui={ui} item={i}/>
    </div>)}
  </div>
}

export function SourceCard({item,ui,index,short=false}:{item:Source;ui:UI;index?:number;short?:boolean}){
  const [answer,setAnswer]=useState(''),[error,setError]=useState(''),[busy,setBusy]=useState(false)
  async function read(){
    if(answer){setAnswer('');return}
    setBusy(true);setError('')
    try {
      const r=await api<{text:string}>('read/'+item.id+'?model='+encodeURIComponent(ui.model),{})
      setAnswer(r.text)
    }catch(e){setError(err(e))}finally{setBusy(false)}
  }
  return <article className={'source '+(short?'short':'')}>
    <div className="source-tags">{index!=null?<b>[{index}]</b>:null}<span>{kinds[item.kind]} · {item.year}</span><i>{item.author}</i><i>{item.location}</i>{item.relation&&<i>{item.relation}</i>}{item.topic&&<i>主题匹配 · {item.topic}</i>}</div>
    <h3>{item.title}</h3><p lang="en">{item.excerpt}</p>
    {answer&&<p className="interpretation">{answer}</p>}{error&&<Problem error={error}/>}
    <div className="row-actions"><External href={item.url}>{item.kind==='meeting'||item.kind==='interview'?'查看视频':'查看原文'}</External>
    <button className="text-action" disabled={busy} onClick={read}>{busy?'正在解读…':answer?'收起解读':'中文解读'}</button></div>
  </article>
}
export function PriceChart({r}:{r:{trend:[string,number][];currency:string;priceDate:string}}){
  const [cursor,setCursor]=useState<number>()
  const rows=r.trend,values=rows.map(v=>v[1])
  const min=Math.min(...values),max=Math.max(...values)
  const x=(i:number)=>i*600/Math.max(1,rows.length-1)
  const y=(i:number)=>127-113*(values[i]-min)/(max-min||1)
  const points=rows.map((_,i)=>x(i)+','+y(i)).join(' ')
  const current=cursor??(values.length-1)
  return <div className="price-chart">
    <div className="spread"><small>近 {rows.length} 个交易日</small><span>{rows[current][0]} &nbsp; <b>{money(values[current],r.currency)}</b></span></div>
    <svg viewBox="0 0 600 140" preserveAspectRatio="none" onMouseLeave={()=>setCursor(undefined)} onPointerMove={e=>{
      const rect=e.currentTarget.getBoundingClientRect()
      setCursor(Math.max(0,Math.min(rows.length-1,Math.round((e.clientX-rect.left)/rect.width*(rows.length-1)))))
    }}>
      <defs><linearGradient id="trending" x1="0" x2="0" y1="0" y2="1"><stop stopColor="#318268" stopOpacity=".20"/><stop offset="1" stopColor="#318268" stopOpacity=".01"/></linearGradient></defs>
      {[14,70,127].map(i=><path key={i} d={'M0 '+i+'H600'} stroke="#e8e9e3" strokeDasharray="4 4"/>)}
      <polygon points={'0,140 '+points+' 600,140'} fill="url(#trending)"/>
      <polyline points={points} stroke="#217059" strokeWidth="2.2" fill="none" vectorEffect="non-scaling-stroke"/>
      <path d={'M'+x(current)+' 0V140'} stroke="#93ada0" strokeDasharray="4 4"/>
      <circle cx={x(current)} cy={y(current)} r={4} fill="#195440"/>
    </svg>
    <div className="spread"><small>{rows[0][0]}</small><small>区间 {num(min)} – {num(max)}</small><small>{r.priceDate}</small></div>
  </div>
}
