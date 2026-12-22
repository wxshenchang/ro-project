export function localizeLogin(root) {
  if (!root || typeof root.querySelector !== 'function') return;

  const doc = root.ownerDocument || document;
  const STYLE_ID = 'zh-login-localize';
  let style = root.querySelector(`style[data-id="${STYLE_ID}"]`);
  if (!style) {
    style = doc.createElement('style');
    style.dataset.id = STYLE_ID;
    root.appendChild(style);
  }

  style.textContent = `
#WinLogin .btn.replay,
#WinLogin .replay-upload {
  display: none !important;
  visibility: hidden !important;
  pointer-events: none !important;
}
#WinLogin #btn_connect.connect,
#WinLogin .btn.connect,
#WinLogin .btn.signup,
#WinLogin #btn_exit,
#WinLogin .btn.exit {
  color: #ffffff !important;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  box-sizing: border-box !important;
  padding: 0 4px !important;
  font-family: "Microsoft YaHei", "PingFang SC", "Segoe UI", sans-serif !important;
  font-size: 12px !important;
  font-weight: 600 !important;
  line-height: 1 !important;
  white-space: nowrap !important;
  text-indent: 0 !important;
  text-shadow: none !important;
  border-radius: 3px !important;
  cursor: pointer !important;
  opacity: 1 !important;
  overflow: hidden !important;
}
#WinLogin #btn_connect.connect,
#WinLogin .btn.connect {
  background: #1f5fbf !important;
  border: 1px solid #154289 !important;
}
#WinLogin #btn_connect.connect:hover,
#WinLogin .btn.connect:hover {
  background: #194ea0 !important;
}
#WinLogin #btn_connect.connect:active,
#WinLogin .btn.connect:active {
  background: #143f82 !important;
}
#WinLogin .btn.signup {
  background: #256f5b !important;
  border: 1px solid #184d3f !important;
  background-image: none !important;
}
#WinLogin .btn.signup:hover {
  background: #1f5e4d !important;
}
#WinLogin .btn.signup:active {
  background: #184a3c !important;
}
#WinLogin #btn_exit,
#WinLogin .btn.exit {
  background: #4a5568 !important;
  border: 1px solid #2d3748 !important;
}
#WinLogin #btn_exit:hover,
#WinLogin .btn.exit:hover {
  background: #374151 !important;
}
#WinLogin #btn_exit:active,
#WinLogin .btn.exit:active {
  background: #27303f !important;
}
#WinLogin #btn_connect.connect:focus-visible,
#WinLogin .btn.signup:focus-visible,
#WinLogin #btn_exit:focus-visible,
#WinLogin #save:focus-visible {
  outline: 2px solid #f59e0b !important;
  outline-offset: 1px !important;
}
#WinLogin #user,
#WinLogin #pass {
  font-family: "Microsoft YaHei", "PingFang SC", "Segoe UI", sans-serif;
}
#WinLogin #user::placeholder,
#WinLogin #pass::placeholder {
  color: #666666;
  opacity: 1;
}
#ro-build-info {
  position: fixed;
  left: 50%;
  bottom: 10px;
  transform: translateX(-50%);
  z-index: 50;
  padding: 3px 10px;
  border-radius: 4px;
  background: rgba(0, 0, 0, .55);
  color: #ffffff;
  font: 12px/1.4 "Microsoft YaHei", "PingFang SC", "Segoe UI", sans-serif;
  white-space: nowrap;
  pointer-events: none;
}
`;

  const win = root.querySelector('#WinLogin');
  if (win) {
    win.lang = 'zh-CN';
    let info = root.querySelector('#ro-build-info');
    if (!info) {
      info = doc.createElement('div');
      info.id = 'ro-build-info';
      root.appendChild(info);
    }
    const build = (typeof window !== 'undefined' && window.__RO_BUILD__) || null;
    info.textContent = build && build.version
      ? `版本 ${build.version} · 更新 ${build.updated || ''}`
      : '版本 开发版';
  }

  const user = root.querySelector('#user');
  if (user) {
    user.placeholder = '请输入账号';
    user.setAttribute('aria-label', '账号');
    user.title = '账号';
  }

  const pass = root.querySelector('#pass');
  if (pass) {
    pass.placeholder = '请输入密码';
    pass.setAttribute('aria-label', '密码');
    pass.title = '密码';
  }

  const save = root.querySelector('#save');
  if (save) {
    save.title = '记住账号';
    save.setAttribute('aria-label', '记住账号');
  }

  const connect = root.querySelector('.btn.connect');
  if (connect) {
    connect.textContent = '登录';
    connect.title = '登录';
    connect.setAttribute('aria-label', '登录');
  }

  const exit = root.querySelector('#btn_exit, .btn.exit');
  if (exit) {
    exit.textContent = "×";
    exit.title = '退出';
    exit.setAttribute('aria-label', '退出');
  }

  for (const el of root.querySelectorAll('.btn.replay, .replay-upload')) {
    el.hidden = true;
    el.setAttribute('aria-hidden', 'true');
    el.tabIndex = -1;
    if (el.tagName === 'BUTTON') el.disabled = true;
  }

  const signup = root.querySelector('.btn.signup');
  if (signup) {
    signup.hidden = false;
    signup.removeAttribute('aria-hidden');
    signup.disabled = false;
    signup.textContent = '注册账号';
    signup.title = '打开账号注册页';
    signup.setAttribute('aria-label', '注册账号');
    if (!signup.dataset.roRegisterBound) {
      signup.dataset.roRegisterBound = '1';
      signup.addEventListener('click', (event) => {
        event.preventDefault();
        event.stopImmediatePropagation();
        const winRef = doc.defaultView || (typeof window !== 'undefined' ? window : null);
        if (winRef && typeof winRef.open === 'function') {
          winRef.open('/register', '_blank', 'noopener');
        }
      }, true);
    }
  }

  const replay = root.querySelector('.btn.replay');
  if (replay) {
    replay.textContent = '回放';
    replay.title = '回放已隐藏';
  }
}

