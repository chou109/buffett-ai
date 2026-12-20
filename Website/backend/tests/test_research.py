"""Run against the installed reference corpus. Writes are confined to temporary PG tables."""
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from backend import db,learning,lens,library,market,research,topics
from backend.common import CACHE,today
from backend.app import app
from backend.tests.sandbox import workspace
from backend.valuation import Assumptions,discounted,price_limit


@pytest.fixture(scope='module')
def client():
    with workspace(),TestClient(app) as client:
        yield client


def test_disjoint_training_periods_and_error_guard(client):
    pool=learning.samples()
    active=learning.active()
    state=active['state']
    assert state['seenThrough']<state['cutoff']
    assert min(row['origin'] for row in state['examples'])>=state['cutoff']
    assert all(row['origin']<row['outcome']<=today() for row in pool)
    assert state['candidate']<min(state['previous'],state['baseline'])-.02
    assert not learning.evaluate(pool,state['cutoff'],state['weights'])['accepted']
    with pytest.raises(ValueError):
        learning.evaluate(pool[:30],state['cutoff'])


def test_learning_idempotent_revert_restore(client):
    version=learning.active()['id']
    assert client.post('/api/learning').json()['unchanged']
    assert client.put('/api/learning/0').is_success
    assert not learning.active()['id']
    assert client.put('/api/learning/10000000').status_code==422
    assert client.put('/api/learning/'+str(version)).is_success
    assert learning.active()['id']==version


def test_all_analogy_anchors_have_real_warren_buffett_passages(client):
    with db.connect() as conn:
        for code,(_,_,anchor,*_) in lens.CASES.items():
            ref=lens.reference(code)
            row=conn.execute('''SELECT available FROM passages
                WHERE url=%s AND strpos(body,%s)>0 AND author=%s''',
                (ref['url'],anchor,research.WB)).fetchone()
            assert row and row['available'].isoformat()==ref['available'],code
    for ticker in ('AAPL','KO','MSFT','600519.SS','0700.HK'):
        result=client.get('/api/evidence/'+ticker).json()
        items=result['items']
        assert items[0]['relation']==('直接讨论过这家公司' if ticker in ('AAPL','KO') else '投资方法类比')
        assert all(item['available']<=today() for item in items)
    hist=client.get('/api/evidence/AAPL?asof=2016-04-28').json()['items']
    assert hist and all(s['available']<='2016-04-28' for s in hist)
    assert all(s['year']!=2020 for s in hist)


def test_api_health_privacy_and_validations(client):
    assert client.get('/api/health').json()['ready']
    assert client.post('/api/report',json={'symbol':'AAPL'},headers={'Origin':'https://example.org'}).status_code==403
    assert client.get('/api/home',headers={'Host':'unknown.invalid'}).status_code==400
    for body in ({'symbol':'../private'}, {'symbol':'AAPL','asof':'9000-02-01'},
                 {'symbol':'AAPL','options':{'discount':5,'terminal':4}},
                 {'symbol':'AAPL','options':{'safety':90}}):
        assert client.post('/api/report',json=body).status_code==422
    assert client.get('/api/find?q=0700').json()[0]['symbol']=='0700.HK'
    assert client.get('/api/find?q=600519').json()[0]['symbol']=='600519.SS'
    assert client.get('/api/find?q=比亚迪').json()[0]['symbol']=='002594.SZ'
    assert client.get('/api/find?q=小米集团').json()[0]['symbol']=='1810.HK'
    assert client.get('/api/find?q=宁德时代').json()[0]['symbol']=='300750.SZ'


def test_archived_snapshot_does_not_change_when_model_changes(client):
    body={'symbol':'AAPL','asof':'2016-04-28'}
    saved=client.post('/api/decisions',json=body).json()
    key='/api/decisions/'+str(saved['id'])
    initial=client.get(key).json()
    old=learning.active()['id']
    learning.select_version(0)
    try:
        view=client.get('/api/decisions').json()[0]
        assert view['filed']>body['asof'] and view['actual']>0
        assert view['error']==pytest.approx(100*(view['forecast']-view['actual'])/initial['history'][-1]['revenue'])
        assert client.get(key).json()==initial
    finally:
        learning.select_version(old)
    assert client.post('/api/decisions',json={**body,'version':10}).status_code==409


def test_document_isolation_pdf_roundtrip_and_invalid_input(client):
    pdf=(CACHE/'letters/2007ltr.pdf').read_bytes()
    def post(name,body):
        return client.post('/api/upload?ticker=KO',files={'file':(name,body)})
    doc=post('2007.pdf',pdf).json()
    assert doc['pages']==21 and doc['id']==post('2007.pdf',pdf).json()['id']
    assert len(client.get('/api/context?ticker=KO').json()['documents'])==1
    assert not client.get('/api/context?ticker=AAPL').json()['documents']
    assert not client.get('/api/context?ticker=KO&asof=2016-04-28').json()['documents']
    assert post('wrong.pdf',b'invalid').status_code==422
    assert post('wrong.exe',b'not allowed').status_code==422
    body={'symbol':'KO','document':doc['id'],'question':'只看附件，FlightSafety 是做什么的？'}
    assert client.post('/api/ask',json={**body,'symbol':'AAPL'}).status_code==422
    with patch('backend.language.available',return_value=[]):
        result=client.post('/api/ask',json=body).json()
    assert result['docRefs'] and not result['sources'] and not result['case']
    assert not client.get('/api/context?ticker=KO').json()['history']


def test_report_price_safety_and_reversal_thresholds(client):
    model=learning.active()
    for symbol in ['AAPL','KO','600519.SS','0700.HK','NVDA','MSFT','ADBE','INTC','AMZN','TSLA']:
        r=research.report(symbol,today(),Assumptions(),model)
        call=r['decision']
        assert call['title'] and call['reason'] and call['trigger']
        assert r['lens']['check'] and r['lens']['outlook']
        if not r['fair']:
            assert call['entry'] is None and r['buy'] is None and call['action']=='暂不估值'
            continue
        assert call['entry']==price_limit(min(r['scenarios'][0]['value'],r['buy']))
        assert r['buy']<=r['fair']*.75<r['buy']+.0100001
        assert call['gap']==pytest.approx(100*(1-r['buy']/r['price']))
        assert call['target']==pytest.approx(r['price']/.75)
        pv=discounted(r['cashPerShare'],call['required']/100,r['options']['discount']/100,r['options']['terminal']/100)
        assert pv['value']*(1-r['options']['safety']/100)==pytest.approx(r['price'])
        answer=research.scenario(r,'到底值不值得买？')
        assert call['title'] in answer and call['reason'] in answer
        low=research.report(symbol,today(),Assumptions(price=call['entry']),model)
        assert low['decision']['action']==('暂不买入' if low['warnings'] else '买入候选')
        high=research.report(symbol,today(),Assumptions(price=r['scenarios'][2]['value']*1.01),model)
        assert '高于乐观估值' in high['decision']['title']


def test_valuation_answer_uses_current_parameters_and_dated_letters(client):
    opts={'growth':7.5,'discount':9,'safety':20}
    req={'symbol':'AAPL','options':opts}
    r=client.post('/api/report',json=req).json()
    with patch('backend.language.generate',side_effect=AssertionError('no generated prices')):
        result=client.post('/api/ask',json={**req,'question':'买入价怎么算的？依据哪些历史资料？'}).json()
    assert result['calculation'] and not result['model']
    assert f"{r['buy']:.2f}" in result['case'] and '7.5%' in result['case'] and '20%' in result['case']
    assert [s['year'] for s in result['sources']]==[1986,1992,1992,2020,2021]
    assert all(s['author']==research.WB and s['available']<=today() for s in result['sources'])
    plain=client.post('/api/ask',json={'symbol':'AAPL','question':'苹果328美元，买入价为什么才110美元？'}).json()
    assert plain['calculation']['buy']!=result['calculation']['buy']
    assert '2020、2021 年信' in plain['answer']
    h=client.post('/api/ask',json={'symbol':'AAPL','asof':'2016-04-28','question':'估值具体是怎么算出来的？'}).json()
    assert [s['year'] for s in h['sources']]==[1986,1992,1992]
    assert '回购' not in h['answer']
    blocked=client.post('/api/ask',json={'symbol':'AMZN','question':'你怎么推导买入价？'}).json()
    assert '自由现金流' in blocked['case'] and '买入线' not in blocked['case']


def test_named_retrieval_and_chronological_topics(client):
    model=topics.status()
    assert model['active'] and model['baseline']<model['accuracy'] and model['seenThrough']<model['cutoff']
    assert sum(row['support'] for row in model['perTopic'])==model['tested']
    assert len(model['perTopic'])==7
    assert topics.train()['unchanged']
    named=library.search('苹果 回购',semantic=False)
    assert named and all('apple' in a['body'].lower() for a in named)
    assert not library.search('贵州茅台',semantic=False)
    assert not any(s.get('topic') for s in library.search('护城河',semantic=False,asof='2016-04-28'))
    assert any(s.get('topic')=='竞争优势' for s in library.search('护城河',semantic=False))
    pages=library.search('',kind='partnership',year=1957,limit=10)
    assert pages and all(row['year']==1957 for row in pages)
    with db.connect() as conn:
        legal=conn.execute("SELECT author FROM passages WHERE kind='partnership' AND location='第 180 页'").fetchall()
    assert legal and all(x['author']!=research.WB for x in legal)


def test_cross_listed_issuer_and_missing_shares(client):
    a=client.post('/api/report',json={'symbol':'300750.SZ'}).json()
    h=client.post('/api/report',json={'symbol':'3750.HK'}).json()
    assert a['base']==h['base']=='CNY'
    assert a['currency']=='CNY' and h['currency']=='HKD'
    assert a['current']['shares']==h['current']['shares']
    assert h['cashPerShare']==pytest.approx(a['cashPerShare']*h['fx'])
    with patch.object(market,'today',return_value='2026-12-18'):
        d=market.load('3690.HK')
        d['reports'][-1].pop('shares',None)
        _,current,_,_=market.point(d,'2026-12-18')
        assert not current['shares']
    r=client.post('/api/report',json={'symbol':'3690.HK'}).json()
    if not r['current']['shares']:
        assert r['buy'] is r['cashPerShare'] is None and '股数缺失' in ''.join(r['blockers'])
