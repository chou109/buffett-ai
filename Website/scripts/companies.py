import sys
import concurrent.futures
from backend.market import acquire,point,today


def build(ticker):
    try:
        data=acquire(ticker,'--refresh' in sys.argv)
        years,current,prices,_=point(data,today())
        print(ticker,len(years),current['period'],current['end'],prices[-1],
            *[round(current[k],1) if current.get(k) is not None else None for k in ('revenue','profit','ocf','capex','shares')],data['base'],data['currency'],flush=True)
    except Exception as err:
        print(ticker,type(err).__name__,err,flush=True)


if __name__=='__main__':
    from backend.profiles import NOTES
    from backend.market import ISSUER_QUOTE
    tickers=[t for t in sys.argv[1:] if not t.startswith('--')] or [*NOTES,*ISSUER_QUOTE]
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        list(pool.map(build,tickers))
