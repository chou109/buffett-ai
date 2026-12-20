"""Bounded lookups at known public disclosure and industry data providers."""
from datetime import date, datetime, timedelta
from functools import lru_cache
import json
import re
from statistics import median
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from . import guidance, market
from .common import CACHE, HKT, fetch, today
from .profiles import profile_path

STOCK='https://stockanalysis.com/'
HK='https://www1.hkexnews.hk'
DAY_FORMAT='%b %d, %Y'
PROBLEMS=(OSError,ValueError,KeyError,IndexError,TypeError,StopIteration,guidance.PdfReadError)


def read(url,**kwargs):
    return fetch(url,seconds=12,limit=14*1024**2,**kwargs)


def document(title,url,filed,kind,**extra):
    return dict(title=title,url=url,filed=filed,kind=kind,**extra)


def sec_reports(symbol,cik):
    notices=market.earnings_notices(symbol,cik,True)
    recent=json.loads((CACHE/'submissions'/f'{symbol}.json').read_bytes())['filings']['recent']
    docs=[]
    foreign=[]
    for i,form in enumerate(recent['form']):
        day=recent['filingDate'][i]
        if day>today():
            continue
        if form in ('10-K','10-Q','20-F','40-F','10-K/A','10-Q/A'):
            kind='filing'
        elif form.startswith('8-K') and '2.02' in recent['items'][i].split(','):
            kind='release'
        elif form=='6-K' and len(foreign)<24 and market.gap(today(),day)<=135:
            kind='foreign'
        else:
            continue
        if any(d['kind']==kind for d in docs):
            continue
        acc=recent['accessionNumber'][i]
        name=recent['primaryDocument'][i]
        if not re.fullmatch(r'\d{10}-\d\d-\d{6}',acc) or not re.fullmatch(r'[\w.-]+\.html?',name,re.I):
            continue
        base=f'https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace("-","")}/'
        if kind=='foreign':
            foreign.append((base,name,day))
            continue
        title='SEC · '+form+(' 业绩公告' if kind=='release' else ' 定期报告')
        item=document(title,base+name,day,kind)
        if kind=='filing':
            item['end']=recent['reportDate'][i]
        elif market.gap(today(),day)<=200:
            item['index']=base+acc+'-index.html'
        docs.append(item)
        if len(docs)==2:
            break
    # An overseas issuer can use the same 6-K form for results, monthly returns and award notices.
    if not any(x['kind']=='release' for x in docs):
        # Monthly revenue, dividends and shareholder meeting notices can bury the earnings filing.
        candidates=[v for v in foreign if not re.search(r'monthend|dividend|agm|revenue|proxy|board|voting|repurchase',v[1],re.I)]
        for base,name,day in candidates[:6]:
            if docs and day<docs[0]['filed']:
                break
            try:
                page=BeautifulSoup(read(base+name),'lxml')
            except PROBLEMS:
                continue
            links={}
            for a in page.select('a[href]'):
                if re.fullmatch(r'[\w.-]+\.(?:html?|pdf)',a['href'],re.I):
                    links.setdefault(a['href'],[]).append(a.get_text(' ',strip=True))
            for href,parts in links.items():
                title=guidance.clean(' '.join(parts))
                if re.search(r'notice|date of|will announce|upcoming|meeting|unauthorized',title,re.I):
                    continue
                if re.search(r'financial results|quarter.{0,32}results|earnings release|results for the|press release.{0,100}(?:earnings|results)',title,re.I) or (
                        re.search(r'press release',title,re.I) and re.search(r'guidance|earnings|results',href,re.I)):
                    docs.append(document('SEC · 6-K 业绩公告',base+href,day,'release'))
                    return docs,notices
                if re.search(r'interim report for|consolidated financial statements for the (?:three|six|nine) months',title,re.I):
                    if not any(d['title'].startswith('SEC · 6-K') for d in docs):
                        docs.append(document('SEC · 6-K 中期报告',base+href,day,'filing'))
    return docs,notices


def sec_attachment(item):
    index=item['index']
    base=index.rsplit('/',1)[0]+'/'
    table=BeautifulSoup(read(index),'lxml')
    matches=[]
    for row in table.select('tr'):
        cells=[td.get_text(' ',strip=True) for td in row.select('td')]
        if len(cells)<4 or not re.fullmatch(r'EX-99(?:[.\-]0?\d)?',cells[3],re.I):
            continue
        a=row.select_one('a[href]')
        if not a:
            continue
        path=a['href'].removeprefix('/ix?doc=')
        prefix=base.removeprefix('https://www.sec.gov')
        if not path.startswith(prefix) or not re.fullmatch(r'[\w.-]+\.(?:html?|pdf)',path[len(prefix):],re.I):
            continue
        priority=bool(re.search(r'earning|release|results',cells[1],re.I))
        matches.append((priority,'https://www.sec.gov'+path))
    if matches:
        item['url']=max(matches,key=lambda pair:pair[0])[1]
    body=read(item['url'])
    if body.startswith(b'%PDF'):
        return guidance.pdf_guidance(body),[]
    return guidance.release_html(body)


def cn_reports(symbol):
    code,ex=symbol.split('.')
    issuer=market.chinese_issuers().get(symbol)
    if not issuer:
        market.update_chinese_directory(today())
        issuer=market.chinese_issuers().get(symbol)
    if not issuer or not re.fullmatch('[a-zA-Z0-9]+',issuer['orgId']):
        return []
    start=date.fromisoformat(today())-timedelta(days=245)
    form=dict(pageNum=1,pageSize=30,column='sse' if ex=='SS' else 'szse',tabName='fulltext',
              plate='',stock=code+','+issuer['orgId'],searchkey='',secid='',category='',trade='',
              seDate=f'{start}~{today()}',sortName='',sortType='',isHLtitle='true')
    docs=[]
    for category in ('','category_ndbg_szsh;category_bndbg_szsh;category_yjdbg_szsh;category_sjdbg_szsh;'):
        form['category']=category
        raw=read('https://www.cninfo.com.cn/new/hisAnnouncement/query',post=urlencode(form).encode(),
                 headers={'Content-Type':'application/x-www-form-urlencoded; charset=UTF-8',
                          'Referer':'https://www.cninfo.com.cn/new/disclosure/stock?'+urlencode(dict(stockCode=code,orgId=issuer['orgId']))})
        for row in json.loads(raw).get('announcements') or []:
            title=re.sub(r'<[^>]+>','',row['announcementTitle'])
            path=row.get('adjunctUrl','')
            if (row.get('secCode')!=code or row.get('orgId')!=issuer['orgId'] or
                    not re.fullmatch(r'finalpage/\d{4}-\d\d-\d\d/\d+\.pdf',path,re.I)):
                continue
            filed=path.split('/')[1]
            if filed>today() or re.search('取消|关于召开|摘要|英文版|审计报告|制度|提示性|董事会决议|监事会决议|说明会预告|说明会公告',title):
                continue
            if re.search(r'年(?:第?[一二三四1-4]季度|半年度|年度|中期|[一三]季)报告(?:[（(].*?[)）])?$',title.strip()):
                kind='filing'
            elif re.search(r'业绩预告|业绩快报|盈利预测',title):
                kind='forecast' if '预告' in title or '预测' in title else 'release'
            elif re.search('投资者关系活动记录|业绩说明会记录|调研活动信息|投资者交流活动',title):
                kind='call'
            elif re.search('主要经营数据|产销快报|销售情况简报',title):
                kind='operating'
            else:
                continue
            if not any(d['kind']==kind for d in docs):
                docs.append(document('巨潮资讯 · '+title[:80],'https://static.cninfo.com.cn/'+path,filed,kind))
        if any(d['kind']=='filing' for d in docs):
            break
    return docs


def hk_reports(symbol):
    code=symbol.split('.')[0].zfill(5)
    raw=read(HK+'/search/prefix.do?'+urlencode(dict(callback='callback',lang='EN',type='A',name=code,market='SEHK')))
    data=json.loads(raw[raw.index(b'{'):raw.rindex(b'}')+1])
    stock=next((t for t in data['stockInfo'] if t['code']==code),None)
    if not stock:
        return []
    end=date.fromisoformat(today())
    query=dict(sortDir=0,sortByOptions='DateTime',category=0,market='SEHK',stockId=int(stock['stockId']),
               documentType=-1,fromDate=(end-timedelta(days=240)).strftime('%Y%m%d'),toDate=end.strftime('%Y%m%d'),
               title='',searchType=0,lang='EN',rowRange=100)
    result=json.loads(read(HK+'/search/titleSearchServlet.do?'+urlencode(query)))['result']
    docs=[]
    for t in json.loads(result):
        if code not in re.findall(r'\b\d{5}\b',t['STOCK_CODE']):
            continue
        title=guidance.clean(re.sub(r'<[^>]*>',' ',t['TITLE'])).upper()
        path=t['FILE_LINK']
        if not re.fullmatch(r'/listedco/listconews/(?:sehk|gem)/\d{4}/\d{4}/\d+\.pdf',path,re.I):
            continue
        if re.search(r'POLL RESULTS|VOTING RESULTS|BOARD MEETING|NOTICE OF|DATE OF|PUBLICATION OF|PROXY|AWARD|TENDER|RESUMPTION|MEETING RESULTS',title):
            continue
        if re.search(r'PROFIT WARNING|POSITIVE PROFIT ALERT|PROFIT ALERT|PROFIT FORECAST',title):
            kind='forecast'
        elif re.search(r'(?:ANNUAL|INTERIM|QUARTERLY|HALF.YEAR) REPORT',title):
            kind='filing'
        elif 'RESULTS' in title and re.search('ANNUAL|INTERIM|QUARTER|MONTHS|HALF.YEAR|YEAR ENDED',title):
            kind='release'
        else:
            continue
        day=datetime.strptime(t['DATE_TIME'][:10],'%d/%m/%Y').date().isoformat()
        if day<=today() and not any(d['kind']==kind for d in docs):
            docs.append(document('港交所 · '+title[:120],HK+path,day,kind))
    return docs


def public_filings(symbol):
    url=STOCK+profile_path(symbol)+'/filings/'
    page=BeautifulSoup(read(url),'lxml')
    market.verify_security(page,symbol)
    docs={}
    pattern=r'^(?:Q[1-4]|H[12]|FY) (?:\d{4}|\d{2}/\d{2})(?: [\w -]{1,36})? - (?:Annual report|Interim report|Quarterly report|Earnings release)$'
    for node in page.find_all(string=re.compile(pattern,re.I)):
        match=re.search(r'[A-Z][a-z]{2} \d{1,2}, \d{4}',node.parent.parent.get_text(' ',strip=True))
        if not match:
            continue
        day=datetime.strptime(match[0],DAY_FORMAT).date().isoformat()
        kind='release' if 'release' in node.lower() else 'filing'
        if 0<=market.gap(today(),day)<=210 and day>docs.get(kind,{}).get('filed',''):
            docs[kind]=document('Stock Analysis 索引 · '+str(node),url,day,kind)
    return list(docs.values())


def latest_call(symbol):
    prefix='/'+profile_path(symbol)+'/transcripts/'
    page=BeautifulSoup(read(STOCK.rstrip('/')+prefix),'lxml')
    market.verify_security(page,symbol)
    for a in page.select('a[href]'):
        path=a['href']
        if not re.fullmatch(re.escape(prefix)+r'\d+-(?:q[1-4]|h[12]|fy)-\d{4}(?:-investor-call|-pre-recorded|-tu)?/',path):
            continue
        match=re.search(r'[A-Z][a-z]{2} \d{1,2}, \d{4}',a.parent.get_text(' ',strip=True))
        if not match:
            continue
        day=datetime.strptime(match[0],DAY_FORMAT).date().isoformat()
        if not 0<=market.gap(today(),day)<=200:
            continue
        url=STOCK.rstrip('/')+path
        return document('业绩会实录 · '+a.get_text(' ',strip=True),url,day,'call')
    return None


def peer_data(profile,symbol):
    path=profile.get('industryPath','')
    if not re.fullmatch(r'/stocks/industry/[a-z0-9-]+/',path):
        return None
    url=STOCK.rstrip('/')+path
    main=BeautifulSoup(read(url),'lxml').find('main')
    if not main or not main.h1 or main.h1.get_text(' ',strip=True).lower()!=profile['industry'].lower():
        return None
    anchor=main.find(string=re.compile(r'^Profit Margin$'))
    count=re.search(r'([\d,]+) stocks\b',main.get_text(' ',strip=True),re.I)
    if not anchor or not count:
        return None
    metrics={}
    for cell in anchor.parent.parent.find_all('div',recursive=False):
        label,_,value=cell.get_text(' ',strip=True).rpartition(' ')
        if label in ('Revenue','Profits','PE Ratio','Profit Margin','Market Cap') and re.fullmatch(r'-?[\d,.]+[KMBT%]?',value):
            metrics[label]=value
    if not metrics:
        return None
    rows=[[x.get_text(' ',strip=True) for x in r.select('td,th')] for r in main.select('table tr')]
    peers=[]
    names=set()
    if rows and {'Symbol','Company Name','Revenue'}<=set(rows[0]):
        for cells in rows[1:]:
            peer=dict(zip(rows[0],cells))
            ticker=peer.get('Symbol','')
            name=peer.get('Company Name','')[:90]
            amount=peer.get('Revenue','')
            if (ticker.replace('.','-')==symbol or not name or name in names or name==profile.get('name')
                    or not re.fullmatch('[A-Z0-9.-]{1,14}',ticker) or not re.fullmatch(r'[\d,.]+[KMBT]',amount)):
                continue
            revenue=float(amount[:-1].replace(',',''))*{'K':.001,'M':1,'B':1000,'T':1e6}[amount[-1]]
            names.add(name)
            peers.append(dict(symbol=ticker,name=name,revenue=revenue))
    peers.sort(key=lambda x:-x['revenue'])
    middle=median(p['revenue'] for p in peers) if peers else None
    return dict(title=profile['industry'],url=url,count=int(count[1].replace(',','')),metrics=metrics,
                peers=peers[:4],median=middle,sample=len(peers),checked=today())


def local_peers(symbol):
    """A/H comparisons use same-day, same-venue, positive trailing P/E only."""
    code,venue=symbol.split('.')
    hk=venue=='HK'
    code=code.zfill(5) if hk else code
    board={'HK':116,'SS':1,'SZ':0}[venue]
    secid=f'{board}.{code}'
    base='https://push2.eastmoney.com/api/qt/'
    fields='f12,f13,f14,f20,f100,f115,f124'
    single=base+'ulist.np/get?'+urlencode(dict(fltt=2,invt=2,fields=fields,secids=secid))
    stock=json.loads(read(single))['data']['diff'][0]
    title=stock['f100']
    if stock['f12']!=code or stock['f13']!=board or not title or title=='-':
        return None
    day=datetime.fromtimestamp(stock['f124'],HKT).date().isoformat()
    if not 0<=market.gap(today(),day)<=10:
        return None
    query='m:116+t:3'
    url='https://quote.eastmoney.com/center/gridlist.html#hk_stocks'
    if not hk:
        info=json.loads(read(base+'stock/get?'+urlencode(dict(secid=secid,fields='f57,f127,f198'))))['data']
        if info['f57']!=code or info['f127']!=title or not re.fullmatch(r'BK\d+',info['f198']):
            return None
        query='b:'+info['f198']
        url='https://quote.eastmoney.com/bk/90.'+info['f198']+'.html'
    def pe(row):
        n=row.get('f115')
        return n if isinstance(n,(int,float)) and n>0 else None
    peers={}
    for page in range(1,4):
        params=dict(pn=page,pz=100,po=1,np=1,fltt=2,invt=2,fid='f20',fs=query,fields=fields)
        data=json.loads(read(base+'clist/get?'+urlencode(params)))['data']
        for row in data['diff']:
            key=row['f12']
            if key==code or row.get('f100')!=title or not pe(row):
                continue
            if hk:
                if row['f13']!=116 or key.startswith('8') or re.search(r'-[A-Z]*R$',row['f14']):
                    continue
            elif row['f13'] not in (0,1) or not re.fullmatch('[036][0-9]{5}',key):
                continue
            if isinstance(row.get('f124'),int) and datetime.fromtimestamp(row['f124'],HKT).date().isoformat()==day:
                peers[key]=dict(symbol=key,name=row['f14'][:40],pe=pe(row))
        if page*100>=data['total']:
            break
    if len(peers)<3:
        return None
    return dict(title=title,market='港股' if hk else 'A 股',url=url,day=day,pe=pe(stock),count=len(peers),
                median=median(p['pe'] for p in peers.values()),peers=list(peers.values())[:4])


def ratios(symbol):
    """Compare the same listed share with its own completed fiscal year ends, never another currency."""
    url=STOCK+profile_path(symbol)+'/financials/ratios/'
    page=BeautifulSoup(read(url),'lxml')
    market.verify_security(page,symbol)
    table=[[td.get_text(' ',strip=True) for td in tr.select('td,th')] for tr in page.select('tr')]
    if not page.title or len(table)<4 or table[0][:2]!=['Fiscal Year','Current']:
        return None
    dates=[]
    for cell in table[1][1:len(table[0])]:
        match=re.search(r'[A-Z][a-z]{2} \d{1,2}, \d{4}',cell)
        dates.append(datetime.strptime(match[0],DAY_FORMAT).date().isoformat() if match else None)
    if not dates or not dates[0] or not 0<=market.gap(today(),dates[0])<=10:
        return None
    labels={'PB Ratio':'市净率','PE Ratio':'市盈率','Price/FFO Ratio':'市价 / FFO','Price/AFFO Ratio':'市价 / AFFO',
            'Return on Equity (ROE)':'净资产收益率','Return on Assets (ROA)':'总资产收益率',
            'Return on Invested Capital (ROIC)':'投入资本回报率','Net Debt / EBITDA':'净债务 / EBITDA',
            'PS Ratio':'市销率'}
    metrics={}
    for row in table[2:]:
        if not row or row[0] not in labels:
            continue
        name=labels[row[0]]
        percent=row[0].startswith('Return on')
        values={}
        for i,(stamp,value) in enumerate(zip(dates,row[1:])):
            if not stamp or (i and (stamp>=dates[0] or not table[0][i+1].startswith('FY '))):
                continue
            value=value.replace(',','').replace('−','-')
            if re.fullmatch(r'-?\d+(?:\.\d+)?'+('%' if percent else ''),value):
                n=float(value.rstrip('%'))
                if percent or n>0 or row[0]=='Net Debt / EBITDA':
                    values[stamp]=n
        if dates[0] not in values:
            continue
        current=values.pop(dates[0])
        past=sorted(values.items(),reverse=True)[:5]
        metrics[name]=dict(value=current,unit='%' if percent else '倍',history=past,
                           median=median(v for _,v in past) if len(past)>=3 else None)
    return dict(url=url,day=dates[0],metrics=metrics) if metrics else None


def income_summary(symbol,specialty=None):
    """Preserve the disclosed income statement even when no comparable cash-flow series exists."""
    try:
        rows,unit,links=market.stockanalysis(symbol,profile_path(symbol),True,True,income_only=True)
        last=next(x for x in reversed(rows) if x['end']<=today() and 'profit' in x)
    except PROBLEMS:
        rows,unit,links=market.stockanalysis(symbol,profile_path(symbol),True,income_only=True)
        last=next(x for x in reversed(rows) if x['period']=='FY' and x['end']<=today() and 'profit' in x)
    prior=next((x for x in rows if x['period']==last['period'] and 345<=market.gap(last['end'],x['end'])<=385),{})
    period='完整财年' if last['period']=='FY' else last['period']+' 单季'
    return summary(last,prior,unit,period,links[0],specialty)


def mainland_summary(data):
    last=data['reports'][-1]
    prior=next((x for x in data['reports'] if x['period']==last['period'] and 360<=market.gap(last['end'],x['end'])<=370),{})
    period={'FY':'完整财年','Q1':'一季度','Q2':'上半年累计','Q3':'前三季度累计'}[last['period']]
    return summary(last,prior,'CNY',period,data['urls'][0])


def summary(last,prior,unit,period,url,kind=None):
    if kind=='银行' or (not kind and 'interest' in last and any(k in last for k in ('provision','beforeLosses','deposits'))):
        kind='银行'
        fields=[('interest','净利息收入'),('otherIncome','非利息收入'),('fees','手续费净收入'),('beforeLosses','拨备前收入'),
                ('provision','贷款损失拨备'),('creditLoss','信用减值损失'),('otherExpense','非利息费用')]
    elif kind=='保险' or 'premiums' in last:
        kind='保险'
        fields=[('premiums','保费及年金收入'),('benefits','保单给付'),('underwriting','获客及承保成本'),('revenue','营业收入')]
    elif kind=='地产信托' or 'ffo' in last:
        kind='地产信托'
        fields=[('rent','租金收入'),('ffo','运营资金 FFO'),('affo','调整后 AFFO'),('interestExpense','利息费用')]
    elif kind=='金融服务':
        fields=[('revenue','营业收入'),('interest','净利息收入'),('fees','手续费净收入'),('operating','营业利润')]
    else:
        fields=[('revenue','营业收入'),('gross','毛利润'),('operating','营业利润')]
    values=[]
    for key,label in fields+[('profit','净利润')]:
        if key in last:
            growth=100*(last[key]/prior[key]-1) if prior.get(key,0)>0 else None
            values.append(dict(key=key,label=label,value=last[key],yoy=growth))
    notes={'银行':'银行的存贷款会影响现金流，需结合净息差、信贷损失和资本充足率判断。',
           '金融服务':'需区分手续费、利差和投资收益，并核实不同业务所消耗的资本。',
           '保险':'保单给付与保费的比值不能替代综合成本率，还需核实赔付准备金与投资收益。',
           '地产信托':'FFO 是房地产信托的经营指标。还需核对维持物业所需的资本开支和分红覆盖。'}
    return dict(currency=unit,end=last['end'],period=period,url=url,rows=values,specialty=kind,
                note=notes.get(kind,'需结合经营现金流、股数及最新行情核实每股价值。'))


def search_names(key):
    return _search(key,int(datetime.now(HKT).timestamp()//900))


@lru_cache(maxsize=256)
def _search(key,window):
    """Search only securities. A search hit is still checked against the listing when fetching reports."""
    if not re.fullmatch(r"[\u3400-\u9fffA-Z0-9. &'()-]{2,64}",key):
        return []
    if key.isascii():
        params=urlencode(dict(q=key,quotesCount=12,newsCount=0))
        try:
            raw=fetch('https://query1.finance.yahoo.com/v1/finance/search?'+params,seconds=4,limit=200000)
            results=[]
            for row in json.loads(raw)['quotes']:
                ticker=row.get('symbol','')
                if row.get('quoteType')!='EQUITY' or not market.SYMBOL.fullmatch(ticker):
                    continue
                if ticker not in market.companies() and row.get('exchange') in ('PNK','OQX','OQB') and '.' not in ticker:
                    ticker+='.OTC'
                if ticker in market.companies() or market.exchange(ticker):
                    title=row.get('longname') or row.get('shortname') or ticker
                    results.append(dict(symbol=ticker,company=title[:90]))
            return results
        except PROBLEMS:
            return []
    names={}
    try:
        raw=fetch('https://smartbox.gtimg.cn/s3/?'+urlencode(dict(q=key,t='all')),seconds=3,limit=200000)
        text=json.loads(raw.decode().split('=',1)[1].strip().rstrip(';'))
        for row in text.split('^'):
            fields=row.split('~')
            if len(fields)<5 or fields[0]!='us' or fields[-1]!='GP':
                continue
            code,_,venue=fields[1].rpartition('.')
            ticker=code.replace('.','-').upper()
            if venue=='ps' and ticker not in market.companies():
                ticker+='.OTC'
            if ((ticker in market.companies() or market.exchange(ticker)=='otc')
                    and not re.search('ETF|ETN|基金|倍做|反向',fields[2],re.I)):
                names[ticker]=fields[2][:70]
    except PROBLEMS:
        pass
    if not names:
        try:
            params=urlencode(dict(input=key,type=14,count=10))
            doc=json.loads(fetch('https://searchapi.eastmoney.com/api/suggest/get?'+params,seconds=3,limit=200000))
            for row in doc['QuotationCodeTable']['Data'] or []:
                ticker=row['Code'].replace('.','-').upper()
                if row.get('Classify')=='UsStock' and ticker in market.companies():
                    names[ticker]=row['Name'][:70]
        except PROBLEMS:
            pass
    if not names:
        try:
            params=urlencode(dict(type='11,12,13,14,31,41,71,73,81',key=key,name='suggestvalue'))
            raw=fetch('https://suggest3.sinajs.cn/suggest/?'+params,seconds=3,limit=200000)
            text=raw.decode('gb18030','replace').split('"',2)[1]
            for row in text.split(';'):
                fields=row.split(',')
                if len(fields)<5 or fields[1]!='41':
                    continue
                ticker=fields[2].upper()
                if market.SYMBOL.fullmatch(ticker) and ticker in market.companies():
                    title=fields[4].strip()
                    if title and not re.search('ETF|ETN|基金|做多|做空|暗盘',title,re.I):
                        names[ticker]=title[:70]
        except PROBLEMS:
            pass
    return [dict(symbol=t,company=n) for t,n in names.items()]
