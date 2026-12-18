"""Restore the most recent project backup to an isolated database, never the live world."""
import json, io, os, secrets, subprocess, tarfile, tempfile, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DB_IMAGE="bf8d77619771ea9efcbddcb70c3f6300c6c687f50e6021d2534a8631c816517f"
def docker(*args,**kw):
    env={k:v for k,v in os.environ.items() if k not in ('DOCKER_HOST','DOCKER_CONTEXT','DOCKER_TLS','DOCKER_TLS_VERIFY','DOCKER_CERT_PATH')}
    return subprocess.check_output(['docker','--host=unix:///var/run/docker.sock',*args],env=env,**kw)

def load_db(tag):
    # Import only the bundled MariaDB image, with a random test tag.
    with tarfile.open(ROOT/'runtime/world/runtime/dist/images.tar.gz') as src, tempfile.TemporaryFile(dir=ROOT/'runtime/scratch') as stream:
        manifest,=[obj for obj in json.load(src.extractfile('manifest.json')) if obj['Config'].endswith('/'+DB_IMAGE)]
        manifest['RepoTags']=[tag]
        payload=json.dumps([manifest]).encode()
        with tarfile.open(fileobj=stream,mode='w') as out:
            info=tarfile.TarInfo('manifest.json')
            info.size=len(payload)
            out.addfile(info,io.BytesIO(payload))
            for name in dict.fromkeys([manifest['Config'],*manifest['Layers']]):
                out.addfile(src.getmember(name),src.extractfile(name))
        stream.seek(0)
        docker('load',stdin=stream)

if __name__=='__main__':
    current=max((ROOT/'runtime/backups').glob('ro-????-??-??.tar.gz'))
    summary=json.loads(subprocess.check_output([ROOT/'tools/stack','inspect','--full',current]))
    expected=next(d['accounts'] for d in summary['databases'] if d['era']=='renewal')
    name='ro-dryrestore-'+secrets.token_hex(5)
    tag=name+':local'
    load_db(tag)
    docker('run','--pull=never','-d','--rm','--network=none','--memory=512m','--tmpfs','/var/lib/mysql:rw,size=384m','--name',name,tag)
    try:
        cli=['exec','-i',name,'mariadb','-uroot','-pragnarok','-N']
        for _ in range(60):
            try:
                docker(*cli,'-e','SELECT 1',stderr=subprocess.DEVNULL)
                break
            except subprocess.CalledProcessError: time.sleep(1)
        else: raise RuntimeError('测试数据库未启动')
        with tarfile.open(current) as backup:
            docker(*cli,input=backup.extractfile('database/renewal.sql').read(),stderr=subprocess.DEVNULL)
        result=docker(*cli,'-e',"SELECT COUNT(*) FROM ragnarok.login WHERE sex <> 'S'; SELECT COUNT(*) FROM ragnarok.char;").split()
        assert int(result[0])==expected and int(result[1])==next(d['characters'] for d in summary['databases'] if d['era']=='renewal')
        print('离线恢复通过，账号及角色数与备份清单一致',*[int(s) for s in result])
    finally:
        docker('stop','--time=15',name)
        for _ in range(60):
            if not docker('ps','-aq','--filter',f'name=^/{name}$').strip():
                break
            time.sleep(0.25)
        docker('image','rm',tag)
