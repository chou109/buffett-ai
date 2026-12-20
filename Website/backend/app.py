"""Public research site. Keep the service on loopback behind the HTTPS proxy."""
from contextlib import asynccontextmanager
from datetime import date
import logging
import os
import re
import unicodedata

from fastapi import FastAPI, HTTPException, UploadFile, Request, Query
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn

from . import db, learning, library, language, market, research, lens, topics, discovery, sources
from .common import ROOT,today
from .valuation import Assumptions

logger=logging.getLogger('uvicorn.error')


@asynccontextmanager
async def lifespan(app):
    db.start()
    research.catalog(learning.active())
    yield


def public_host(value):
    host=value.strip().lower()
    if host and not re.fullmatch(r'[a-z0-9-]+(?:\.[a-z0-9-]+)*',host):
        raise RuntimeError('BUFFETT_PUBLIC_HOST 请填写单个域名，不含协议、端口或路径')
    return host


PUBLIC_HOST=public_host(os.getenv('BUFFETT_PUBLIC_HOST',''))
app=FastAPI(title='Buffett AI',lifespan=lifespan,docs_url=None,redoc_url=None)


@app.middleware('http')
async def site_access(request:Request,call_next):
    if request.method not in ('GET','HEAD','OPTIONS'):
        origin=request.headers.get('origin')
        if origin and origin not in ('http://'+request.headers.get('host',''),'https://'+request.headers.get('host','')):
            return JSONResponse({'detail':'请在研究站内发起请求'},status_code=403)
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['X-Frame-Options']='DENY'
    response.headers['Referrer-Policy']='no-referrer'
    if request.url.path.startswith('/api/'):
        response.headers['Cache-Control']='no-store'
    return response


app.add_middleware(TrustedHostMiddleware,allowed_hosts=[PUBLIC_HOST] if PUBLIC_HOST else ['127.0.0.1','localhost','testserver'])


@app.exception_handler(language.DeepSeekError)
async def provider_error(request,exc):
    return JSONResponse({'detail':str(exc)},status_code=503)


@app.exception_handler(ValueError)
async def invalid_value(request,exc):
    return JSONResponse({'detail':str(exc)[:250]},status_code=422)


@app.exception_handler(RequestValidationError)
async def invalid_request(request,exc):
    msg=exc.errors()[0].get('msg','')
    return JSONResponse({'detail':msg.split('Value error, ')[-1] if '折现率' in msg else '请检查输入的代码、日期和参数范围'},status_code=422)


@app.exception_handler(OSError)
async def unavailable(request,exc):
    logger.warning('Source request failed: %s',exc)
    return JSONResponse({'detail':'暂时无法从来源获取数据，请稍后重试。已有的本地记录仍可使用。'},status_code=502)


def symbol(value):
    key=value.strip().upper()
    if not market.SYMBOL.fullmatch(key) or '..' in key:
        raise ValueError('请使用有效的证券代码')
    return key


def checked_day(value):
    day=value or today()
    if not re.fullmatch(r'\d{4}-\d\d-\d\d',day) or day>today() or day<'1950-01-01':
        raise ValueError('请选择有效的历史日期')
    return date.fromisoformat(day).isoformat()


class Input(BaseModel):
    symbol: str=Field(default='',max_length=14)
    asof: str=''
    options: Assumptions=Field(default_factory=Assumptions)


class Archive(Input):
    note: str=Field('',max_length=1600)
    priceDate: str=''
    version:int | None=None


class Question(Input):
    question: str=Field(min_length=1,max_length=1200)
    document: str=Field(default='',max_length=32)
    model: str=Field(default='',max_length=96)


def build(body):
    return research.report(symbol(body.symbol),checked_day(body.asof),body.options,learning.active())


def summary_counts():
    with db.connect() as conn:
        watch=[r['ticker'] for r in conn.execute('SELECT ticker FROM watch ORDER BY created DESC')]
        recent=[r['ticker'] for r in conn.execute('SELECT ticker FROM visits ORDER BY visited DESC LIMIT 24')]
        saved=conn.execute('SELECT count(*) AS count FROM decisions').fetchone()['count']
    return {'watch':watch,'recent':recent,'saved':saved}


@app.get('/api/health')
def health():
    with db.connect() as conn:
        conn.execute('SELECT 1')
    return {'service':'buffett-ai','ready':True}


@app.get('/api/home')
def home():
    m=learning.active()
    models=[n for n in language.available() if 'embed' not in n]
    return {**summary_counts(),'date':today(),'items':research.catalog(m),'library':library.stats(),
        'models':models,'defaultModel':language.default_model(),'version':m['id'],'holdings':len(research.holdings()),
        'universe':len(market.companies()),'cnUniverse':len(market.chinese_names()),'topics':topics.status()}


@app.get('/api/find')
def find(q:str=Query(max_length=96)):
    key=unicodedata.normalize('NFKC',q).strip().upper()
    if not key:
        return []
    key=re.sub(r'^(NASDAQ|NYSE|AMEX|美股)\s*:\s*','',key)
    key=re.sub(r'\.SH$','.SS',key)
    if match:=re.fullmatch(r'(SH|SSE|SZ|SZSE|BJ|北交所|HK|HKEX|港股|沪|深|台股|日股)\s*:?\s*(\d{1,6})',key):
        suffix={'SH':'SS','SSE':'SS','沪':'SS','SZSE':'SZ','深':'SZ','北交所':'BJ','HKEX':'HK',
                '港股':'HK','台股':'TW','日股':'T'}.get(match[1],match[1])
        key=match[2]+'.'+suffix
    if re.fullmatch(r'\d{1,5}\.HK',key):
        key=str(int(key[:-3])).zfill(4)+'.HK'
    regional=market.chinese_names()
    if re.search('[\u4e00-\u9fff]',key):
        def primary(name):
            return re.sub(r'-(?:W|SW|S|B|R|P|WP)$','',name.upper())==key
        matches=[{'symbol':s,'company':name} for s,name in regional.items() if key in name.upper()]
        if not matches:
            market.update_chinese_directory(today())
            matches=[{'symbol':s,'company':name} for s,name in market.chinese_names().items() if key in name.upper()]
        if not any(primary(row['company']) for row in matches):
            matches+=sources.search_names(key)
        return sorted(matches,key=lambda row:(not primary(row['company']),row['symbol'].endswith('.OTC'),len(row['company'])))[:12]
    if re.fullmatch(r'\d{1,6}',key):
        local=str(int(key)).zfill(4)+'.HK' if len(key)<=5 else key+('.SS' if key.startswith('6') else '.BJ' if key.startswith('92') else '.SZ')
        choices={local:regional[local]} if local in regional else {}
        if len(key)==4 or not choices:
            for row in sources.search_names(key):
                code=row['symbol'].split('.')[0]
                if code==key:
                    choices.setdefault(row['symbol'],row['company'])
        return [dict(symbol=s,company=n) for s,n in choices.items()]
    if market.exchange(key):
        return [{'symbol':key,'company':regional.get(key,key)}]
    key=unicodedata.normalize('NFKD',key).encode('ascii','ignore').decode().strip()
    if not key:
        return []
    if len(key)>=3 and key.isascii() and key.replace('.','-') not in market.companies():
        market.update_directory(today())
    if key.replace('.','-') in market.companies():
        key=key.replace('.','-')
    exact=[]
    more=[]
    for ticker,r in tuple(market.companies().items()):
        if ticker==key:
            exact.append({'symbol':ticker,'company':r['Name']})
        elif ticker.startswith(key) or key in r['Name'].upper():
            if len(more)<10:
                more.append({'symbol':ticker,'company':r['Name']})
    international=sources.search_names(key) if not exact else []
    # Preserve the most relevant native listing over unrelated substrings and OTC receipts.
    hits={row['symbol']:row for row in more+international+exact}
    def rank(item):
        ticker=item['symbol']
        name=item['company'].upper()
        return (ticker!=key and ticker!=key+'.OTC',name!=key,not name.startswith(key),
                ticker.endswith('.OTC'),item not in international)
    return sorted(hits.values(),key=rank)[:10]


@app.post('/api/report')
def analyse(body:Input):
    return build(body)


@app.post('/api/research/{ticker}')
def investigate(ticker:str,force:bool=False):
    return discovery.start(symbol(ticker),force)


@app.get('/api/research/{ticker}')
def progress(ticker:str):
    return discovery.status(symbol(ticker))


@app.post('/api/refresh/{ticker}')
def refresh(ticker:str):
    key=symbol(ticker)
    item,_=research.company(key,True)
    if item['pointInTime']:
        learning.learn()
    return {'ok':True}


@app.post('/api/visit/{ticker}')
def visit(ticker:str):
    ticker=symbol(ticker)
    market.load(ticker)
    with db.connect() as conn:
        conn.execute("""INSERT INTO visits(ticker) VALUES (%s)
                ON CONFLICT(ticker) DO UPDATE SET visited=now()""",(ticker,))
    return summary_counts()


@app.put('/api/watch/{ticker}')
def toggle(ticker:str,enabled:bool):
    key=symbol(ticker)
    market.load(key)
    with db.connect() as conn:
        if enabled:
            conn.execute('INSERT INTO watch(ticker) VALUES(%s) ON CONFLICT DO NOTHING',(key,))
        else:
            conn.execute('DELETE FROM watch WHERE ticker=%s',(key,))
    return summary_counts()


@app.get('/api/library')
def archive(q:str=Query('',max_length=260),kind:str='',year:int=0,author:str='',asof:str='',
            limit:int=Query(8,ge=1,le=30),offset:int=Query(0,ge=0,le=15000)):
    day=checked_day(asof)
    rows=library.search(q,kind,year,author,day,limit+1,offset)
    return {'items':[library.snippet(r,q) for r in rows[:limit]],'more':len(rows)>limit}


@app.get('/api/holdings')
def positions():
    return research.holdings()


@app.get('/api/cases')
def cases():
    return lens.comparisons()


@app.get('/api/evidence/{ticker}')
def evidence(ticker:str,asof:str=''):
    day=checked_day(asof)
    r=research.report(symbol(ticker),day,Assumptions(),learning.active())
    rows=research.evidence('',r,day)
    holding=None
    for h in research.holdings():
        if h['filed']<=day:
            holding=next(({**p,'period':h['period'],'filed':h['filed'],'url':h['url']}
                for p in h['positions'] if p['ticker']==r['symbol']),None)
            break
    return {'items':[library.snippet(x,x['focus']) for x in rows],'holding':holding}


@app.post('/api/decisions')
def save_decision(body:Archive):
    r=build(body)
    if body.priceDate and body.priceDate!=r['priceDate'] or body.version is not None and body.version!=r['model']:
        raise HTTPException(409,'行情或模型有更新，请重新检查报告后存档')
    with db.connect() as conn:
        row=conn.execute('''INSERT INTO decisions(ticker,asof,report,note) VALUES (%s,%s,%s,%s) RETURNING id''',
            (r['symbol'],r['asof'],Jsonb(r),body.note.strip())).fetchone()
    return row


@app.get('/api/decisions')
def saved():
    with db.connect() as conn:
        rows=conn.execute('SELECT * FROM decisions ORDER BY id DESC').fetchall()
    return [research.review(row) for row in rows]


@app.get('/api/decisions/{key}')
def snapshot(key:int):
    with db.connect() as conn:
        row=conn.execute('SELECT report FROM decisions WHERE id=%s',(key,)).fetchone()
    if not row:
        raise HTTPException(404,'找不到该报告')
    return row['report']


@app.get('/api/learning')
def learning_log():
    with db.connect() as conn:
        return conn.execute('SELECT id,stamp,state,active FROM models ORDER BY id DESC').fetchall()


@app.post('/api/learning')
def retrain():
    result=learning.learn()
    if topics.status():
        result['topics']=topics.train()
    return result


@app.put('/api/learning/{version}')
def activate(version:int):
    learning.select_version(version)
    return learning_log()


@app.post('/api/ask')
def ask(body:Question):
    if not body.question.strip():
        raise ValueError('请输入研究问题')
    if body.symbol and not body.document and checked_day(body.asof)==today():
        key=symbol(body.symbol)
        if not (market.STORE/(key+'.json')).is_file() and (web:=discovery.saved(key)):
            return research.ask(body.question.strip(),research.limited_report(key,web),'',body.model)
    return research.ask(body.question.strip(),build(body) if body.symbol else None,body.document,body.model)


@app.post('/api/deepseek/check')
def check_deepseek():
    return language.check_deepseek()


@app.get('/api/context')
def context(ticker:str='',asof:str='',document:str=''):
    key=symbol(ticker) if ticker else ''
    day=checked_day(asof)
    with db.connect() as conn:
        docs=conn.execute("""SELECT id,name,ticker,jsonb_array_length(pages) AS pages FROM documents
                  WHERE ticker=%s ORDER BY created DESC""",(key,)).fetchall() if day==today() else []
        history=conn.execute("""SELECT question,result,created FROM chats WHERE ticker=%s AND asof=%s
                     AND coalesce(result->>'document','')=%s ORDER BY id DESC LIMIT 20""",
                     (key,day,document)).fetchall()
    return dict(documents=docs,history=history[::-1])


@app.post('/api/upload')
def upload(file:UploadFile,ticker:str=''):
    key=symbol(ticker) if ticker else ''
    if key:
        market.load(key)
    return research.save_document(key,file.filename or '附件',file.file.read(20*1024*1024+1))


@app.post('/api/read/{key}')
def explain(key:str,model:str=''):
    import httpx
    with db.connect() as conn:
        row=conn.execute('SELECT * FROM passages WHERE id=%s',(key,)).fetchone()
    if not row:
        raise HTTPException(404,'找不到该段落')
    name=model or language.default_model()
    if name not in language.available() or 'embed' in name.lower():
        raise HTTPException(503,'对话模型未就绪，请在研究设置中检查服务。')
    try:
        text=language.generate('这是读书笔记。只据材料，用简体中文简述核心思想，再写一个用于检查公司的具体问题。'
            '不虚构人物、引语或数据。标题索引只能概述话题。两段以内，不超过180字。不要复述指令或整段翻译。',
            row['title']+'\n'+row['body'],380,name)
    except httpx.HTTPError as e:
        raise HTTPException(503,'模型暂时无法完成解读，请稍后再试') from e
    return {'text':text,'model':name}


OUT=ROOT/'frontend/out'
if OUT.exists():
    app.mount('/',StaticFiles(directory=OUT,html=True),name='site')


if __name__=='__main__':
    uvicorn.run(app,host='127.0.0.1',port=3107)
