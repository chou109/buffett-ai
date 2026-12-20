import {useState} from 'react'
import {ArrowRight,Calculator,RotateCcw} from 'lucide-react'
import {DEFAULT,money,num,pct,yi,type Report,type Option} from './core'
import {Problem} from './ui'
import {StressTest} from './earnings'

export function Scenarios({r}:{r:Report}){
  if(!r.scenarios.length)return <div className="notice">{r.blockers.join(' ')}</div>
  return <div className="scenario-grid">
    {r.scenarios.map((s,i)=><div key={s.label} className={i===1?'base':''}>
      <span>{s.label}情景</span><b>{money(s.value,r.currency)}</b>
      <small>增长 {pct(s.growth,false,1)} · 折现 {pct(s.discount,false,1)}</small>
      <div>估值参考价 <strong>{money(s.buy,r.currency)}</strong></div>
    </div>)}
  </div>
}

export function CalculatorPanel({r,run,readonly,busy,showCalculation}:{r:Report;run:(o:Option)=>Promise<void>;readonly:boolean;busy:boolean;showCalculation:()=>void}){
  const [o,setO]=useState<Option>(r.options),[error,setError]=useState('')
  const fields:[keyof Option,string,number,number,number][]=[
    ['growth','前五年增速 %',-25,40,0.1],['discount','折现率 %',5,25,.1],['terminal','永续增速 %',-2,4,.1],
    ['safety','所需安全边际 %',0,60,1],['maintenance','维持性资本开支占比 %',30,100,1],['price','模拟价格 · '+r.currency,.01,100000000,.01]
  ]
  function update(key:string,val:string){
    setO(prev=>({...prev,[key]:val===''?null:Number(val)}))
    setError('')
  }
  const changed=Object.keys(o).some(k=>o[k as keyof Option]!==r.options[k as keyof Option])
  return <>
    <section className="panel section-pad calculator">
      <div className="spread"><h2>估值假设</h2>
        {!readonly&&<button className="text-action" disabled={busy} onClick={()=>{setO(DEFAULT);setError('');void run(DEFAULT)}}><RotateCcw size={14}/>恢复默认</button>}
      </div>
      <p className="subtext">修改假设可重新计算估值、估值参考价和敏感性。空白增速和价格沿用默认值。</p>
      <form onSubmit={e=>{e.preventDefault()
        if(o.discount-o.terminal<2){setError('折现率至少高于永续增速 2 个百分点');return}
        void run(o)
      }}>
        <div className="params">{fields.map(([k,label,min,max,step])=><label key={k}>{label}
          <input aria-label={label} value={o[k]??''} min={min} max={max} step={step} disabled={readonly||busy}
            required={!['price','growth'].includes(k)} type="number"
            placeholder={k==='growth'?r.defaultGrowth+'（模型）':k==='price'?num(r.close)+'（收盘）':''}
            onChange={e=>update(k,e.target.value)}/></label>)}</div>
        {error&&<Problem error={error}/>}
        {!readonly&&<div className="spread flex-wrap gap-2"><small>{changed?'下方仍是上次结果，请重新计算。':'下方为当前参数的结果。'}</small>
          <button type="submit" className="primary" disabled={busy}><Calculator size={16}/>{busy?'正在计算…':'重新计算'}</button></div>}
      </form>
    </section>
    <section className="panel section-pad">
      <div className="spread flex-wrap"><h2>每股内在价值</h2>
        <button className="text-action" disabled={busy||changed} onClick={showCalculation}>{r.fair==null?'查看暂停原因':'查看基准推导'} <ArrowRight size={14}/></button></div>
      <Scenarios r={r}/>
      {r.fair!=null&&r.warnings.length>0&&<p className="notice">{r.decision?.title}。{r.warnings[0]}</p>}
      {r.fair!=null&&<>
        <div className="notice">
          <b>反向 DCF</b>　{r.implied==null?'当前价格超出模型可反推的区间。':
          '以 '+money(r.price,r.currency)+' 买入，在相同折现率和永续假设下，前五年每股现金流需年均增长 '+pct(r.implied)+'。基准假设为 '+pct(r.growth)+'。'}
        </div>
        <h3 className="mt-6">敏感性分析 <span className="subtext">· 每股 {r.currency}</span></h3>
        <div className="table-scroll"><table className="sensitivity"><thead><tr><th>折现率 ＼ 增速</th>{[-4,-2,0,2,4].map(x=><th key={x}>{pct(r.growth+x,false,1)}</th>)}</tr></thead>
          <tbody>{r.matrix.map((row,i)=><tr key={i}><th>{pct(row.discount)}</th>
            {row.values.map((p,j)=><td key={j} style={{backgroundColor:'rgba(36,125,95,'+(0.035+(j+4-i)*.024)+')'}} className={i===2&&j===2?'mid':''}>{num(p)}</td>)}
          </tr>)}</tbody></table></div>
        <p className="subtext">中间框为基准情景。终值贡献占估值的 {pct(r.scenarios[1].terminalValue/r.fair*100)}，折现率的小幅变化可能显著改变结论。</p>
      </>}
    </section>
    <StressTest r={r}/>
    <section className="panel section-pad">
      <h2>现金流基数与计算口径</h2>
      <p className="subtext">财务数据单位为亿 {r.base}，价格单位为 {r.currency}。</p>
      <div className="table-scroll"><table><thead><tr><th>期末</th><th>经营现金流</th><th>资本开支</th><th>股东盈余近似</th></tr></thead>
      <tbody>{r.basis.map(b=><tr key={b.end}><td>{b.end}</td><td>{num(b.ocf/100)}</td><td>{num(b.capex/100)}</td><td>{num(b.owner/100)}</td></tr>)}</tbody></table></div>
      <div className="reading">
        <p>从经营现金流扣除资本开支的 {pct(r.options.maintenance,false,0)}，作为股东盈余的近似。默认全部扣除，等同这里定义的自由现金流。维持性投入未单独披露时为估算。</p>
        <p>常态现金流取本期数与表中各期中位数的均值，结果为 {yi(r.normal)} {r.base}。{r.current.shares?'用 '+num(r.current.shares/100,2)+' 亿股折算，每股现金流为 '+money(r.cashPerShare,r.currency)+'。':'当期股数缺失，无法计算每股金额。'}假设净借款为零，不另加现金或重复扣减债务。</p>
        {r.fx!==1&&<p>按 {r.fxdate} 汇率换算，1 {r.base} = {num(r.fx,5)} {r.currency}。</p>}
        <p>默认前五年增速取过去三年营收复合增速和下一财年营收预测增速的均值，约束在 −8% 至 15%，用作现金流增长假设。第 6 至 10 年逐步收敛至永续增速。</p>
        <p>折现每年现金流，加上第 10 年末永续价值的现值。保守和乐观情景将增速上下调整 3 个百分点、折现率反向调整 1 个百分点。估值参考价按内在价值 ×（1 − 所需安全边际）计算，向下保留两位小数。上述参数为本站假设。</p>
      </div>
    </section>
  </>
}
