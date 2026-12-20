"""Stop only the local service started by this project's launcher."""
import sys
import psutil
from pathlib import Path
from backend.common import ROOT
from backend import db

def stop_app():
    pid_file=ROOT/'logs/app.pid'
    if not pid_file.is_file():
        return
    pid=int(pid_file.read_text().strip())
    if not psutil.pid_exists(pid):
        return
    parent=psutil.Process(pid)
    if parent.cmdline()[-2:]!=['-m','backend.app'] or not Path(parent.cwd()).samefile(ROOT):
        raise RuntimeError('PID no longer belongs to this site. No process stopped.')
    processes=[parent]+parent.children()
    for p in reversed(processes):
        if p.is_running() and p.cmdline()[-2:]==['-m','backend.app'] and Path(p.cwd()).samefile(ROOT):
            p.terminate()
            p.wait(8)

if __name__=='__main__':
    stop_app()
    if '--app-only' not in sys.argv:
        db.stop()
