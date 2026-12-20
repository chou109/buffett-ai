"""Exercise the real app and UI on a separate loopback port with disposable personal data."""
import os
import subprocess
import threading
import time
import sys
from unittest.mock import patch

import uvicorn

from backend.app import app
from backend import discovery,market
from backend.common import ROOT
from backend.tests.sandbox import workspace

if __name__=='__main__':
    # Browser regression tests use the existing fixtures and must never update the user's financial files.
    with workspace(),patch.object(discovery,'start',lambda ticker,force=False:discovery.status(ticker)),patch.object(market,'update_directory'):
        port=3117
        server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port,log_level='warning'))
        thread=threading.Thread(target=server.run,daemon=True)
        thread.start()
        for _ in range(50):
            if server.started or not thread.is_alive():
                break
            time.sleep(.1)
        if not server.started:
            raise RuntimeError('Isolated test server not available')
        try:
            result=subprocess.run(['node','node_modules/@playwright/test/cli.js','test',*(sys.argv[1:] or ['flows'])],
                cwd=ROOT/'frontend',env={**os.environ,'RESEARCH_URL':f'http://127.0.0.1:{port}'})
        finally:
            server.should_exit=True
            thread.join(timeout=8)
        raise SystemExit(result.returncode)
