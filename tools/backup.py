"""One daily, verified backup kept for each of the latest seven backup days."""
import datetime, json, os, subprocess, tempfile, fcntl
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
STACK=ROOT/'tools/stack'
def backup():
    os.umask(0o077)
    folder=ROOT/'runtime/backups'
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/'.lock').open('w') as lock, tempfile.TemporaryDirectory(dir=folder) as staging:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        name=f'ro-{datetime.date.today()}.tar.gz'
        temp=Path(staging)/name
        subprocess.run([STACK,'backup','--full',temp],check=True)
        meta=json.loads(subprocess.check_output([STACK,'inspect','--full',temp]))
        if not meta['settings'] or not any(d['era']=='renewal' for d in meta['databases']):
            raise ValueError('备份缺少配置或 Renewal 数据库')
        print(json.dumps(meta,ensure_ascii=False))
        os.replace(temp,folder/name)
        for old in sorted(folder.glob('ro-????-??-??.tar.gz'))[:-7]:
            datetime.date.fromisoformat(old.name[3:13])
            old.unlink()
if __name__=='__main__': backup()
