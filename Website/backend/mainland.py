"""Mainland consolidated statements and exchange-qualified shares when the global source has no coverage."""
from datetime import date,datetime
import json
import math
import re
from statistics import median
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from . import market,profiles
from .common import HKT,dump,fetch,today

BASE='https://money.finance.sina.com.cn/'
FIELDS={'BIZTOTINCO':'revenue','BIZINCO':'revenue','NETPROFIT':'profit','DEVEEXPE':'rd','BIZCOST':'cost',
        'PERPROFIT':'operating','OPERPROFIT':'operating','TOTASSET':'assets','INVE':'inventory',
        'ACCORECE':'receivables','PARESHARRIGH':'equity','LONGTERMBORR':'debt','SHORTTERMBORR':'debtDue',
        'MANANETR':'ocf','ACQUASSETCASH':'capex','NETINTEINCO':'interest','CLIEDEPO':'deposits',
        'LENDANDLOANCUST':'loans','CREDITIMPLOSSE':'creditLoss','NETPOUNINCO':'fees'}


def identifiers(symbol):
    code,ex=symbol.split('.')
    if not market.exchange(symbol) or symbol not in market.chinese_issuers():
        raise ValueError('未核实发行人')
    return code,{'SS':'sh','SZ':'sz','BJ':'bj'}[ex]+code


def page(url,code):
    soup=BeautifulSoup(fetch(url,seconds=8,limit=2500000).decode('gb18030','replace'),'lxml')
    if not soup.title or '('+code+')' not in soup.title.get_text():
        raise ValueError('页面与证券代码不符')
    return soup


def profile(symbol):
    code,_=identifiers(symbol)
    url=BASE+'corp/go.php/vCI_CorpInfo/stockid/'+code+'.phtml'
    soup=page(url,code)
    t=soup.find(string=re.compile('^主营业务[：:]'))
    if not t or not t.find_parent('tr'):
        return
    description=t.find_parent('tr').find_all('td')[-1].get_text(' ',strip=True)
    result=dict(name=market.chinese_names()[symbol],description=description[:900],url=url)
    dump(profiles.DATA/'profiles'/(symbol+'.json'),result)
    return result


def peers(symbol):
    code,key=identifiers(symbol)
    url='https://finance.sina.com.cn/realstock/company/'+key+'/nc.shtml'
    soup=page(url,code)
    node=re.search(r'\bsw2_\d{6}\b',str(soup))
    if not node:
        return
    link=soup.find('a',href=re.compile('#'+node[0]+'$'))
    title=link.get_text(strip=True) if link else '申万二级行业 '+node[0][4:]
    params=urlencode(dict(page=1,num=80,sort='mktcap',asc=0,node=node[0],symbol='',_s_r_a='init'))
    rows=json.loads(fetch(BASE+'quotes_service/api/json_v2.php/Market_Center.getHQNodeData?'+params,seconds=6,limit=300000))
    samples={}
    for row in rows or []:
        ticker=row['code']
        pb=row.get('pb')
        if (re.fullmatch(r'[036]\d{5}|92\d{4}',ticker) and isinstance(pb,(int,float))
                and math.isfinite(pb) and pb>0 and row['symbol'][2:]==ticker):
            samples[ticker]=dict(symbol=ticker,name=row['name'][:32],pb=pb)
    own=samples.pop(code,{}).get('pb')
    if len(samples)>=3:
        return dict(title=title,market='A 股',url=url,day=today(),pb=own,count=len(samples),node=node[0],
                    median=median(r['pb'] for r in samples.values()),peers=list(samples.values())[:4])


def statements(key):
    rows={}
    urls=[]
    for source in ('lrb','llb','fzb'):
        params=urlencode(dict(paperCode=key,source=source,type=0,page=1,num=24))
        url='https://quotes.sina.cn/cn/api/json_v2.php/CompanyFinanceService.getFinanceReport2022?'+params
        body=json.loads(fetch(url,seconds=10,limit=3000000))
        urls.append(url)
        for stamp,r in body['report_list'].items():
            end=date.fromisoformat(stamp).isoformat()
            published=date.fromisoformat(r['publish_date']).isoformat() if r.get('publish_date') else ''
            if (r['rCurrency']!='CNY' or r['rType']!='合并期末' or r['data_source']!='定期报告'
                    or not end<=published<=today() or stamp[4:] not in ('0331','0630','0930','1231')):
                continue
            period={'0331':'Q1','0630':'Q2','0930':'Q3','1231':'FY'}[stamp[4:]]
            row=rows.setdefault(end,dict(end=end,period=period,form=period,filed=today(),published=published,url=urls[0],tags={}))
            for item in r['data']:
                field=FIELDS.get(item['item_field'])
                if not field or item['item_source']!=source or not re.fullmatch(r'-?\d+(\.\d+)?',str(item['item_value'])):
                    continue
                value=float(item['item_value'])/1e6
                if field not in row and math.isfinite(value):
                    row[field]=abs(value) if field=='capex' else value
                    row['tags'][field]='新浪财经 · '+item['item_title']
    return sorted((r for r in rows.values() if 'revenue' in r and 'profit' in r),key=lambda r:r['end']),urls


def acquire(symbol):
    code,key=identifiers(symbol)
    shares_url=BASE+'corp/go.php/vCI_StockStructure/stockid/'+code+'.phtml'
    shares={}
    dates=[]
    for tr in page(shares_url,code).select('tr'):
        text=tr.get_text(' ',strip=True)
        if text.startswith('·变动日期'):
            dates=re.findall(r'\d{8}',text)
        if text.startswith('·总股本'):
            amounts=re.findall(r'([\d.]+)\s*万股',text)
            if len(amounts)==len(dates):
                shares.update((date.fromisoformat(dt).isoformat(),float(n)/100) for dt,n in zip(dates,amounts))
    reports,urls=statements(key)
    for row in reports:
        when=max((d for d in shares if d<=row['end']),default=None)
        if when and shares[when]>0:
            row['shares']=shares[when]
            row['tags']['shares']='新浪财经 · 期末总股本，最近变动 '+when
    quote=BASE+'quotes_service/api/json_v2.php/CN_MarketData.getKLineData?'+urlencode(dict(symbol=key,scale=240,ma='no',datalen=1200))
    data=json.loads(fetch(quote,seconds=8,limit=500000))
    now=datetime.now(HKT)
    prices=[[r['day'],float(r['close'])] for r in data if float(r['close'])>0 and
            (r['day']<today() or r['day']==today() and now.hour>=16)]
    if not prices or not reports or not any(r['period']=='FY' for r in reports):
        raise ValueError('未取得有效年报或收盘价')
    result=dict(symbol=symbol,company=market.chinese_names()[symbol],base='CNY',currency='CNY',fx=1,fxdate=None,
                urls=urls+[shares_url],priceBasis='新浪财经 · 未复权',quoteUrl=quote,prices=prices,splits={},
                reports=reports,updated=today(),cumulative=True,pointInTime=False)
    _,current,_,_=market.point(result,today())
    if any(current['end']<day<=today() for day in shares):
        result['shareChange']=True
    return result
