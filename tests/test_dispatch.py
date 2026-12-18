import json
from pathlib import Path
import subprocess
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from agents import dispatch


class Rotation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / '.git').mkdir()
        for name in ('codex', 'agy'):
            p = self.root / '.worktrees' / name
            p.mkdir(parents=True)
            (p / '.git').touch()
        self.logs = self.root / 'runtime/logs'
        root = patch.object(dispatch, 'ROOT', self.root)
        root.start()
        self.addCleanup(root.stop)

    def test_cross_role_and_restart(self):
        def reply(cmd, **kwargs):
            return subprocess.CompletedProcess(cmd, 0, 'ok' if cmd[0]=='codex' else
                json.dumps({'status':'SUCCESS','response':'ok'}))
        with patch.object(subprocess, 'run', side_effect=reply) as run:
            for role in ('04','01','02','08'):
                self.assertEqual(dispatch.run(role, None, 'test'), 'ok')
            self.assertEqual([call.args[0][0] for call in run.call_args_list],
                             ['codex','agy','codex','agy'])
        self.assertEqual(dispatch.next_platform(self.logs), 'chatgpt')
        for role in dispatch.POLICY['roles']:
            for platform in dispatch.WORKERS:
                self.assertEqual(dispatch.route(role, dispatch.select(role, platform)), platform)

    def test_invalid_or_missing_cli_does_not_advance(self):
        with patch.object(subprocess, 'run', side_effect=FileNotFoundError) as run:
            with self.assertRaises(ValueError):
                dispatch.run('08','gemini-4-hydrogen-medium','test')
            with self.assertRaises(ValueError):
                dispatch.run('08',None,' ')
            run.assert_not_called()
            with self.assertRaises(FileNotFoundError):
                dispatch.run('08',None,'test')
        self.assertEqual(dispatch.next_platform(self.logs),'chatgpt')

    def test_limit_and_timeout_each_consume_one_turn(self):
        errors = [subprocess.CalledProcessError(1, 'codex', stderr='usage limit'),
                  subprocess.TimeoutExpired('agy', 450)]
        with patch.object(subprocess, 'run', side_effect=errors) as run:
            for error, expected in zip(errors, ('agy','chatgpt')):
                with self.assertRaises(type(error)):
                    dispatch.run('00',None,'test')
                self.assertEqual(dispatch.next_platform(self.logs),expected)
            self.assertEqual(run.call_count,2)

    def test_parallel_callers_are_serialized(self):
        active = threading.Lock()
        order = []
        def cli(cmd, **kwargs):
            self.assertTrue(active.acquire(blocking=False))
            try:
                order.append(cmd[0])
                time.sleep(0.02)
                return subprocess.CompletedProcess(cmd, 0, '{"status":"SUCCESS","response":"ok"}')
            finally:
                active.release()
        with patch.object(subprocess,'run',side_effect=cli), ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda r:dispatch.run(r,None,'test'),('01','03','04','06')))
        self.assertEqual(order,['codex','agy']*2)
