"""Fetch pinned upstream code and the Linux runtime. Does not publish or start servers."""
import hashlib, json, os, shutil, subprocess, tarfile, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
R=ROOT/'runtime'
PINS=json.loads((ROOT/'deploy/release.json').read_text())
V=PINS['version']
APP=Path.home()/'.local/opt'/('ragnarok-offline-'+V)
def fetch(url,out):
    subprocess.run(['curl','-fLsS','--retry','2','--max-time','600','--proto','=https',url,'-o',out],check=True)
def main():
    os.umask(0o077)
    for name in ['assets','bin','downloads','logs','scratch','xdg','world']:
        (R/name).mkdir(parents=True,exist_ok=True)
    (ROOT/'upstream').mkdir(exist_ok=True)
    for key,repo in [('app','ragnarokoffline.app'),('client','roBrowserLegacy'),('npc','rathena')]:
        out=ROOT/'upstream'/key
        if out.exists(): continue
        with tempfile.TemporaryDirectory(dir=R/'scratch') as d:
            archive=Path(d)/'code.tgz'
            fetch(f'https://codeload.github.com/Flux159/{repo}/tar.gz/{PINS[key]}',archive)
            with tarfile.open(archive) as tar:
                tar.extractall(Path(d)/'src',filter='data')
            src,=(Path(d)/'src').iterdir()
            src.rename(out)
    image=R/'downloads/ro.AppImage'
    if not image.exists():
        fetch(f'https://github.com/Flux159/ragnarokoffline.app/releases/download/v{V}/Ragnarok.Offline-{V}-x86_64.AppImage',image)
    with image.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=PINS['linux_sha256']:
            raise SystemExit('AppImage 校验失败，请检查下载文件')
    if not APP.exists():
        helper=Path('/opt/google/chrome/chrome-sandbox')
        if not helper.exists() or helper.stat().st_uid or not helper.stat().st_mode & 0o4000:
            raise SystemExit('需要本机已安装的 Chrome 沙箱助手')
        APP.parent.mkdir(parents=True,exist_ok=True)
        image.chmod(0o700)
        with tempfile.TemporaryDirectory(dir=APP.parent) as temp:
            subprocess.run([image,'--appimage-extract'],cwd=temp,stdout=subprocess.DEVNULL,check=True)
            folder=Path(temp)/'squashfs-root'
            (folder/'chrome-sandbox').rename(folder/'chrome-sandbox.shipped')
            (folder/'chrome-sandbox').symlink_to(helper)
            folder.rename(APP)
    link=R/'bin/squashfs-root'
    if not link.exists(): link.symlink_to(APP,target_is_directory=True)
    if link.resolve()!=APP.resolve(): raise SystemExit('运行时目录冲突')
    payload=APP/'resources/payload'
    if (payload/'VERSION').read_text().strip()!=PINS['app'][:7]:
        raise SystemExit('运行时版本不一致')
    if not (R/'world/runtime').exists(): shutil.copytree(payload,R/'world/runtime')
    state=R/'world/state'
    (state/'conf').mkdir(parents=True,exist_ok=True)
    def seed(path,obj):
        if not path.exists(): path.write_text(json.dumps(obj,indent=2)+'\n')
    seed(R/'world/client.json',dict(mode='host',lan=False,vm_ram_mib=4096,hosting_scope='local'))
    seed(state/'settings.json',dict(json.loads((ROOT/'population/low.json').read_text()),
        hosting_scope='local',open_registration=False,prerenewal=False,auto_update=False,
        install_update_on_quit=False,discord_presence=False,discord_announce_world=False))
    battle=state/'conf/battle_conf.txt'
    if not battle.exists():
        body=subprocess.check_output(['node','-e','console.log(require(process.argv[1]).lines(require(process.argv[2])))',
            ROOT/'upstream/app/electron/population-conf.js',state/'settings.json'])
        battle.write_bytes(body)
    print('已核对 Linux 发行包和应用版本。现有服务和配置未改动。')
if __name__=='__main__': main()
