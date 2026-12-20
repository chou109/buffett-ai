import {ArrowRight,BookOpen,ChevronDown} from 'lucide-react'
import {DEFAULT,money,num,pct,type Derivation,type Report} from './core'
import {External} from './ui'

const compact=(v:number,digits=6)=>v.toLocaleString('en-US',{maximumFractionDigits:digits})
const rate=(v:number)=>compact(v,4)+'%'
const origin=(v:number,def:number)=>v===def?'本站默认':'自定义'

function MethodSources({r}:{r:Report}){
  if(!r.methodSources?.length)return null
  return <section className="panel section-pad trace-sources">
    <h2><BookOpen size={19}/>巴菲特的原文支持哪一步？</h2>
    <p className="subtext">点击年份可查原文。十年期限和增速过渡方式由本站设定。增长率、折现率和折价比例可在「估值推演」中调整。</p>
    {r.methodSources.map(s=><div className="method-row" key={s.key}>
      <div><b>{s.key==='apple'?'苹果的回购':s.title}</b>
        <External href={s.url+(s.url.endsWith('.html')?'#:~:text='+encodeURIComponent(s.anchor):'')}>{s.year} 年致股东信{s.location==='正文'?'':' · '+s.location}</External>
      </div>
      <p>{s.text}</p>
    </div>)}
    {r.methodSources.length>3&&<div className="trace-note">涉及{r.name}的信件只用于理解经营与资本配置。模型没有用历史成交价或持仓反推估值参考价，也没有另加未来回购带来的每股增幅。</div>}
  </section>
}

function CashBasis({r,d}:{r:Report;d:Derivation}){
  const c=r.current,latest=r.basis.at(-1)!,portion=r.options.maintenance
  const combined=c.period==='TTM'&&r.sources.length>=3
  const cashUrl=r.urls.find(s=>s.includes('cash-flow'))
  const sharesUrl=c.shareDate?r.urls.find(s=>s.includes('income-statement')):c.url
  return <section className="panel section-pad reading">
    <h2><em>01</em>先算每股能留下多少现金</h2>
    <p>经营现金流 − 资本开支 × {rate(portion)}（{origin(portion,DEFAULT.maintenance)}），作为股东盈余的近似值。
      {portion===100?'这里扣除了全部资本开支。若其中包含大量扩张投资，估计可能偏低。':'剩余部分按扩张开支处理，若增长依赖这笔投入，估计可能偏高。'}</p>
    <div className="trace-meta"><span>金额单位为亿 {r.base}</span>{cashUrl&&<External href={cashUrl}>原始现金流量表</External>}</div>
    <div className="table-scroll"><table aria-label="常态现金流基数">
      <thead><tr><th>期末</th><th>经营现金流</th><th>资本开支</th><th>扣除后</th></tr></thead>
      <tbody>{r.basis.map(b=>{
        const y=r.history.find(h=>h.end===b.end)??c
        return <tr key={b.end}><td>{combined&&y===c?b.end+' · TTM':<External href={cashUrl||y.url}>{b.end}</External>}</td>
          <td>{compact(b.ocf/100)}</td><td>{compact(b.capex/100)}</td><td>{compact(b.owner/100)}</td></tr>
      })}</tbody></table></div>
    {c.preliminary&&r.sources[1]&&<div className="trace-note">
      <External href={r.sources[1].url}>10-Q 前三季度</External> ＋ <External href={c.url}>8-K 第四季度 · 未审计</External>
      <p>经营现金流 {num(r.sources[1].ocf/100)} ＋ {num((c.ocf-r.sources[1].ocf)/100)} = {num(c.ocf/100)} 亿 {r.base}，资本开支 {num(r.sources[1].capex/100)} ＋ {num((c.capex-r.sources[1].capex)/100)} = {num(c.capex/100)} 亿 {r.base}。</p>
    </div>}
    {combined&&<details><summary>近十二个月的三份财报 <ChevronDown size={15}/></summary>
      <p>上一财年＋本年累计−上年同期。下表金额按相同顺序列出。</p>
      <div className="table-scroll"><table><thead><tr><th>披露文件</th><th>经营现金流</th><th>资本开支</th></tr></thead>
        <tbody>{r.sources.slice(0,3).map((s,i)=><tr key={s.end}><td>{['','＋','−'][i]} <External href={s.url}>{s.end} · {s.form}</External></td>
          <td>{compact(s.ocf/100)}</td><td>{compact(s.capex/100)}</td></tr>)}</tbody></table></div>
    </details>}
    <p>为减少单年波动，取本期与表中各期中位数的平均值。历史样本最多取两份年报，与本期期末至少相隔 270 天。</p>
    <div className="trace-math">
      <div>常态现金流 ≈（{compact(latest.owner/100)} ＋ {compact(d.median/100)}）÷ 2 = <b>{compact(r.normal/100)} 亿 {r.base}</b></div>
      <div>每股基数 ≈ {compact(r.normal/100)} 亿 ÷ {compact(c.shares!/100,8)} 亿股{r.fx!==1?' × '+compact(r.fx,8):''} ≈ <b>{num(r.cashPerShare,6)} {r.currency}</b></div>
    </div>
    <p className="trace-note"><External href={sharesUrl||c.url}>{/diluted/i.test(c.tags.shares||'')?'稀释股数':'本期股数'} · {c.shareDate?'Stock Analysis':c.form}</External>　{c.shareDate||c.filed} {c.shareDate||!r.pointInTime?'采集':'披露'}，股数按拆股调整。{r.fx!==1&&<>按 {r.fxdate} 汇率，1 {r.base} = {compact(r.fx,8)} {r.currency}。</>}假设净借款为零，不另加账面现金或扣减债务。</p>
  </section>
}

function GrowthBasis({r,d}:{r:Report;d:Derivation}){
  const m=r.metrics,first=r.history.at(-4)!,last=r.history.at(-1)!
  const manual=r.options.growth!=null
  const labels=['常数项','三年营收复合增速','最新财年营收同比','三次同比增速的标准差','最新财年净利率','经营现金流 ÷ 营收']
  return <section className="panel section-pad reading">
    <h2><em>02</em>前五年增速为何取 {rate(r.growth)}？</h2>
    {manual&&<div className="notice">本次手动指定 {rate(r.growth)}，已覆盖默认的 {rate(r.defaultGrowth)}。下面只解释默认值。</div>}
    <p>本站把历史营收增速和下一财年营收预测各取一半，作为每股现金流增速的近似。利润率、资本开支或股数变化，都会让两者偏离。</p>
    <div className="trace-math">
      <div>三年营收复合增速 =（{compact(last.revenue/100)} ÷ {compact(first.revenue/100)}）<sup>1/3</sup> − 1 ≈ <b>{pct(m.cagr,false,4)}</b></div>
      <div>两者均值 ≈（{pct(m.cagr,false,4)} ＋ {pct(m.predicted,false,4)}）÷ 2 ≈ <b>{pct((m.cagr!+m.predicted!)/2,false,4)}</b></div>
      <div>限制在 −8% 至 15% 之间，取一位小数 → <b>{rate(r.defaultGrowth)}</b></div>
    </div>
    <div className="trace-meta"><span>营业收入 · 亿 {r.base}</span>
      <External href={first.url}>{first.end.slice(0,4)} 财年</External><External href={last.url}>{last.end.slice(0,4)} 财年</External></div>
    {d.weights?<details><summary>预测的 {pct(m.predicted,false,4)} 从哪里来？ · 模型 V{r.model}<ChevronDown size={15}/></summary>
      <p>模型用历史财报学习下一财年的营收增速。把下表各项的输入乘以权重后相加，再把结果限制在 −15% 至 25%。训练目标不含巴菲特的交易价格。</p>
      <div className="table-scroll"><table aria-label="营收模型计算明细">
        <thead><tr><th>指标</th><th>输入</th><th>权重</th><th>贡献</th></tr></thead>
        <tbody>{d.weights.map((w,i)=><tr key={labels[i]}><td>{labels[i]}</td><td>{num(d.inputs[i],6)}</td>
          <td>{num(w,6)}</td><td>{pct(100*d.inputs[i]*w,true,4)}</td></tr>)}</tbody>
      </table></div>
      <p className="trace-note">输入用小数表示。模型对极端值设限，三年复合增速为 −25% 至 50%，最近一年增速为 −50% 至 75%，波动率上限为 50%，净利率为 −40% 至 50%，经营现金流占比为 −40% 至 70%。</p>
    </details>:<p>本次未使用训练模型。预测项沿用三年营收复合增速，限制在 −15% 到 25%，得到 {pct(m.predicted,false,4)}。</p>}
  </section>
}

function DiscountedCash({r,d}:{r:Report;d:Derivation}){
  const o=r.options,tail=r.scenarios[1].terminalValue,first=d.years[0],last=d.years[9]
  const check=d.discountCheck
  return <section className="panel section-pad reading">
    <h2><em>03</em>把未来现金流折算到今天</h2>
    <p>折现率 {rate(o.discount)}（{origin(o.discount,DEFAULT.discount)}）代表要求的年回报。第 1 至 5 年沿用 {rate(r.growth)} 增速，第 6 至 10 年分五步等距过渡到永续增速 {rate(o.terminal)}（{origin(o.terminal,DEFAULT.terminal)}）。</p>
    <div className="trace-math">
      <div>当年每股现金流 = 上年每股现金流 ×（1 ＋ 当年增速）</div>
      <div>当年现值 = 当年每股现金流 ÷（1 ＋ 折现率）<sup>年数</sup></div>
      <div>第 1 年 ≈ {num(r.cashPerShare,6)} ×（1 ＋ {rate(r.growth)}）÷（1 ＋ {rate(o.discount)}）≈ <b>{num(first.pv,6)}</b></div>
    </div>
    <details className="trace-years"><summary>逐年核对 10 笔现金流 · 每股 {r.currency}<ChevronDown size={15}/></summary>
      <div className="table-scroll"><table aria-label="十年折现明细">
        <thead><tr><th>年份</th><th>增速</th><th>每股现金流</th><th>折现后</th></tr></thead>
        <tbody>{d.years.map((y,i)=><tr key={i}><td>第 {i+1} 年</td><td>{rate(y.growth)}</td>
          <td>{num(y.cash,6)}</td><td>{num(y.pv,6)}</td></tr>)}</tbody>
        <tfoot><tr><th colSpan={3}>前十年现值合计</th><th>{num(d.pvSum,6)}</th></tr></tfoot>
      </table></div>
    </details>
    <p>从第 11 年起假设现金流永久按 {rate(o.terminal)} 增长。先把这部分现金流折算到第 10 年末，再折回今天。</p>
    <div className="trace-math">
      <div>第 10 年末终值 ≈ {num(last.cash,6)} ×（1 ＋ {rate(o.terminal)}）÷（{rate(o.discount)} − {rate(o.terminal)}）≈ <b>{num(d.terminalAtTen,6)}</b></div>
      <div>终值现值 ≈ {num(d.terminalAtTen,6)} ÷（1 ＋ {rate(o.discount)}）<sup>10</sup> ≈ <b>{num(tail,6)}</b></div>
      <div>每股内在价值 ≈ {num(d.pvSum,6)} ＋ {num(tail,6)} ≈ <b>{num(r.fair,6)} {r.currency}</b></div>
    </div>
    <p className="trace-note">终值占估值的 {pct(tail/r.fair!*100)}。如果只把折现率从 {rate(o.discount)} 调到 {rate(check.rate)}，内在价值会变为 {money(check.value,r.currency)}，估值参考价会变为 {money(check.buy,r.currency)}。</p>
  </section>
}

export function DerivationPanel({r,tab,readonly}:{r:Report;tab:(s:string)=>void;readonly:boolean}){
  const d=r.derivation,o=r.options,call=r.decision
  if(!d||r.fair==null||r.buy==null)return <div className="derivation">
    <section className="panel section-pad reading">
      <h2>{r.fair==null?'本次无法推导估值参考价':'旧快照未保存逐年推导'}</h2>
      {r.fair==null?<>{r.blockers.map(b=><p key={b}>{b}</p>)}<p>{call?.trigger}</p></>:
        <p>保留当时的基准价值 {money(r.fair,r.currency)} 和估值参考价 {money(r.buy,r.currency)}。可在估值推演中查看当时保存的假设与现金流基数。</p>}
      <div className="row-actions"><button className="text-action" onClick={()=>tab('calculator')}>查看估值假设 <ArrowRight size={14}/></button></div>
    </section>
    <MethodSources r={r}/>
  </div>
  const tail=r.scenarios[1].terminalValue,gap=r.price-r.buy
  return <div className="derivation">
    <section className="panel section-pad trace-overview">
      <div className="spread flex-wrap"><h2>{money(r.buy,r.currency)} 是怎么算出来的？</h2><small>基准情景 · 每股 {r.currency}</small></div>
      <p className="subtext">估值参考价是预留安全边际后的测算结果。即使股价更低，也要核对保守估值和经营风险。巴菲特的股东信提供方法，没有给出这个报价。</p>
      <div className="trace-total">
        <div><small>前十年现值</small><strong>{num(d.pvSum,4)}</strong></div><span>＋</span>
        <div><small>终值现值</small><strong>{num(tail,4)}</strong></div><span>≈</span>
        <div><small>每股内在价值</small><strong>{num(r.fair,4)}</strong></div>
      </div>
      <div className="trace-result"><span>预留 {rate(o.safety)} 安全边际</span><b>{num(r.fair,8)} × {rate(100-o.safety)} ≈ {num(d.rawBuy,6)}</b>
        <strong>→ {money(r.buy,r.currency)}</strong></div>
      <p className="trace-note">内在价值显示为 {money(r.fair,r.currency)}，计算时保留完整精度。折价后向下保留两位小数，避免高于计算结果。</p>
      <div className="trace-compare">
        <div className="spread flex-wrap"><h3>如何理解{r.options.price?'模拟价':'收盘价'} {money(r.price,r.currency)}？</h3>
          <External href={r.quoteUrl}>{r.priceDate} 行情</External></div>
        {r.price>r.fair&&o.safety>0&&<div className="trace-gap">
          <div className="spread flex-wrap"><span>与估值参考价相差 <b>{money(gap,r.currency)}</b></span>
            <span>高出估值 <b>{money(r.price-r.fair,r.currency)}</b></span><span>预留折价及取整 <b>{money(r.fair-r.buy,r.currency)}</b></span></div>
          <div aria-hidden="true"><i style={{width:100*(r.price-r.fair)/gap+'%'}}/></div>
        </div>}
        <p>{r.lens?.reason}价格用于反推所需增速，不参与计算内在价值。</p>
        {r.implied!=null&&call?.target!=null&&<details><summary>股价对应的增速怎么反推？<ChevronDown size={15}/></summary>
          <p>固定每股基数、折现率和永续增速，只改变前五年增速，反复计算直到估值与目标金额相等。下文第 03 步展示正向算法。</p>
          <div className="trace-math">
            <div>要让每股价值达到 {money(r.price,r.currency)}，所需年增速约为 <b>{pct(r.implied,false,2)}</b>。</div>
            {o.safety>0&&<div>要再留 {rate(o.safety)} 折价，价值需达到 {money(r.price,r.currency)} ÷ {rate(100-o.safety)} ≈ <b>{money(call.target,r.currency)}</b>。{call.required==null?'超出可反推范围。':'对应年增速约为 '+pct(call.required,false,2)+'。'}</div>}
          </div>
          <p className="trace-note">这是价格成立所需的条件，不能据此预测公司一定能达到该增速。</p>
        </details>}
      </div>
    </section>
    <MethodSources r={r}/>
    <CashBasis r={r} d={d}/>
    <GrowthBasis r={r} d={d}/>
    <DiscountedCash r={r} d={d}/>
    <section className="panel section-pad reading">
      <h2><em>04</em>留出安全边际，再核对保守情景</h2>
      <p>所需安全边际是 {rate(o.safety)}（{origin(o.safety,DEFAULT.safety)}），用于给估算误差留出空间。按当前假设计算的估值参考价为 <b>{money(r.buy,r.currency)}</b>。</p>
      <div className="trace-math">未舍入内在价值 ×（1 − {rate(o.safety)}）≈ {num(d.rawBuy,6)} → <b>{money(r.buy,r.currency)}</b></div>
      <p>保守情景将增速调低 3 个百分点，折现率调高 1 个百分点，得到 {money(r.scenarios[0].value,r.currency)}。两道门槛都要满足，取保守估值与估值参考价中较低者，向下取到分，得到 <b>{money(call?.entry,r.currency)}</b>。到价后仍需核查经营风险。</p>
      <div className="row-actions"><button className="text-action" onClick={()=>tab('')}>返回投资判断</button>
        <button className="text-action" onClick={()=>tab('financials')}>核对财报</button>
        <button className="text-action" onClick={()=>tab('calculator')}>{readonly?'查看原始假设':'调整假设重新计算'} <ArrowRight size={14}/></button></div>
    </section>
  </div>
}
