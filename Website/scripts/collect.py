"""Download the primary sources into a private, restartable research cache."""
import concurrent.futures
import json
import re
import time
from urllib.parse import urljoin

from backend.common import fetch, CACHE

LETTERS = "https://www.berkshirehathaway.com/letters/"
EARLY = "https://assets.empirefinancialresearch.com/uploads/2021/02/Buffett-partnership-letters-1957-70-Tilson.pdf"
MAP = "https://raw.githubusercontent.com/jadchaar/sec-cik-mapper/main/mappings/stocks/mappings.csv"
UNIVERSE = {
    "KO":21344, "AAPL":320193, "MSFT":789019, "GOOGL":1652044, "COST":909832,
    "MCD":63908, "PG":80424, "PEP":77476, "WMT":104169, "SBUX":829224,
    "NKE":320187, "AMZN":1018724, "META":1326801, "NVDA":1045810, "TSLA":1318605,
    "HD":354950, "JNJ":200406, "XOM":34088, "DIS":1744489, "V":1403161,
    "IBM":51143, "INTC":50863, "ADBE":796343, "NFLX":1065280,
}

def annual_letters():
    index = fetch(LETTERS+'letters.html','letters/index.html').decode('latin1')
    for uri, year in re.findall(r'href="([^"]+)"[^>]*>\s*((?:19|20)\d\d)\s*<', index, re.I):
        try:
            body = fetch(LETTERS+uri, 'letters/'+uri)
            if len(body)<14000 and uri.endswith('html'):
                linked = re.findall(r'href="([^"]+\.pdf)"',body.decode('latin1'),re.I)
                if linked:
                    body=fetch(urljoin(LETTERS,linked[0]),'letters/'+linked[0].split('/')[-1])
                    uri=linked[0]
            print('letter',year,uri,len(body),flush=True)
            time.sleep(0.4)
        except Exception as e:
            print('missing',uri,str(e),flush=True)
    fetch(EARLY,'letters/partnership.pdf')


def gather(symbol):
    try:
        cik = str(UNIVERSE[symbol]).zfill(10)
        facts = fetch(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json','sec/'+symbol+'.json')
        price = fetch(f'https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range=20y&events=splits','price/'+symbol+'.json')
        print(symbol,json.loads(facts)['entityName'].replace('\xa0',' '),len(price),flush=True)
    except Exception as exc:
        print('missing',symbol,str(exc),flush=True)


if __name__=='__main__':
    for key in ('szse_stock','hke_stock'):
        try:
            fetch('https://www.cninfo.com.cn/new/data/'+key+'.json','cninfo/'+key+'.json',refresh=True)
        except (OSError,ValueError) as exc:
            print('Chinese listing directory',key,exc)
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        letters=pool.submit(annual_letters)
        mapping=pool.submit(fetch,MAP,'tickers.csv')
        list(pool.map(gather,UNIVERSE))
        letters.result()
        mapping.result()
