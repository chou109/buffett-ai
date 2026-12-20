"""Extract small, attributed pieces of operating evidence. Never use an analyst estimate as company guidance."""
import re
from datetime import datetime
from io import BytesIO

from bs4 import BeautifulSoup
from pypdf import PdfReader
from pypdf.errors import PdfReadError

OUTLOOK=re.compile(r'\b(?:guidance|outlook|forecast(?:s|ing)?|targets?|expects?|expecting|expected to|anticipates?|(?:we|company) projects?|aims? to|plans? to)\b|预计|有望|经营目标|业绩预告|业绩预测|发展目标|预期|力争|展望',re.I)
EXCLUDE=re.compile(r'forward.looking|actual results|safe harbor|no obligation|risks? and uncertainties|market (?:estimates?|expectations?)|consensus|analysts?|reconcilia|above (?:our )?guidance|exceed(?:ed|ing)|beat (?:our )?|previously expected|accounting guidance|legal proceedings|not (?:providing|issuing)|不构成|不代表|风险提示|免责声明|未披露|不适用|不应依赖|此前预计|股票期权',re.I)
METRICS=[
    ('同店销售',r'\b(?:same[- ]store|comparable(?:[- ]store)?) sales\b|同店销售'),
    ('门店扩张',r'\b(?:unit growth|new (?:stores?|restaurants?|locations?)|store openings?)\b|新开门店|净增门店'),
    ('内生增长',r'\borganic (?:revenue |sales )?growth\b|有机增长|内生增长'),
    ('保费与承保',r'\b(?:premium growth|premiums written|combined ratio|underwriting margin)\b|保费收入|综合成本率'),
    ('信贷与息差',r'\b(?:net interest margin|credit costs?|loan growth|charge[- ]offs?|NIM)\b|净息差|信贷成本|贷款增速'),
    ('物业经营',r'\b(?:AFFO|FFO|rent growth|occupancy)\b|出租率|租金增长'),
    ('研发费用',r'\b(?:R&D|research and development)\b|研发费用'),
    ('每股收益',r'\b(?:EPS|earnings per share|net income per (?:diluted )?share)\b|每股收益'),
    ('毛利率',r'\bgross margins?\b|毛利率'),
    ('营业利润率',r'\boperating margins?\b|营业利润率'),
    ('现金流',r'cash flows?|cash generation|现金流'),
    ('费用',r'\b(?:expenses?|operating costs?|opex|SG&A)\b|营业费用|销售费用|管理费用'),
    ('净利息收入',r'\b(?:net interest income|NII)\b|净利息收入|利息净收入'),
    ('营收',r'\b(?:revenues?|net sales|turnover)\b(?![- ]related)|营收|收入|销售额'),
    ('盈利能力',r'margin|income|profit|eps\b|earnings per share|利润|毛利|每股收益'),
    ('资本开支',r'capex|capital (?:expenditures?|spending|investment)|资本开支|资本性支出|固定资产投资'),
    ('经营指标',r'\b(?:ARR|RPO|bookings|backlog|volumes?|shipments?|subscribers?|deliveries|users?|production|output|pricing)\b|销量|产量|订单|用户|交付|产能|出货量')]
HORIZON=re.compile(r'(?:first|second|third|fourth|next|current) (?:fiscal )?(?:quarter|year)|\b(?:Q[1-4]|FY)\s*\d{0,4}|(?:fiscal|calendar|full[ -]year|year ending)\s*(?:20\d\d)?|20\d\d\s*(?:年|财年)?|下半年|下一季|本年度|未来|明年|全年',re.I)
NUMBER=re.compile(r'\d[\d,.]*\s*(?:%|％|billion|million|trillion|basis points|bps|cents?|dollars?|[亿万千元吨辆台])|[$¥€£]\s*\d',re.I)


def clean(text):
    return re.sub(r'\s+',' ',text.replace('\u200b','')).strip(' •·\t')


def metric(text):
    matches=[(m.start(),idx,label) for idx,(label,pattern) in enumerate(METRICS) if (m:=re.search(pattern,text,re.I))]
    return min(matches)[2] if matches else None


def period_label(text):
    text=re.split(r'\b(?:than in|versus|compared (?:to|with)|relative to|vs\.)\s+|相比|相较',text,1,flags=re.I)[0]
    quarter=re.search(r'\bQ([1-4])\b|\b(first|second|third|fourth) (?:fiscal )?quarter|第([一二三四])季',text,re.I)
    year=re.search(r'\bFY\s*(?:20)?(\d\d)\b|(?<!\d)20(\d\d)(?!\d)',text,re.I)
    fiscal='20'+(year[1] or year[2]) if year else ''
    if quarter:
        no=quarter[1] or str(['first','second','third','fourth'].index(quarter[2].lower())+1 if quarter[2] else '一二三四'.index(quarter[3])+1)
        return (fiscal+' Q'+no).strip()
    month=re.search(r'\b(March|June|September|December) quarter',text,re.I)
    if month:
        return (fiscal+' '+str(['march','june','september','december'].index(month[1].lower())*3+3)+' 月季末').strip()
    if re.search(r'\bquarter|季度|下季',text,re.I):
        return '季度'
    if fiscal and re.search(r'\bFY\s*\d|full[ -]year|fiscal (?:year )?\d|for 20\d\d\b|全年|年度',text,re.I):
        return fiscal+' 财年'
    return ''


def revenue_range(text):
    # Extract only an explicit USD sales range, never EPS, growth rates or changes in the midpoint.
    if re.search(r'\b(?:incremental|contribute|midpoint|mid-point|impact|currency|margin|fx|additional|increases? by|segment|division|organic|adjusted|region|subscription|services?|product|international|constant|non-gaap|china|emea|domestic)\b',text,re.I):
        return None
    match=re.search(r'(?:\brevenues?|\bnet sales)[^%$]{0,80}\$\s*(\d+(?:,\d{3})*(?:\.\d+)?)\s*(billion|million)?\s*'
                    r'(?:to|through|and|[–—-])\s*\$?\s*(\d+(?:,\d{3})*(?:\.\d+)?)\s*(billion|million)\b',text,re.I)
    if not match or match[2] and match[2].lower()!=match[4].lower():
        return None
    low,high=[float(match[i].replace(',',''))*(1000 if match[4].lower()=='billion' else 1) for i in (1,3)]
    if 0<low<=high:
        return [low,high]


def guidance_line(text,heading=''):
    line=clean(text)
    full=clean(heading+' '+line)
    if len(line)<6 or len(line)>620 or EXCLUDE.search(full) or not OUTLOOK.search(full):
        return None
    if re.search(r'\b(?:prior|last|previous|original|withdraw\w*|suspend\w*|versus|vs\.?)\s+(?:(?:our|the|year.s|quarter.s|financial|revenue)\s+){0,3}(?:outlook|guidance|forecast|target)|\b(?:previously|expected by|industry growth|market size|market is expected|revenue recognition)\b|上次指引|撤回|取消业绩|前次预告|超出预期|低于预期|符合预期',full,re.I):
        return None
    label=metric(line)
    if not label or not HORIZON.search(full) and not NUMBER.search(line):
        return None
    if re.search(r'\b(?:achieved|reported|grew|delivered|was|were|rose|declined|increased|decreased|outperformed|came in|met|resulted|concluded|represented|compared with our|(?:higher|lower|better|worse) than (?:our |the )?(?:outlook|guidance|target))\b|已实现|实际完成|实际发生',line,re.I):
        return None
    if label=='营收' and re.search(r'\b(?:additional week|contribut\w*|impact|revenue-related|headwind|tailwind|foreign exchange)\b',line,re.I):
        return None
    quantified=bool(NUMBER.search(line))
    if not quantified and not re.search(r'grow|decline|increase|decrease|flat|stable|expand|improve|higher|lower|增长|下降|持平|提高|改善',line,re.I):
        return None
    item=dict(metric=label,heading=heading[:115],period=period_label(full),excerpt=line[:320]+('…' if len(line)>320 else ''),numeric=quantified)
    if label=='营收' and (bounds:=revenue_range(full)):
        item['salesRange']=bounds
    elif label=='每股收益' and (eps:=re.search(r'\$(\d+(?:\.\d+)?) (?:to|–|-) \$(\d+(?:\.\d+)?)',line)):
        if not re.search(r'adjusted|non.gaap|excluding',line[:eps.start()],re.I):
            item['epsRange']=[float(eps[1]),float(eps[2])]
    elif label=='营收' and (m:=re.search(r'\brevenue is expected to be|\bexpects revenue to be',line,re.I)):
        point=re.match(r'\s*(?:approximately )?\$([\d]+(?:\.\d+)?) (billion|million),? (?:plus or minus|±) (\d+(?:\.\d+)?)%',line[m.end():],re.I)
        if point and float(point[3])<100:
            item['estimate']=[float(point[1])*(1000 if point[2].lower()=='billion' else 1),float(point[3])]
    return item


def select(lines,limit=4):
    result=[]
    # Prefer an explicit amount or range and preserve distinct reporting periods.
    for item in sorted(lines,key=lambda x:(not x['numeric'],not bool(x.get('salesRange')),not bool(x['period']),x['metric']!='营收')):
        if any(p['excerpt']==item['excerpt'] or (p['metric'],p['period'])==(item['metric'],item['period']) for p in result):
            continue
        result.append(item)
        if len(result)==limit:
            break
    return result


def sentences(text):
    return re.split(r'(?<=[。！？；])|(?<=[.!?])\s+(?=[A-Z])|[•\n]',text)


def release_html(raw):
    """Match forward-looking tables by their adjacent heading, not by an arbitrary earlier keyword."""
    soup=BeautifulSoup(raw,'lxml')
    for node in soup.select('script,style,noscript'):
        node.decompose()
    lines=[]
    facts=[]
    for table in soup.select('table'):
        rows=[clean(tr.get_text(' ',strip=True)) for tr in table.select('tr')]
        rows=[v for v in rows if v]
        if not rows:
            continue
        previous=table.find_previous(string=lambda t:t and len(t.strip())>5)
        heading=next((s for s in rows[:2] if OUTLOOK.search(s) and len(s)<100),'')
        if not heading and previous:
            heading=clean(str(previous))
        if not heading or len(heading)>160 or not OUTLOOK.search(heading) or not HORIZON.search(heading):
            continue
        if re.search(r'(three|six|nine|twelve) months ended|unaudited|consolidated statements', ' '.join(rows[:4]),re.I):
            continue
        for row in rows[:20]:
            if row!=heading and (line:=guidance_line(row,heading)):
                lines.append(line)
    for table in soup.select('table'):
        table.decompose()
    heading=''
    for node in soup.select('p,li,div'):
        if node.find(['p','li','div']):
            continue
        raw_text=node.get_text(' ',strip=True)
        text=clean(raw_text)
        if len(text)<135 and text.endswith(':') and HORIZON.search(text) and OUTLOOK.search(text):
            heading=text
            continue
        if len(text)>3500 or not raw_text.startswith(('•','▪','●')):
            heading=''
        if len(text)>3500:
            continue
        context=period_label(heading)
        for part in sentences(text):
            if item:=guidance_line(part,heading):
                if item['period'] in ('','季度') and context:
                    item['period']=context
                    item['heading']=heading
                if item['period']:
                    context=item['period']
                lines.append(item)
            elif (len(facts)<3 and 18<len(part)<230 and NUMBER.search(part) and metric(part)
                  and not OUTLOOK.search(part) and not EXCLUDE.search(part)
                  and re.search(r'\b(?:increased|grew|decreased|down|up|year.over.year|y/y|rose|declined|compared|growth)\b',part,re.I)):
                facts.append(clean(part))
    return select(lines),list(dict.fromkeys(facts))[:3]


def call_html(raw,doc=None,symbol=None):
    """Keep Q&A commentary outside the guidance dataset."""
    page=BeautifulSoup(raw,'lxml')
    if symbol:
        from .market import verify_security
        verify_security(page,symbol)
    main=page.find('main')
    if not main:
        return []
    results=[]
    questions=False
    for p in main.select('p'):
        row=p.parent.find_all('div',recursive=False)
        if len(row)<2:
            continue
        name,role=[clean(s.get_text(' ',strip=True)) for s in row[:2]]
        if len(name)>80 or len(role)>150:
            continue
        if re.search(r'analyst|equity research',role,re.I):
            questions=True
            continue
        if not re.search(r'\b(?:CEO|CFO|COO|CTO|EVP|Chief|President|Director|Chairman|Controller|Managing Officer)\b',role,re.I):
            continue
        for part in sentences(clean(p.get_text(' ',strip=True))):
            if questions:
                if (doc is not None and len(doc.get('remarks',[]))<3 and 42<=len(part)<=300
                        and re.search(r'\bwe (?:expect|anticipate|intend|plan|aim)\b',part,re.I)
                        and metric(part) and not EXCLUDE.search(part)):
                    doc.setdefault('remarks',[]).append(dict(speaker=name+' · '+role,excerpt=part))
                continue
            if item:=guidance_line(part):
                item['speaker']=name+' · '+role
                results.append(item)
    return select(results,3)


def quarterly_sales(text):
    """Only compare unambiguous consolidated single-quarter CNY columns. Never treat YTD as quarterly."""
    compact=re.sub(r'\s+','',text)
    cn=re.search(r'(20\d\d)年(?:第)?([一三13])季(?:度)?报告',compact)
    if cn and '本报告期比上年同期' in compact and '年初至报告期末' in compact:
        row=re.search(r'营业收入(（元）)?([\d,]+\.\d\d)([-+]?\d+\.\d\d)%?([\d,]+\.\d\d)',compact)
        if row and (row[1] or '单位：元币种：人民币' in compact):
            end=cn[1]+('-03-31' if cn[2] in ('一','1') else '-09-30')
            return dict(end=end,value=float(row[2].replace(',',''))/1e6,yoy=float(row[3]),currency='CNY')
    flat=clean(text)
    match=re.search(r'Three months ended (\d{1,2} [A-Za-z]+ 20\d\d|[A-Za-z]+ \d{1,2}, 20\d\d)',flat,re.I)
    if not match:
        return None
    window=flat[match.end():match.end()+310]
    if not re.search(r'Year-\s*(?:on|over)-year',window,re.I) or not re.search(r'RMB.{0,6} in millions',window,re.I):
        return None
    row=re.search(r'\bRevenues? ([\d,.]+) ([\d,.]+) (-?\d+(?:\.\d+)?)%',window,re.I)
    if row:
        end=datetime.strptime(match[1],'%B %d, %Y' if ',' in match[1] else '%d %B %Y').date().isoformat()
        current,prior=[float(row[i].replace(',','')) for i in (1,2)]
        if prior>0 and abs(100*(current/prior-1)-float(row[3]))<=.55:
            return dict(end=end,value=current,yoy=float(row[3]),currency='CNY')


def pdf_guidance(body,doc=None):
    if not body.startswith(b'%PDF'):
        return []
    reader=PdfReader(BytesIO(body),strict=False)
    if reader.is_encrypted:
        return []
    lines=[]
    count=len(reader.pages)
    for i in range(min(count,32)):
        try:
            text=reader.pages[i].extract_text()[:16000]
        except (PdfReadError,ValueError,KeyError,TypeError):
            continue
        if doc is not None and i<3 and 'sales' not in doc and doc['kind'] in ('filing','release'):
            if sales:=quarterly_sales(text):
                doc['sales']={**sales,'page':i+1}
        text=re.sub(r'(?<=[\u3400-\u9fff])\s+(?=[\u3400-\u9fff])','',text)
        text=re.sub(r'(?<=[a-zA-Z,]) *\n *(?=[a-z0-9$])',' ',text)
        for part in sentences(text):
            if item:=guidance_line(part):
                item['page']=i+1
                lines.append(item)
        if len(lines)>=14:
            break
    return select(lines,3)
