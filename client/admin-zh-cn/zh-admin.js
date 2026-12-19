// Lightweight Simplified Chinese DOM localizer for Ragnarok Offline admin settings page.
// Injected via Nginx sub_filter without modifying upstream app.asar.
// Strictly skips inputs, textareas, code/pre blocks, tokens, URLs, and account names.
(() => {
  'use strict';

  const SKIP_TAGS = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'CODE', 'PRE', 'KBD', 'SAMP', 'INPUT', 'TEXTAREA']);
  const ATTRS = ['placeholder', 'title', 'aria-label'];
  const STORAGE_KEY = 'ro-admin-zh-enabled';
  const origText = new WeakMap();
  const origAttrs = new WeakMap();

  let dict = null;
  let enabled = localStorage.getItem(STORAGE_KEY) !== '0';

  function norm(s) {
    return s.replace(/\s+/g, ' ').trim();
  }

  function lookup(raw) {
    if (!dict || typeof raw !== 'string') return null;
    const key = norm(raw);
    if (!key) return null;
    if (Object.prototype.hasOwnProperty.call(dict, key)) {
      return dict[key];
    }
    if (key.startsWith('Server time: ')) {
      return '服务器时间：' + key.slice('Server time: '.length);
    }
    if (key.startsWith('This computer (')) {
      return '跟随本机 (' + key.slice('This computer ('.length);
    }
    if (key.endsWith(' — default')) {
      return key.slice(0, -' — default'.length) + ' — 默认';
    }
    const instByYou = /^Installed by you\s*·\s*(\d+)$/i.exec(key);
    if (instByYou) return `自行安装 · ${instByYou[1]}`;
    const incWithApp = /^Included with the app\s*·\s*(\d+)$/i.exec(key);
    if (incWithApp) return `应用内置 · ${incWithApp[1]}`;
    return null;
  }

  function isSkippedElement(el) {
    for (let cur = el; cur && cur.nodeType === 1; cur = cur.parentElement) {
      if (SKIP_TAGS.has(cur.tagName)) return true;
      if (cur.hasAttribute('data-no-zh') || cur.id === 'ro-zh-toggle') return true;
      if (cur.isContentEditable) return true;
    }
    return false;
  }

  function processTextNode(node) {
    if (!node || node.nodeType !== 3) return;
    const parent = node.parentElement;
    if (!parent || isSkippedElement(parent)) return;

    if (!enabled) {
      if (origText.has(node)) {
        const orig = origText.get(node);
        if (node.nodeValue !== orig) node.nodeValue = orig;
      }
      return;
    }

    const current = node.nodeValue;
    if (!current || !current.trim()) return;
    const base = origText.has(node) ? origText.get(node) : current;
    const translated = lookup(base);
    if (translated !== null) {
      if (!origText.has(node)) origText.set(node, current);
      const lead = /^\s*/.exec(base)[0];
      const trail = /\s*$/.exec(base)[0];
      const next = `${lead}${translated}${trail}`;
      if (node.nodeValue !== next) node.nodeValue = next;
    }
  }

  function processAttrs(el) {
    if (!el || el.nodeType !== 1 || el.id === 'ro-zh-toggle') return;
    if (SKIP_TAGS.has(el.tagName) && el.tagName !== 'INPUT' && el.tagName !== 'TEXTAREA') return;

    let saved = origAttrs.get(el);
    for (const attr of ATTRS) {
      if (!el.hasAttribute(attr)) continue;
      if (!enabled) {
        if (saved && saved.has(attr)) {
          const orig = saved.get(attr);
          if (el.getAttribute(attr) !== orig) el.setAttribute(attr, orig);
        }
        continue;
      }
      const cur = el.getAttribute(attr);
      const base = saved && saved.has(attr) ? saved.get(attr) : cur;
      const translated = lookup(base);
      if (translated !== null) {
        if (!saved) {
          saved = new Map();
          origAttrs.set(el, saved);
        }
        if (!saved.has(attr)) saved.set(attr, cur);
        if (el.getAttribute(attr) !== translated) el.setAttribute(attr, translated);
      }
    }
  }

  function walk(root) {
    if (!root) return;
    if (root.nodeType === 3) {
      processTextNode(root);
      return;
    }
    if (root.nodeType === 1) {
      processAttrs(root);
      if (SKIP_TAGS.has(root.tagName) || root.id === 'ro-zh-toggle') return;
      for (let c = root.firstChild; c; c = c.nextSibling) walk(c);
    }
  }

  function injectFontAndToggle() {
    if (!document.getElementById('ro-zh-admin-style')) {
      const style = document.createElement('style');
      style.id = 'ro-zh-admin-style';
      style.textContent = `
        body, button, input, select, textarea {
          font-family: -apple-system, BlinkMacSystemFont, "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", sans-serif;
        }
        #ro-zh-toggle {
          position: fixed;
          right: 14px;
          bottom: 14px;
          z-index: 99999;
          padding: 5px 10px;
          border-radius: 999px;
          border: 1px solid rgba(125, 174, 245, 0.45);
          background: rgba(15, 29, 52, 0.9);
          color: #eef4ff;
          font-size: 12px;
          cursor: pointer;
          box-shadow: 0 4px 12px rgba(0, 0, 0, 0.35);
        }
        #ro-zh-toggle:hover { background: rgba(31, 95, 191, 0.95); }
      `;
      document.head.appendChild(style);
    }
    if (!document.getElementById('ro-zh-toggle')) {
      const btn = document.createElement('button');
      btn.id = 'ro-zh-toggle';
      btn.type = 'button';
      btn.textContent = enabled ? '简中 / EN' : 'EN / 简中';
      btn.title = '切换管理页中英文显示';
      btn.addEventListener('click', () => {
        enabled = !enabled;
        localStorage.setItem(STORAGE_KEY, enabled ? '1' : '0');
        btn.textContent = enabled ? '简中 / EN' : 'EN / 简中';
        walk(document.body);
      });
      document.body.appendChild(btn);
    }
  }

  function start() {
    injectFontAndToggle();
    fetch('/zh-admin-strings.json', { cache: 'no-cache' })
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (!data || typeof data !== 'object') return;
        dict = data;
        if (document.title && document.title.includes('settings')) {
          document.title = document.title.replace('settings', '管理设置');
        }
        walk(document.body);
        const obs = new MutationObserver((records) => {
          for (const rec of records) {
            if (rec.type === 'characterData') {
              processTextNode(rec.target);
            } else if (rec.type === 'childList') {
              for (const n of rec.addedNodes) walk(n);
            } else if (rec.type === 'attributes') {
              processAttrs(rec.target);
            }
          }
        });
        obs.observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
      })
      .catch(() => {});
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();
