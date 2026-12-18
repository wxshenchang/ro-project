"""Serialize project tasks on the worker explicitly chosen by the user."""
import argparse
import datetime
import fcntl
import json
import re
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
POLICY = json.loads((ROOT / 'agents/policy.json').read_text())
WORKERS = {'chatgpt': 'codex', 'agy': 'agy'}


def route(role, model):
    if role not in POLICY['roles'] or model not in POLICY['roles'][role][1:]:
        raise ValueError('岗位与模型不匹配')
    platform, = [p for p, choices in POLICY['models'].items() if model in choices]
    return platform


def select(role, platform, model=None):
    if role not in POLICY['roles']:
        raise ValueError('未知岗位')
    assigned, = [m for m in POLICY['roles'][role][1:] if route(role, m) == platform]
    if platform == 'agy' and model is not None:
        if not re.fullmatch(re.escape(assigned) + r'-[a-z0-9]+', model):
            raise ValueError(f'请从 agy models 手动选择 {assigned} 系列的完整型号')
        return model
    if model is not None and model != assigned:
        raise ValueError(f'该岗位仅允许 {WORKERS[platform]} 使用 {assigned}')
    return assigned


def run(role, worker, prompt, model=None):
    if worker not in WORKERS.values():
        raise ValueError('请手动指定 codex 或 agy')
    platform = next(key for key, name in WORKERS.items() if name == worker)
    if worker == 'agy' and not model:
        raise ValueError('请提供手动选择的 AGY 完整型号，项目不预设思考强度')
    model = select(role, platform, model)
    if not prompt.strip():
        raise ValueError('任务内容不能为空')
    if not (ROOT / '.git').is_dir():
        raise RuntimeError('请从主工作区运行调度器，以共享项目锁')
    logs = ROOT / 'runtime/logs'
    logs.mkdir(exist_ok=True, parents=True, mode=0o700)
    with (logs / 'dispatch.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        work = ROOT / '.worktrees' / WORKERS[platform]
        if not (work / '.git').is_file():
            raise RuntimeError(f'缺少平台工作树 {work}')
        if platform == 'agy':
            cmd = ['agy', '--model', model, '--mode', 'plan', '--output-format', 'json',
                   '--print-timeout', '420s', '--disable-slash-commands', '-p', prompt]
        else:
            cmd = ['codex', 'exec', '--model', model, '--sandbox', 'read-only',
                   '--disable', 'multi_agent', '-']
        record = {'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  'role': role, 'platform': platform, 'requested_model': model, 'status': 'failed'}
        try:
            result = subprocess.run(cmd, input=prompt if platform == 'chatgpt' else None,
                                    text=True, capture_output=True, cwd=work, timeout=450, check=True)
            content = result.stdout
            if platform == 'agy':
                reply = json.loads(content)
                record['reported_model'] = reply.get('model')
                if reply.get('model') and reply['model'] != model:
                    raise ValueError('返回模型不匹配')
                if reply.get('denied_actions') or reply.get('status') != 'SUCCESS':
                    raise RuntimeError('工具被拒或任务失败，未自动重试')
                content = reply['response']
            if not content.strip():
                raise ValueError('无有效答复')
            record['status'] = 'response'
            return content
        except OSError:
            record['status'] = 'not_started'
            raise
        finally:
            with (logs / 'dispatch.jsonl').open('a') as out:
                print(json.dumps(record, ensure_ascii=False), file=out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('role', nargs='?')
    parser.add_argument('model', nargs='?', help='AGY 由用户指定完整型号，Codex 可省略')
    parser.add_argument('--platform', choices=list(WORKERS.values()), help='手动选择平台')
    parser.add_argument('--status', action='store_true', help='查看配置，不调用模型')
    args = parser.parse_args()
    try:
        if args.status:
            print('手动选择平台，已关闭自动轮换')
            for platform, worker in WORKERS.items():
                if not args.platform or args.platform == worker:
                    print(worker, select(args.role, platform, args.model) if args.role else '')
        elif args.platform == 'agy' and not args.model:
            parser.error('请从 agy models 手动选择完整型号')
        elif args.role and args.platform:
            print(run(args.role, args.platform, sys.stdin.read(), args.model))
        else:
            parser.error('派单须指定岗位和 --platform codex 或 --platform agy')
    except subprocess.CalledProcessError as e:
        sys.exit(f'命令失败，未自动重试。退出码 {e.returncode}')
    except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as e:
        sys.exit('任务超时，未自动重试' if isinstance(e, subprocess.TimeoutExpired) else str(e))
