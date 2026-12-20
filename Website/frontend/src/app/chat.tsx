import {useEffect,useRef,useState} from 'react'
import {ArrowUp,BookOpen,FilePlus2,FileText,LoaderCircle,Sparkles} from 'lucide-react'
import {api,DEEPSEEK,err,modelName,type Report,type UI,type ResponseText,type FileRecord,type ChatEntry} from './core'
import {Busy,External,Problem} from './ui'

export default function Chat({ui,report,limited,initial='',full=false,showCalculation}:{ui:UI;report?:Report;limited?:{symbol:string;checked:string};initial?:string;full?:boolean;showCalculation?:()=>void}){
  const [text,setText]=useState(''),[doc,setDoc]=useState(initial)
  const [messages,setMessages]=useState<ChatEntry[]>([]),[files,setFiles]=useState<FileRecord[]>([])
  const [busy,setBusy]=useState(false),[pending,setPending]=useState(''),[error,setError]=useState(''),[loading,setLoading]=useState(true)
  const scroll=useRef<HTMLDivElement>(null)
  const symbol=report?.symbol||limited?.symbol||'',day=report?.asof||ui.home.date
  const prompts=doc?['提炼这份财报的核心变化，并列出所在页。','哪三项风险最值得进一步核实？']:
    limited||report?.specialty?['核心经营指标和估值倍数怎样？','最新财报、管理层指引和行业对比支持当前判断吗？','现在值得买吗？还要核实什么？','未来三到五年的主要风险是什么？']:
    report?['按巴菲特的标准，这家公司值得买吗？',...(report.verdict==='重点核查'?['股价低于估值参考价，为什么还不买？']:[]),...(report.checks?.online?['最新财报、管理层指引和行业对比支持当前判断吗？']:[]),report.checks?.release?'数字媒体净新增 ARR 和经营现金流连续两季同比下降了吗？':'最近两季营收和经营现金流同比怎样？',report.fair?'估值参考价怎么算的？依据哪些股东信？':'为什么暂时不能给出买入价？','它的护城河最可能从哪里被打破？','如果股价下跌 30%，判断会改变吗？','未来三到五年，什么变化会推翻这个判断？']:
    ['巴菲特如何判断企业的护城河？','如何理解股东盈余和安全边际？']
  useEffect(()=>{
    const ctrl=new AbortController()
    setLoading(true);setMessages([]);setError('')
    api<{documents:FileRecord[];history:ChatEntry[]}>('context?'+new URLSearchParams({ticker:symbol,asof:day,document:doc}),undefined,'GET',ctrl.signal)
      .then(r=>{setMessages(r.history);setFiles(r.documents)})
      .catch(e=>{if(!ctrl.signal.aborted)setError(err(e))})
      .finally(()=>{if(!ctrl.signal.aborted)setLoading(false)})
    return ()=>ctrl.abort()
  },[symbol,day,doc])
  useEffect(()=>{
    const el=scroll.current
    if(!el)return
    const entry=el.querySelector<HTMLElement>('.chat-entry:last-child')
    el.scrollTop=entry&&entry.offsetHeight>el.clientHeight-32?el.scrollTop+entry.getBoundingClientRect().top-el.getBoundingClientRect().top-12:el.scrollHeight
  },[messages,pending,loading])
  async function ask(question:string){
    if(!question.trim()||busy||loading)return
    setBusy(true);setText('');setPending(question);setError('')
    try{
      const result=await api<ResponseText>('ask',{question,symbol,document:doc,asof:day,options:report?.options,model:ui.model})
      setMessages(old=>[...old,{question,result}])
    }catch(e){setError(err(e));setText(question)}finally{setBusy(false);setPending('')}
  }
  return <section className={'panel chatbox '+(full?'long':'')} id="chatbox">
    <div className="chat-head">
      <span className="chat-symbol"><Sparkles size={19}/></span>
      <div><h3>{full?'档案研读':'追问研究员'}</h3><small>{modelName(ui.model)||'仅检索与规则计算'}</small></div>
      {!limited&&day===ui.home.date&&<button className="icon ml-auto" aria-label="关联财报" title="关联财报" disabled={busy} onClick={()=>ui.upload(symbol)}><FilePlus2 size={19}/></button>}
    </div>
    {files.length>0&&<label className="attachment"><FileText size={15}/><select aria-label="选取研读文件" value={doc} disabled={busy} onChange={e=>setDoc(e.target.value)}>
      <option value="">不关联文件</option>{files.map(f=><option key={f.id} value={f.id}>{f.name} · {f.pages} 页 / 段</option>)}
    </select></label>}
    <div ref={scroll} className="chat-flow" aria-live="polite">
      {loading?<Busy text="读取研究记录…"/>:!messages.length&&!pending&&<>
        <p className="chat-intro">{doc?'已关联资料。可以询问经营变化、异常数字和管理层风险披露。':report||limited?
          '我会结合本页财务数据和历史档案回答。可以从这几个问题开始。':'可以直接向档案提问，或关联一份财报进行研读。'}</p>
        <div className="prompts">{prompts.map(q=><button key={q} onClick={()=>ask(q)}>{q}</button>)}</div>
      </>}
      {messages.map(({question,result},i)=><article className="chat-entry" key={i}>
        <div className="chat-ask">{question}</div>
        {limited&&result.checked!==limited.checked&&<small className="chat-ref older-answer">历史回答 · 数据已更新</small>}
        {report?.checks&&!doc&&(result.financialEnd!==report.current.end||result.filed!==report.current.filed||result.priceDate!==report.priceDate||result.checked!==report.checks.online?.checked)&&
          <small className="chat-ref older-answer">历史回答 · 与当前报告的数据版本不同，请重新提问核对。</small>}
        {result.case&&<div className="case">{result.case}</div>}
        <div className="chat-answer">{result.answer}</div>
        {result.calculation&&showCalculation&&(result.calculation.price===report?.price&&result.calculation.fair===report?.fair&&result.calculation.buy===report?.buy?
          <button className="text-action" onClick={showCalculation}>查看本页计算与原文 →</button>:<small className="chat-ref">这条历史回答与本页估值条件不同。</small>)}
        {!!result.docRefs?.length&&<small className="chat-ref">{[...new Set(result.docRefs)].join(' · ')}</small>}
        {result.sources?.length>0&&<details><summary><BookOpen size={14}/> 参考资料 · {result.sources.length}</summary>
          {result.sources.map((s,k)=><div key={s.id}><External href={s.url}>[{k+1}] {s.year} · {s.title}</External><small>{s.relation} · {s.excerpt}</small></div>)}
        </details>}
        <small className="chat-ref">{result.verified?'财报核验 · 按披露数据计算':result.calculation?'估值引擎 · 提问时的参数':(modelName(result.model)||'规则模式')+' · '+(result.model?'AI 推演，请核对来源':'原始数据')}</small>
      </article>)}
      {pending&&<><div className="chat-ask">{pending}</div><Busy text="检索档案并核对假设…"/></>}
      {error&&<Problem error={error}/>}
    </div>
    <form className="ask" onSubmit={e=>{e.preventDefault();ask(text.trim())}}>
      <textarea placeholder="继续提问…" aria-label="研究问题" maxLength={1200} value={text} onChange={e=>setText(e.target.value)}
        onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();ask(text.trim())}}}/>
      <button type="submit" className="send" disabled={busy||loading||!text.trim()} aria-label="发送问题">{busy?<LoaderCircle size={17} className="spin"/>:<ArrowUp size={19}/>}</button>
    </form>
    <small className="chat-foot">{ui.model===DEEPSEEK?'提问及相关资料摘录会发送至 DeepSeek':'按公开资料模拟分析，不代表本人观点'}</small>
  </section>
}
