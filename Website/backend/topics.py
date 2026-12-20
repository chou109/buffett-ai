"""Learn seven investment themes from archived, attributed Buffett texts only."""
import hashlib
import json
from functools import lru_cache
from threading import Lock
import re

import numpy as np
from . import db
from .common import DATA,dump,today

PATH=DATA/'private'/'archive-topics.json'
LOCK=Lock()
TOPICS=[
    ('竞争优势','护城河|品牌|定价|竞争优势|壁垒|特许经营',r'moats?|pricing power|competitive (?:advantage|position)|(?:consumer )?brands?|franchises?'),
    ('估值方法','估值|现金流|股东盈余|内在价值|安全边际|折现',r'intrinsic (?:business )?value|owner earnings|margin of safety|cash flows?|discount(?:ed| rate)|present value'),
    ('股东回报','股东回报|股利|分红|回购|派息|股息',r'repurchas\w*|buy[ -]?backs?|buy(?:ing)? (?:it|them|our stock|their stock|stock|in shares) back|dividends?'),
    ('收购决策','收购|并购|商誉|合并',r'acquisitions?|acquir(?:e|ed|ing)|mergers?|goodwill|takeover'),
    ('管理层','管理层|诚信|激励|薪酬|经理人|高管',r'managers?|management|incentives?|executive compensation|integrity'),
    ('财务风险','杠杆|债务|破产|偿债|借款|负债|融资',r'debts?|leverag\w*|borrow(?:ing|ed|s)?|insolvency|bankrupt\w+'),
    ('保险经营','保险|浮存金|承保|再保',r'underwrit\w*|float|reinsurance|insurance|premiums?')
]
RULES=[re.compile(r'\b(?:'+pattern+r')\b',re.I) for _,__,pattern in TOPICS]
CONDITION="author='沃伦·巴菲特' AND kind IN ('letter','meeting') AND embedding IS NOT NULL"


@lru_cache(maxsize=1)
def read_version(stamp):
    return json.loads(PATH.read_bytes())


def installed():
    return read_version(PATH.stat().st_mtime_ns) if PATH.exists() else {}


def status():
    return installed().get('summary')


def rerank(q,rows,scores):
    """Small positive boost only for candidates already returned by the hybrid retriever."""
    matching=[i for i,(_,pattern,_) in enumerate(TOPICS) if re.search(pattern,q) or RULES[i].search(q)]
    if len(matching)!=1:
        return
    model=installed()
    if not model or not model['summary']['active']:
        return
    target=matching[0]
    for key,row in rows.items():
        predicted=model['labels'].get(key)
        if predicted==target:
            row['topic']=TOPICS[target][0]
            scores[key]+=.012


def evaluate(truth,predicted):
    correct=predicted==truth
    support=np.bincount(truth,minlength=len(TOPICS))
    recalls=np.bincount(truth[correct],minlength=len(TOPICS))/support
    return {'accuracy':float(correct.mean()*100),'balanced':float(recalls.mean()*100),
            'perTopic':[{'title':t[0],'support':int(n),'recall':float(acc*100)}
                     for t,n,acc in zip(TOPICS,support,recalls)]}


def train():
    with LOCK:
        return fit()


def fit():
    with db.connect() as conn:
        cutoff=f'{int(today()[:4])-10}-01-01'
        digest=conn.execute(f"""SELECT md5(string_agg(id||available::text,'' ORDER BY id)) d
            FROM passages WHERE {CONDITION}""").fetchone()['d']
        signature=hashlib.sha256(str(('topic-ridge-1',TOPICS,digest,cutoff)).encode()).hexdigest()
        existing=installed()
        if existing.get('signature')==signature:
            return {**existing['summary'],'unchanged':True}
        ids,features,train_ids,test_ids,years,targets=[],[],[],[],[],[]
        seen=set()
        with conn.cursor(name='source_topics') as cur:
            cur.execute(f"""SELECT id,available,body,embedding::text as x FROM passages
                         WHERE {CONDITION} ORDER BY available,id""")
            for row in cur:
                index=len(ids)
                ids.append(row['id'])
                features.append(np.fromstring(row['x'][1:-1],sep=','))
                # Deterministic weak labels. No manual labels or LLM answers enter the target.
                groups=[i for i,rx in enumerate(RULES) if rx.search(row['body'])]
                norm=''.join(row['body'].lower().split())
                targets.append(groups[0] if len(groups)==1 else -1)
                years.append(str(row['available']))
                if norm in seen or len(groups)!=1:
                    continue
                seen.add(norm)
                (train_ids if years[-1]<cutoff else test_ids).append(index)
    x=np.asarray(features)
    y=np.asarray(targets)
    if any(min(np.bincount(y[idx],minlength=len(TOPICS)))<5 for idx in (train_ids,test_ids)):
        raise ValueError('各主题需要足够的独立档案样本，暂不更新分类器。')
    mean=x[train_ids].mean(axis=0)
    centered=x-mean
    design=centered[train_ids]
    classes=np.eye(len(TOPICS))[y[train_ids]]
    sums=design.T@classes
    centroids=sums/np.maximum(np.linalg.norm(sums,axis=0),1e-12)
    baseline=evaluate(y[test_ids],(centered[test_ids]@centroids).argmax(axis=1))
    weights=np.linalg.solve(design.T@design+np.eye(design.shape[1]),sums)
    raw=centered@weights
    candidate=evaluate(y[test_ids],raw[test_ids].argmax(axis=1))
    better=all(candidate[k]>baseline[k] for k in ('accuracy','balanced'))
    last=existing.get('summary',{})
    promoted=better
    if last.get('active') and last['seenThrough']<cutoff:
        incumbent=(x-np.array(existing['mean']))@np.array(existing['weights'])
        prior=evaluate(y[test_ids],incumbent[test_ids].argmax(axis=1))
        if prior['balanced']>=candidate['balanced'] or prior['accuracy']>=candidate['accuracy']:
            raw,candidate,weights,mean=incumbent,prior,np.array(existing['weights']),np.array(existing['mean'])
            promoted=False
    active=all(candidate[k]>baseline[k] for k in ('accuracy','balanced'))
    summary={'active':active,'trained':len(train_ids) if promoted else last.get('trained',len(train_ids)),
             'tested':len(test_ids),'cutoff':cutoff,'version':last.get('version',0)+int(promoted),
             'seenThrough':max(years[i] for i in train_ids) if promoted else last.get('seenThrough',cutoff),
             'through':max(years[i] for i in test_ids),'baseline':baseline['accuracy'],**candidate}
    labels={key:int(i) for key,i,v in zip(ids,raw.argmax(axis=1),raw.max(axis=1)) if v>.18}
    dump(PATH,dict(summary=summary,signature=signature,mean=mean.tolist(),weights=weights.tolist(),labels=labels))
    return {**summary,'unchanged':False}


if __name__=='__main__':
    db.start()
    print(train())
