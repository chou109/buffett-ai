"""Extract the sources for local search. Preserve page, date, author and video chapter."""
import argparse
import hashlib
import json
import logging
import re
from collections import Counter
from datetime import date,datetime

from bs4 import BeautifulSoup
from pypdf import PdfReader
from backend import db
from backend.common import CACHE, dump
from backend.language import embed
from scripts.collect import EARLY, LETTERS

logging.getLogger('pypdf').setLevel(logging.ERROR)
WB='沃伦·巴菲特'
CM='查理·芒格'

# Page starts checked against the dated headers of the 181-page Tilson compilation.
# The first four labels refer to the year reviewed. The last pages are later wind-up notices.
PARTNERS={
    1:'1958-12-31',4:'1959-02-11',7:'1960-02-20',9:'1961-01-30',14:'1961-07-22',
    17:'1962-01-24',26:'1962-07-06',30:'1962-11-01',32:'1962-12-24',34:'1963-01-18',
    44:'1963-07-10',51:'1963-11-06',53:'1963-12-26',55:'1964-01-18',67:'1964-07-08',
    71:'1964-11-04',74:'1965-01-18',87:'1965-07-09',91:'1965-11-01',93:'1966-01-20',
    103:'1966-07-12',108:'1966-11-01',111:'1966-12-23',113:'1967-01-25',121:'1967-07-12',
    124:'1967-10-09',128:'1967-11-01',130:'1967-12-22',132:'1968-01-24',137:'1968-07-11',
    140:'1968-11-01',143:'1969-01-22',149:'1969-05-29',152:'1969-10-09',157:'1969-12-05',
    161:'1969-12-26',165:'1970-02-18',169:'1970-02-25',177:'1971-01-22',179:'1971-08-11',
    181:'1973-08-28'
}


def chunks(raw):
    text=re.sub(r'[\x00-\x1f\s]+',' ',raw.replace('\u00ad','')).strip()
    while text:
        boundary=1550
        if len(text)>boundary:
            i=max(text.rfind('. ',650,boundary), text.rfind('? ',650,boundary))
            boundary=i+1 if i>0 else max(1450,text.rfind(' ',0,boundary))
        item,text=text[:boundary].strip(),text[boundary:].strip()
        if len(re.findall(r'[a-zA-Z\u4e00-\u9fff]',item))>55:
            yield item


def record(kind, title, year, available, author, url, location, raw):
    for text in chunks(raw):
        identity='合伙人信件汇编' if kind=='partnership' else author
        key=hashlib.sha256((url+location+identity+text).encode()).hexdigest()[:32]
        yield key,kind,title,year,available,author,url,location,text


def letters():
    for path in sorted((CACHE/'letters').glob('*')):
        if path.name=='index.html' or (path.suffix=='.html' and path.stat().st_size<14000):
            continue
        extracted=CACHE/'text'/(path.stem+'.json')
        if extracted.exists():
            pages=json.loads(extracted.read_bytes())
        elif path.suffix=='.pdf':
            pages=[p.extract_text() for p in PdfReader(path).pages]
            dump(extracted,pages)
        else:
            pages=[BeautifulSoup(path.read_text(encoding='cp1252', errors='replace'),'lxml').get_text(' ',strip=True)]
            dump(extracted,pages)
        if path.name=='partnership.pdf':
            if len(pages)!=181 or 'Daniel J. Monen' not in pages[179]:
                raise ValueError('合伙人信件合辑版次有变，先确认页码和日期')
            for n,body in enumerate(pages,1):
                start=max(page for page in PARTNERS if page<=n)
                day=PARTNERS[start]
                year=int(day[:4])-int(n<14)
                title=f'{year} 年致合伙人信' if n<14 else day+' · 致合伙人信'
                speaker=WB if start not in (1,30,53) else '合伙人信件汇编'
                if n>=177:
                    title=day+' · 合伙企业清算后续'
                if n==180:
                    title,speaker,day='清算法律附件 · 未注明日期','Daniel J. Monen Jr.','2021-02-28'
                yield from record('partnership',title,year,day,speaker,EARLY+f'#page={n}',f'第 {n} 页',body)
            continue
        year=int(re.search(r'\d{4}',path.name).group())
        for n,body in enumerate(pages,1):
            speaker=CM if year==2014 and n>=38 else WB
            url=LETTERS+path.name
            loc='HTML 正文'
            if path.suffix=='.pdf':
                url+=f'#page={n}'
                loc=f'第 {n} 页'
            # Use a conservative cutoff when the exact release timestamp isn't established.
            yield from record('letter',f'{year} 年致股东信',year,f'{year+1}-06-30',speaker,url,loc,body)


def meetings():
    for path in sorted((CACHE/'meetings').glob('*.json')):
        item=json.loads(path.read_bytes())
        url=item['url']
        day='-'.join(url.split('/')[4:7])
        year=int(path.stem[:4])
        # The CNBC URL may point to a later upload. The video page gives the event date.
        page=path.with_suffix('.html')
        if page.is_file():
            stamp=re.search(r'(?:\(|- )((?:April|May|June) \d\d?, '+str(year)+r')(?:\)|</title>)',
                            page.read_text(encoding='utf8'))
            if stamp:
                day=datetime.strptime(stamp[1],'%B %d, %Y').date().isoformat()
        if date.fromisoformat(day).year!=year:
            raise ValueError('会议日期需核对 '+path.name)
        for ch in item['chapters']:
            current=None
            excerpt=[]
            start=ch['in']
            for line in ch.get('transcript',[]):
                raw=(line.get('script') or line.get('title') or '').strip()
                tag=re.match(r'^([A-Z][A-Z .\-\u2019\']{2,45}):\s*', raw)
                if tag:
                    speaker={'WARREN BUFFETT':WB,'WARREN E. BUFFETT':WB,'CHARLIE MUNGER':CM}.get(tag[1])
                    if speaker!=current:
                        if current and excerpt:
                            yield from session(year,day,ch,current,url,start,excerpt)
                        current,excerpt,start=speaker,[],line['in']
                    raw=raw[tag.end():]
                if current and raw:
                    excerpt.append(raw)
            if current and excerpt:
                yield from session(year,day,ch,current,url,start,excerpt)


def session(year,day,ch,speaker,url,start,fragments):
    seconds=int(start)
    yield from record('meeting',ch['title'],year,day,speaker,url+f'?start={seconds}',
        f'第 {ch["chapter"]} 章 · {seconds//3600}:{seconds//60%60:02}:{seconds%60:02}',' '.join(fragments))


def ingest(source):
    sql="""INSERT INTO passages(id,kind,title,year,available,author,url,location,body)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET
           title=excluded.title,year=excluded.year,available=excluded.available,author=excluded.author,
           embedding=CASE WHEN passages.title<>excluded.title THEN NULL ELSE passages.embedding END
           WHERE (passages.title,passages.year,passages.available,passages.author) IS DISTINCT FROM
                 (excluded.title,excluded.year,excluded.available,excluded.author)"""
    docs=list({row[0]:row for row in source}.values())
    with db.connect() as conn:
        with conn.cursor() as cur:
            cur.executemany(sql,docs)
            inserted=cur.rowcount
    print(Counter(r[1] for r in docs),len(docs),'passages; changed',inserted,flush=True)


def vectorize():
    total=0
    while True:
        with db.connect() as conn:
            batch=conn.execute("""SELECT id,title,body FROM passages WHERE embedding IS NULL
                ORDER BY (kind='letter') DESC,year DESC,id LIMIT 12""").fetchall()
        if not batch:
            break
        values=embed([p['title']+'\n'+p['body'] for p in batch])
        with db.connect() as conn,conn.cursor() as cur:
            cur.executemany("UPDATE passages SET embedding=%s::vector WHERE id=%s",
                [(str(v),p['id']) for v,p in zip(values,batch,strict=True)])
        total+=len(batch)
        if total%120==0:
            print('embedded',total,flush=True)
    print('embedded',total,'done',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('source',choices=['all','letters','meetings','vectors'],default='all',nargs='?')
    section=parser.parse_args().source
    db.start()
    if section in ('all','letters'):
        ingest(letters())
    if section in ('all','meetings'):
        ingest(meetings())
    if section in ('all','vectors'):
        vectorize()
        from backend.topics import train
        print(train(),flush=True)
