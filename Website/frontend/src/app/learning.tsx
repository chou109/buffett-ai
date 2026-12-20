import {useEffect,useState} from 'react'
import {ArrowUpRight,ChevronDown,RefreshCw,RotateCcw} from 'lucide-react'
import {api,err,num,pct,type UI,type Version} from './core'
import {Busy,External,Problem} from './ui'

export function LearningPage({ui}:{ui:UI}){
  const [models,setModels]=useState<Version[]>(),[error,setError]=useState('')
  const [busy,setBusy]=useState(false),[limit,setLimit]=useState(8),[selected,setSelected]=useState(0)
  const [notice,setNotice]=useState('')
  const query=()=>api<Version[]>('learning').then(setModels)
  useEffect(()=>{query().catch(e=>setError(err(e)))},[])
  async function learn(){
    setBusy(true);setError('');setNotice('')
    try{
      const data=await api<Version&{unchanged:boolean;topics?:{unchanged:boolean}}>('learning',{})
      setNotice((data.unchanged?'本地财报没有新增可验证样本，保留现有版本。':data.active?'误差通过验证，新预测版本已启用。':'误差未达到升级条件，保留原版本。')+(data.topics&&!data.topics.unchanged?'档案主题模型已重新检验。':''))
      setSelected(0);await query();await ui.reload()
    }catch(e){setError(err(e))}finally{setBusy(false)}
  }
  async function activate(version:number){
    setBusy(true);setError('');setNotice('')
    try{
      setModels(await api<Version[]>('learning/'+version,{},'PUT'));await ui.reload()
      setNotice(version?'已切换到 V'+version:'已恢复三年增长基线，存档判断保持不变。')
    }catch(e){setError(err(e))}finally{setBusy(false)}
  }
  const current=models?.[selected],s=current?.state,t=ui.home.topics
  return <main className="wrap content">
    <div className="page-title"><div><div className="eyebrow"><i/>MODEL EVALUATION</div><h1>学习中心</h1>
      <p>用历年原文学习如何筛选资料，用后续业绩检验增长预测。</p></div>
      <button className="primary" disabled={busy} onClick={learn}><RefreshCw size={17} className={busy?'spin':''}/>重新验证</button>
    </div>
    {error&&<Problem error={error} retry={query}/>}
    {notice&&<div className="notice mb-5">{notice}</div>}
    {!models&&!error&&<Busy/>}
    {!current&&models&&<section className="panel section-pad">尚未生成验证记录。点击「重新验证」使用本地财报训练并检验。</section>}
    {current&&s&&<>
      <section className="panel section-pad learning-overview">
        <div className="spread flex-wrap gap-2"><h2>下一财年营收预测 <span className="status positive">{ui.home.version?'当前 V'+ui.home.version:'三年增长基线'}</span></h2>
          <select aria-label="查看验证版本" value={selected} onChange={e=>setSelected(Number(e.target.value))}>
            {models?.map((m,i)=><option value={i} key={m.id}>{'V'+m.id+' · '+m.stamp.slice(0,10)+(m.active?' · 已启用':'')}</option>)}</select></div>
        <div className="learning-grid">
          <div><small>训练样本</small><strong>{s.trained}</strong><p>{s.companies} 家企业的跨年记录</p></div>
          <div><small>验证样本</small><strong>{s.tested}</strong><p>{s.cutoff} 起的历史预测</p></div>
          <div><small>基线平均绝对误差</small><strong>{num(s.baseline)}</strong><p>个百分点 · 三年复合增速</p></div>
          <div><small>V{current.id} 平均绝对误差</small><strong>{num(s.candidate)}</strong><p>个百分点 · {s.accepted?'通过验证':'未达门槛'}</p></div>
        </div>
        <p className="notice">比较下一财年营收增速误差，越低越好。新研究的公司有足够的原始年报和披露日期后可进入样本，同一发行人只计一次。仅有当前快照的公司不参与回测。样本有行业和存续偏差，结果不能代表投资收益。</p>
        <div className="row-actions">
          {current.active?<button className="text-action" disabled={busy} onClick={()=>activate(0)}><RotateCcw size={15}/>恢复历史增速基线</button>:
           s.accepted&&<button className="text-action" disabled={busy} onClick={()=>activate(current.id)}>启用 V{current.id}</button>}
          <small>验证结果截至 {s.testThrough}</small>
        </div>
      </section>
      {t&&<section className="panel section-pad topics-learning">
        <div className="spread flex-wrap gap-2"><h2>巴菲特档案主题识别 <span className={'status '+(t.active?'positive':'quiet')}>{t.active?'已启用 V'+t.version:'未通过验证'}</span></h2>
          <button className="text-action" onClick={()=>ui.go('library')}>检索档案 <ArrowUpRight size={15}/></button></div>
        <p className="subtext">用巴菲特署名的股东信与大会发言训练。检索时优先展示与提问主题相关的段落，主题模型不参与价格计算。</p>
        <div className="learning-grid">
          <div><small>训练原文</small><strong>{num(t.trained,0)}</strong><p>{t.cutoff} 以前</p></div>
          <div><small>验证原文</small><strong>{num(t.tested,0)}</strong><p>截至 {t.through}</p></div>
          <div><small>基线分类准确率</small><strong>{pct(t.baseline)}</strong><p>按主题平均向量匹配</p></div>
          <div><small>模型分类准确率</small><strong>{pct(t.accuracy)}</strong><p>各类平均召回率 {pct(t.balanced)}</p></div>
        </div>
        <details className="topic-breakdown"><summary>查看七个主题的验证结果</summary>
          <table><thead><tr><th>主题</th><th>验证段数</th><th>召回率</th></tr></thead>
            <tbody>{t.perTopic.map(row=><tr key={row.title}><td>{row.title}</td><td>{row.support}</td><td>{pct(row.recall)}</td></tr>)}</tbody></table>
        </details>
        <p className="subtext">标签由关键词规则生成，只选命中单个主题的去重段落。准确率表示分类与规则标签一致的比例，不衡量回答是否正确或投资回报。上传文件和个人对话不参与训练。</p>
      </section>}
      <section className="panel section-pad method">
        <h2>模型如何更新</h2>
        <div className="three-steps">
          <div><b>01　从披露中学习</b><p>用过去三年的营收、波动、利润率和现金转化特征拟合岭回归，训练结果只取 {s.seenThrough} 及以前已知的业绩。</p></div>
          <div><b>02　按时间检验</b><p>以 {s.cutoff} 分隔历史样本，剔除跨越训练和验证区间的记录。对比下一财年最初披露的营收。</p></div>
          <div><b>03　择优启用</b><p>更新样本公司财报后自动复核。平均绝对误差同时较基线和原版本改善超过 0.02 个百分点才升级。可切回旧版本。</p></div>
        </div>
      </section>
      <section className="panel section-pad">
        <div className="spread"><h2>误差最大的案例</h2><small>按绝对偏差排序</small></div>
        <div className="table-scroll"><table className="examples"><thead><tr><th>公司</th><th>预测日</th><th>基线增速</th><th>模型增速</th><th>实际增速</th><th>偏差（百分点）</th><th>原始披露</th></tr></thead>
          <tbody>{s.examples.slice(0,limit).map(e=><tr key={e.ticker+e.origin}>
            <td><button className="text-action" title="按预测日回看" onClick={()=>ui.open(e.ticker,e.origin)}>{e.ticker} <ArrowUpRight size={13}/></button></td>
            <td>{e.origin}</td><td>{pct(e.base*100)}</td><td>{pct(e.learned*100)}</td><td>{pct(e.y*100)}</td><td>{num(e.error*100)}</td>
            <td><External href={e.target}>{e.outcome}</External></td>
          </tr>)}</tbody></table></div>
        {limit<s.examples.length&&<button className="text-action mt-5" onClick={()=>setLimit(limit+16)}>显示更多案例 <ChevronDown size={15}/></button>}
      </section>
    </>}
  </main>
}
