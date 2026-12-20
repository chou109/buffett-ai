'use client'

import {useCallback,useEffect,useRef,useState} from 'react'
import {ArrowRight,Check,FileUp,FolderUp,LoaderCircle,Menu,Settings2,ShieldCheck,X} from 'lucide-react'
import {api,DEEPSEEK,err,modelName,num,type FileRecord,type Home,type UI,type Watch} from './core'
import {Busy,Dialog,Problem} from './ui'
import {CompaniesPage,HomePage} from './home'
import {CompanyPage,FileStudy} from './report'
import {LibraryPage,ReviewPage} from './archive'
import {LearningPage} from './learning'

const nav=[['home','研究首页'],['watch','我的自选'],['review','决策复盘'],['library','知识库'],['learning','学习中心']]
function getRoute(){return location.hash.replace(/^#\/?/,'')||'home'}

function DeepSeekSettings({configured}:{configured:boolean}){
  const [checking,setChecking]=useState(false),[result,setResult]=useState(''),[error,setError]=useState('')
  async function check(){
    setChecking(true);setResult('');setError('')
    try{
      const r=await api<{model:string}>('deepseek/check',{})
      setResult('认证通过，模型列表包含 '+r.model+'。本次未生成内容。')
    }catch(e){setError(err(e))}finally{setChecking(false)}
  }
  return <div className="deepseek-settings">
    <div className="spread flex-wrap"><h3>{modelName(DEEPSEEK)}</h3><span className={'status '+(configured?'':'quiet')}>{configured?'已配置':'未配置'}</span></div>
    {configured?<><p>使用服务器密钥。测试只检查模型列表，不会发送研究资料。</p>
      <button className="secondary" onClick={check} disabled={checking}>{checking?<><LoaderCircle size={15} className="spin"/>检测中…</>:'测试连接'}</button>
      {result&&<p role="status">{result}</p>}{error&&<Problem error={error}/>}</>:
      <p>在服务器的 <code>.env</code> 中填写 <code>DEEPSEEK_API_KEY</code>，重启后端即可启用。无需在网页输入密钥。</p>}
  </div>
}

export default function Site(){
  const [home,setHome]=useState<Home>(),[route,setRoute]=useState('home'),[error,setError]=useState('')
  const [menu,setMenu]=useState(false),[modal,setModal]=useState(''),[message,setMessage]=useState('')
  const [model,setModel]=useState(''),[ticker,setTicker]=useState(''),[sending,setSending]=useState(false),[notice,setNotice]=useState('')
  const [file,setFile]=useState<File>(),timer=useRef<ReturnType<typeof setTimeout>>(undefined)
  const toast=useCallback((t:string)=>{
    setMessage(t);clearTimeout(timer.current);timer.current=setTimeout(()=>setMessage(''),3300)
  },[])
  const reload=useCallback(async()=>{
    setError('')
    try{
      const data=await api<Home>('home')
      setHome(data)
      const saved=localStorage.getItem('buffettModel')
      setModel(saved&&data.models.includes(saved)?saved:data.models.includes(data.defaultModel)?data.defaultModel:data.models[0]||'')
    }catch(e){setError(err(e))}
  },[])
  useEffect(()=>{
    function change(){setRoute(getRoute());setMenu(false);window.scrollTo({top:0,behavior:'instant'})}
    change();void reload()
    window.addEventListener('hashchange',change)
    return ()=>{window.removeEventListener('hashchange',change);clearTimeout(timer.current)}
  },[reload])
  const go=useCallback((url:string)=>{
    if(getRoute()===url){setMenu(false);window.scrollTo(0,0)}
    else location.hash='/'+url
  },[])
  const open=useCallback((s:string,day?:string)=>go('company/'+encodeURIComponent(s)+(day?'/'+day:'')),[go])
  async function toggle(s:string){
    const enabled=!home?.watch.includes(s)
    try{
      const w=await api<Watch>('watch/'+s+'?enabled='+enabled,{},'PUT')
      setHome(old=>old&&({...old,...w}));toast(enabled?'已加入自选':'已移出自选')
    }catch(e){toast(err(e))}
  }
  const [path,section='']=route.split('?tab=')
  const [tab,key='',day='',doc='']=path.split('/')
  function upload(s=''){
    setTicker(s);setFile(undefined);setNotice('');setMenu(false);setModal('upload')
  }
  async function submitFile(){
    if(!file)return
    setNotice('');setSending(true)
    try{
      const data=new FormData();data.append('file',file)
      const item=await api<FileRecord>('upload?ticker='+encodeURIComponent(ticker),data)
      setModal('');go(ticker?'company/'+ticker+'/'+home?.date+'/'+item.id:'documents/'+item.id)
      toast('已提取 '+item.pages+' 页 / 段')
    }catch(e){setNotice(err(e))}finally{setSending(false)}
  }
  const ui:UI|undefined=home?{home,go,open,toggle,model,toast,reload,upload}:undefined
  const active=['companies','documents','company','snapshot'].includes(tab)?'home':tab
  const ready=Boolean(model&&home?.models.includes(model))
  return <>
    <header className="topbar"><div className="wrap header-in">
      <a className="brand" href="#/home" aria-label="Buffett AI 研究首页"><img src="/mark.svg" alt=""/><span>Buffett <b>AI</b></span></a>
      <nav className={menu?'open':''}>{nav.map(([url,label])=>
        <a onClick={()=>setMenu(false)} key={url} className={active===url?'current':''} href={'#/'+url}>{label}</a>
      )}</nav>
      <div className="header-tools">
        {home&&<button className="online" title="对话模型设置" onClick={()=>setModal('settings')}><i className={ready?'':'offline'}/>{model===DEEPSEEK?'DeepSeek':ready?'Agent 在线':'规则模式'}</button>}
        <button className="secondary import" disabled={!home} onClick={()=>upload(tab==='company'&&(!day||day===home?.date)?key:'')}><FileUp size={16}/> 导入财报</button>
        <button className="icon" aria-label="设置" title="模型与数据设置" onClick={()=>setModal('settings')}><Settings2 size={20}/></button>
        <button className="icon mobile-nav" aria-label="打开菜单" onClick={()=>setMenu(!menu)}>{menu?<X/>:<Menu/>}</button>
      </div>
    </div></header>
    {error&&<div className="wrap pt-6"><Problem error={error} retry={reload}/></div>}
    {!ui&&!error&&<div className="wrap first-load"><Busy text="正在载入研究台…"/></div>}
    {ui&&(tab==='watch'||tab==='companies'?<CompaniesPage key={tab} ui={ui} watch={tab==='watch'}/>:
       tab==='company'||tab==='snapshot'?<CompanyPage key={path} ui={ui} ticker={key} day={day} doc={doc} snapshot={tab==='snapshot'}
         tab={section} setTab={s=>go(path+(s?'?tab='+s:''))}/>:
       tab==='review'?<ReviewPage ui={ui}/>:tab==='learning'?<LearningPage ui={ui}/>:
       tab==='library'?<LibraryPage key={key} section={key} ui={ui}/>:
       tab==='documents'?<FileStudy key={key} ui={ui} document={key}/>:<HomePage ui={ui}/>)}
    {home&&<footer><div className="wrap spread"><span>Buffett AI <i>·</i> 独立研究工具，与巴菲特及伯克希尔无隶属关系。</span><span>模拟分析仅供研究，投资决策请独立核实。</span></div></footer>}
    {message&&<div role="status" className="toast"><Check size={16}/>{message}</div>}
    {modal==='settings'&&home&&<Dialog close={()=>setModal('')} title="研究设置">
      <div className="settings">
        <DeepSeekSettings configured={home.models.includes(DEEPSEEK)}/>
        {model!==DEEPSEEK&&home.models.length>0&&<label>当前对话模型<select value={model} onChange={e=>{setModel(e.target.value);localStorage.setItem('buffettModel',e.target.value)}}>
          {home.models.map(m=><option key={m} value={m}>{modelName(m)}</option>)}
        </select></label>}
        <p>{ready?'对话模型用于公司追问、财报研读和档案解读。':'当前使用规则计算和关键词检索。'}每股估值、估值参考价与情景推演由独立程序计算。</p>
        <div className="info-line"><span>已载入公司</span><b>{home.items.length} 家</b></div>
        <div className="info-line"><span>美股代码目录</span><b>{num(home.universe,0)} 项</b></div>
        <div className="info-line"><span>沪深北及港股中文目录</span><b>{num(home.cnUniverse,0)} 项</b></div>
        <div className="info-line"><span>语义索引</span><b>{num(home.library.vectors,0)} / {num(home.library.total,0)}</b></div>
        <div className="info-line"><span>营收预测</span><b>{home.version?'模型 V'+home.version:'三年增长基线'}</b></div>
        <p className="safety"><ShieldCheck size={18}/>{model===DEEPSEEK?'资料和对话保存在本站。使用 DeepSeek 时，会发送提问、相关对话、研究数据和选定资料摘录。':'资料和对话保存在本站。读取新公司或刷新财报时会向数据源查询股票代码。'}</p>
        <div className="modal-actions"><button className="secondary" onClick={reload}>刷新配置</button><button className="primary" onClick={()=>setModal('')}>完成</button></div>
      </div>
    </Dialog>}
    {modal==='upload'&&home&&<Dialog title="导入财报" close={()=>{if(!sending)setModal('')}}>
      <div className="settings">
        <label>关联公司<select value={ticker} onChange={e=>setTicker(e.target.value)}>
          <option value="">仅研读这份文件</option>
          {home.items.map(s=><option key={s.symbol} value={s.symbol}>{s.name} · {s.symbol}</option>)}
        </select></label>
        <label className="drop-zone" onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();setFile(e.dataTransfer.files[0])}}>
          <FolderUp size={30}/><strong>{file?.name||'选择文件或拖放到这里'}</strong>
          <span>文字版 PDF、TXT、MD、CSV · 最大 20 MB</span>
          <input aria-label="选择财报文件" type="file" accept=".pdf,.txt,.md,.csv" onChange={e=>setFile(e.target.files?.[0])}/>
        </label>
        <p>本站提取文字作为对话证据。{model===DEEPSEEK?'关联文件提问时，相关摘录将发送给 DeepSeek，请确认有权分享。':''}文件中的金额不会自动覆盖已披露的财报数字。</p>
        {notice&&<Problem error={notice}/>}
        <div className="modal-actions spread">
          <button className="text-action" onClick={()=>{setModal('');go('documents')}}>查看独立文件</button>
          <button className="primary" onClick={submitFile} disabled={!file||sending}>{sending?<><LoaderCircle className="spin" size={17}/>提取中</>:<>开始研读 <ArrowRight size={16}/></>}</button>
        </div>
      </div>
    </Dialog>}
  </>
}
