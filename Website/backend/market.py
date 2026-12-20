"""Normalise SEC companyfacts by accession, preserving filing-time information."""
import csv
from datetime import date, datetime, timezone, timedelta
from functools import lru_cache
import json
import math
import re

from .common import CACHE, DATA, HKT, dump, fetch, today

STORE=DATA/'companies'
# These two secondary quote pages have no accounts of their own. Map only the same
# CNINFO issuer and consolidated ordinary shares. The share price remains market-specific.
ISSUER_QUOTE={'002594.SZ':'1211.HK','3750.HK':'300750.SZ'}
SYMBOL=re.compile(r'[A-Z0-9][A-Z0-9.-]{0,13}')
VENUES={'HK':'hkg','SS':'sha','SZ':'she','BJ':'bse','T':'tyo','TW':'tpe','TWO':'tpex','KS':'krx','KQ':'kosdaq',
        'DE':'etr','AS':'ams','PA':'epa','AX':'asx','TO':'tsx','SI':'sgx','NS':'nse','L':'lon',
        'SW':'swx','F':'fra','MI':'bit','MC':'bme','ST':'sto','OL':'osl','HE':'hel','CO':'cph','BR':'ebr',
        'VI':'vie','LS':'eli','IR':'ise','WA':'wse','SA':'bvmf','MX':'bmv','JK':'idx','BK':'bkk','KL':'klse',
        'NZ':'nze','V':'tsxv','BO':'bom','SR':'tadawul','JO':'jse','IS':'ist','TA':'tlv','OTC':'otc'}


def exchange(symbol):
    code,_,suffix=symbol.partition('.')
    pattern={'HK':r'\d{4}|[1-9]\d{4}','SS':r'6\d{5}','SZ':r'[03]\d{5}','BJ':r'92\d{4}','T':r'\d{3}[0-9A-Z]',
             'TW':r'\d{4}','TWO':r'\d{4}','KS':r'\d{6}','KQ':r'\d{6}','SR':r'\d{4}','KL':r'\d{4}',
             'OTC':r'[A-Z]{2,6}','BO':r'[A-Z0-9-]{1,10}'}.get(suffix,r'[A-Z0-9][A-Z0-9-]{0,10}')
    return VENUES.get(suffix) if re.fullmatch(pattern,code) else None


def verify_security(page,symbol):
    """Reject provider redirects to a different stock or a different listing of the same stock."""
    title=page.title.get_text(' ',strip=True) if page.title else ''
    codes=re.findall(r'\((?:([A-Z]+):)?([A-Z0-9.-]+)\)',title)
    if not codes:
        return
    venue,code=codes[-1]
    expected=exchange(symbol) or ''
    if (venue.lower()!=expected and not (expected=='otc' and not venue)) or code.replace('.','-')!=symbol.split('.')[0]:
        raise ValueError('页面交易所或证券代码与查询不符')


FIELDS={
 'revenue': ['RevenueFromContractWithCustomerExcludingAssessedTax','Revenues','SalesRevenueNet',
             'RevenueFromContractWithCustomerIncludingAssessedTax','SalesRevenueGoodsNet'],
 'profit':['NetIncomeLoss','ProfitLoss','NetIncomeLossAvailableToCommonStockholdersBasic'],
 'operating':['OperatingIncomeLoss'],
 'ocf':['NetCashProvidedByUsedInOperatingActivities','NetCashProvidedByUsedInOperatingActivitiesContinuingOperations'],
 'capex':['PaymentsToAcquirePropertyPlantAndEquipment','PaymentsToAcquireProductiveAssets',
          'PaymentsForAdditionsToPropertyPlantAndEquipment','PaymentsToAcquirePropertyPlantAndEquipmentAndIntangibleAssets'],
 'shares':['WeightedAverageNumberOfDilutedSharesOutstanding','WeightedAverageNumberOfSharesOutstandingBasic',
           'CommonStockSharesOutstanding','EntityCommonStockSharesOutstanding'],
 'cash':['CashAndCashEquivalentsAtCarryingValue','CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents'],
 'debt':['LongTermDebtNoncurrent','LongTermDebtAndCapitalLeaseObligationsNoncurrent',
         'LongTermDebtAndCapitalLeaseObligations','LongTermDebt'],
 'assets':['Assets'],
 'equity':['StockholdersEquity','StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest'],
 'buyback':['PaymentsForRepurchaseOfCommonStock'],
 'dividend':['PaymentsOfDividends','PaymentsOfDividendsCommonStock'],
 'sbc':['ShareBasedCompensation'],
 'gross':['GrossProfit'],
 'rd':['ResearchAndDevelopmentExpense'],
 'receivables':['AccountsReceivableNetCurrent'],
 'inventory':['InventoryNet'],
 'debtDue':['LongTermDebtCurrent'],
}
FLOW={'revenue','profit','operating','ocf','capex','buyback','dividend','sbc','gross','rd'}
ESSENTIAL=('revenue','profit','ocf','capex','shares')
PRICE_URL='https://query1.finance.yahoo.com/v8/finance/chart/{}?interval=1d&range=20y&events=splits'


def gap(a,b):
    return (date.fromisoformat(a)-date.fromisoformat(b)).days


@lru_cache
def companies():
    with (CACHE/'tickers.csv').open(encoding='utf-8-sig') as f:
        records={r['Ticker'].replace('.','-'):r for r in csv.DictReader(f) if r['Ticker']}
    extra=CACHE/'new-tickers.json'
    if extra.is_file():
        records.update(json.loads(extra.read_bytes())['items'])
    return records


@lru_cache(maxsize=1)
def update_directory(day):
    """Supplement the shipped index with listed companies missing from it, at most once a day."""
    path=CACHE/'new-tickers.json'
    prior=json.loads(path.read_bytes()) if path.is_file() else {}
    if prior.get('day')==day:
        return
    try:
        data=json.loads(fetch('https://www.sec.gov/files/company_tickers_exchange.json',seconds=7,limit=4000000))
        if data['fields']!=['cik','name','ticker','exchange']:
            return
        items=prior.get('items',{})
        index=companies()
        for cik,name,symbol,venue in data['data']:
            key=(symbol or '').replace('.','-')
            if venue and SYMBOL.fullmatch(key) and key not in index and str(cik).isdecimal():
                items[key]=dict(Ticker=key,CIK=str(cik).zfill(10),Name=name,Exchange=venue)
        dump(path,dict(day=day,items=items))
        index.update(items)
    except (OSError,ValueError,KeyError,TypeError):
        pass


@lru_cache
def chinese_issuers():
    names={}
    for key in ['szse_stock','hke_stock']:
        path=CACHE/'cninfo'/f'{key}.json'
        if not path.exists():
            continue
        for row in json.loads(path.read_bytes())['stockList']:
            code=row['code']
            if row['category']=='A股' and re.fullmatch(r'[036]\d{5}|92\d{4}',code):
                symbol=code+('.SS' if code.startswith('6') else '.BJ' if code.startswith('92') else '.SZ')
            elif row['category']=='港股' and re.fullmatch('[0-9]{5}',code):
                symbol=str(int(code)).zfill(4)+'.HK'
            else:
                continue
            names[symbol]=row
    return names


@lru_cache
def chinese_names():
    return {ticker:row['zwjc'].strip() for ticker,row in chinese_issuers().items()}


@lru_cache(maxsize=1)
def update_chinese_directory(day):
    """Refresh both symbol/name and the identifier required for an issuer's filings."""
    for key,category in [('szse_stock','A股'),('hke_stock','港股')]:
        path=CACHE/'cninfo'/f'{key}.json'
        if path.exists() and datetime.fromtimestamp(path.stat().st_mtime,HKT).date().isoformat()==day:
            continue
        try:
            doc=json.loads(fetch('https://www.cninfo.com.cn/new/data/'+key+'.json',seconds=5,limit=3000000))
            rows=doc['stockList']
            if len(rows)<1000 or any(not all(isinstance(t.get(k),str) for k in ('code','category','orgId','zwjc')) for t in rows):
                continue
            if sum(t['category']==category for t in rows)>1000:
                dump(path,doc)
                chinese_issuers.cache_clear()
                chinese_names.cache_clear()
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            continue


def price_data(symbol, refresh=False):
    symbol=symbol.removesuffix('.OTC')
    j=json.loads(fetch(PRICE_URL.format(symbol),'price/'+symbol+'.json',refresh=refresh))
    if not j['chart']['result']:
        raise ValueError('没有找到对应的交易行情')
    series=j['chart']['result'][0]
    if series['meta'].get('symbol',symbol).upper()!=symbol:
        raise ValueError('证券代码与行情来源不匹配')
    zone=timezone(timedelta(seconds=series['meta']['gmtoffset']))
    def day(stamp):
        return datetime.fromtimestamp(stamp,zone).date().isoformat()
    regular=series['meta'].get('currentTradingPeriod',{}).get('regular',{})
    now=datetime.now(timezone.utc).timestamp()
    prices=[[day(t),round(p,5)] for t,p in zip(series['timestamp'],series['indicators']['quote'][0]['close'])
            if p is not None and math.isfinite(p) and p>0
            and not (regular and now<regular['end'] and t>=regular['start'] and not symbol.endswith('=X'))]
    splits={day(s['date']):s['numerator']/s['denominator'] for s in series.get('events',{}).get('splits',{}).values()}
    if not prices:
        raise ValueError('行情缺失')
    currency=series['meta']['currency']
    if symbol.endswith('.L') and currency=='GBp':
        prices=[[day,round(value/100,7)] for day,value in prices]
        currency='GBP'
    return {'prices':prices,'splits':splits,'currency':currency,
            'quoteUrl':'https://finance.yahoo.com/quote/'+symbol+'/history/'}


def filings(doc):
    source={**doc['facts'].get('dei',{}),**doc['facts'].get('us-gaap',{})}
    outstanding={x['accn']:x['val'] for x in source.get('EntityCommonStockSharesOutstanding',{}).get('units',{}).get('shares',[]) if x['val']>0}
    candidates={}
    for field,keys in FIELDS.items():
        for rank,key in enumerate(keys):
            unit='shares' if field=='shares' else 'USD'
            for item in source.get(key,{}).get('units',{}).get(unit,[]):
                form=item.get('form','').split('/')[0]
                if form not in ('10-K','10-Q','20-F') or item.get('fp') not in ('FY','Q1','Q2','Q3'):
                    continue
                end=item['end']
                if not 0<=gap(item['filed'],end)<=225:
                    continue
                if item.get('start'):
                    duration=gap(end,item['start'])+1
                    target={'FY':365,'Q1':91,'Q2':182,'Q3':273}[item['fp']]
                    if abs(duration-target)>25:
                        continue
                elif field in FLOW:
                    continue
                value=item['val']
                label=key
                if field=='shares':
                    base=outstanding.get(item['accn'])
                    if base and 0.8<value*1e6/base<1.25:
                        value*=1e6
                        label+=' · 股数单位按同表流通股校核为百万股'
                    elif base and not 0.1<value/base<10:
                        continue
                    elif value<10000:
                        continue
                scale=value/1e6
                if field=='shares' and scale<=0:
                    continue
                entry=candidates.setdefault(item['accn'],dict(form=item['form'],filed=item['filed'],
                    period=item['fp'],acc=item['accn'],values={}))
                # A 10-Q can repeat the prior year-end balance before the current value.
                # Rank tags within the same date, not across different accounting periods.
                key_at_date=(field,end)
                if key_at_date not in entry['values'] or rank<entry['values'][key_at_date][0]:
                    entry['values'][key_at_date]=(rank,scale,label)
    results=[]
    for entry in candidates.values():
        values=entry.pop('values')
        periods=[dt for f,dt in values if f=='ocf' and ('revenue',dt) in values and ('profit',dt) in values]
        if not periods:
            continue
        end=max(periods)
        entry['end']=end
        entry['tags']={}
        for (field,dt),(_,val,key) in values.items():
            if dt==end:
                entry[field]=abs(val) if field=='capex' else val
                entry['tags'][field]=key
        if 'shares' not in entry:
            cover=[(dt,v) for (field,dt),v in values.items() if field=='shares' and dt>=end
                   and v[2]=='EntityCommonStockSharesOutstanding']
            if cover:
                _,(_,amount,tag)=max(cover)
                entry['shares']=amount
                entry['tags']['shares']=tag
        entry['url']=f'https://www.sec.gov/Archives/edgar/data/{int(doc["cik"])}/{entry["acc"].replace("-","")}/{entry["acc"]}-index.html'
        if 'revenue' in entry and 'profit' in entry:
            results.append(entry)
    return sorted(results,key=lambda r:(r['end'],r['filed']))


def earnings_notices(symbol,cik,refresh):
    url=f'https://data.sec.gov/submissions/CIK{cik}.json'
    doc=json.loads(fetch(url,f'submissions/{symbol}.json',refresh=refresh,seconds=8))
    if int(doc['cik'])!=int(cik):
        raise ValueError('公告公司标识不匹配')
    recent=doc['filings']['recent']
    results=[]
    for i,form in enumerate(recent['form']):
        if form not in ('10-K','10-Q','20-F') and not (form.startswith('8-K') and '2.02' in recent['items'][i].split(',')):
            continue
        acc=recent['accessionNumber'][i]
        results.append(dict(form=form,filed=recent['filingDate'][i],acc=acc,
            url=f'https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace("-","")}/{acc}-index.html'))
    return dict(checked=today(),items=results[:32])


def stockanalysis(ticker, prefix, refresh, quarterly=False, *, income_only=False):
    from bs4 import BeautifulSoup
    # These tables are current snapshots. They have no historical availability dates.
    grouped={}
    units=set()
    urls=[]
    suffix='?p=quarterly' if quarterly else ''
    parts=['income-statement'] if income_only else ['income-statement','cash-flow-statement']
    if not quarterly and not income_only:
        parts.append('balance-sheet')
    for part in parts:
        url='https://stockanalysis.com/'+prefix+'/financials/'+part+'/'+suffix
        urls.append(url)
        series='-quarter' if quarterly else ''
        body=fetch(url,f'global/{ticker}-{part}{series}.html',refresh=refresh)
        soup=BeautifulSoup(body,'lxml')
        verify_security(soup,ticker)
        match=re.search(r'in millions\s+([A-Z]{3})\b',soup.get_text(' ',strip=True),re.I)
        if not match:
            raise ValueError('无法确认披露币种与报表单位')
        units.add(match[1].upper())
        fields={'Revenue':'revenue','Total Revenue':'revenue','Net Income':'profit','Operating Income':'operating','Operating Cash Flow':'ocf',
            'Capital Expenditures':'capex','Shares Outstanding (Diluted)':'shares','Long-Term Debt':'debt',
            'Diluted Shares Outstanding':'shares','Inventory':'inventory','Accounts Receivable':'receivables',
            'Current Portion of Long-Term Debt':'debtDue','Total Non-Interest Expense':'otherExpense',
            'Premiums & Annuity Revenue':'premiums','Policy Benefits':'benefits',
            'Policy Acquisition & Underwriting Costs':'underwriting','Rental Revenue':'rent',
            'Funds From Operations (FFO)':'ffo','Adjusted Funds From Operations (AFFO)':'affo','Interest Expense':'interestExpense',
            'Cash & Equivalents':'cash','Total Assets':'assets',"Shareholders' Equity":'equity',
            'Repurchase of Common Stock':'buyback','Dividends Paid':'dividend',
            'Stock-Based Compensation':'sbc','Gross Profit':'gross','Research & Development':'rd',
            'Net Interest Income':'interest','Provision for Loan Losses':'provision',
            'Revenues Before Loan Losses':'beforeLosses','Total Non-Interest Income':'otherIncome'}
        table=[[td.get_text(' ',strip=True) for td in tr.select('td,th')] for tr in soup.select('tr')]
        if len(table)<5 or table[0][0]!=('Fiscal Quarter' if quarterly else 'Fiscal Year'):
            raise ValueError('暂时无法解析该市场的财报')
        keys=[]
        for col,dt in zip(table[0][1:],table[1][1:]):
            m=re.search(r'[A-Za-z]{3} \d{1,2}, \d{4}',dt)
            if not m:
                raise ValueError('无法确认财报日期')
            end=datetime.strptime(m[0],'%b %d, %Y').date().isoformat()
            period=col.split()[0] if quarterly else 'TTM' if col=='TTM' else 'FY'
            if quarterly and period not in ('Q1','Q2','Q3','Q4'):
                raise ValueError('季度口径不明确')
            keys.append((period,end))
            grouped.setdefault((period,end),dict(period=period,end=end,form=period,filed=today(),url=urls[0],tags={}))
        for row in table[2:]:
            if not row or row[0] not in fields:
                continue
            for key,text in zip(keys,row[1:]):
                value=text.replace(',','').replace('−','-')
                if not re.fullmatch(r'-?\d+(\.\d+)?',value):
                    continue
                field=fields[row[0]]
                grouped[key][field]=abs(float(value)) if field in ('capex','dividend','buyback') else float(value)
                grouped[key]['tags'][field]=row[0]
    if len(units)!=1:
        raise ValueError('三张报表使用不同币种，暂停估值')
    return sorted(grouped.values(),key=lambda r:r['end']),units.pop(),urls


def snapshot_quarters(issuer,prefix,base,refresh):
    rows,unit,links=stockanalysis(issuer,prefix,refresh,True)
    if unit!=base:
        raise ValueError('季度报表币种无法与年度核对')
    for row in rows:
        row.pop('tags')
        row['cashUrl']=links[1]
    return rows[-8:]


def acquire(symbol, refresh=False, *, persist=True, notices=None, secondary=False):
    if not SYMBOL.fullmatch(symbol):
        raise ValueError('股票代码格式有误')
    row=companies().get(symbol)
    international=exchange(symbol)
    if not row and not international:
        raise ValueError('尚未找到该股票，请使用美股代码、600519.SS、0700.HK 或 7203.T 等代码')
    if international=='bse':
        from .mainland import acquire as acquire_cn
        result=acquire_cn(symbol)
        if persist:
            dump(STORE/(symbol+'.json'),result)
        return result
    if international or secondary:
        issuer=ISSUER_QUOTE.get(symbol,symbol)
        from .profiles import profile_path
        prefix=profile_path(issuer)
        reports,base,urls=stockanalysis(issuer,prefix,refresh)
        name=symbol
        sic=None
    else:
        # A one-for-one holding company reorganisation can change the filing CIK.
        successor=supplement(symbol).get('successor')
        cik=successor['prior'] if successor else row['CIK'].zfill(10)
        address=f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json'
        doc=json.loads(fetch(address,'sec/'+symbol+'.json',refresh=refresh))
        if int(doc['cik'])!=int(cik):
            raise ValueError('公司标识不匹配')
        reports=filings(doc)
        name=doc['entityName']
        base='USD'
        urls=[address]
        if successor:
            cik=successor['cik']
            address=f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json'
            doc=json.loads(fetch(address,f'sec/{symbol}-{cik}.json',refresh=refresh))
            if int(doc['cik'])!=int(cik):
                raise ValueError('后续申报主体不匹配')
            reports=[r for r in reports if r['filed']<successor['from']]+filings(doc)
            urls.append(address)
        sic=None
        if not reports:
            raise ValueError('未找到满足年报口径的 SEC 数据。可导入文字版财报研读，暂不提供自动报价。')
        # Some multi-class issuers report shares only by class, outside entity-level XBRL.
        if any(r['period']=='FY' and r['form']=='10-K' and not r.get('shares') for r in reports[-16:]):
            try:
                rows,unit,extra=stockanalysis(symbol,'stocks/'+symbol.lower(),refresh,income_only=True)
            except (OSError,ValueError,IndexError,KeyError):
                rows,unit,extra=[],None,[]
            by_end={r['end']:r for r in rows if unit==base and r['period']=='FY' and r.get('shares',0)>0}
            for r in reports:
                match=by_end.get(r['end'])
                if (not r.get('shares') and r['form']=='10-K' and match and
                        abs(match.get('revenue',0)-r['revenue'])<=max(1,abs(r['revenue'])*.005)):
                    r['shares']=match['shares']
                    r['tags']['shares']='Stock Analysis · '+match['tags']['shares']
                    r['shareDate']=today()
            if any('shareDate' in r for r in reports):
                urls+=extra[:1]
    marketdata=price_data(symbol,refresh)
    quote=marketdata['currency']
    fx=1
    fxdate=None
    if base!=quote:
        if not re.fullmatch('[A-Z]{3}',base) or not re.fullmatch('[A-Z]{3}',quote):
            raise ValueError('币种不明确，暂停估值')
        foreign=price_data(base+quote+'=X',refresh)
        fxdate,fx=foreign['prices'][-1]
        urls.append(foreign['quoteUrl'])
    result=dict(symbol=symbol,company=name,base=base,fx=fx,fxdate=fxdate,urls=urls,
        pointInTime=not (international or secondary), reports=reports,updated=today(),sic=sic,**marketdata)
    if international or secondary:
        try:
            result['quarterRows']=snapshot_quarters(issuer,prefix,base,refresh)
        except (OSError,ValueError):
            result['quarterRows']=[]
        if secondary:
            result['secondary']=True
    else:
        try:
            result['notices']=notices or earnings_notices(symbol,cik,True)
        except (OSError,ValueError,KeyError,IndexError):
            result['noticeFailure']=today()
    if symbol in ISSUER_QUOTE:
        result['issuerQuote']=issuer
    if not any(r['period']=='FY' and all(f in r for f in ESSENTIAL) for r in reports):
        raise ValueError('缺少关键的盈利、股数或资本开支披露，无法可靠估值')
    point(result,today())
    if persist:
        dump(STORE/(symbol+'.json'),result)
    return result


def load(symbol):
    if not SYMBOL.fullmatch(symbol):
        raise ValueError('股票代码格式有误')
    path=STORE/(symbol+'.json')
    if not path.is_file():
        raise ValueError('尚未下载该公司资料')
    return json.loads(path.read_bytes())


def split_factor(data, after, through='9999-12-31'):
    return math.prod(v for dt,v in data['splits'].items() if after<dt<=through)


@lru_cache
def supplement(symbol):
    path=DATA/'disclosures'/(symbol+'.json')
    return json.loads(path.read_bytes()) if path.is_file() else {}


def visible_reports(data,asof):
    if not data['pointInTime'] and asof<today():
        raise ValueError('该来源不提供当时版本的财报，无法进行历史回测')
    extra=supplement(data['symbol'])
    selected={}
    for r in extra.get('successor',{}).get('reports',[])+data['reports']:
        if r['filed']<=asof:
            row=r.copy()
            fields=extra.get('fields',{}).get(r.get('acc'),{})
            if fields:
                row['tags']=r['tags'].copy()
                for key,value in fields.items():
                    if key not in row:
                        row[key]=value
                        row['tags'][key]=FIELDS[key][0]
            key=(r['period'],r['end'])
            if key not in selected or selected[key]['filed']<=r['filed']:
                selected[key]=row
    # Use the annual release only until the same period's 10-K is available.
    release=extra.get('release')
    if release and release['filed']<=asof and ('FY',release['end']) not in selected:
        nine=selected.get(('Q3',release['nineMonths']))
        if nine and all(k in nine for k in ('ocf','capex')):
            row=dict(form='8-K',period='FY',preliminary=True,**release['annual'])
            row.update({k:release[k] for k in ('end','filed','url','acc')})
            row['tags']={k:'8-K · Exhibit 99.1 · '+v for k,v in release['labels'].items()}
            for k,v in release['quarterCash'].items():
                if k in nine:
                    row[k]=nine[k]+v
                    row['tags'][k]=f'10-Q 前三季 {nine[k]:g} + 8-K 第四季 {v:g}（百万）'
            selected[('FY',row['end'])]=row
    return sorted(selected.values(),key=lambda r:r['end'])


def point(data,asof,rows=None):
    rows=visible_reports(data,asof) if rows is None else rows
    years=[r for r in rows if r['period']=='FY']
    if not years:
        raise ValueError('截至该日期没有已披露年报')
    last=years[-1]
    source=[last]
    recent=last.copy()
    if rows[-1]['end']>last['end']:
        interim=rows[-1]
        prev=next((r for r in reversed(rows) if r['period']==interim['period'] and abs(gap(interim['end'],r['end'])-365)<=15),None)
        if interim['period']=='TTM':
            recent=interim.copy()
            source=[interim]
        elif prev and all(all(k in r for k in ('revenue','ocf','capex','profit')) for r in (last,prev,interim)):
            recent=dict(interim,period='TTM')
            for f in FLOW:
                if all(f in r for r in (last,prev,interim)):
                    recent[f]=last[f]+interim[f]-prev[f]
                else:
                    recent.pop(f,None)
            source=[last,interim,prev]
    if last.get('preliminary') and last in source:
        source.append(next(r for r in rows if r['end']==supplement(data['symbol'])['release']['nineMonths']))
    if data['pointInTime']:
        for row in years+[recent]:
            if row.get('shareDate','')>asof:
                row.pop('shares',None)
            elif row.get('shares'):
                row['shares']*=split_factor(data,row['filed'],asof)
    for row in years+[recent]:
        if 'ocf' in row and 'capex' in row:
            row['fcf']=row['ocf']-row['capex']
    if not all(k in recent for k in ('revenue','profit','ocf','capex')) or recent['revenue']<=0:
        raise ValueError('当前口径缺少收入、盈利或资本开支，暂停估值')
    if not recent.get('shares') or recent['shares']<=0:
        recent['shares']=None
    adj=split_factor(data,asof)
    prices=[[dt,round(p*adj,4)] for dt,p in data['prices'] if dt<=asof]
    # Extend an older installation without replacing a newer quote.
    for dt,p in supplement(data['symbol']).get('closes',[]):
        if data['prices'][-1][0]<dt<=asof:
            prices.append([dt,p])
    if not prices:
        raise ValueError('截至该日期未找到有效收盘价')
    return years,recent,prices,source
