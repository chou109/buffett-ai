"""Package the built site and public research inputs only. Run from the project root."""
from zipfile import ZipFile,ZIP_DEFLATED

from dotenv import dotenv_values

from backend import db
from backend.common import ROOT
from deploy.prepare import COLUMNS


def package():
    if not (ROOT/'frontend/out/index.html').is_file():
        raise SystemExit('先运行前端生产构建')
    if any(dotenv_values(ROOT/'.env.example',interpolate=False).values()):
        raise SystemExit('配置模板必须留空，请将实际配置保存在 .env')
    dest=ROOT/'release'/'BuffettAI-DeepSeek.zip'
    dest.parent.mkdir(exist_ok=True)
    with ZipFile(dest.with_suffix('.tmp'),'w',ZIP_DEFLATED,compresslevel=3) as archive:
        for pattern in ['backend/*.py','scripts/collect.py','scripts/companies.py','deploy/prepare.py',
                        'frontend/out/**/*','frontend/public/logos/*.svg',
                        'data/companies/*.json','data/profiles/*.json','data/disclosures/*.json','data/holdings.json',
                        'data/cache/tickers.csv','data/cache/cninfo/*.json']:
            for path in sorted(ROOT.glob(pattern)):
                if path.is_file() and not path.name.startswith('.'):
                    archive.write(path,path.relative_to(ROOT))
        archive.write(ROOT/'.env.example','.env.example')
        archive.write(ROOT/'deploy/README.md','README.md')
        archive.write(ROOT/'deploy/requirements.txt','requirements.txt')
        with db.connect() as conn,conn.cursor() as cur,archive.open('data/archive.copy','w') as target:
            with cur.copy(f"""COPY (SELECT {COLUMNS} FROM passages WHERE kind IN
                ('letter','manual','meeting','partnership','interview','message') ORDER BY id) TO STDOUT""") as copy:
                for chunk in copy:
                    target.write(chunk)
    dest.with_suffix('.tmp').replace(dest)
    print(dest)


if __name__=='__main__':
    package()
