"""Use the SEC filing date and accession to join quarter-end positions for reference only."""
import json
import re
import time

from backend.common import DATA, CACHE, fetch, dump

CIK='0001067983'


def collect(refresh=False):
    index=json.loads(fetch(f'https://data.sec.gov/submissions/CIK{CIK}.json','brk.json',refresh=refresh))['filings']
    documents=[index['recent']]
    for old in index['files']:
        if old['filingTo']>='2013-06-30':
            documents.append(json.loads(fetch('https://data.sec.gov/submissions/'+old['name'],old['name'])))
    output=[]
    for recent in documents:
        for kind,period,filed,number in zip(*(recent[k] for k in ('form','reportDate','filingDate','accessionNumber'))):
            if kind!='13F-HR' or period<'2013-06-30':
                continue
            code=number.replace('-','')
            if not re.fullmatch(r'\d{18}',code):
                continue
            path=f'13f/{code}.json'
            if not (CACHE/path).exists():
                time.sleep(1.2)
            try:
                rows=json.loads(fetch('https://13f.info/data/13f/'+code,path))['data']
                positions=[{'ticker':r[0],'issuer':r[1],'shares':r[6],'weight':f'{r[5]}%'}
                           for r in rows if r[0] and not r[8] and r[6]]
                if positions:
                    output.append({'filed':filed,'period':period,'accession':number,
                        'url':f'https://13f.info/13f/{code}-berkshire-hathaway-inc-q{int(period[5:7])//3}-{period[:4]}',
                        'source':f'https://www.sec.gov/Archives/edgar/data/1067983/{code}/{number}-index.html',
                        'positions':positions})
                print(period,filed,len(positions),flush=True)
            except (OSError,ValueError,KeyError) as exc:
                print(period,exc,flush=True)
    if output:
        dump(DATA/'holdings.json',sorted(output,key=lambda r:r["period"],reverse=True))


if __name__=='__main__':
    collect(True)
