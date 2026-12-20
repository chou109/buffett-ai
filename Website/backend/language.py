"""Server-side DeepSeek chat, with optional Ollama chat and embeddings."""
import os
from functools import lru_cache
import httpx

DEEPSEEK = 'deepseek-flash'
OLLAMA = os.getenv('OLLAMA_HOST', '' if os.getenv('BUFFETT_PUBLIC_HOST') else 'http://127.0.0.1:11434').rstrip('/')
if OLLAMA and not OLLAMA.startswith(('http://','https://')):
    OLLAMA = 'http://' + OLLAMA
CHAT = os.getenv('BUFFETT_MODEL', 'qwen3:4b-instruct')
EMBED = 'qwen3-embedding:0.6b'


@lru_cache(maxsize=1)
def client():
    return httpx.Client(trust_env=False)


class DeepSeekError(Exception):
    """Only sanitized, user-facing messages may be returned by this provider."""


def default_model():
    if os.getenv('DEEPSEEK_API_KEY','').strip():
        return DEEPSEEK
    return CHAT if OLLAMA and CHAT!=DEEPSEEK else ''


def deepseek_request(path,payload=None):
    key=os.getenv('DEEPSEEK_API_KEY','').strip()
    if not key:
        raise DeepSeekError('服务器尚未配置 DEEPSEEK_API_KEY。')
    if not key.isascii() or not key.isprintable() or ' ' in key:
        raise DeepSeekError('DeepSeek API Key 格式不正确，请检查服务器配置。')
    try:
        response=client().request('GET' if payload is None else 'POST','https://api.deepseek.com/'+path,
            headers={'Authorization':'Bearer '+key},json=payload,timeout=10 if payload is None else 75)
    except httpx.HTTPError:
        raise DeepSeekError('暂时无法连接 DeepSeek，请检查服务器网络或稍后重试。') from None
    if not response.is_success:
        messages={401:'认证失败，请检查服务器上的 API Key。',403:'访问受限，请检查账号权限。',
                  402:'账户余额不足。',429:'请求过于频繁，请稍后再试。',503:'服务繁忙，请稍后再试。'}
        raise DeepSeekError('DeepSeek '+messages.get(response.status_code,'请求失败，请稍后再试。'))
    try:
        data=response.json()
    except ValueError:
        data=None
    if not isinstance(data,dict):
        raise DeepSeekError('DeepSeek 返回格式异常，请稍后重试。')
    return data


def check_deepseek():
    models=deepseek_request('models').get('data')
    if not isinstance(models,list) or not any(isinstance(m,dict) and m.get('id')==DEEPSEEK for m in models):
        raise DeepSeekError('DeepSeek 账号未返回 deepseek-flash 模型，请检查模型权限。')
    return {'model':DEEPSEEK}


def available():
    if default_model()==DEEPSEEK:
        return [DEEPSEEK]
    if not OLLAMA:
        return []
    try:
        response = client().get(OLLAMA+'/api/tags',timeout=2)
        return [model['name'] for model in response.raise_for_status().json()['models']
                if not model.get('remote_host') and not model['name'].endswith('cloud') and model['name']!=DEEPSEEK]
    except (httpx.HTTPError, ValueError, KeyError):
        return []


def post(api, payload, timeout=120):
    response = client().post(OLLAMA+'/api/'+api,json=payload,timeout=timeout)
    return response.raise_for_status().json()


def embed(batch):
    return post('embed',{'model':EMBED,'input':batch,'options':{'num_ctx':1024},
                         'keep_alive':'10m'})['embeddings']


@lru_cache(maxsize=128)
def query_vector(question):
    if not OLLAMA:
        return None
    return str(embed(['Instruct: Retrieve Warren Buffett investment passages relevant to this question.\nQuery: '+question])[0])


def generate(system, message, tokens=600,model=None):
    name=model or default_model()
    messages=[{'role':'system','content':system},{'role':'user','content':message}]
    if name==DEEPSEEK:
        data=deepseek_request('chat/completions',{'model':DEEPSEEK,'stream':False,'messages':messages,
            'max_tokens':tokens,'thinking':{'type':'disabled'},'temperature':0.15})
        try:
            choice=data['choices'][0]
            text=choice['message']['content']
        except (KeyError,IndexError,TypeError):
            raise DeepSeekError('DeepSeek 返回格式异常，请稍后重试。') from None
        if choice.get('finish_reason')!='stop' or not isinstance(text,str) or not text.strip():
            raise DeepSeekError('DeepSeek 未返回完整回答，请缩短问题后重试。')
        return text.strip()
    data=post('chat',{'model':name,'stream':False,'think':False,'messages':messages,
        'options':{'temperature':0.15,'num_predict':tokens, 'num_ctx':6144},'keep_alive':'5m'},180)
    return data['message']['content'].strip()
