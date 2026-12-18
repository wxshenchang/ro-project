"""Only launch an explicitly assigned CLI model. Tasks read prompts on stdin."""
import argparse, datetime, fcntl, json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
POLICY = json.loads((ROOT/'agents/policy.json').read_text())
def route(role, model):
    if role not in POLICY['roles'] or model not in POLICY['roles'][role][1:]:
        raise ValueError('岗位与模型不匹配')
    platform, = [p for p, choices in POLICY['models'].items() if model in choices]
    return platform

def run(role, model, prompt):
    platform = route(role, model)
    work = ROOT/'.worktrees'/('ro-'+role)
    if not (work/'.git').is_file():
        raise RuntimeError('先建立岗位专用 git 工作树')
    if platform == 'agy':
        cmd = ['agy','--model',model,'--mode','plan','--output-format','json',
               '--print-timeout','420s','--disable-slash-commands','-p',prompt]
    else:
        cmd = ['codex','exec','--model',model,'--sandbox','read-only','--disable','multi_agent','-']
    logs = ROOT/'runtime/logs'
    logs.mkdir(exist_ok=True, parents=True, mode=0o700)
    with (logs/('lock-'+role)).open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for n in range(4):
            slot = (logs/f'slot-{n}').open('w')
            try:
                fcntl.flock(slot, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                slot.close()
        else:
            raise RuntimeError('四个并发任务已满')
        record = {'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'role':role,
                  'platform':platform,'requested_model':model,'status':'failed'}
        try:
            result = subprocess.run(cmd, input=prompt if platform=='chatgpt' else None,
                                    text=True, capture_output=True, cwd=work, timeout=450, check=True)
            content = result.stdout
            if platform=='agy':
                reply = json.loads(content)
                record['reported_model'] = reply.get('model')
                if reply.get('model') and reply['model'] != model:
                    raise ValueError('返回模型不匹配')
                if reply.get('denied_actions') or reply.get('status')!='SUCCESS':
                    raise RuntimeError('工具被拒或任务失败，未自动重试')
                content = reply['response']
            if not content.strip():
                raise ValueError('无有效答复')
            record['status']='response'
            return content
        finally:
            with (logs/'dispatch.jsonl').open('a') as out:
                print(json.dumps(record,ensure_ascii=False),file=out)
            slot.close()

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('role')
    parser.add_argument('model')
    args=parser.parse_args()
    try:
        print(run(args.role,args.model,sys.stdin.read()))
    except subprocess.CalledProcessError as e:
        sys.exit('命令失败，未尝试其他模型。退出码 '+str(e.returncode))
