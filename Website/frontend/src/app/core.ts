export type Option = { growth:number|null;discount:number;terminal:number;safety:number;maintenance:number;price:number|null }
export const DEFAULT:Option = {growth:null,discount:10,terminal:2,safety:25,maintenance:100,price:null}
export type Company = {
  symbol:string;name:string;alias:string;company:string;currency:string;base:string;logo?:string;
  fair:number|null;price:number;change:number|null;buy:number|null;verdict:string;priceDate:string;
  updated:string;margin:number|null;pointInTime:boolean;model:number;spark:number[]
}
export type Fiscal = {
  period:string;end:string;filed:string;form:string;revenue:number;profit:number;ocf:number;capex:number;
  fcf:number;shares?:number|null;shareDate?:string;cash?:number;debt?:number;equity?:number;assets?:number;
  operating?:number;buyback?:number;dividend?:number;sbc?:number;rd?:number;gross?:number;debtDue?:number;
  receivables?:number;inventory?:number;published?:string;preliminary?:boolean;tags:Record<string,string>;url:string
}
type Flow='revenue'|'profit'|'operating'|'ocf'|'capex'|'fcf'
type Filing=Pick<Fiscal,'end'|'url'|'form'|'filed'>
type Period=Partial<Record<Flow,number>>&{end:string;inputs:Filing[]}
export type SingleQuarter=Period & {
  period:string;filed:string;prior?:Period;yoy:Record<Flow,number|null>;operatingMargin?:number;marginDelta?:number
}
export type WebResearch={
  name?:string
  alternate?:{symbol:string;url:string;matched:string}
  specialty?:string;profile?:{description?:string;url?:string;industry?:string}
  assessment?:{title:string;reason:string;signal:string;check:string}
  relative?:{day:string;url:string;text:string;metrics:{label:string;value:number;unit:string;median:number|null;history:[string,number][]}[]}
  checked:string;day:string;financial:boolean;gaps:string[];facts:string[];analysis?:string[];priorDocuments?:string;priorIndustry?:boolean
  crossCheck?:string
  documents:{title:string;kind:string;filed:string;url:string;end?:string;remarks?:{speaker:string;excerpt:string}[];
    sales?:{end:string;value:number;page:number;yoy:number;currency:string}}[]
  guidance:{metric:string;period:string;heading:string;excerpt:string;numeric:boolean;salesRange?:number[];estimate?:number[];epsRange?:number[];
    source:string;filed:string;url:string;speaker?:string;page?:number}[]
  industry?:{title:string;url:string;count:number;sample:number;checked:string;median:number|null
    metrics:Record<string,string>;peers:{name:string;symbol:string;revenue:number}[]}|null
  local?:{title:string;market:string;url:string;day:string;pe?:number|null;pb?:number|null;node?:string;median:number;count:number;cached?:boolean
    peers:{name:string;symbol:string;pe?:number;pb?:number}[]}|null
  comparison?:{period:string;base:string;low:number;high:number;predicted:number}
  overview?:{currency:string;period:string;end:string;url:string;note:string;
    rows:{label:string;value:number;yoy:number|null}[]}|null
}
export type ResearchStatus={phase:string|null;available:boolean;result:WebResearch|null}
type Checks={
  online?:WebResearch
  quarters:SingleQuarter[];trend?:string;checked?:string;pending?:Omit<Filing,'end'>&{note?:string};mismatch?:string[]
  differences?:Record<string,[number,number]>
  annual?:Record<'revenue'|'profit'|'fcf'|'shares'|'perShare',number|null>
  sbcRatio?:number;buybackRatio?:number
  release?:{
    filed:string;url:string;sheet:string;basis:string;missing:string;cashNote:string;outlook:string
    business:{title:string;values:number[];prior:number[];yoy:number[]}[]
    bridge:{title:string;value:number;prior:number;delta:number}[]
  }
}
type Pressure={cash:number;value:number;buy:number}
export type Scenario={label:string;value:number;buy:number;discount:number;growth:number;pv:number[];terminalValue:number}
export type BuffettCase={key:string;title:string;year:number;available:string;url:string;location:string;text:string;question:string}
export type Derivation={
  median:number;inputs:number[];weights:number[]|null;years:{growth:number;cash:number;pv:number}[];
  pvSum:number;terminalAtTen:number;rawBuy:number;discountCheck:{rate:number;value:number;buy:number}
}
export type Report=Company & {
  specialty?:string;priceBasis?:string
  checks?:Checks;stress?:{flat:Pressure;afterSbc?:Pressure}
  derivation?:Derivation;methodSources?:(BuffettCase&{anchor:string})[];
  decision?:{action:string;title:string;reason:string;trigger:string;required:number|null;target?:number;gap:number|null;entry:number|null};
  lens?:BuffettCase&{relation:string;reason:string;signal:string;outlook:string;check:string};
  asof:string;business:string;moat:string;risk:string;why:string;close:number;fx:number;fxdate?:string;
  profile:{description?:string;url?:string;sector?:string;industry?:string};options:Option;
  trend:[string,number][];urls:string[];quoteUrl:string;sources:Fiscal[];history:Fiscal[];current:Fiscal;
  metrics:{margin:number;conversion:number|null;capexRatio:number|null;positive:number;years:number;
    cagr:number|null;predicted:number|null;forecast:number|null;fiscal:string;yield:number|null};
  basis:{end:string;ocf:number;capex:number;owner:number}[];normal:number;cashPerShare:number|null;
  scenarios:Scenario[];matrix:{discount:number;values:number[]}[];growth:number;defaultGrowth:number;
  implied:number|null;blockers:string[];warnings:string[]
}
export type Source={id:string;year:number;kind:string;available:string;author:string;title:string;location:string;url:string;excerpt:string;relation?:string;topic?:string}
export type Holding={ticker:string;issuer:string;weight:string;shares:number}
export type Quarter={period:string;filed:string;url:string;source:string;positions:Holding[]}
export type Watch={watch:string[];recent:string[];saved:number}
export type Home=Watch & {
  topics?:{active:boolean;version:number;trained:number;tested:number;cutoff:string;through:string;baseline:number;accuracy:number;balanced:number;perTopic:{title:string;support:number;recall:number}[]};
  date:string;items:Company[];universe:number;cnUniverse:number;models:string[];defaultModel:string;
  version:number;holdings:number;library:{total:number;vectors:number;groups:{kind:string;count:number;embedded:number;years:number;first:number;last:number;documents:number}[]}
}
export type Decision={
  id:number;ticker:string;note:string;asof:string;created:string;options:Option;detail:string;fiscal:string;why:string;
  snapshot:Company;forecast:number|null;actual:number|null;error:number|null;filing?:string;filed?:string
}
export type Example={ticker:string;origin:string;end:string;outcome:string;y:number;base:number;learned:number;target:string;error:number;source:string}
export type Version={id:number;active:boolean;stamp:string;state:{
  accepted:boolean;cutoff:string;trained:number;tested:number;seenThrough:string;testThrough:string;
  companies:number;baseline:number;candidate:number;previous:number;examples:Example[]
}}
export type FileRecord={id:string;name:string;ticker:string;pages:number}
export type ResponseText={answer:string;case:string;sources:Source[];model:string;document:string;docRefs:string[];
  calculation?:{price:number;fair:number|null;buy:number|null};verified?:boolean;financialEnd?:string;filed?:string;priceDate?:string;checked?:string}
export type ChatEntry={question:string;result:ResponseText}
export const DEEPSEEK='deepseek-flash'
export const modelName=(name:string)=>name===DEEPSEEK?'DeepSeek V4.1 Flash':name
export type Nav=(route:string)=>void
export type UI={
  home:Home;go:Nav;open:(ticker:string,day?:string)=>void;toggle:(s:string)=>void;model:string;
  toast:(text:string)=>void;reload:()=>Promise<void>;upload:(symbol?:string)=>void
}
export const kinds:Record<string,string>={letter:'致股东信',meeting:'股东大会',partnership:'合伙人信件',manual:'股东手册',interview:'媒体访谈',message:'股东寄语'}
export const unit:Record<string,string>={USD:'$',HKD:'HK$',CNY:'¥',JPY:'JP¥'}
export function num(n:number|null|undefined,digits=2){
  return n==null || !Number.isFinite(n)?'—':n.toLocaleString('en-US',{minimumFractionDigits:digits,maximumFractionDigits:digits})
}
export const money=(n:number|null|undefined,currency='USD')=>n==null?'—':(unit[currency]||currency+' ')+num(n)
export const pct=(n:number|null|undefined,sign=false,digits=1)=>n==null?'—':(n>0&&sign?'+':'')+num(n,digits)+'%'
export const yi=(n:number|null|undefined)=>n==null?'—':num(n/100,1)+' 亿'
export const err=(e:unknown)=>e instanceof Error?e.message:'操作未完成，请稍后再试'
export const tone=(v:string)=>v==='买入候选'?'positive':v==='暂不估值'?'quiet':v==='等待价格'?'wait':'observe'
const venues:Record<string,string>={HK:'港股',T:'日股',SS:'A 股',SZ:'A 股',BJ:'北交所',TW:'台股',TWO:'台湾上柜',KS:'韩股',KQ:'韩国科斯达克',DE:'德国',AS:'荷兰',PA:'法国',AX:'澳大利亚',TO:'加拿大',SI:'新加坡',NS:'印度',L:'英国',
  SW:'瑞士',F:'德国',MI:'意大利',MC:'西班牙',ST:'瑞典',OL:'挪威',HE:'芬兰',CO:'丹麦',BR:'比利时',VI:'奥地利',LS:'葡萄牙',IR:'爱尔兰',WA:'波兰',SA:'巴西',MX:'墨西哥',JK:'印尼',BK:'泰国',KL:'马来西亚',NZ:'新西兰',V:'加拿大',BO:'印度',SR:'沙特',JO:'南非',IS:'土耳其',TA:'以色列',OTC:'美国场外'}
export const marketName=(s:string)=>venues[s.split('.')[1]]||'美股'
export function asDay(d:string){
  return d ? d.slice(0,10).replaceAll('-','.') : '—'
}
export async function api<T>(path:string,body?:unknown,method?:string,signal?:AbortSignal):Promise<T>{
  const file=body instanceof FormData
  const res=await fetch('/api/'+path,{
    method:method||(body===undefined?'GET':'POST'),signal,
    body:body===undefined?undefined:file?body:JSON.stringify(body),
    headers:body!==undefined&&!file?{'Content-Type':'application/json'}:{}
  })
  if(!res.ok){
    const data=await res.json().catch(()=>null)
    throw new Error(typeof data?.detail==='string'?data.detail:'服务暂时没有响应，请重试')
  }
  return res.json()
}
