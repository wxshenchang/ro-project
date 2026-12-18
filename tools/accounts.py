"""Create non-GM accounts or secure the factory GM, with passwords only on disk."""
import argparse, json, os, re, secrets, subprocess, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def request(action, **data):
    reply = subprocess.run([ROOT/'tools/stack','accounts'],input=json.dumps(
        dict(action=action,era='renewal',**data)),text=True,capture_output=True)
    if reply.returncode:
        raise SystemExit('账号操作失败，请核对服务状态与账号。'+reply.stderr[-450:])
    if action=='list':
        return json.loads(reply.stdout)['accounts']

def create(name, admin=False):
    users = {row['username'].lower():row for row in request('list')}
    if not re.fullmatch(r'[A-Za-z0-9_-]{4,23}',name) or name.endswith(('_M','_F')):
        raise SystemExit('账号需为 4–23 个字母、数字、下划线或连字符')
    if admin:
        row=users.get('ragnarok',{})
        if name!='ragnarok' or row.get('group')!=99 or not row.get('defaultPassword'):
            raise SystemExit('没有需要修改的出厂 GM 密码')
    elif name.lower() in users:
        raise SystemExit('账号已存在')
    secret = secrets.token_urlsafe(15)
    folder = ROOT/'runtime/credentials'
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    out = folder/(name+'.txt')
    if out.exists(): raise SystemExit("凭据文件已存在，请先复核本机账号")
    with tempfile.NamedTemporaryFile(mode='w',dir=folder,prefix=name+'.pending-',delete=False) as f:
        os.fchmod(f.fileno(),0o600)
        f.write(name+'\n'+secret+'\n')
    data = dict(username=name,password=secret,confirmation=secret)
    if admin:
        data['id']=row['id']
    # On ambiguous failures retain a private recovery copy, never print the password.
    request('password' if admin else 'create', **data)
    os.replace(f.name,out)
    print('账号操作完成，凭据保存在',out)
if __name__=='__main__':
    os.umask(0o077)
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--secure-gm',action='store_true')
    group.add_argument('--create')
    args=parser.parse_args()
    create('ragnarok' if args.secure_gm else args.create,args.secure_gm)
