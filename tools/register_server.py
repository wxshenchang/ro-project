"""Lightweight loopback-only self-registration service with shared invite code.

Exposes only:
  - GET  /register            (Chinese registration page)
  - GET  /api/register/health (health status, never leaks invite code or accounts)
  - POST /api/register        (creates non-GM Renewal accounts via tools/stack)

Intended to sit behind Nginx (and optional FRP + VPS Caddy). Never exposes
admin port 3339 or database port 3306, and never stores secrets in Git.
"""
from __future__ import annotations

import argparse
import base64
from collections import deque
import hashlib
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import threading
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / 'runtime/register.json'
USERNAME_RE = re.compile(r'^[A-Za-z0-9_-]{4,23}$')
RESERVED_NAMES = frozenset({
    'ragnarok', 'admin', 'administrator', 'root', 'gm',
    'gamemaster', 'system', 'support', 'moderator', 'server',
})
MAX_BODY_BYTES = 4096

REGISTER_HTML = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>账号注册 - 仙境传说</title>
  <style>
    :root {
      color-scheme: dark;
      --bg1: #0b1628;
      --bg2: #162b4d;
      --card: rgba(15, 29, 52, 0.92);
      --border: rgba(125, 174, 245, 0.28);
      --text: #eef4ff;
      --muted: #9eb3d6;
      --accent: #2c74e6;
      --accent-hover: #2161c7;
      --ok-bg: rgba(22, 163, 74, 0.16);
      --ok-bd: rgba(74, 222, 128, 0.45);
      --err-bg: rgba(220, 38, 38, 0.16);
      --err-bd: rgba(248, 113, 113, 0.45);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      display: grid;
      place-items: center;
      padding: 20px;
      font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", sans-serif;
      color: var(--text);
      background: radial-gradient(circle at top, var(--bg2), var(--bg1) 70%);
    }
    .card {
      width: 100%;
      max-width: 420px;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 28px 26px 24px;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.45);
    }
    h1 {
      margin: 0 0 6px;
      font-size: 22px;
      font-weight: 700;
      letter-spacing: 0.5px;
    }
    .sub {
      margin: 0 0 20px;
      font-size: 13px;
      color: var(--muted);
    }
    .field {
      margin-bottom: 14px;
    }
    label {
      display: block;
      font-size: 13px;
      margin-bottom: 6px;
      color: #cfe0ff;
    }
    input {
      width: 100%;
      height: 40px;
      padding: 0 12px;
      border-radius: 7px;
      border: 1px solid rgba(148, 184, 240, 0.3);
      background: rgba(7, 15, 29, 0.78);
      color: var(--text);
      font-size: 14px;
      outline: none;
    }
    input:focus {
      border-color: #60a5fa;
      box-shadow: 0 0 0 2px rgba(96, 165, 250, 0.25);
    }
    .hint {
      margin-top: 4px;
      font-size: 12px;
      color: var(--muted);
    }
    button {
      width: 100%;
      height: 42px;
      margin-top: 6px;
      border: 0;
      border-radius: 8px;
      background: var(--accent);
      color: #fff;
      font-size: 15px;
      font-weight: 600;
      cursor: pointer;
    }
    button:hover:not(:disabled) { background: var(--accent-hover); }
    button:disabled { opacity: 0.55; cursor: not-allowed; }
    .msg {
      display: none;
      margin-top: 14px;
      padding: 10px 12px;
      border-radius: 7px;
      font-size: 13px;
      line-height: 1.5;
    }
    .msg.ok { display: block; background: var(--ok-bg); border: 1px solid var(--ok-bd); color: #bbf7d0; }
    .msg.err { display: block; background: var(--err-bg); border: 1px solid var(--err-bd); color: #fecaca; }
    .footer {
      margin-top: 18px;
      text-align: center;
      font-size: 13px;
    }
    a {
      color: #7cb3ff;
      text-decoration: none;
    }
    a:hover { text-decoration: underline; }
  </style>
</head>
<body>
  <main class="card">
    <h1>账号注册</h1>
    <p class="sub">仙境传说 Renewal · 仅限持有邀请码的玩家注册普通游戏账号</p>
    <form id="regForm" novalidate>
      <div class="field">
        <label for="username">游戏账号</label>
        <input id="username" name="username" type="text" autocomplete="username" minlength="4" maxlength="23" required placeholder="4-23 位字母、数字、下划线或连字符">
        <div class="hint">不能以 _M 或 _F 结尾，区分与密码分开保存</div>
      </div>
      <div class="field">
        <label for="password">登录密码</label>
        <input id="password" name="password" type="password" autocomplete="new-password" minlength="8" maxlength="23" required placeholder="请输入 8-23 位字母、数字或符号">
      </div>
      <div class="field">
        <label for="confirm">确认密码</label>
        <input id="confirm" name="confirm" type="password" autocomplete="new-password" minlength="8" maxlength="23" required placeholder="请再次输入密码">
      </div>
      <div class="field">
        <label for="invite">邀请码</label>
        <input id="invite" name="invite" type="password" autocomplete="off" required placeholder="请输入管理员提供的邀请码">
      </div>
      <button id="submitBtn" type="submit">立即注册</button>
      <div id="status" class="msg" role="alert"></div>
    </form>
    <div class="footer">
      <a href="/">← 返回游戏登录页</a>
    </div>
  </main>
  <script>
    const form = document.getElementById('regForm');
    const btn = document.getElementById('submitBtn');
    const statusEl = document.getElementById('status');

    function show(type, text) {
      statusEl.className = 'msg ' + type;
      statusEl.textContent = text;
    }

    fetch('/api/register/health', { cache: 'no-store' })
      .then(r => r.json())
      .then(data => {
        if (!data.enabled) {
          btn.disabled = true;
          show('err', '当前暂未开放自助注册，请联系管理员。');
        }
      })
      .catch(() => {});

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const username = document.getElementById('username').value.trim();
      const password = document.getElementById('password').value;
      const confirm = document.getElementById('confirm').value;
      const invite = document.getElementById('invite').value.trim();

      if (!/^[A-Za-z0-9_-]{4,23}$/.test(username) || /_[MF]$/i.test(username)) {
        show('err', '账号需为 4-23 位字母、数字、下划线或连字符，且不能以 _M / _F 结尾。');
        return;
      }
      if (password.length < 8 || password.length > 23) {
        show('err', '密码长度需为 8-23 位。');
        return;
      }
      if (password.toLowerCase() === username.toLowerCase()) {
        show('err', '密码不能与账号名相同。');
        return;
      }
      if (password !== confirm) {
        show('err', '两次输入的密码不一致。');
        return;
      }
      if (!invite) {
        show('err', '请输入邀请码。');
        return;
      }

      btn.disabled = true;
      btn.textContent = '正在提交...';
      statusEl.className = 'msg';
      try {
        const resp = await fetch('/api/register', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ username, password, confirmation: confirm, invite_code: invite }),
        });
        const data = await resp.json().catch(() => ({}));
        if (resp.ok && data.ok) {
          show('ok', data.message || '注册成功！请返回游戏登录页使用新账号登录。');
          form.reset();
        } else {
          show('err', data.error || '注册失败，请稍后重试。');
        }
      } catch {
        show('err', '无法连接注册服务，请稍后重试。');
      } finally {
        btn.disabled = false;
        btn.textContent = '立即注册';
      }
    });
  </script>
</body>
</html>
"""


PBKDF2_ITERATIONS = 200_000
DEFAULT_BIRTHDATE = '2000-01-01'


def hash_password(plain: str, salt: bytes | None = None, iterations: int = PBKDF2_ITERATIONS) -> str:
    """Match upstream stack/src/password.rs and rAthena password.cpp byte for byte."""
    raw_salt = secrets.token_bytes(16) if salt is None else salt
    digest = hashlib.pbkdf2_hmac('sha256', plain.encode('utf-8'), raw_salt, iterations, dklen=32)
    b64_salt = base64.b64encode(raw_salt).decode('ascii').rstrip('=')
    b64_hash = base64.b64encode(digest).decode('ascii').rstrip('=')
    return f'$pbkdf2-sha256${iterations}${b64_salt}${b64_hash}'


def sql_hex(value: str) -> str:
    return '0x' + value.encode('utf-8').hex()


def build_insert_sql(username: str, password_hash: str) -> str:
    u_hex = sql_hex(username)
    p_hex = sql_hex(password_hash)
    return (
        f"LOCK TABLES login WRITE, login AS existing READ; "
        f"INSERT INTO login (userid,user_pass,pass_flags,sex,email,group_id,birthdate) "
        f"SELECT {u_hex},{p_hex},0,'M','a@a.com',0,'{DEFAULT_BIRTHDATE}' "
        f"FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM login AS existing WHERE userid={u_hex}); "
        f"SELECT ROW_COUNT(); UNLOCK TABLES;"
    )


def default_stack_runner(action: str, **payload) -> dict:
    if action == 'list':
        reply = subprocess.run(
            [str(ROOT / 'tools/stack'), 'accounts'],
            input=json.dumps({'action': 'list', 'era': 'renewal'}),
            text=True,
            capture_output=True,
            timeout=15,
        )
        if reply.returncode != 0:
            raise RuntimeError('stack accounts list failed')
        return json.loads(reply.stdout) if reply.stdout.strip() else {}

    if action == 'create':
        # Insert a brand-new group_id=0 row directly via private MariaDB socket
        # so registration completes in ~0.1s without stopping live game servers.
        world_runtime = ROOT / 'runtime/world/runtime'
        docker_bin = world_runtime / 'bin/docker-slim'
        env = {
            **os.environ,
            'RAGNAROK_OFFLINE_HOME': str(ROOT / 'runtime/world'),
            'RAGNAROKMAC_STATE': str(ROOT / 'runtime/world/state'),
            'NEBULA_HOME': str(ROOT / 'runtime/world/nebula'),
            'PATH': f"{world_runtime / 'bin'}:{os.environ.get('PATH', '')}",
        }
        sql = build_insert_sql(payload['username'], hash_password(payload['password']))
        reply = subprocess.run(
            [
                str(docker_bin), 'exec', '-i', 'ragnarok-db', 'mariadb',
                '--defaults-extra-file=/run/ragnarok-private/database.cnf',
                '--protocol=TCP', '-h127.0.0.1', '--batch', '--raw',
                '--skip-column-names', 'ragnarok',
            ],
            input=sql,
            text=True,
            capture_output=True,
            cwd=str(world_runtime),
            env=env,
            timeout=15,
        )
        if reply.returncode != 0:
            raise RuntimeError('db insert failed')
        if reply.stdout.strip() != '1':
            raise FileExistsError('account already exists')
        return {'ok': True}

    raise ValueError(f'unsupported action: {action}')


class RateLimiter:
    """In-memory per-IP sliding window rate limiter (60 seconds)."""

    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = {}

    def allow(self, key: str, limit_per_min: int) -> bool:
        if limit_per_min <= 0:
            return True
        now = self._clock()
        cutoff = now - 60.0
        with self._lock:
            q = self._hits.setdefault(key, deque())
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= limit_per_min:
                return False
            q.append(now)
            return True


class RegistrationService:
    def __init__(
        self,
        config_path: Path | None = None,
        stack_runner=default_stack_runner,
        clock=time.monotonic,
    ):
        self.config_path = config_path or Path(os.environ.get('RO_REG_CONFIG', str(DEFAULT_CONFIG)))
        self.stack_runner = stack_runner
        self.limiter = RateLimiter(clock=clock)
        self._account_lock = threading.Lock()

    def load_config(self) -> dict:
        cfg = {
            'enabled': False,
            'invite_code': '',
            'max_accounts': 100,
            'rate_limit_per_min': 5,
        }
        if self.config_path.is_file():
            try:
                raw = json.loads(self.config_path.read_text(encoding='utf-8'))
                if isinstance(raw, dict):
                    cfg.update(raw)
            except (OSError, json.JSONDecodeError):
                cfg['enabled'] = False
                cfg['invite_code'] = ''
        if 'RO_REG_ENABLED' in os.environ:
            cfg['enabled'] = os.environ['RO_REG_ENABLED'].strip().lower() in ('1', 'true', 'yes', 'on')
        if 'RO_REG_INVITE_CODE' in os.environ:
            cfg['invite_code'] = os.environ['RO_REG_INVITE_CODE']
        return cfg

    def is_enabled(self) -> bool:
        cfg = self.load_config()
        return bool(cfg.get('enabled')) and isinstance(cfg.get('invite_code'), str) and bool(cfg['invite_code'].strip())

    def register(self, client_ip: str, body: dict) -> tuple[int, dict]:
        cfg = self.load_config()
        limit = int(cfg.get('rate_limit_per_min', 5))
        if not self.limiter.allow(client_ip, limit):
            return HTTPStatus.TOO_MANY_REQUESTS, {'ok': False, 'error': '操作过于频繁，请一分钟后再试。'}

        invite_expected = cfg.get('invite_code')
        if not cfg.get('enabled') or not isinstance(invite_expected, str) or not invite_expected.strip():
            return HTTPStatus.SERVICE_UNAVAILABLE, {'ok': False, 'error': '当前暂未开放自助注册，请联系管理员。'}

        if not isinstance(body, dict):
            return HTTPStatus.BAD_REQUEST, {'ok': False, 'error': '请求格式无效。'}

        invite_given = body.get('invite_code', '')
        if not isinstance(invite_given, str) or not hmac.compare_digest(invite_given.strip(), invite_expected.strip()):
            return HTTPStatus.FORBIDDEN, {'ok': False, 'error': '邀请码错误。'}

        username = body.get('username', '')
        password = body.get('password', '')
        confirmation = body.get('confirmation', '')

        if not isinstance(username, str) or not USERNAME_RE.fullmatch(username) or username.lower().endswith(('_m', '_f')):
            return HTTPStatus.BAD_REQUEST, {'ok': False, 'error': '账号需为 4-23 位字母、数字、下划线或连字符，且不能以 _M / _F 结尾。'}

        if username.lower() in RESERVED_NAMES:
            return HTTPStatus.BAD_REQUEST, {'ok': False, 'error': '该账号名为系统保留名称，请更换。'}

        if (
            not isinstance(password, str)
            or not isinstance(confirmation, str)
            or not (8 <= len(password) <= 23)
            or password != password.strip()
            or not all(0x20 <= ord(ch) <= 0x7E for ch in password)
        ):
            return HTTPStatus.BAD_REQUEST, {'ok': False, 'error': '密码需为 8-23 位可见 ASCII 字符，且首尾不能包含空格。'}

        if password.lower() == username.lower():
            return HTTPStatus.BAD_REQUEST, {'ok': False, 'error': '密码不能与账号名相同。'}

        if password != confirmation:
            return HTTPStatus.BAD_REQUEST, {'ok': False, 'error': '两次输入的密码不一致。'}

        max_accounts = int(cfg.get('max_accounts', 100))
        with self._account_lock:
            try:
                listed = self.stack_runner('list')
                accounts = listed.get('accounts', []) if isinstance(listed, dict) else []
            except Exception:
                return HTTPStatus.SERVICE_UNAVAILABLE, {'ok': False, 'error': '游戏账号服务暂不可用，请稍后再试。'}

            existing = {str(row.get('username', '')).lower() for row in accounts if isinstance(row, dict)}
            if username.lower() in existing:
                return HTTPStatus.CONFLICT, {'ok': False, 'error': '该账号已存在，请更换其他账号名。'}

            if max_accounts > 0 and len(accounts) >= max_accounts:
                return HTTPStatus.SERVICE_UNAVAILABLE, {'ok': False, 'error': '当前服务器注册名额已满，请联系管理员。'}

            try:
                self.stack_runner(
                    'create',
                    username=username,
                    password=password,
                    confirmation=confirmation,
                )
            except FileExistsError:
                return HTTPStatus.CONFLICT, {'ok': False, 'error': '该账号已存在，请更换其他账号名。'}
            except Exception:
                return HTTPStatus.INTERNAL_SERVER_ERROR, {'ok': False, 'error': '创建账号失败，请稍后重试。'}

        return HTTPStatus.CREATED, {
            'ok': True,
            'message': f'账号 {username} 注册成功！请返回游戏登录页登录。',
        }


JOB_NAMES_ZH = {
    0: '初心者', 1: '剑士', 2: '魔法师', 3: '弓箭手', 4: '服事', 5: '商人', 6: '盗贼',
    7: '骑士', 8: '牧师', 9: '巫师', 10: '铁匠', 11: '猎人', 12: '刺客',
    14: '十字军', 15: '武僧', 16: '贤者', 17: '流氓', 18: '炼金术师', 19: '吟游诗人', 20: '舞娘',
    23: '超级初心者', 24: '枪手', 25: '忍者',
    4001: '进阶初心者', 4002: '进阶剑士', 4003: '进阶魔法师', 4004: '进阶弓箭手', 4005: '进阶服事', 4006: '进阶商人', 4007: '进阶盗贼',
    4008: '骑士领主', 4009: '神官', 4010: '超魔导士', 4011: '神工匠', 4012: '神射手', 4013: '十字刺客',
    4015: '圣殿十字军', 4016: '武术宗师', 4017: '智者', 4018: '神行太保', 4019: '创造者', 4020: '搞笑艺人', 4021: '冷艳舞姬',
    4046: '跆拳少年/少女', 4047: '拳圣', 4049: '悟灵士',
    4054: '卢恩骑士', 4055: '咒术士', 4056: '游侠', 4057: '大主教', 4058: '机匠', 4059: '十字斩首者',
    4060: '卢恩骑士', 4061: '咒术士', 4062: '游侠', 4063: '大主教', 4064: '机匠', 4065: '十字斩首者',
    4066: '皇家禁卫军', 4067: '元素使', 4068: '宫廷乐师', 4069: '漫游舞者', 4070: '修罗', 4071: '基因学者', 4072: '魅影追踪者',
    4073: '皇家禁卫军', 4074: '元素使', 4075: '宫廷乐师', 4076: '漫游舞者', 4077: '修罗', 4078: '基因学者', 4079: '魅影追踪者',
    4190: '极限超级初心者', 4211: '影狼', 4212: '胧', 4215: '反叛者', 4218: '召唤师(喵族)',
    4239: '星帝', 4240: '猎灵士',
    4252: '龙爵', 4253: '迈斯特', 4254: '暗影十字', 4255: '大法师', 4256: '枢机主教', 4257: '风鹰',
    4258: '帝国卫队', 4259: '生物学家', 4260: '深渊追猎者', 4261: '元素大师', 4262: '审判官', 4263: '吟游诗人', 4264: '乐舞者',
    4302: '天帝', 4303: '魂禁师', 4304: '不知火', 4305: '蜃气楼', 4306: '夜行者', 4307: '超凡初心者', 4308: '灵魂召唤师',
}


class CashPointsAdminService:
    """Loopback admin helper for querying & adjusting #CASHPOINTS and GM status via ragnarok-db."""

    def __init__(self, world_dir: Path | None = None):
        self.world_dir = world_dir or (ROOT / 'runtime/world')
        self._lock = threading.Lock()
        self._maps_zh = None

    def _map_name(self, map_id: str) -> str:
        if self._maps_zh is None:
            try:
                p = ROOT / 'localization/maps/zh-CN.json'
                self._maps_zh = json.loads(p.read_text(encoding='utf-8')) if p.is_file() else {}
            except Exception:
                self._maps_zh = {}
        key = str(map_id or '').replace('.rsw', '').replace('.gat', '').lower()
        return self._maps_zh.get(key) or key

    def _run_sql(self, sql: str) -> str:
        env = os.environ.copy()
        env['RAGNAROK_OFFLINE_HOME'] = str(self.world_dir)
        env['RAGNAROKMAC_STATE'] = str(self.world_dir / 'state')
        env['NEBULA_HOME'] = str(self.world_dir / 'nebula')
        docker = str(self.world_dir / 'runtime/bin/docker-slim')
        cmd = [
            docker, 'exec', '-i', 'ragnarok-db',
            'mariadb', '--defaults-extra-file=/run/ragnarok-private/database.cnf',
            '--protocol=TCP', '-h127.0.0.1', '-N', '-B', 'ragnarok',
        ]
        res = subprocess.run(
            cmd,
            input=sql,
            text=True,
            capture_output=True,
            timeout=15,
            env=env,
        )
        if res.returncode != 0:
            raise RuntimeError(res.stderr.strip() or f'mariadb exit {res.returncode}')
        return res.stdout

    def _ensure_table(self):
        self._run_sql(
            "CREATE TABLE IF NOT EXISTS `ro_cash_topup` ("
            "`id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,"
            "`account_id` INT UNSIGNED NOT NULL,"
            "`delta` INT NOT NULL,"
            "`note` VARCHAR(120) NOT NULL DEFAULT '',"
            "`status` TINYINT NOT NULL DEFAULT 0,"
            "`created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,"
            "`applied_at` DATETIME NULL,"
            "INDEX `idx_acc_status` (`account_id`, `status`)"
            ") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;"
        )

    def list_state(self) -> tuple[int, dict]:
        with self._lock:
            try:
                self._ensure_table()
                # Reconcile rows already delivered in-memory by RoCashDelivery (#RO_CASH_LAST_ID watermark)
                self._run_sql(
                    "UPDATE ro_cash_topup t "
                    "JOIN acc_reg_num r ON r.account_id = t.account_id AND r.`key` = '#RO_CASH_LAST_ID' AND r.`index` = 0 "
                    "SET t.status = 1, t.applied_at = COALESCE(t.applied_at, NOW()) "
                    "WHERE t.status = 0 AND t.id <= r.value;"
                )
                acc_out = self._run_sql(
                    "SELECT l.account_id, l.userid, l.group_id, l.state, "
                    "COALESCE(l.lastlogin, ''), l.logincount, "
                    "COALESCE(a.value, 0) AS cash_points, "
                    "COALESCE((SELECT SUM(t.delta) FROM ro_cash_topup t WHERE t.account_id = l.account_id AND t.status = 0), 0) AS pending_delta, "
                    "COALESCE((SELECT MAX(c.online) FROM `char` c WHERE c.account_id = l.account_id), 0) AS is_online, "
                    "COALESCE((SELECT GROUP_CONCAT(c.name ORDER BY c.char_id SEPARATOR ', ') FROM `char` c WHERE c.account_id = l.account_id), '') AS chars "
                    "FROM login l "
                    "LEFT JOIN acc_reg_num a ON a.account_id = l.account_id AND a.`key` = '#CASHPOINTS' AND a.`index` = 0 "
                    "WHERE l.account_id >= 2000000 "
                    "ORDER BY l.account_id ASC;"
                )
                char_out = self._run_sql(
                    "SELECT c.char_id, c.account_id, c.char_num, c.name, c.class, "
                    "c.base_level, c.job_level, c.zeny, c.hp, c.max_hp, c.sp, c.max_sp, "
                    "c.str, c.agi, c.vit, c.`int`, c.dex, c.luk, "
                    "c.last_map, c.last_x, c.last_y, c.online, c.inventory_slots, "
                    "COALESCE(g.name, ''), COALESCE(p.name, ''), COALESCE(c.last_login, '') "
                    "FROM `char` c "
                    "LEFT JOIN guild g ON g.guild_id = c.guild_id "
                    "LEFT JOIN party p ON p.party_id = c.party_id "
                    "WHERE c.account_id >= 2000000 "
                    "ORDER BY c.account_id ASC, c.char_num ASC;"
                )
                log_out = self._run_sql(
                    "SELECT t.id, t.account_id, COALESCE(l.userid, ''), t.delta, t.note, t.status, t.created_at, COALESCE(t.applied_at, '') "
                    "FROM ro_cash_topup t LEFT JOIN login l ON l.account_id = t.account_id "
                    "ORDER BY t.id DESC LIMIT 25;"
                )
            except Exception as exc:
                return HTTPStatus.SERVICE_UNAVAILABLE, {'ok': False, 'error': f'数据库查询失败：{exc}'}

        chars_by_acc: dict[int, list[dict]] = {}
        for line in char_out.splitlines():
            p = line.split('\t')
            if len(p) < 26:
                continue
            aid = int(p[1])
            cls_id = int(p[4])
            mp = p[18]
            chars_by_acc.setdefault(aid, []).append({
                'char_id': int(p[0]),
                'slot': int(p[2]),
                'name': p[3],
                'class_id': cls_id,
                'job_name': JOB_NAMES_ZH.get(cls_id, f'职业#{cls_id}'),
                'base_level': int(p[5]),
                'job_level': int(p[6]),
                'zeny': int(p[7]),
                'hp': int(p[8]),
                'max_hp': int(p[9]),
                'sp': int(p[10]),
                'max_sp': int(p[11]),
                'stats': {
                    'str': int(p[12]), 'agi': int(p[13]), 'vit': int(p[14]),
                    'int': int(p[15]), 'dex': int(p[16]), 'luk': int(p[17]),
                },
                'map': mp,
                'map_name': self._map_name(mp),
                'x': int(p[19]),
                'y': int(p[20]),
                'online': p[21] == '1',
                'inventory_slots': int(p[22]),
                'guild': p[23],
                'party': p[24],
                'last_login': p[25],
            })

        accounts = []
        for line in acc_out.splitlines():
            parts = line.split('\t')
            if len(parts) < 10:
                continue
            aid = int(parts[0])
            accounts.append({
                'account_id': aid,
                'userid': parts[1],
                'group_id': int(parts[2]),
                'state': int(parts[3]),
                'last_login': parts[4],
                'login_count': int(parts[5]),
                'cash_points': int(parts[6]),
                'pending_delta': int(parts[7]),
                'online': parts[8] == '1',
                'chars': parts[9],
                'characters': chars_by_acc.get(aid, []),
            })
        logs = []
        for line in log_out.splitlines():
            parts = line.split('\t')
            if len(parts) < 8:
                continue
            logs.append({
                'id': int(parts[0]),
                'account_id': int(parts[1]),
                'userid': parts[2],
                'delta': int(parts[3]),
                'note': parts[4],
                'status': int(parts[5]),
                'created_at': parts[6],
                'applied_at': parts[7],
            })
        return HTTPStatus.OK, {'ok': True, 'accounts': accounts, 'logs': logs}

    def adjust(self, body: dict) -> tuple[int, dict]:
        if not isinstance(body, dict):
            return HTTPStatus.BAD_REQUEST, {'ok': False, 'error': '请求体无效。'}
        if body.get('action') == 'set_gm':
            try:
                account_id = int(body.get('account_id'))
                group_id = int(body.get('group_id'))
            except (TypeError, ValueError):
                return HTTPStatus.BAD_REQUEST, {'ok': False, 'error': '账号 ID 和权限组必须为整数。'}
            if account_id <= 2000000:
                return HTTPStatus.BAD_REQUEST, {'ok': False, 'error': '内置默认管理员账号（ragnarok）不允许在此修改权限。'}
            if group_id not in (0, 99):
                return HTTPStatus.BAD_REQUEST, {'ok': False, 'error': '权限组仅支持 0（普通玩家）或 99（管理员 GM）。'}
            with self._lock:
                try:
                    chk = self._run_sql(f"SELECT userid FROM login WHERE account_id = {account_id} LIMIT 1;").strip()
                    if not chk:
                        return HTTPStatus.NOT_FOUND, {'ok': False, 'error': f'账号 ID {account_id} 不存在。'}
                    self._run_sql(f"UPDATE login SET group_id = {group_id} WHERE account_id = {account_id};")
                except Exception as exc:
                    return HTTPStatus.SERVICE_UNAVAILABLE, {'ok': False, 'error': f'修改 GM 权限失败：{exc}'}
            role_label = '管理员 GM（group 99）' if group_id == 99 else '普通玩家（group 0）'
            return HTTPStatus.OK, {'ok': True, 'message': f'已将账号 {chk} 设为 {role_label}，该账号重新登录游戏后立即生效。'}
        try:
            account_id = int(body.get('account_id'))
            delta = int(body.get('delta'))
        except (TypeError, ValueError):
            return HTTPStatus.BAD_REQUEST, {'ok': False, 'error': '账号 ID 和点券变动值必须为整数。'}
        if account_id < 2000000:
            return HTTPStatus.BAD_REQUEST, {'ok': False, 'error': '无效的玩家账号 ID。'}
        if delta == 0 or abs(delta) > 1000000:
            return HTTPStatus.BAD_REQUEST, {'ok': False, 'error': '单次充值/调整幅度需在 ±1 ~ ±1,000,000 之间且不能为 0。'}
        note = str(body.get('note') or '').strip()[:100]
        safe_note = note.replace('\\', '\\\\').replace("'", "\\'")

        with self._lock:
            try:
                self._ensure_table()
                chk = self._run_sql(
                    f"SELECT l.userid, COALESCE((SELECT MAX(c.online) FROM `char` c WHERE c.account_id = l.account_id), 0) "
                    f"FROM login l WHERE l.account_id = {account_id} LIMIT 1;"
                ).strip()
                if not chk:
                    return HTTPStatus.NOT_FOUND, {'ok': False, 'error': f'账号 ID {account_id} 不存在。'}
                userid, online_str = (chk.split('\t') + ['0'])[:2]
                is_online = online_str == '1'
                if is_online:
                    # Queue for live in-memory delivery by ro-cash-shop (within 5s) to avoid logout overwrite race
                    self._run_sql(
                        f"INSERT INTO `ro_cash_topup` (`account_id`, `delta`, `note`, `status`) "
                        f"VALUES ({account_id}, {delta}, '{safe_note}', 0);"
                    )
                    msg = f'账号 {userid} 当前在线，已加入实时发放队列（{"+" if delta > 0 else ""}{delta} 点券，5 秒内自动到账并弹窗提示）。'
                    mode = 'queued_online'
                else:
                    # Apply immediately to acc_reg_num (#CASHPOINTS + watermark #RO_CASH_LAST_ID) so login never double-credits
                    self._run_sql(
                        f"INSERT INTO `ro_cash_topup` (`account_id`, `delta`, `note`, `status`, `applied_at`) "
                        f"VALUES ({account_id}, {delta}, '{safe_note}', 1, NOW()); "
                        f"SET @tid = LAST_INSERT_ID(); "
                        f"INSERT INTO `acc_reg_num` (`account_id`, `key`, `index`, `value`) "
                        f"VALUES ({account_id}, '#CASHPOINTS', 0, GREATEST(0, {delta})) "
                        f"ON DUPLICATE KEY UPDATE `value` = GREATEST(0, `value` + ({delta})); "
                        f"INSERT INTO `acc_reg_num` (`account_id`, `key`, `index`, `value`) "
                        f"VALUES ({account_id}, '#RO_CASH_LAST_ID', 0, @tid) "
                        f"ON DUPLICATE KEY UPDATE `value` = GREATEST(`value`, @tid);"
                    )
                    msg = f'账号 {userid} 离线直充成功（{"+" if delta > 0 else ""}{delta} 点券），下次上线即可直接在商城消费。'
                    mode = 'instant_offline'
            except Exception as exc:
                return HTTPStatus.SERVICE_UNAVAILABLE, {'ok': False, 'error': f'操作失败：{exc}'}

        return HTTPStatus.OK, {'ok': True, 'delivered': mode, 'message': msg}


def make_handler(service: RegistrationService, cash_admin: CashPointsAdminService | None = None):
    class Handler(BaseHTTPRequestHandler):
        server_version = 'RO-Register/1.0'
        protocol_version = 'HTTP/1.1'

        def log_message(self, fmt, *args):
            # Never log request bodies or secrets; emit minimal access log only.
            pass

        def _client_ip(self) -> str:
            real_ip = (self.headers.get('X-Real-IP') or '').strip()
            if real_ip:
                return real_ip
            fwd = (self.headers.get('X-Forwarded-For') or '').strip()
            if fwd:
                return fwd.split(',')[0].strip()
            return self.client_address[0]

        def _send_headers(self, status: int, content_type: str, length: int):
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(length))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('X-Frame-Options', 'DENY')
            self.send_header('Referrer-Policy', 'same-origin')
            if content_type.startswith('text/html'):
                self.send_header(
                    'Content-Security-Policy',
                    "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'",
                )
            self.end_headers()

        def _send_json(self, status: int, payload: dict):
            raw = json.dumps(payload, ensure_ascii=False).encode('utf-8')
            try:
                self._send_headers(status, 'application/json; charset=utf-8', len(raw))
                self.wfile.write(raw)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def do_GET(self):
            path = urlsplit(self.path).path
            if path in ('/register', '/register/'):
                raw = REGISTER_HTML.encode('utf-8')
                self._send_headers(HTTPStatus.OK, 'text/html; charset=utf-8', len(raw))
                self.wfile.write(raw)
                return
            if path == '/api/register/health':
                self._send_json(HTTPStatus.OK, {'status': 'ok', 'enabled': service.is_enabled()})
                return
            if path == '/api/admin/cashpoints' and cash_admin is not None:
                if self.headers.get('X-RO-Admin-Proxy') != '1':
                    self._send_json(HTTPStatus.FORBIDDEN, {'ok': False, 'error': 'Forbidden'})
                    return
                status, payload = cash_admin.list_state()
                self._send_json(status, payload)
                return
            self._send_json(HTTPStatus.NOT_FOUND, {'ok': False, 'error': 'Not Found'})

        def do_POST(self):
            path = urlsplit(self.path).path
            if path not in ('/api/register', '/api/admin/cashpoints'):
                self._send_json(HTTPStatus.NOT_FOUND, {'ok': False, 'error': 'Not Found'})
                return
            if path == '/api/admin/cashpoints':
                if cash_admin is None or self.headers.get('X-RO-Admin-Proxy') != '1':
                    self._send_json(HTTPStatus.FORBIDDEN, {'ok': False, 'error': 'Forbidden'})
                    return
            ctype = (self.headers.get('Content-Type') or '').split(';')[0].strip().lower()
            if ctype != 'application/json':
                self._send_json(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {'ok': False, 'error': '请使用 JSON 格式提交。'})
                return
            try:
                length = int(self.headers.get('Content-Length') or '0')
            except ValueError:
                self._send_json(HTTPStatus.BAD_REQUEST, {'ok': False, 'error': '请求头无效。'})
                return
            if length <= 0 or length > MAX_BODY_BYTES:
                self._send_json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {'ok': False, 'error': '请求体大小无效。'})
                return
            try:
                body = json.loads(self.rfile.read(length).decode('utf-8'))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json(HTTPStatus.BAD_REQUEST, {'ok': False, 'error': 'JSON 解析失败。'})
                return
            if path == '/api/admin/cashpoints':
                status, payload = cash_admin.adjust(body)
            else:
                status, payload = service.register(self._client_ip(), body)
            self._send_json(status, payload)

    return Handler


def main():
    parser = argparse.ArgumentParser(description='RO Renewal loopback-only registration service')
    parser.add_argument('--host', default=os.environ.get('RO_REG_HOST', '127.0.0.1'))
    parser.add_argument('--port', type=int, default=int(os.environ.get('RO_REG_PORT', '3340')))
    parser.add_argument('--config', default=os.environ.get('RO_REG_CONFIG', str(DEFAULT_CONFIG)))
    args = parser.parse_args()
    if args.host not in ('127.0.0.1', '::1', 'localhost'):
        raise SystemExit('出于安全要求，注册服务仅允许绑定本机回环地址（127.0.0.1 / ::1）')
    service = RegistrationService(config_path=Path(args.config))
    cash_admin = CashPointsAdminService()
    server = ThreadingHTTPServer((args.host, args.port), make_handler(service, cash_admin))
    print(f'RO 注册服务已启动：http://{args.host}:{args.port}/register', flush=True)
    server.serve_forever()


if __name__ == '__main__':
    main()
