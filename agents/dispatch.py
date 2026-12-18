"""Serialize project tasks and alternate the two approved CLI workers."""
import argparse
import datetime
import fcntl
import json
import os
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


def next_platform(logs):
    state = logs / 'rotation.json'
    order = POLICY['rotation']
    if set(order) != set(WORKERS) or len(order) != 2:
        raise ValueError('轮转配置无效')
    if not state.exists():
        return order[0]
    current = json.loads(state.read_text()).get('next')
    if current not in order:
        raise ValueError('轮转状态无效，请检查 rotation.json')
    return current


def select(role, platform, model=None):
    if role not in POLICY['roles']:
        raise ValueError('未知岗位')
    assigned, = [m for m in POLICY['roles'][role][1:] if route(role, m) == platform]
    if model is not None and model != assigned:
        raise ValueError(f'本轮仅允许 {WORKERS[platform]} 使用 {assigned}')
    return assigned


def advance(logs, platform):
    other, = [p for p in POLICY['rotation'] if p != platform]
    tmp = logs / 'rotation.tmp'
    tmp.write_text(json.dumps({'next': other}) + '\n')
    os.replace(tmp, logs / 'rotation.json')


def run(role, model, prompt):
    if not prompt.strip():
        raise ValueError('任务内容不能为空')
    if not (ROOT / '.git').is_dir():
        raise RuntimeError('请从主工作区运行调度器，以共享轮次和锁')
    logs = ROOT / 'runtime/logs'
    logs.mkdir(exist_ok=True, parents=True, mode=0o700)
    with (logs / 'dispatch.lock').open('a') as lock:
        # Resolve the model after acquiring the lock, including queued callers.
        fcntl.flock(lock, fcntl.LOCK_EX)
        platform = next_platform(logs)
        model = select(role, platform, model)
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
            # Even failed/limited CLI calls may consume quota. Never resend a task.
            if record['status'] != 'not_started':
                advance(logs, platform)
            with (logs / 'dispatch.jsonl').open('a') as out:
                print(json.dumps(record, ensure_ascii=False), file=out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('role', nargs='?')
    parser.add_argument('model', nargs='?', help='可选，仅核对本轮型号')
    parser.add_argument('--status', action='store_true', help='不调用模型，查看轮次')
    args = parser.parse_args()
    try:
        if args.status:
            platform = next_platform(ROOT / 'runtime/logs')
            print('当前轮次', WORKERS[platform], select(args.role, platform) if args.role else '')
        elif args.role:
            print(run(args.role, args.model, sys.stdin.read()))
        else:
            parser.error('请指定岗位或 --status')
    except subprocess.CalledProcessError as e:
        sys.exit(f'命令失败，未自动重试。退出码 {e.returncode}')
    except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as e:
        sys.exit('任务超时，未自动重试' if isinstance(e, subprocess.TimeoutExpired) else str(e))
