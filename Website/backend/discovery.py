"""On-demand refresh for the active company. Home, saved decisions and replays never schedule network calls."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
import logging
import re
import threading
import time
import unicodedata

from . import guidance,insight,mainland,market,profiles,sources
from .common import DATA,HKT,dump,today

ROOT=DATA/'research'
POOL=ThreadPoolExecutor(3,thread_name_prefix='research')
LOCK=threading.Lock()
ACTIVE={}
log=logging.getLogger('uvicorn.error')


def saved(ticker):
    path=ROOT/(ticker+'.json')
    if not path.is_file():
        return None
    web=json.loads(path.read_bytes())
    if web.get('ratios'):
        web['relative']=insight.relative(web)
        web.pop('ratios')
    if not web.get('financial') or web.get('specialty'):
        web['assessment']=insight.limited(web)
    return web


def status(ticker):
    with LOCK:
        phase=ACTIVE.get(ticker)
    return dict(phase=phase,available=(market.STORE/(ticker+'.json')).is_file(),result=None if phase else saved(ticker))


def start(ticker,force=False):
    if re.fullmatch('[A-Z][A-Z-]{0,8}',ticker) and ticker not in market.companies():
        market.update_directory(today())
    if (not market.SYMBOL.fullmatch(ticker) or '..' in ticker or
        (ticker not in market.companies() and not market.exchange(ticker))):
        raise ValueError('请先选择能确认交易所和代码的上市公司')
    with LOCK:
        old=saved(ticker)
        ttl=30 if force else 900 if old and old['retry'] else 6*3600
        fresh=old and old['day']==today() and 0<=time.time()-old['stamp']<ttl
        if ticker not in ACTIVE and not fresh:
            if len(ACTIVE)>=12:
                raise ValueError('正在核对多家公司的资料，请稍后重试')
            ACTIVE[ticker]='核对上市公司与披露日期'
            POOL.submit(_run,ticker,force)
    return status(ticker)


def _run(ticker,force=False):
    def update(phase):
        with LOCK:
            ACTIVE[ticker]=phase
    try:
        try:
            result=collect(ticker,update)
        except Exception:
            log.exception('Research refresh failed for %s',ticker)
            result=dict(financial=False,documents=[],guidance=[],facts=[],industry=None,retry=True,
                        gaps=['本次联网核对中断，未能确认最新披露。'])
        old=saved(ticker)
        if old:
            if not result['documents'] and old['documents']:
                result.update(documents=old['documents'],guidance=old['guidance'],facts=old['facts'],
                              priorDocuments=old.get('priorDocuments',old['checked']))
                result['gaps'].append('原文链接沿用 '+result['priorDocuments']+' 的记录，未确认仍是最新版本。')
            if not result['industry'] and old['industry']:
                result['industry']=old['industry']
                result['gaps'].append('行业数据仅保留 '+old['industry']['checked']+' 的历史样本。')
                result['priorIndustry']=True
            if not result.get('local') and old.get('local'):
                result['local']={**old['local'],'cached':True}
                result['gaps'].append('本地同行沿用 '+old['local']['day']+' 的旧行情，仅供回顾。')
        result.update(stamp=time.time(),day=today(),checked=datetime.now(HKT).strftime('%Y-%m-%d %H:%M'))
        dump(ROOT/(ticker+'.json'),result)
        if result.get('annual') and (force or not old or result['annual']!=old.get('annual')):
            from . import learning
            try:
                learning.learn()
            except ValueError:
                log.warning('Insufficient verified learning samples after refresh of %s',ticker)
    finally:
        with LOCK:
            ACTIVE.pop(ticker,None)


def industry(issuer):
    try:
        if issuer.endswith('.BJ'):
            mainland.profile(issuer)
            return None
        profile=profiles.gather_profile(issuer,True)
        return sources.peer_data(profile,issuer)
    except sources.PROBLEMS:
        if issuer.endswith(('.SS','.SZ')) and not profiles.describe(issuer,issuer)['profile']:
            try:
                mainland.profile(issuer)
            except sources.PROBLEMS:
                pass
        return None


def regional_peers(ticker):
    if not ticker.endswith('.BJ'):
        try:
            if local:=sources.local_peers(ticker):
                return local
        except sources.PROBLEMS:
            if ticker.endswith('.HK'):
                raise
    if not ticker.endswith('.HK'):
        return mainland.peers(ticker)


def documents(issuer):
    notices=None
    docs=[]
    try:
        if issuer.endswith(('.SS','.SZ','.BJ')):
            docs=sources.cn_reports(issuer)
        elif issuer.endswith('.HK'):
            docs=sources.hk_reports(issuer)
        elif issuer in market.companies():
            cik=market.supplement(issuer).get('successor',{}).get('cik') or market.companies()[issuer]['CIK'].zfill(10)
            docs,notices=sources.sec_reports(issuer,cik)
    except sources.PROBLEMS:
        pass
    if not any(d['kind'] in ('filing','release') for d in docs):
        try:
            docs+=sources.public_filings(issuer)
        except sources.PROBLEMS:
            pass
    return sorted(docs,key=lambda d:d['filed'],reverse=True),notices


def related_disclosures(issuer,profile):
    """Resolve an issuer's other listing for documents only. Never substitute its price or share count."""
    if not profile.get('name') or profile['name']==issuer:
        return [],None
    def normalized(s):
        return ''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if c.isalnum())
    code=issuer.split('.')[0]
    candidates=[code] if code!=issuer and code in market.companies() else []
    if issuer.endswith('.OTC') or not candidates:
        hits=sources.search_names(profile['name'].upper())
        candidates.extend(h['symbol'] for h in hits if normalized(h['company']).startswith(normalized(profile['name'])))
    for candidate in list(dict.fromkeys(t for t in candidates if t!=issuer and not t.endswith('.OTC')))[:3]:
        try:
            other=profiles.gather_profile(candidate,persist=False)
        except sources.PROBLEMS:
            continue
        same_id=profile.get('isin') and profile['isin']==other.get('isin')
        same_issuer=(profile.get('website') and profile['website']==other.get('website') and
                     normalized(profile['name'])==normalized(other.get('name','')))
        if not (same_id or same_issuer):
            continue
        extra,_=documents(candidate)
        if any(t['kind'] in ('release','filing') for t in extra):
            for item in extra:
                item['via']=candidate
                item['title']=candidate+' · '+item['title']
            return extra,dict(symbol=candidate,url=other['url'],matched='ISIN' if same_id else '公司名称及官网')
    return [],None


def disclosures(issuer,docs,alternate=None):
    """Prefer the issuer's document. Use only recent, identified management remarks as fallback."""
    items=[]
    facts=[]
    latest=max((d['filed'] for d in docs if d['kind'] in ('filing','release')),default='')
    read_count=0
    failed=False
    for doc in docs:
        if market.gap(today(),doc['filed'])>200 or latest and market.gap(latest,doc['filed'])>45:
            continue
        if read_count>=2:
            break
        try:
            if 'index' in doc:
                read_count+=1
                lines,facts=sources.sec_attachment(doc)
            elif doc['kind']=='release' and doc['url'].lower().endswith(('.htm','.html')):
                read_count+=1
                lines,facts=guidance.release_html(sources.read(doc['url']))
            elif doc['url'].lower().endswith('.pdf') and doc['kind']!='operating':
                read_count+=1
                lines=guidance.pdf_guidance(sources.read(doc['url']),doc)
            else:
                continue
            items.extend({**x,'url':doc['url'],'filed':doc['filed'],'source':doc['title']} for x in lines)
        except sources.PROBLEMS:
            failed=True
            continue
    if not any(x['numeric'] for x in items) and not issuer.endswith(('.SZ','.SS','.BJ')):
        try:
            target=alternate['symbol'] if alternate else issuer
            call=sources.latest_call(target)
            if call and (not latest or market.gap(latest,call['filed'])<=35):
                if alternate:
                    call.update(via=target,title=target+' · '+call['title'])
                docs.append(call)
                lines=guidance.call_html(sources.read(call['url']),call,target)
                items.extend({**x,'url':call['url'],'filed':call['filed'],'source':call['title']} for x in lines)
        except sources.PROBLEMS:
            failed=True
    for item in items:
        text=item['excerpt']
        if re.search(r'\b(?:HK|CA?|AU|NZ|NT|S)\$',text) or (market.exchange(issuer) and
                not re.search(r'\bU\.?S\.? (?:dollars?|currency)|US\$|\bUSD\b',text,re.I)):
            for key in ('estimate','epsRange','salesRange'):
                item.pop(key,None)
    return guidance.select(items),facts,failed


def financials(ticker,notices):
    path=market.STORE/(ticker+'.json')
    old=market.load(ticker) if path.exists() else None
    try:
        data=market.acquire(ticker,True,persist=False,notices=notices)
    except sources.PROBLEMS:
        regional=ticker.endswith(('.SZ','.SS'))
        if (not regional and ticker not in market.companies()) or (old and old['pointInTime']):
            return False
        try:
            data=mainland.acquire(ticker) if regional else market.acquire(ticker,True,persist=False,secondary=True)
        except sources.PROBLEMS:
            return False
    # A network error or truncated response must not silently replace a more recent filing.
    if old:
        if old['reports'][-1]['end']>data['reports'][-1]['end'] or old['prices'][-1][0]>data['prices'][-1][0]:
            return False
        if not data['pointInTime'] and not data.get('cumulative') and not data.get('quarterRows') and old.get('quarterRows'):
            data['quarterRows']=old['quarterRows']
    dump(path,data)
    return True


def collect(ticker,update=lambda _:None):
    issuer=market.ISSUER_QUOTE.get(ticker,ticker)
    alternate=None
    local=None
    local_failure=False
    multiples=None
    with ThreadPoolExecutor(4) as pool:
        peers=pool.submit(industry,issuer)
        regional=pool.submit(regional_peers,ticker) if ticker.endswith(('.HK','.SS','.SZ','.BJ')) else None
        ratios=pool.submit(sources.ratios,ticker) if not ticker.endswith('.BJ') else None
        docs,notices=documents(issuer)
        update('读取财务报表、行业样本和管理层指引')
        numbers=pool.submit(financials,ticker,notices)
        if not any(row['kind'] in ('release','filing') and market.gap(today(),row['filed'])<=210 for row in docs):
            peers.result()
            linked,alternate=related_disclosures(issuer,profiles.describe(issuer,issuer)['profile'])
            docs=sorted(docs+linked,key=lambda row:row['filed'],reverse=True)
        guidance_items,facts,failed=disclosures(issuer,docs,alternate)
        update('核对报告期间、行情和可比口径')
        financial=numbers.result()
        sector=peers.result()
        if ratios:
            try:
                multiples=ratios.result()
            except sources.PROBLEMS:
                pass
        if regional:
            try:
                local=regional.result()
            except sources.PROBLEMS:
                local_failure=True
    gaps=[]
    overview=None
    info=profiles.describe(issuer,ticker)
    available=(market.STORE/(ticker+'.json')).is_file()
    data=market.load(ticker) if available else {}
    specialty=profiles.specialty(info['profile'],data)
    if not financial and available:
        gaps.append('无法更新完整财务数据和行情，已有报告沿用上次成功读取的数值。')
    if not available or specialty:
        try:
            if data.get('cumulative'):
                overview=sources.mainland_summary(data)
            elif not ticker.endswith('.BJ'):
                overview=sources.income_summary(issuer,specialty)
        except sources.PROBLEMS:
            if not available:
                gaps.append('未取得可核实币种与期间的利润表，无法计算估值。')
        if overview:
            specialty=specialty or overview.get('specialty')
    if not available:
        gaps.append('本次未能同步核实每股估值需要的完整报表、股数与行情。')
    reports=[doc for doc in docs if doc['kind'] in ('filing','release')]
    if not reports:
        gaps.append('未核实最新定期报告或业绩公告的原文日期。')
    elif all('stockanalysis.com' in doc['url'] for doc in reports):
        gaps.append('披露日期来自第三方文件索引，尚未核对交易所原件。')
    elif market.gap(today(),max(doc['filed'] for doc in reports))>210:
        gaps.append('最近找到的业绩材料已超过 210 天，未能核实最新披露。')
    if not sector and not local:
        gaps.append('没有取得可核实的行业样本，不做行业排名。')
    elif local_failure:
        gaps.append('本次未能读取本地同行行情，无法更新同一市场的市盈率比较。')
    elif regional and not local:
        gaps.append('本地同业未取得至少三家同日、滚动市盈率为正的可比样本。')
    if failed:
        gaps.append('部分公告或业绩会材料未能读取，指引可能不完整。')
    if not any(x['numeric'] for x in guidance_items):
        gaps.append('本次查阅的材料中未提取到可核实的量化指引，未用分析师一致预期代替。')
    name=market.chinese_names().get(ticker) or info['name']
    annual=[r['filed'] for r in data.get('reports',[]) if r['form'] in ('10-K','20-F') and r['period']=='FY']
    return dict(name=name,financial=financial,documents=docs,guidance=guidance_items,facts=facts,industry=sector,local=local,overview=overview,
                specialty=specialty,ratios=multiples,alternate=alternate,profile=info['profile'] if not available else None,
                annual=max(annual) if financial and data['pointInTime'] and len(annual)>=5 else None,
                retry=(not financial and not overview) or not reports or not (sector or local) or failed,gaps=gaps)
