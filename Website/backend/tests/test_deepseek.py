"""Exercise the server provider against a fake transport, never a real paid account."""
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from backend import language
from backend.app import app
from backend.tests.sandbox import workspace


@pytest.fixture(scope='module')
def site():
    with workspace(),TestClient(app) as client:
        yield client


@pytest.fixture
def provider(monkeypatch):
    monkeypatch.setenv('DEEPSEEK_API_KEY','test-only-secret')
    monkeypatch.setattr(language,'OLLAMA','')
    calls=[]
    def reply(request):
        assert request.url.host=='api.deepseek.com' and request.url.scheme=='https'
        assert request.headers['Authorization']=='Bearer test-only-secret'
        assert 'test-only-secret' not in str(request.url) and b'test-only-secret' not in request.content
        calls.append(request)
        if request.url.path=='/models':
            return httpx.Response(200,json={'data':[{'id':'deepseek-flash'}]})
        assert request.url.path=='/chat/completions'
        message={'content':'请跟踪客户留存与资本开支。[1]','reasoning_content':'private-reasoning'}
        return httpx.Response(200,json={'choices':[{'message':message,'finish_reason':'stop'}]})
    with httpx.Client(transport=httpx.MockTransport(reply)) as client:
        monkeypatch.setattr(language,'client',lambda:client)
        yield calls


def test_configured_and_missing_key(site,provider,monkeypatch):
    home=site.get('/api/home')
    assert home.json()['models']==['deepseek-flash'] and home.json()['defaultModel']=='deepseek-flash'
    assert 'test-only-secret' not in home.text and not provider
    assert site.post('/api/deepseek/check').json()['model']=='deepseek-flash'
    assert len(provider)==1 and provider[0].method=='GET'
    monkeypatch.setenv('DEEPSEEK_API_KEY','  ')
    missing=site.get('/api/home').json()
    assert not missing['models'] and not missing['defaultModel']
    check=site.post('/api/deepseek/check')
    assert check.status_code==503 and '未配置' in check.text and len(provider)==1
    assert site.post('/api/report',json={'symbol':'AAPL'}).json()['fair']


def test_quarter_verification_stays_local_and_model_uses_current_evidence(site,provider):
    body={'symbol':'ADBE','asof':'2026-12-19'}
    reply=site.post('/api/ask',json={**body,'question':'数字媒体净新增 ARR 和经营现金流连续两季同比下降了吗？'}).json()
    assert not provider and reply['verified'] and reply['financialEnd']=='2026-11-27'
    assert '未连续两季下降' in reply['case'] and '未取得可比' in reply['answer']
    reply=site.post('/api/ask',json={**body,'question':'主要的竞争风险是什么？'}).json()
    assert len(provider)==1 and reply['model']=='deepseek-flash'
    prompt=json.loads(json.loads(provider[0].content)['messages'][1]['content'])
    check=prompt['公司分析']['经营核验']
    assert check['近四个单季'][-1]['fcf']==2752
    assert check['经营指标'][0]['values'][-1]==28100
    assert '未取得可比' in check['缺失指标'] and '暂不买入' in check['研究判断']


def test_chat_read_documents_and_calculation(site,provider):
    r=site.post('/api/ask',json={'symbol':'AAPL','question':'苹果的护城河会怎样变化？'})
    assert r.is_success and r.json()['model']=='deepseek-flash'
    assert 'private-reasoning' not in r.text and 'test-only-secret' not in r.text
    body=json.loads(provider[0].content)
    assert body['model']=='deepseek-flash' and not body['stream']
    assert body['thinking']=={'type':'disabled'} and body['max_tokens']==560
    assert [m['role'] for m in body['messages']]==['system','user']
    prompt=json.loads(body['messages'][1]['content'])
    assert prompt['公司分析']['symbol']=='AAPL' and prompt['档案']
    ref=r.json()['sources'][0]['id']
    read=site.post('/api/read/'+ref+'?model=deepseek-flash')
    assert read.json()['model']=='deepseek-flash' and '客户留存' in read.json()['text']
    assert json.loads(provider[1].content)['max_tokens']==380
    sample='主要风险来自成本变化。'+'财报测试内容'*10+'a'*5500+'unused-tail'
    doc=site.post('/api/upload',files={'file':('sample.txt',sample.encode())}).json()
    a=site.post('/api/ask',json={'document':doc['id'],'question':'只看附件，主要风险是什么？'})
    assert a.json()['docRefs'] and '成本变化' in provider[2].content.decode()
    assert b'unused-tail' not in provider[2].content
    why=site.post('/api/ask',json={'symbol':'AAPL','question':'买入线怎么算的？'})
    assert why.json()['calculation'] and not why.json()['model']
    assert not site.post('/api/read/'+ref+'?model=unknown').is_success
    assert len(provider)==3


@pytest.mark.parametrize('status,reason',[(401,'认证'),(402,'余额'),(429,'频繁'),(503,'繁忙')])
def test_failure_is_visible_and_redacted(site,provider,monkeypatch,status,reason):
    def error(request):
        return httpx.Response(status,text='test-only-secret upstream')
    with httpx.Client(transport=httpx.MockTransport(error)) as client:
        monkeypatch.setattr(language,'client',lambda:client)
        check=site.post('/api/deepseek/check')
        assert check.status_code==503 and reason in check.text and 'test-only-secret' not in check.text
        answer=site.post('/api/ask',json={'symbol':'KO','question':'可口可乐的长期前景如何？'})
        assert answer.json()['model']=='' and reason in answer.json()['answer']
        assert 'test-only-secret' not in answer.text and 'upstream' not in answer.text


@pytest.mark.parametrize('response',[{}, {'choices':[]},
    {'choices':[{'message':{'content':'cut short'},'finish_reason':'length'}]},
    {'choices':[{'message':{'content':' '},'finish_reason':'stop'}]}])
def test_incomplete_answers_never_become_reports(response,provider,monkeypatch):
    with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,json=response))) as client:
        monkeypatch.setattr(language,'client',lambda:client)
        with pytest.raises(language.DeepSeekError):
            language.generate('system','question')


def test_public_access_without_browser_prompt(site,provider):
    from backend import app as server
    assert server.public_host(' Research.Example.com ')=='research.example.com'
    with pytest.raises(RuntimeError):
        server.public_host('*')
    for path in ['/api/health','/api/home','/api/context','/api/decisions']:
        response=site.get(path,follow_redirects=False)
        assert response.status_code==200 and 'www-authenticate' not in response.headers
    if server.OUT.is_dir():
        home=site.get('/',follow_redirects=False)
        assert home.status_code==200 and 'www-authenticate' not in home.headers
    assert site.post('/api/deepseek/check').is_success
    assert site.get('/api/health',headers={'Host':'other.example.com'}).status_code==400
    assert site.post('/api/deepseek/check',headers={'Origin':'https://other.example.com'}).status_code==403
    assert len(provider)==1
