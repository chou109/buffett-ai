"""Local file cache for sources. Data acquisition never follows a user-provided URL."""
import json
import os
import threading
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
CACHE = DATA / 'cache'
CACHE.mkdir(exist_ok=True, parents=True)
HKT = timezone(timedelta(hours=8))
SEC_AGENT = os.getenv("SEC_USER_AGENT", "Buffett Research/1.0 Local individual investor")
SEC_LOCK = threading.Lock()


def today():
    return datetime.now(HKT).date().isoformat()


def save(path: Path, data: bytes):
    path.parent.mkdir(exist_ok=True, parents=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    Path(tmp.name).replace(path)


def dump(path, obj):
    save(path, json.dumps(obj, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode())


def fetch(url: str, file: str | None = None, *, refresh=False, seconds=32, raw=False,
          post=None, headers=None, limit=65*1024**2):
    path = CACHE / file if file else None
    if path and path.exists() and not refresh:
        return path.read_bytes()
    if 'sec.gov/' in url:
        with SEC_LOCK:
            time.sleep(0.45)
    request = urllib.request.Request(url,data=post,headers={'User-Agent':SEC_AGENT,**(headers or {})})
    with urllib.request.urlopen(request, timeout=seconds) as response:
        body = response.read(limit+1)
    if len(body)>limit:
        raise ValueError('来源文件过大，保留原文链接')
    if not raw and (not body or b'<title>Access Denied' in body[:3000]):
        raise ValueError('来源暂时无法访问')
    if file and file.endswith('.json'):
        json.loads(body)
    if file and file.endswith('.pdf') and not body.startswith(b'%PDF'):
        raise ValueError('来源未返回 PDF')
    if path:
        save(path, body)
    return body
