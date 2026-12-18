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


class ManualDispatch(unittest.TestCase):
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

    def test_manual_selection_ignores_old_rotation(self):
        self.logs.mkdir(parents=True)
        state = self.logs / 'rotation.json'
        state.write_text('obsolete')
        def reply(cmd, **kwargs):
            return subprocess.CompletedProcess(cmd, 0, 'ok' if cmd[0]=='codex' else
                json.dumps({'status':'SUCCESS','response':'ok'}))
        with patch.object(subprocess, 'run', side_effect=reply) as run:
            for role, worker in zip(('04','01','02','08'), ('agy','agy','codex','codex')):
                model = {'04':'gemini-4-hydrogen-low','01':'gemini-4-neon-medium'}.get(role)
                self.assertEqual(dispatch.run(role, worker, 'test', model), 'ok')
            self.assertEqual([call.args[0][0] for call in run.call_args_list],
                             ['agy','agy','codex','codex'])
        self.assertEqual(state.read_text(), 'obsolete')
        for role in dispatch.POLICY['roles']:
            for platform in dispatch.WORKERS:
                self.assertEqual(dispatch.route(role, dispatch.select(role, platform)), platform)

    def test_invalid_or_missing_cli_does_not_advance(self):
        with patch.object(subprocess, 'run', side_effect=FileNotFoundError) as run:
            with self.assertRaises(ValueError):
                dispatch.run('08','codex','test','gemini-4-hydrogen-medium')
            with self.assertRaises(ValueError):
                dispatch.run('08',None,'test')
            with self.assertRaises(ValueError):
                dispatch.run('08','agy',' ')
            run.assert_not_called()
            with self.assertRaises(FileNotFoundError):
                dispatch.run('08','agy','test','gemini-4-hydrogen-low')
        self.assertFalse((self.logs / 'rotation.json').exists())

    def test_agy_effort_is_user_selected(self):
        with patch.object(subprocess, 'run') as cli:
            for model in (None, 'gemini-4-neon', 'auto', 'gemini-4-carbon-low'):
                with self.assertRaises(ValueError):
                    dispatch.run('00','agy','test',model)
            cli.assert_not_called()
            cli.return_value.stdout = '{"status":"SUCCESS","response":"ok"}'
            for effort in ('low','medium','high','xhigh'):
                model = 'gemini-4-neon-' + effort
                dispatch.run('00','agy','test',model)
                cmd = cli.call_args.args[0]
                self.assertEqual(cmd[cmd.index('--model')+1],model)
                self.assertNotIn('--effort',cmd)

    def test_limit_and_timeout_never_switch(self):
        errors = [subprocess.CalledProcessError(1, 'codex', stderr='usage limit'),
                  subprocess.TimeoutExpired('codex', 450)]
        with patch.object(subprocess, 'run', side_effect=errors) as run:
            for error in errors:
                with self.assertRaises(type(error)):
                    dispatch.run('00','codex','test')
            self.assertEqual([c.args[0][0] for c in run.call_args_list], ['codex'] * 2)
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
            list(pool.map(lambda r:dispatch.run(r,'agy','test',dispatch.select(r,'agy')+'-low'),('01','03','04','06')))
        self.assertEqual(order,['agy']*4)
