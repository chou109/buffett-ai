"""Index public meeting transcripts without confusing speakers or redistributing video."""
import json
import re
import time

from backend.common import CACHE, fetch, dump


def chapters(body):
    # The public Next.js document streams JSON in HTML script chunks.
    parts = re.findall(r'self\.__next_f\.push\((\[1,.*?\])\)</script>', body)
    document = ''.join(json.loads(p)[1] for p in parts)
    start = document.index('{"chapters":[')
    transcript = json.JSONDecoder().raw_decode(document, start)[0]
    return transcript['chapters']


def collect(year):
    base = f'https://buffett.cnbc.com/{year}-berkshire-hathaway-annual-meeting/'
    index = fetch(base,f'meetings/{year}.html').decode()
    urls = list(dict.fromkeys(re.findall(r'https://buffett\.cnbc\.com/video/\d{4}/\d\d/\d\d/[\w-]+\.html',index)))
    sessions = [u for u in urls if 'session' in u or ('annual-meeting' in u and 'highlights' not in u)]
    if not sessions:
        print(year,'no sessions',urls[:4],flush=True)
    for n, url in enumerate(sessions):
        if 'highlight' in url:
            continue
        try:
            target = CACHE/f'meetings/{year}-{n}.json'
            if target.exists():
                continue
            time.sleep(1.2)
            body=fetch(url,f'meetings/{year}-{n}.html').decode()
            items=chapters(body)
            dump(target,{'url':url,'chapters':items})
            print(year,n,len(items),url,flush=True)
        except (OSError,ValueError,KeyError) as exc:
            print(year,n,url,exc,flush=True)


if __name__ == '__main__':
    for year in range(1994,2026):
        try:
            collect(year)
        except (OSError,ValueError) as exc:
            print(year,exc,flush=True)
