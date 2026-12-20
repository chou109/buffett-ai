"""Supplementary public originals. Unlabelled interviews are indexed as topics only."""
import json
import re
import time
from io import BytesIO

from bs4 import BeautifulSoup
from pypdf import PdfReader

from backend.common import CACHE,fetch,dump
from backend import db
from scripts.index import WB,ingest,record
from scripts.meetings import chapters

EARLY_SITE='https://www.rbcpa.com/warren-e-buffett/buffett-letters-1959-present/'
LATE='https://berkshirehathaway.com/news/nov1025.pdf'


def additional():
    # The owner's manual is a revision that refers to 2016. The original 1996 date
    # cannot be used as the timestamp for this copy.
    for path,day,title,start in [
        ('ownman.pdf','2026-12-18','伯克希尔股东手册 · 修订版','OWNER-RELATED BUSINESS PRINCIPLES'),
        ('news/jun2321.pdf','2021-06-23','巴菲特谈股权捐赠与长期承诺','Today is a milestone'),
        ('news/nov2123.pdf','2023-11-21','2023 年感恩节股东寄语','The donations itemized'),
        ('news/nov2524.pdf','2024-11-25','2024 年感恩节股东寄语','The gifts I am making')
    ]:
        url='https://www.berkshirehathaway.com/'+path
        content=fetch(url,'more/'+path.split('/')[-1])
        for n,page in enumerate(PdfReader(BytesIO(content)).pages,1):
            body=' '.join(page.extract_text().split())
            if n==1:
                body=body[body.index(start):]
            body=body.split('About Berkshire Berkshire Hathaway')[0].split('— END —')[0]
            yield from record('manual' if 'ownman' in path else 'message',title,int(day[:4]),day,WB,
                              url+f'#page={n}',f'第 {n} 页',body)


def ocr(path):
    output=path.with_suffix('.json')
    if not output.exists():
        import pypdfium2 as pdf
        import tesserocr
        fetch('https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/eng.traineddata','ocr/eng.traineddata')
        with tesserocr.PyTessBaseAPI(path='data/cache/ocr/',lang='eng') as api:
            pages=[]
            for page in pdf.PdfDocument(path):
                api.SetImage(page.render(scale=3).to_pil())
                pages.append(api.GetUTF8Text())
        dump(output,pages)
    return json.loads(output.read_bytes())


def early():
    soup=BeautifulSoup(fetch(EARLY_SITE,'earlysite.sample'),'lxml')
    for a in soup.select('a[href]'):
        url=a['href']
        if not url.startswith('https://www.rbcpa.com/') or not re.search(r'197[1-6]',url):
            continue
        filename=url.split('/')[-1]
        raw=fetch(url,'extra/'+filename)
        scanned=filename.lower().endswith('.pdf')
        pages=ocr(CACHE/'extra'/filename) if scanned else [BeautifulSoup(raw,'lxml').get_text(' ',strip=True)]
        if 'Warren E. Buffett' not in ' '.join(pages):
            continue
        year=int(re.search(r'197\d',filename)[0])-int('.03.' in filename)
        for n,body in enumerate(pages,1):
            loc='HTML 正文' if not scanned else f'第 {n} 页 · OCR 需核对'
            origin=url if not scanned else url+f'#page={n}'
            yield from record('letter',f'{year} 年致股东信 · 历史档案',year,f'{year+1}-06-30',WB,origin,loc,body)
    pages=PdfReader(BytesIO(fetch(LATE,'november.sample'))).pages
    for n,page in enumerate(pages[:-1],1):
        body=page.extract_text()
        if n==1:
            body=body[body.find('To My Fellow Shareholders'):] if 'To My Fellow Shareholders' in body else ''
        yield from record('message','2025 年感恩节致股东的信',2025,'2025-11-10',WB,
                          LATE+f'#page={n}',f'第 {n} 页',body)


def interviews():
    index=fetch('https://buffett.cnbc.com/cnbc-interviews/','cnindex.sample').decode()
    urls=list(dict.fromkeys(re.findall(r'https://buffett\.cnbc\.com/video/\d{4}/\d\d/\d\d/[\w-]+\.html',index)))
    urls.append('https://buffett.cnbc.com/video/2026/05/04/warren-buffetts-mid-meeting-live-interview.html')
    for i,url in enumerate(urls):
        if 'munger' in url or 'buffett' not in url:
            continue
        name=f'interviews/{i}.html'
        if not (CACHE/name).exists():
            time.sleep(1.2)
        try:
            raw=fetch(url,name).decode()
            day='-'.join(url.split('/')[4:7])
            title=BeautifulSoup(raw,'lxml').title.get_text(strip=True)
            try:
                topics=[ch.get('title','') for ch in chapters(raw)]
            except (ValueError,KeyError):
                topics=[]
            # These interviews have no trustworthy speaker labels. Preserve topic/timestamp metadata.
            text=f'CNBC interview catalogue · {day} · {title}. Warren Buffett interview topics. '+' · '.join(topics)
            yield from record('interview',title,int(day[:4]),day,'CNBC 访谈索引',url,'视频主题 · 未核对发言人',text)
        except OSError as err:
            print(url,err,flush=True)


if __name__=='__main__':
    db.start()
    ingest(early())
    ingest(additional())
    ingest(interviews())
