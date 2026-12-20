"""Initialize the server with public research inputs."""
from backend import db,learning,topics
from backend.app import PUBLIC_HOST
from backend.common import DATA

COLUMNS='id,kind,title,year,available,author,url,location,body,embedding'


def prepare():
    if not PUBLIC_HOST:
        raise SystemExit('请先填写 .env 中的 BUFFETT_PUBLIC_HOST。')
    db.start()
    with db.connect() as conn:
        if not conn.execute('SELECT 1 FROM passages LIMIT 1').fetchone():
            with (DATA/'archive.copy').open('rb') as source,conn.cursor() as cur:
                with cur.copy(f'COPY passages ({COLUMNS}) FROM STDIN') as copy:
                    while chunk:=source.read(1024*1024):
                        copy.write(chunk)
        count=conn.execute('SELECT count(*) AS n FROM passages').fetchone()['n']
        trained=conn.execute('SELECT 1 FROM models LIMIT 1').fetchone()
    if not trained:
        learning.learn()
    if not topics.status():
        topics.train()
    print(f'知识库已就绪，共 {count} 段。')


if __name__=='__main__':
    prepare()
