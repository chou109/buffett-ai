"""A small, reproducible, point-in-time model. Learns growth, not trading recommendations."""
import hashlib
import json
from statistics import mean

import numpy as np
from psycopg.types.json import Jsonb

from . import db,market
from .market import gap, load, today


def clamp(x,low,high):
    return max(low,min(high,x))


def features(years):
    if len(years)<4:
        return None
    seq=years[-4:]
    if (any(y.get('revenue',0)<=0 for y in seq) or 'ocf' not in seq[-1] or
            not 1020<gap(seq[-1]['end'],seq[0]['end'])<1170):
        return None
    last=seq[-1]
    growth=[b['revenue']/a['revenue']-1 for a,b in zip(seq,seq[1:])]
    return [clamp((last['revenue']/seq[0]['revenue'])**(1/3)-1,-.25,.5),
            clamp(growth[-1],-.5,.75),min(.5,float(np.std(growth))),
            clamp(last['profit']/last['revenue'],-.4,.5),
            clamp(last['ocf']/last['revenue'],-.4,.7)]


def predict(x,weights):
    if x is None:
        return None
    rate=sum(v*w for v,w in zip([1]+x,weights)) if weights else x[0]
    return clamp(rate,-.15,.25)


def samples():
    pool=[]
    issuers=set()
    for path in sorted(market.STORE.glob('*.json')):
        symbol=path.stem
        if not market.SYMBOL.fullmatch(symbol):
            continue
        data=load(symbol)
        # Only filing-time facts are eligible. A second share class is not another company.
        if not data['pointInTime'] or data.get('secondary'):
            continue
        issuer=data['urls'][0]
        if issuer in issuers:
            continue
        issuers.add(issuer)
        # First annual release per fiscal period. Comparative values in later filings never enter.
        reports={}
        for row in data['reports']:
            if row['period']=='FY' and row['filed']<=today() and row['form'] in ('10-K','20-F') and row.get('acc'):
                reports.setdefault(row['end'],row)
        years=list(reports.values())
        for i in range(3,len(years)-1):
            r=years[i]
            target=years[i+1]
            x=features(years[:i+1])
            if x is None or not 335<gap(target['end'],r['end'])<395 or target['filed']<=r['filed']:
                continue
            if any(a['filed']>r['filed'] for a in years[:i]):
                continue
            pool.append(dict(ticker=symbol,origin=r['filed'],end=r['end'],outcome=target['filed'],
                x=x,y=target['revenue']/r['revenue']-1,source=r['url'],target=target['url']))
    return sorted(pool,key=lambda r:r['outcome'])


def fit(train):
    x=np.array([[1]+r['x'] for r in train])
    y=np.clip([r['y'] for r in train],-.3,.5)
    penalty=np.diag([0,.25,.25,.25,.25,.25])
    return np.linalg.solve(x.T@x+penalty,x.T@y).tolist()


def error(rows,weights):
    return mean(abs(predict(r['x'],weights)-r['y']) for r in rows)*100


def evaluate(pool,cutoff,current=None):
    train=[r for r in pool if r['outcome']<cutoff]
    test=[r for r in pool if r['origin']>=cutoff]
    if len(train)<40 or len(test)<15:
        raise ValueError('可验证的历史样本不足，维持原有规则')
    weights=fit(train)
    baseline=error(test,None)
    previous=error(test,current)
    candidate=error(test,weights)
    accepted=candidate<min(baseline,previous)-0.02
    items=[{**r,'base':predict(r['x'],None),'learned':predict(r['x'],weights),
            'error':abs(predict(r['x'],weights)-r['y'])} for r in test]
    return dict(cutoff=cutoff,trained=len(train),tested=len(test),
        seenThrough=max(r['outcome'] for r in train),testThrough=max(r['outcome'] for r in test),
        weights=weights,baseline=baseline,candidate=candidate,previous=previous,accepted=accepted,
        examples=sorted(items,key=lambda x:-x['error']),companies=len({r['ticker'] for r in train}))


def active():
    with db.connect() as conn:
        model=conn.execute('SELECT id,state FROM models WHERE active').fetchone()
    return model or {'id':0,'state':{'weights':None}}


def learn():
    pool=samples()
    cutoff=f'{int(today()[:4])-3}-01-01'
    signature=hashlib.sha256(json.dumps(['ridge-1',cutoff,pool],sort_keys=True).encode()).hexdigest()
    with db.connect() as conn:
        conn.execute('SELECT pg_advisory_xact_lock(210531)')
        old=conn.execute('SELECT id,state,active FROM models WHERE signature=%s',(signature,)).fetchone()
        if old:
            return {**old,'unchanged':True}
        current=conn.execute('SELECT state FROM models WHERE active').fetchone()
        evaluation=evaluate(pool,cutoff,current['state']['weights'] if current else None)
        if evaluation['accepted']:
            conn.execute('UPDATE models SET active=false WHERE active')
        row=conn.execute("""INSERT INTO models(signature,state,active) VALUES (%s,%s,%s)
                     RETURNING id,state,active""",(signature,Jsonb(evaluation),evaluation['accepted'])).fetchone()
        return {**row,'unchanged':False}


def select_version(version):
    with db.connect() as conn:
        conn.execute('SELECT pg_advisory_xact_lock(210531)')
        row=conn.execute('SELECT state FROM models WHERE id=%s',(version,)).fetchone()
        if version and (not row or not row['state']['accepted']):
            raise ValueError('只允许启用通过验证的版本')
        conn.execute('UPDATE models SET active=false WHERE active')
        if version:
            conn.execute('UPDATE models SET active=true WHERE id=%s',(version,))


if __name__=='__main__':
    db.start()
    result=learn()
    print({k:v for k,v in result['state'].items() if k not in ['weights','examples']})
