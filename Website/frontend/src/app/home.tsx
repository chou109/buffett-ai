import {useState} from 'react'
import {ArrowRight,ArrowUpRight,BookOpen,LibraryBig,ChevronLeft,ChevronRight,Clock3,Mic2,ScrollText,Layers,Mails,Video} from 'lucide-react'
import {asDay,marketName,type UI} from './core'
import {CompanySearch,CompanyTable,Empty} from './ui'

const notes=[
  {year:1996,text:'能力圈有多大并不重要，重要的是你知道它的边界在哪里。',url:'1996.html'},
  {year:1992,text:'如果算出的价值只比价格高一点，就没有足够的安全边际。',url:'1992.html'},
  {year:2007,text:'一门真正出色的生意，需要有能长期守住高回报的护城河。',url:'2007ltr.pdf#page=5'},
  {year:1986,text:'估计股东能拿走多少现金，先要算清维持竞争力需要投入多少。',url:'1986.html'},
  {year:1989,text:'以合理的价格买入出色的公司，胜过以出色的价格买入普通的公司。',url:'1989.html'},
  {year:2022,text:'几次正确的重大决策，经过足够长的时间，就能带来巨大的变化。',url:'2022ltr.pdf#page=3'}
]
function Notebook(){
  const [index,setIndex]=useState(0)
  const note=notes[index]
  return <section className="notebook">
    <div className="spread"><span className="gold-label"><BookOpen size={17}/> 投资札记</span>
      <div className="note-arrows">
        <button onClick={()=>setIndex((index+notes.length-1)%notes.length)} aria-label="上一条札记"><ChevronLeft size={16}/></button>
        <button onClick={()=>setIndex((index+1)%notes.length)} aria-label="下一条札记"><ChevronRight size={16}/></button>
      </div>
    </div>
    <div className="quote-symbol" aria-hidden="true">“</div>
    <blockquote>{note.text}</blockquote>
    <a href={'https://www.berkshirehathaway.com/letters/'+note.url} target="_blank" rel="noreferrer">
      <i/> {note.year} 年致股东信 · 观点摘译 <ArrowUpRight size={14}/>
    </a>
  </section>
}
function LibraryPreview({ui}:{ui:UI}){
  const {library}=ui.home
  const count=(k:string)=>library.groups.find(g=>g.kind===k)?.years||0
  return <section className="panel lib-preview">
    <div className="spread"><h3><LibraryBig size={18}/>研究资料库</h3><button className="icon" aria-label="打开研究资料库" onClick={()=>ui.go('library')}><ArrowUpRight size={17}/></button></div>
    <button onClick={()=>ui.go('library/letter')}><ScrollText/>历年致股东信 <span>{count('letter')} 封</span></button>
    <button onClick={()=>ui.go('library/meeting')}><Mic2/>股东大会记录 <span>{count('meeting')} 年</span></button>
    <button onClick={()=>ui.go('library/partnership')}><Mails/>早期合伙人信件 <span>1957–1970</span></button>
    <button onClick={()=>ui.go('library/interview')}><Video/>媒体访谈索引 <span>{library.groups.find(g=>g.kind==='interview')?.documents||30} 条</span></button>
    <button onClick={()=>ui.go('library/holdings')}><Layers/>伯克希尔持仓 <span>{ui.home.holdings} 季度</span></button>
  </section>
}
export function MarketPanel({ui,full=false,watch=false}:{ui:UI;full?:boolean;watch?:boolean}){
  const [filter,setFilter]=useState('全部'),[sort,setSort]=useState('featured')
  const all=ui.home.items
  const markets=Array.from(new Set(['全部','美股','港股','A 股','日股',...all.map(i=>marketName(i.symbol))]))
  const tickers=watch?ui.home.watch:sort==='recent'?ui.home.recent:[]
  const items=(watch||sort==='recent'?tickers.flatMap(s=>all.filter(i=>i.symbol===s)):all).filter(i=>filter==='全部'||marketName(i.symbol)===filter)
  const order=['AAPL','KO','MSFT','GOOGL','NVDA','COST','ADBE','600519.SS','0700.HK']
  if(sort==='margin')items.sort((a,b)=>(b.margin??-Infinity)-(a.margin??-Infinity))
  else if(sort==='featured'&&!watch)items.sort((a,b)=>(order.includes(a.symbol)?order.indexOf(a.symbol):99)-(order.includes(b.symbol)?order.indexOf(b.symbol):99))
  const show=full?items:items.slice(0,6)
  const dates=Array.from(new Set(show.map(i=>i.priceDate).filter(Boolean))).sort()
  return <section className="panel markets">
    <div className="market-head">
      {!full&&<h2>公司速览</h2>}
      <div className="tabs">{markets.map(t=><button className={filter===t?'active':''} aria-pressed={filter===t} key={t} onClick={()=>setFilter(t)}>{t}</button>)}</div>
      {full?<select className="sort" value={sort} aria-label="公司排序" onChange={e=>setSort(e.target.value)}>
        <option value="featured">默认排序</option><option value="margin">安全边际优先</option>{!watch&&<option value="recent">最近研究</option>}
      </select>:<button className="text-action view-more" onClick={()=>ui.go('companies')}>查看全部 <ArrowRight size={15}/></button>}
    </div>
    {items.length?<><CompanyTable items={show} ui={ui}/><div className="market-foot">
      <span><Clock3 size={13}/>收盘数据 {dates.map(asDay).join(' / ')}</span>
      <span>基准情景估值 · 非实时行情</span></div></>:
      <Empty title={watch?'自选列表还是空的':sort==='recent'?'还没有最近研究记录':'该市场暂无公司'}>
        <p>{watch?'点击公司旁的星标，把想长期跟踪的企业放在这里。':'可以用公司名称或股票代码发起研究。'}</p>
        <button className="secondary" onClick={()=>watch?ui.go('companies'):setFilter('全部')}>{watch?'选择公司':'查看全部市场'}</button>
      </Empty>}
  </section>
}
export function HomePage({ui}:{ui:UI}){
  const items=ui.home.items
  return <>
    <section className="hero">
      <div className="wrap hero-inner">
        <img className="engraving" src="/omaha.png" alt="巴菲特与奥马哈城市剪影的版画插图" fetchPriority="high"/>
        <div className="hero-content">
          <div className="eyebrow"><i/> VALUE INVESTING</div>
          <h1>巴菲特投资研究院</h1>
          <p className="hero-desc">输入公司名称或代码，<span>自动查财报、同行数据和管理层指引。</span></p>
          <CompanySearch ui={ui}/>
          <div className="quick"><span>快速研究</span>
            {['AAPL','KO','0700.HK','600519.SS'].map(s=>{
              const item=items.find(i=>i.symbol===s)
              return item&&<button key={s} onClick={()=>ui.open(s)}>{item.name}</button>
            })}
          </div>
        </div>
      </div>
    </section>
    <main className="wrap home-grid">
      <MarketPanel ui={ui}/>
      <aside className="home-aside"><Notebook/><LibraryPreview ui={ui}/></aside>
    </main>
  </>
}
export function CompaniesPage({ui,watch=false}:{ui:UI;watch?:boolean}){
  return <main className="wrap content">
    <div className="page-title">
      <div><div className="eyebrow"><i/>{watch?'WATCHLIST':'RESEARCH UNIVERSE'}</div>
        <h1>{watch?'我的自选':'公司研究'}</h1>
        <p>{watch?'跟踪你关心的企业，点击星标可以移出自选。':'已载入 '+ui.home.items.length+' 家公司。输入名称或上市代码可联网研究新公司，如 AAPL、600519.SS、0700.HK、7203.T、2330.TW、005930.KS。'}</p>
      </div>
      <CompanySearch ui={ui} compact/>
    </div>
    <MarketPanel ui={ui} full watch={watch}/>
  </main>
}
