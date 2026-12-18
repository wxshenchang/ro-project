import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib import error, request

from tools.register_server import RegistrationService, make_handler


class FakeStack:
    def __init__(self, initial=None):
        self.accounts = list(initial or [])
        self.calls = []

    def __call__(self, action, **payload):
        self.calls.append((action, payload))
        if action == 'list':
            return {'accounts': list(self.accounts)}
        if action == 'create':
            self.accounts.append({'username': payload['username'], 'group': 0})
            return {'ok': True}
        raise ValueError(f'unexpected action {action}')


class RegisterServerTests(unittest.TestCase):
    def _make_service(self, cfg, initial=None, clock=None):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        cfg_path = Path(tmp.name) / 'register.json'
        cfg_path.write_text(json.dumps(cfg), encoding='utf-8')
        stack = FakeStack(initial)
        svc = RegistrationService(
            config_path=cfg_path,
            stack_runner=stack,
            clock=clock or (lambda: 1000.0),
        )
        return svc, stack

    def test_disabled_or_missing_invite_code(self):
        svc, _ = self._make_service({'enabled': False, 'invite_code': 'secret-1'})
        self.assertFalse(svc.is_enabled())
        code, body = svc.register('127.0.0.1', {'username': 'alice01', 'password': 'password1', 'confirmation': 'password1', 'invite_code': 'secret-1'})
        self.assertEqual(code, 503)
        self.assertFalse(body['ok'])

        svc2, _ = self._make_service({'enabled': True, 'invite_code': '   '})
        self.assertFalse(svc2.is_enabled())
        code2, _ = svc2.register('127.0.0.1', {'username': 'alice01', 'password': 'password1', 'confirmation': 'password1', 'invite_code': ''})
        self.assertEqual(code2, 503)

    def test_validation_and_invite_check(self):
        svc, stack = self._make_service(
            {'enabled': True, 'invite_code': 'ro-2026', 'max_accounts': 10, 'rate_limit_per_min': 20},
            initial=[{'username': 'TakenUser', 'group': 0}],
        )
        # Wrong invite code
        code, _ = svc.register('10.0.0.2', {'username': 'alice01', 'password': 'password1', 'confirmation': 'password1', 'invite_code': 'wrong'})
        self.assertEqual(code, 403)
        # Invalid usernames
        for bad_name in ('abc', 'bad name', 'hero_M', 'hero_f', 'ragnarok', 'Admin'):
            code, _ = svc.register('10.0.0.2', {'username': bad_name, 'password': 'password1', 'confirmation': 'password1', 'invite_code': 'ro-2026'})
            self.assertEqual(code, 400, bad_name)
        # Invalid passwords
        for pw, conf in (('12345', '12345'), (' pass123', ' pass123'), ('pass123', 'pass456')):
            code, _ = svc.register('10.0.0.2', {'username': 'alice01', 'password': pw, 'confirmation': conf, 'invite_code': 'ro-2026'})
            self.assertEqual(code, 400)
        # Duplicate (case-insensitive)
        code, _ = svc.register('10.0.0.2', {'username': 'takenuser', 'password': 'password1', 'confirmation': 'password1', 'invite_code': 'ro-2026'})
        self.assertEqual(code, 409)
        # Success
        code, body = svc.register('10.0.0.2', {'username': 'alice_01', 'password': 'password1', 'confirmation': 'password1', 'invite_code': 'ro-2026'})
        self.assertEqual(code, 201)
        self.assertTrue(body['ok'])
        create_calls = [p for a, p in stack.calls if a == 'create']
        self.assertEqual(len(create_calls), 1)
        self.assertEqual(create_calls[0]['username'], 'alice_01')
        self.assertNotIn('group', create_calls[0])

    def test_max_accounts_and_rate_limit(self):
        svc, _ = self._make_service(
            {'enabled': True, 'invite_code': 'ro-2026', 'max_accounts': 1, 'rate_limit_per_min': 2},
            initial=[{'username': 'existing01', 'group': 0}],
        )
        code, _ = svc.register('10.0.0.9', {'username': 'alice01', 'password': 'password1', 'confirmation': 'password1', 'invite_code': 'ro-2026'})
        self.assertEqual(code, 503)
        code, _ = svc.register('10.0.0.9', {'username': 'alice02', 'password': 'password1', 'confirmation': 'password1', 'invite_code': 'ro-2026'})
        self.assertEqual(code, 503)
        # Third hit within 60s hits rate limit
        code, _ = svc.register('10.0.0.9', {'username': 'alice03', 'password': 'password1', 'confirmation': 'password1', 'invite_code': 'ro-2026'})
        self.assertEqual(code, 429)

    def test_http_endpoints(self):
        svc, _ = self._make_service({'enabled': True, 'invite_code': 'ro-2026', 'max_accounts': 10, 'rate_limit_per_min': 10})
        httpd = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(svc))
        port = httpd.server_address[1]
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        self.addCleanup(httpd.shutdown)
        self.addCleanup(httpd.server_close)

        base = f'http://127.0.0.1:{port}'
        with request.urlopen(base + '/register') as resp:
            html = resp.read().decode('utf-8')
            self.assertEqual(resp.status, 200)
            self.assertIn('账号注册', html)
            self.assertEqual(resp.headers.get('X-Frame-Options'), 'DENY')

        with request.urlopen(base + '/api/register/health') as resp:
            health = json.loads(resp.read().decode('utf-8'))
            self.assertEqual(health, {'status': 'ok', 'enabled': True})

        req = request.Request(
            base + '/api/register',
            data=json.dumps({'username': 'novice01', 'password': 'password1', 'confirmation': 'password1', 'invite_code': 'ro-2026'}).encode('utf-8'),
            headers={'Content-Type': 'application/json', 'X-Real-IP': '198.51.100.7'},
            method='POST',
        )
        with request.urlopen(req) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            self.assertEqual(resp.status, 201)
            self.assertTrue(data['ok'])

        with self.assertRaises(error.HTTPError) as ctx:
            request.urlopen(base + '/admin')
        self.assertEqual(ctx.exception.code, 404)
