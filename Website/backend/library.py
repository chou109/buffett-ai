"""Hybrid full text + semantic retrieval over attributable, date-bounded passages."""
import re
import httpx

from . import db,topics
from .language import query_vector
from .common import today

TERMS={
 '安全边际':'margin safety','护城河':'moat competitive advantage','定价权':'pricing power',
 '内在价值':'intrinsic value','估值':'valuation intrinsic value','盈利':'earnings',
 '股东盈余':'owner earnings','自由现金流':'free cash flow','现金流':'cash flow',
 '能力圈':'circle competence','管理层':'management integrity','回购':'repurchase buyback',
 '资本配置':'capital allocation','资本开支':'capital expenditures','分红':'dividend',
 '复利':'compound interest','通胀':'inflation','债务':'debt leverage','风险':'risk',
 '错误':'mistake','失败':'mistake failure','商誉':'goodwill','成长':'growth',
 '买入':'purchase price','卖出':'sell','品牌':'brand','保险':'insurance float',
 '苹果':'Apple','可口可乐':'Coca-Cola Coke','喜诗':'See Candy','芒格':'Munger',
 '亚马逊':'Amazon','谷歌':'Google','微软':'Microsoft','航空':'airline','白酒':'liquor brands',
 '巴菲特':'Buffett','科技':'technology','银行':'banking','纺织':'textile',
 '比亚迪':'BYD','日本':'Japan','美国运通':'American Express','鞋业':'Dexter Shoe'
}
TERMS.update({'竞争优势':'competitive advantage','腾讯':'Tencent','茅台':'Moutai','英伟达':'Nvidia',
              '特斯拉':'Tesla','好市多':'Costco','日本商社':'Japanese trading companies'})
# An issuer name is a constraint. A neighbouring embedding is not proof that it was mentioned.
ISSUERS={
    '苹果|AAPL|Apple':'Apple','可口可乐|KO|Coca-Cola':'Coca-Cola|Coca Cola|Coke',
    '腾讯|Tencent|0700.HK':'Tencent','茅台|Moutai|600519.SS':'Moutai|Maotai',
    '五粮液|Wuliangye':'Wuliangye','特斯拉|TSLA|Tesla':'Tesla','英伟达|NVDA|Nvidia':'Nvidia',
    '微软|MSFT|Microsoft':'Microsoft','谷歌|Google|GOOGL':'Google|Alphabet',
    '好市多|开市客|Costco':'Costco','亚马逊|AMZN|Amazon':'Amazon',
    '阿里巴巴|Alibaba':'Alibaba','比亚迪|BYD':'BYD','喜诗糖果|喜诗':"See.s Cand(?:y|ies)",
    '美国运通|American Express':'American Express|Amex','麦当劳|MCD':"McDonald.s|McDonald",
    '沃尔玛|Walmart':'Walmart|Wal-Mart','耐克|Nike':'Nike','百事':'Pepsi|PepsiCo'
}


def issuer(q):
    for aliases,pattern in ISSUERS.items():
        for name in aliases.split('|'):
            if (not name.isascii() and name in q) or (name.isascii() and re.search(
                '(?<![A-Za-z0-9])'+re.escape(name)+'(?![A-Za-z0-9])',q,re.I)):
                return pattern
    return ''
FIELDS='id,kind,title,year,available,author,url,location,body'


def stats():
    with db.connect() as conn:
        groups=conn.execute("""SELECT kind, count(*) AS count, count(embedding) AS embedded,
            count(distinct split_part(split_part(url,'#',1),'?',1)) AS documents,
            count(distinct year) AS years,min(year) as first,max(year) as last
            FROM passages GROUP BY kind ORDER BY kind""").fetchall()
        return dict(groups=groups,total=sum(g['count'] for g in groups),vectors=sum(g['embedded'] for g in groups))


def search(q='',kind='',year=0,author='',asof='',limit=8,offset=0,semantic=True):
    q=q.strip()[:260]
    filters=['available<=%s']
    args=[asof or today()]
    for key,val in [('kind',kind),('year',year),('author',author)]:
        if val:
            filters.append(key+'=%s')
            args.append(val)
    name=issuer(q)
    if name:
        filters.append('body ~* %s')
        args.append(r'\m('+name+r')\M')
    translated=' '.join(en for cn,en in TERMS.items() if cn in q)
    terms=' '.join([q,translated,name.replace('|',' ')])
    tokens=list(dict.fromkeys(t.lower() for t in re.findall(r'[a-zA-Z]{2,}|[0-9]{4}',terms)))[:16]
    where=' AND '.join(filters)
    rows={}
    scores={}
    vector=None
    if q and semantic:
        try:
            vector=query_vector(terms)
        except (httpx.HTTPError,KeyError,ValueError):
            pass
    with db.connect() as conn:
        if not q:
            result=conn.execute(f"""SELECT {FIELDS} FROM passages WHERE {where}
                ORDER BY available DESC,kind,year DESC,substring(location from '[0-9]+')::integer,id
                LIMIT %s OFFSET %s""",args+[limit,offset]).fetchall()
            return result
        if tokens:
            query=' | '.join(tokens)
            phrase=TERMS.get(q,' '.join(tokens))
            textrows=conn.execute(f"""WITH t AS (SELECT to_tsquery('english',%s) AS k, phraseto_tsquery('english',%s) AS exact)
                SELECT {FIELDS}, ts_rank_cd(words,t.k,32) + 3*ts_rank_cd(words,t.exact,32) AS rank
                FROM passages,t WHERE {where} AND words @@ t.k
                ORDER BY rank DESC,id LIMIT %s""",[query,phrase]+args+[max(35,limit+offset)]).fetchall()
            for i,row in enumerate(textrows):
                rows[row['id']]=row
                scores[row['id']]=1.25/(15+i)+min(.12,row['rank']*.06)
        if vector:
            found=conn.execute(f"""SELECT {FIELDS},embedding <=> %s::vector AS distance
                FROM passages WHERE {where} AND embedding IS NOT NULL
                ORDER BY distance,id LIMIT %s""",[vector]+args+[max(35,limit+offset)]).fetchall()
            for i,row in enumerate(found):
                if row['distance']>.65:
                    continue
                key=row['id']
                rows[key]=row
                scores[key]=scores.get(key,0)+1/(15+i)
        if not rows:
            rows={r['id']:r for r in conn.execute(f"""SELECT {FIELDS} FROM passages
                WHERE {where} AND (strpos(lower(body),lower(%s))>0 OR strpos(lower(title),lower(%s))>0)
                ORDER BY year DESC,id LIMIT %s""",args+[q,q,limit+offset]).fetchall()}
            return list(rows.values())[offset:offset+limit]
    if not asof or asof==today():
        topics.rerank(q,rows,scores)
    return [rows[k] for k in sorted(rows,key=scores.get,reverse=True)[offset:offset+limit]]


def snippet(row,query=''):
    # Short excerpts link to the original page. Full text is for local retrieval only.
    text=row['body']
    words=text.split()
    keys=[word.lower() for cn,en in TERMS.items() if cn in query for word in en.split()]
    keys+=re.findall('[a-zA-Z]{3,}',query.lower())
    start=0
    if keys:
        index=next((i for i,w in enumerate(words) if w.lower().strip('.,:;()"') in keys),0)
        start=max(0,min(len(words)-22,index-7))
    excerpt=('… ' if start else '')+' '.join(words[start:start+22])+(' …' if len(words)>start+22 else '')
    return {**{k:row[k] for k in FIELDS.split(',') if k!='body'},'excerpt':excerpt,
            'relation':row.get('relation',''),'topic':row.get('topic','')}
