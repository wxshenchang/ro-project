import { localizeLogin } from "./login.js";
const RO_COMPANION_ICON = 'iVBORw0KGgoAAAANSUhEUgAAACAAAAAiCAYAAAA+stv/AAAD5ElEQVR42sWXX0xbVRzHP+fe29uW0lJoWXEsDMRFZboQl+1FhxFNNCZO9yA+mTi3yR4Wo4mLM/HNmZhohkumzqgv6oPxxX/RhKe5B2IGiS6IJmaaEQVGLZSWFkov957jQymjlLYUU3aS83B/53fO7/v7nt/53d9PKJQC+PibebZjHH8yUPBtrP145djemhp/55PfimTGes9b9+yviXEhNNYynWfC2A7PAZSSDLz1LJPXfi5gwqi15+t4KLJjlFJdWkgyFx1nfnYKx7aqNqW73DSEW2mKdGB664vWm8PNpQFk0nP88+cIvecGCPU+Bb7gylvZ7H0D6VmiP3zJ5TOv0rG3B9Pj21B3QwBz0+M8cuE93Iee4ca8g53IVhlwoOt+Gg/30+M4jJ77gEj7PRvqahsJk7OThHqPkEgsYy87IGXJ6VKShxt1DocNgroCKVGOxLYcEgmLlsf7SM5MlARbxIB0ljH99TjCxLGXynqqCXi3K8A+f+6YflvR/+s8E0sOAI4tkLqJlLL0GSWfjVRlPUdKDgSMVeMAAUPwXKtnnV756zJKP1wJ0im7eZdbFMncmlqzT+TOKcdimdSR21xiPrrDzdE2Hym70MBXUwuFuqitMnDTE5cm6Al78RmC4fgSxzsauNtv8uLVGIllydO76qk3BIPTi4zNWwWJp4L9MgCkBEfmAq07wr6gOydWcDm2yPNXbpCVudM/vDZXwgkBUvw/Bg6EvKvG85FvOZKsbW8q9Za95coAJF6t2IM6XeQY2gwApW0tCKWSKOkwEksRzRR6ezBcx0t3hWj1aCjpYCDpjdTxRGs9DQYo6axOWeEVVHyGacvhxNB1+jqa8Bkag5NJNCE4sruRzw61MxxLc1udye3+3DWdvDPMC0PjTCxYKwwYWw1CtUpzPGNx8ffpguXRmTTnTYNTXRHuj9yMkYBL5+gdId74ZXIFgKpNHkBJElmLoWhxLWlqYo3eFvOAQFXMhAAj0STRjEXEa67Kvr4ey+0VWu6cagBougsrlcYQDroucJbLg0hnJScu/UFfZzM+l87g33HG4gsrRYmGho2madUxEGxu499L3xK87zGSsRS27ZTNaPGMxcWxyTX1gEB36QSb/Ux8/znBHburA9DU0s6Pp0/Te96kZf+DCLcPVUVJJIRALaWIDX3HT2fP0nnvQ9UBcNcFaNtzkOHX3yQVP7X1mjC0k/auBzBMT/VB6PEF2dnZDZ3dNa2TjXzHks0u8v7AyZoae/nMp8UA8h3KhS9STP11Ned1Dcdrxzo3vgKP18/bH42y3UPku+N8o3DLAKzvWGo9YjOxSv+CW8TAdo//AL1ByIioAfdqAAAAAElFTkSuQmCC';
// Ragnarok Offline v1.8.8 (roBrowserLegacy) 简体中文界面翻译插件（客户端 API v1）
import strings from './strings.js';

const hasOwn = Object.prototype.hasOwnProperty;

const FONT_STYLE_ATTR = 'data-ro-zh-font-style';
const FONT_SCOPE_ATTR = 'data-ro-zh-font-scope';
const BG_STYLE_ATTR = 'data-ro-zh-bg-style';
// 登录与加载背景图保留原比例居中显示（暗色衬底，禁止宽屏拉伸变形）
const BG_ASPECT_CSS = `
.ro-background {
    background-color: #0b0d12 !important;
}
.ro-background[data-ro-tiled="false"] {
    background-size: contain !important;
    background-position: center center !important;
    background-repeat: no-repeat !important;
}
.ro-background[data-ro-tiled="true"] {
    width: min(100vw, calc(100vh * 4 / 3)) !important;
    height: min(100vh, calc(100vw * 3 / 4)) !important;
    left: 50% !important;
    top: 50% !important;
    transform: translate(-50%, -50%) !important;
    display: grid !important;
    grid-template-columns: repeat(4, 1fr) !important;
    grid-template-rows: repeat(3, 1fr) !important;
    box-shadow: 0 0 0 100vmax #0b0d12 !important;
    overflow: hidden !important;
}
.ro-background[data-ro-tiled="true"] > div {
    width: 100% !important;
    height: 100% !important;
    float: none !important;
    background-size: 100% 100% !important;
    background-repeat: no-repeat !important;
}
/* Clamp plugin windows (e.g. Database) inside narrow mobile viewports so the close (×) button stays visible */
@media (max-width: 520px) {
    div[data-plugin][data-window] {
        max-width: calc(100vw - 12px) !important;
        max-height: calc(100dvh - 80px) !important;
        left: 6px !important;
    }
}
`;
// 保留拉丁界面字体，补充主流系统简体中文字体回退栈
const ZH_FONT_STACK = 'Tahoma, Arial, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", "Source Han Sans SC", "WenQuanYi Micro Hei", sans-serif';

// 绝不翻译的非文本展示标签
const SKIP_ALL_TAGS = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE']);
// 含用户输入内容的可编辑表单标签
const EDITABLE_TAGS = new Set(['INPUT', 'TEXTAREA']);
// 以 value 作为按钮标签的非输入型 <input>
const BUTTON_INPUT_TYPES = new Set(['button', 'submit', 'reset']);
// 聊天窗口内允许翻译提示/占位符属性的交互控件
const CONTROL_TAGS = new Set(['BUTTON', 'INPUT', 'SELECT', 'LABEL']);

// 需要翻译的提示、占位符与无障碍标签属性
const TRANSLATABLE_ATTRS = ['title', 'placeholder', 'aria-label', 'alt', 'data-tooltip', 'data-title'];
const OBSERVED_ATTRS = [...TRANSLATABLE_ATTRS, 'value'];
const OBSERVER_OPTIONS = {
    childList: true,
    subtree: true,
    characterData: true,
    attributes: true,
    attributeFilter: OBSERVED_ATTRS,
};

// 聊天类窗口：保留聊天记录与用户输入，仅注入中文字体并翻译控件提示属性
const CHAT_COMPONENT_RE = /^(?:ChatBox|ChatRoom|WhisperBox)(?:V\d+|\d+)?$/i;
// 玩家自定义文本窗口（如聊天室/露天招牌）：仅注入字体，不翻译文本
const PLAYER_TEXT_COMPONENT_RE = /^(?:EntityRoom|EntityName)(?:V\d+|\d+)?$/i;
// 包含角色名或玩家名字段的窗口前缀
const PLAYER_NAME_COMPONENT_RE = /^(?:BasicInfo|CharSelect|Party|Friend|Guild|Trade|ChatRoom|Whisper|Vending|BuyingStore|Mail|Rodex|Entity)/i;

// 显式禁译、聊天区域与玩家名选择器
const NO_TRANSLATE_SELECTOR = '[translate="no"], .notranslate, [data-no-translate]';
const CHAT_AREA_SELECTOR = '[role="log"], [data-chat], [data-chat-message], .chat-log, .chat-message, .chat-messages, .chat-content, .chat_content, .chat-history';
const CHAT_COMPONENT_CONTENT_SELECTOR = '.content, .messages, .message-list, .members, .chat';
const PLAYER_NAME_SELECTOR = '[data-player-name], [data-char-name], [data-character-name], [data-player], [data-username], .player-name, .player_name, .playername, .char-name, .char_name, .charname, .character-name, .character_name, .username, .user-name, .user_name, .nickname, .guild-name, .party-name, .member-name, .friend-name, .sender-name, .recipient-name';
const PLAYER_NAME_LOCAL_SELECTOR = '.name, .member, .members, .master, .leader, .owner, .sender, .receiver, .player, .shopname, .shop_name, .notice';

// 记录已写入的译文，防止重复翻译或循环触发监听
const lastTextMap = new WeakMap();
const lastAttrMap = new WeakMap();

function lookup(key) {
    if (!strings || typeof strings !== 'object' || !hasOwn.call(strings, key)) {
        return null;
    }
    const value = strings[key];
    return typeof value === 'string' && value.length > 0 ? value : null;
}

/**
 * 纯函数：精确翻译字符串并保留首尾空白，未命中时原样返回。
 * @param {string} text
 * @returns {string}
 */
export function translate(text) {
    if (typeof text !== 'string' || !text.trim()) return text;

    const exact = lookup(text);
    if (exact !== null) return exact;

    const match = /^(\s*)([\s\S]*?)(\s*)$/.exec(text);
    if (!match || !match[2]) return text;

    const translated = lookup(match[2]);
    if (translated !== null) return `${match[1]}${translated}${match[3]}`;

    const savedComp = /^Saved companions \((\d+)\)$/.exec(match[2]);
    if (savedComp) return `${match[1]}已保存同伴 (${savedComp[1]})${match[3]}`;

    const dynamic = translateDynamic(match[2]);
    if (dynamic !== null) return `${match[1]}${dynamic}${match[3]}`;

    return text;
}

function translateJobLabel(job) {
    const spaced = job.replace(/([a-z])([A-Z])/g, '$1 $2');
    return lookup(job) ?? lookup(spaced) ?? job;
}

function translateDynamic(core) {
    let m;
    if ((m = /^(.+?) - ready to be reborn$/.exec(core))) {
        return `${m[1]} - 可以转生`;
    }
    if ((m = /^(.+?) - not ready yet: needs base 99 and job 50\.$/.exec(core))) {
        return `${m[1]} - 尚未就绪：需基本等级 99 且职业等级 50。`;
    }
    if ((m = /^Delete (.+?) permanently\?$/.exec(core))) {
        return `永久删除 ${m[1]}？`;
    }
    if ((m = /^Rebirth (.+?) as a High Novice\?$/.exec(core))) {
        return `将 ${m[1]} 转生为进阶初心者？`;
    }
    if ((m = /^Advance (.+?) straight to its transcendent class\?$/.exec(core))) {
        return `让 ${m[1]} 直接晋升为进阶二转职业？`;
    }
    if ((m = /^Skills — (.+?) \(([^)]+)\)$/.exec(core))) {
        return `技能 — ${m[1]}（${translateJobLabel(m[2])}）`;
    }
    if ((m = /^Skills — (.+)$/.exec(core))) {
        return `技能 — ${m[1]}`;
    }
    if ((m = /^(\d+) of (\d+) selected( — using the full class list)?\. Right-click a skill for its description\.$/.exec(core))) {
        const suffix = m[3] ? ' — 当前使用全职业默认列表' : '';
        return `已选 ${m[1]}/${m[2]} 项${suffix}。右键点击技能可查看说明。`;
    }
    if ((m = /^(.+?) · (.+?) job$/.exec(core))) {
        return `${translateJobLabel(m[1])} · ${lookup(m[2]) ?? m[2]}`;
    }
    if ((m = /^(.+?) \(live at Lv\.(\d+)\)$/.exec(core))) {
        return `${translateJobLabel(m[1])}（当前 Lv.${m[2]}）`;
    }
    if ((m = /^(.+?) is down\. Revive it with Resurrection or a Yggdrasil Leaf\.$/.exec(core))) {
        return `${m[1]} 已倒下。请使用复活术或天地树叶子复活。`;
    }
    if ((m = /^Choose which skills (.+?) may use$/.exec(core))) {
        return `选择 ${m[1]} 可使用的技能`;
    }
    if ((m = /^Draft a (.+?) \(always (male|female)\)$/.exec(core))) {
        return `招募 ${translateJobLabel(m[1])}（仅限${m[2] === 'male' ? '男性' : '女性'}）`;
    }
    if ((m = /^Draft a (.+)$/.exec(core))) {
        return `招募 ${translateJobLabel(m[1])}`;
    }
    if ((m = /^Take back: (.+)$/.exec(core))) {
        return `收回：${lookup(m[1]) ?? m[1]}`;
    }
    if ((m = /^Carry as spare: (.+)$/.exec(core))) {
        return `收入备用：${lookup(m[1]) ?? m[1]}`;
    }
    if ((m = /^Put on: (.+)$/.exec(core))) {
        return `穿戴：${m[1]}`;
    }
    if ((m = /^Total: (.+)$/.exec(core))) {
        return `总计：${m[1]}`;
    }
    if ((m = /^You have (.+)$/.exec(core))) {
        return `你当前拥有：${m[1]}`;
    }
    if ((m = /^Not enough: (.+)$/.exec(core))) {
        return `不足：${m[1]}`;
    }
    if ((m = /^No monster called "(.+)"\.$/.exec(core))) {
        return `未找到名为“${m[1]}”的魔物。`;
    }
    if ((m = /^Companions are hired from a Companion Recruiter, beside the healer in each town\.(?: The fee for you is (.+?)\.)? Your saved companions can still be called back from the Party tab\.$/.exec(core))) {
        const fee = m[1] ? `你当前的雇佣费用为 ${m[1]}。` : '';
        return `同伴需在各城镇治疗师旁的同伴招募官处雇佣。${fee}你已保存的同伴仍可在“队伍”页签中重新召唤。`;
    }
    if ((m = /^Hire a companion of your own class tier, at your level\. It joins your party at once\.(?: Fee: (.+?)\.)?( There is nobody to hire for your tier right now\.)?$/.exec(core))) {
        const fee = m[1] ? `费用：${m[1]}。` : '';
        const none = m[2] ? '当前没有与你同阶位的可雇佣同伴。' : '';
        return `雇佣一名与你同阶位、同等级的同伴，它会立即加入你的队伍。${fee}${none}`;
    }
    return null;
}

function isShadowRoot(node) {
    return Boolean(node && node.nodeType === 11 && 'host' in node);
}

function getTag(el) {
    return el?.tagName ? el.tagName.toUpperCase() : '';
}

function matches(el, selector) {
    return Boolean(el && el.nodeType === 1 && typeof el.matches === 'function' && el.matches(selector));
}

function isButtonInput(el) {
    return getTag(el) === 'INPUT' && BUTTON_INPUT_TYPES.has((el.getAttribute('type') || 'text').toLowerCase());
}

function isContentEditableEl(el) {
    if (!el || el.nodeType !== 1) return false;
    if (el.isContentEditable) return true;
    const attr = el.getAttribute?.('contenteditable');
    return attr !== null && attr !== undefined && attr.toLowerCase() !== 'false';
}

function isEditableEl(el) {
    if (!el || el.nodeType !== 1) return false;
    const tag = getTag(el);
    if (tag === 'TEXTAREA') return true;
    if (tag === 'INPUT') return !isButtonInput(el);
    return isContentEditableEl(el);
}

function isNoTranslateEl(el) {
    if (!el || el.nodeType !== 1) return false;
    const attr = el.getAttribute?.('translate');
    if (attr && attr.toLowerCase() === 'no') return true;
    return matches(el, NO_TRANSLATE_SELECTOR);
}

function isPlayerNameEl(el, state) {
    if (!el || el.nodeType !== 1) return false;
    if (matches(el, PLAYER_NAME_SELECTOR)) return true;
    if (/^BasicInfo/.test(state.name) && matches(el, '.event_add_cursor > span.name')) return false;
    return state.hasPlayerNames && matches(el, PLAYER_NAME_LOCAL_SELECTOR);
}

function isChatAreaEl(el, state) {
    if (!el || el.nodeType !== 1) return false;
    if (matches(el, CHAT_AREA_SELECTOR)) return true;
    return state.isChat && matches(el, CHAT_COMPONENT_CONTENT_SELECTOR);
}

// 向上查找祖先元素，支持穿透嵌套 Shadow DOM，但不越过当前组件边界
function getParentEl(node, state) {
    if (!node || node === state.host) return null;
    const parent = node.parentNode;
    if (!parent) return null;
    if (parent.nodeType === 1) return parent;
    if (isShadowRoot(parent) && parent.host && parent.host.nodeType === 1) {
        return parent === state.root ? (state.host.nodeType === 1 ? state.host : null) : parent.host;
    }
    return null;
}

function shouldSkipTextNode(textNode, state) {
    if (state.isChat || state.isPlayerText) return true;

    for (let cur = getParentEl(textNode, state); cur; cur = getParentEl(cur, state)) {
        if (SKIP_ALL_TAGS.has(getTag(cur))) return true;
        if (isEditableEl(cur)) return true;
        if (state.composingTargets.size > 0 && state.composingTargets.has(cur)) return true;
        if (isNoTranslateEl(cur) || isChatAreaEl(cur, state) || isPlayerNameEl(cur, state)) return true;
    }
    return false;
}

function canTranslateElementAttrs(el, state) {
    if (!el || el.nodeType !== 1 || state.isPlayerText) return 'skip';
    const tag = getTag(el);
    if (SKIP_ALL_TAGS.has(tag)) return 'skip';
    if (state.isChat && !CONTROL_TAGS.has(tag)) return 'skip';

    const selfIsEditableControl = EDITABLE_TAGS.has(tag);
    let composing = false;

    for (let cur = el; cur; cur = getParentEl(cur, state)) {
        if (SKIP_ALL_TAGS.has(getTag(cur))) return 'skip';
        if (isNoTranslateEl(cur) || isChatAreaEl(cur, state)) return 'skip';
        if (isPlayerNameEl(cur, state) && !(cur === el && selfIsEditableControl)) {
            return 'skip';
        }
        if (state.composingTargets.size > 0 && state.composingTargets.has(cur)) {
            composing = true;
        }
    }

    return composing ? 'defer' : 'allow';
}

function translateTextNode(node, state) {
    if (!node || node.nodeType !== 3) return;
    const current = node.nodeValue;
    if (!current || !current.trim()) return;
    if (lastTextMap.get(node) === current) return;
    if (shouldSkipTextNode(node, state)) return;

    let next = translate(current);
    if (state.name === 'ragnarok-controls') {
        const directions = {up:'上', down:'下', left:'左', right:'右'};
        next = translate(current.replace(/\s+/g, ' ')).replace(/^(up|down|left|right): /, (_, key) => directions[key] + '：')
            .replace(/^Press a letter, number or arrow for (up|down|left|right)\. Escape cancels\.$/,
                (_, key) => '请为“' + directions[key] + '”按下字母、数字或方向键。按 Esc 取消。');
    }
    if (next !== current) {
        lastTextMap.set(node, next);
        node.nodeValue = next;
    }
}

function translateAttr(el, attr) {
    if (attr === 'value' && !isButtonInput(el)) return;
    if (attr !== 'value' && !TRANSLATABLE_ATTRS.includes(attr)) return;
    if (!el.hasAttribute(attr)) return;

    const current = el.getAttribute(attr);
    if (!current || !current.trim()) return;

    let cache = lastAttrMap.get(el);
    if (cache?.get(attr) === current) return;

    const next = translate(current);
    if (next !== current) {
        if (!cache) {
            cache = new Map();
            lastAttrMap.set(el, cache);
        }
        cache.set(attr, next);
        el.setAttribute(attr, next);
        if (attr === 'value' && el.value === current) {
            el.value = next;
        }
    }
}

function translateElementAttrs(el, state, attrName = null) {
    const status = canTranslateElementAttrs(el, state);
    if (status === 'defer') {
        state.deferredElements.add(el);
        return;
    }
    if (status !== 'allow') return;

    if (attrName) {
        translateAttr(el, attrName);
        return;
    }
    for (const attr of TRANSLATABLE_ATTRS) {
        translateAttr(el, attr);
    }
    if (isButtonInput(el)) {
        translateAttr(el, 'value');
    }
}

function getEventTarget(event) {
    if (!event) return null;
    if (typeof event.composedPath === 'function') {
        const path = event.composedPath();
        if (path && path.length > 0) return path[0];
    }
    return event.target ?? null;
}

// 监听输入法组合态，避免在 IME 拼写期间修改当前输入节点
function bindImeListeners(target, state) {
    if (!target || typeof target.addEventListener !== 'function') return;

    const onStart = (event) => {
        const el = getEventTarget(event);
        if (el) state.composingTargets.add(el);
    };
    const onEnd = (event) => {
        const el = getEventTarget(event);
        if (!el || !state.composingTargets.delete(el)) return;
        if (state.composingTargets.size === 0 && state.deferredElements.size > 0) {
            const pending = Array.from(state.deferredElements);
            state.deferredElements.clear();
            for (const item of pending) {
                translateElementAttrs(item, state);
            }
        }
    };

    target.addEventListener('compositionstart', onStart, true);
    target.addEventListener('compositionend', onEnd, true);
    target.addEventListener('blur', onEnd, true);

    state.listeners.push(() => {
        target.removeEventListener('compositionstart', onStart, true);
        target.removeEventListener('compositionend', onEnd, true);
        target.removeEventListener('blur', onEnd, true);
    });
}

// 为组件根（Shadow DOM 或普通容器）注入中文字体回退样式
function injectFontStyle(root, state) {
    if (!root || state.styledRoots.has(root)) return;
    const doc = root.ownerDocument || (typeof document !== 'undefined' ? document : null);
    if (!doc) return;

    const style = doc.createElement('style');
    style.setAttribute(FONT_STYLE_ATTR, '');

    if (isShadowRoot(root)) {
        style.textContent =
            `:host, *:not(code):not(pre):not(kbd):not(samp) { font-family: ${ZH_FONT_STACK} !important; }\n` +
            `::slotted(*) { font-family: ${ZH_FONT_STACK} !important; }`;
    } else if (root.nodeType === 1) {
        root.setAttribute(FONT_SCOPE_ATTR, '');
        state.scopedElements.add(root);
        style.textContent = `[${FONT_SCOPE_ATTR}], [${FONT_SCOPE_ATTR}] *:not(code):not(pre):not(kbd):not(samp) { font-family: ${ZH_FONT_STACK} !important; }`;
    } else {
        return;
    }

    root.append(style);
    state.styledRoots.add(root);
    state.styles.add(style);
}

function attachRoot(root, state) {
    injectFontStyle(root, state);
    if (state.isPlayerText || state.observedRoots.has(root)) return;

    state.observedRoots.add(root);
    bindImeListeners(root, state);
    if (state.observer) {
        state.observer.observe(root, OBSERVER_OPTIONS);
    }
}

function walkChildren(parent, state, states) {
    for (let child = parent.firstChild; child; child = child.nextSibling) {
        walkNode(child, state, states);
    }
}

// 仅修改纯文本节点与目标属性，完整保留原有 HTML 节点结构
function walkNode(node, state, states) {
    if (!node) return;
    const type = node.nodeType;

    if (type === 3) {
        translateTextNode(node, state);
        return;
    }
    if (type === 1) {
        if (node !== state.host && states.has(node)) return;
        const tag = getTag(node);
        if (SKIP_ALL_TAGS.has(tag)) return;

        translateElementAttrs(node, state);

        if (node.shadowRoot && node.shadowRoot !== state.root) {
            attachRoot(node.shadowRoot, state);
            walkChildren(node.shadowRoot, state, states);
        }

        if (EDITABLE_TAGS.has(tag)) return;
        walkChildren(node, state, states);
        return;
    }
    if (type === 11) {
        walkChildren(node, state, states);
    }
}

function handleMutations(records, state, states) {
    if (state.disposed) return;

    const addedNodes = new Set();
    const textNodes = new Set();
    const attrPairs = new Map();

    for (const record of records) {
        if (record.type === 'childList') {
            for (const node of record.addedNodes) {
                addedNodes.add(node);
            }
        } else if (record.type === 'characterData') {
            textNodes.add(record.target);
        } else if (record.type === 'attributes' && record.attributeName) {
            let attrs = attrPairs.get(record.target);
            if (!attrs) {
                attrs = new Set();
                attrPairs.set(record.target, attrs);
            }
            attrs.add(record.attributeName);
        }
    }

    for (const node of addedNodes) {
        walkNode(node, state, states);
    }
    for (const textNode of textNodes) {
        translateTextNode(textNode, state);
    }
    for (const [el, attrs] of attrPairs) {
        for (const attr of attrs) {
            translateElementAttrs(el, state, attr);
        }
    }
}

// 兼容读取初始化前已挂载的 UI 组件列表
function getMountedComponents(api) {
    const snapshot = typeof api?.snapshot === 'function' ? api.snapshot() : null;
    const source = snapshot?.ui?.components ?? snapshot?.ui ?? snapshot?.components ?? snapshot?.windows;
    if (!source) return [];
    if (Array.isArray(source)) return source;
    if (typeof source[Symbol.iterator] === 'function' && typeof source !== 'string') {
        return Array.from(source, (item) => (Array.isArray(item) ? item[1] : item));
    }
    if (typeof source === 'object') return Object.values(source);
    return [];
}

export default function initialize(parameters, api) {
    if (api?.version !== 1) {
        throw new Error('简体中文界面翻译插件需要客户端 API 1');
    }

    let disposed = false;
    const states = new Map();

    const mountComponent = (component) => {
        if (disposed || !component || typeof component !== 'object') return;
        const host = component.host ?? component.root;
        const root = component.root ?? component.host?.shadowRoot ?? component.host;
        if (!host || !root || states.has(host)) return;

        const name = typeof component.name === 'string' ? component.name : '';
        const state = {
            name,
            host,
            root,
            isChat: CHAT_COMPONENT_RE.test(name),
            isPlayerText: PLAYER_TEXT_COMPONENT_RE.test(name),
            hasPlayerNames: PLAYER_NAME_COMPONENT_RE.test(name),
            observer: null,
            styles: new Set(),
            styledRoots: new WeakSet(),
            observedRoots: new WeakSet(),
            scopedElements: new Set(),
            composingTargets: new Set(),
            deferredElements: new Set(),
            listeners: [],
            disposed: false,
        };

        const Observer = root.ownerDocument?.defaultView?.MutationObserver ?? globalThis.MutationObserver;
        if (typeof Observer === 'function' && !state.isPlayerText) {
            state.observer = new Observer((records) => handleMutations(records, state, states));
        }

        states.set(host, state);
        if (root.querySelector("#WinLogin")) localizeLogin(root);
        if (name === 'NpcMenu') {
            for (const [sel, text] of [['.btn.ok', '确定'], ['.btn.cancel', '取消']]) {
                const btn = root.querySelector(sel);
                if (!btn) continue;
                btn.textContent = text;
                btn.setAttribute('aria-label', text);
                btn.title = text;
            }
            let npcMenuStyle = root.querySelector('style[data-id="zh-npcmenu-buttons"]');
            if (!npcMenuStyle) {
                npcMenuStyle = document.createElement('style');
                npcMenuStyle.dataset.id = 'zh-npcmenu-buttons';
                root.appendChild(npcMenuStyle);
            }
            npcMenuStyle.textContent = `
#NpcMenu .btn.ok, #NpcMenu .btn.cancel {
  background-image: none !important;
  background-color: #f2ede0 !important;
  border: 1px solid #8a795a !important;
  border-radius: 5px !important;
  color: #2c251b !important;
  font: 600 12px "Microsoft YaHei", "PingFang SC", sans-serif !important;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  box-sizing: border-box !important;
  padding: 0 8px !important;
  min-width: 56px !important;
  width: auto !important;
  height: 24px !important;
  line-height: 24px !important;
}
#NpcMenu .btn.ok { right: 68px !important; }
#NpcMenu .btn.cancel { right: 4px !important; }
`;
        }
        if (/^BasicInfo/i.test(name)) {
            let companionStyle = root.querySelector('style[data-id="zh-companion-icon"]');
            if (!companionStyle) {
                companionStyle = document.createElement('style');
                companionStyle.dataset.id = 'zh-companion-icon';
                root.appendChild(companionStyle);
            }
            companionStyle.textContent = `#companion { background-image: url("data:image/png;base64,${RO_COMPANION_ICON}") !important; background-size: 32px 34px !important; background-position: center !important; background-repeat: no-repeat !important; }`;
            const companionBtn = root.querySelector('#companion');
            if (companionBtn) {
                const iconUrl = `url("data:image/png;base64,${RO_COMPANION_ICON}")`;
                const keepCompanionIcon = () => {
                    companionBtn.style.setProperty('background-image', iconUrl, 'important');
                    companionBtn.style.setProperty('background-size', '32px 34px', 'important');
                    companionBtn.style.setProperty('background-position', 'center', 'important');
                    companionBtn.style.setProperty('background-repeat', 'no-repeat', 'important');
                };
                keepCompanionIcon();
                for (const ev of ['mouseover', 'mouseout', 'mouseenter', 'mouseleave', 'mousedown', 'mouseup', 'mousemove']) {
                    companionBtn.addEventListener(ev, keepCompanionIcon);
                }
            }
        }
        if (name === 'ragnarok-controls' || name === 'ragnarok-mobile') {
            let buttonStyle = root.querySelector('style[data-id="zh-float-buttons"]');
            if (!buttonStyle) {
                buttonStyle = document.createElement('style');
                buttonStyle.dataset.id = 'zh-float-buttons';
                root.appendChild(buttonStyle);
            }
            buttonStyle.textContent = name === 'ragnarok-controls'
                ? '#open{min-height:44px!important;padding:8px 12px!important;font-size:14px!important;opacity:1!important;}'
                : '#displayButton{position:fixed!important;top:calc(env(safe-area-inset-top) + 206px)!important;bottom:auto!important;right:calc(env(safe-area-inset-right) + 145px)!important;left:auto!important;min-height:44px!important;min-width:44px!important;padding:9px!important;font-size:14px!important;line-height:24px!important;opacity:1!important;background:#f7f0df!important;color:#312a1d!important;border:1px solid #b4a27e!important;border-radius:6px!important;box-sizing:border-box!important;}';
            if (name === 'ragnarok-controls') {
                host.style.setProperty('top', 'calc(env(safe-area-inset-top) + 156px)', 'important');
                host.style.setProperty('right', 'calc(env(safe-area-inset-right) + 145px)', 'important');
            }
        }
        if (/^Char(Create|Select)/i.test(name)) labelCharacterControls(root,state);
        if (/^CharCreate/i.test(name)) {
            const nameInput = root.querySelector('#char_name');
            if (nameInput) {
                nameInput.title = '中文最多 7 个字，英文/数字最多 23 个字符';
                const clampName = () => {
                    const enc = new TextEncoder();
                    let v = Array.from(nameInput.value);
                    while (v.length && enc.encode(v.join('')).length > 23) v.pop();
                    const out = v.join('');
                    if (out !== nameInput.value) nameInput.value = out;
                };
                nameInput.addEventListener('input', clampName);
                state.listeners.push(() => nameInput.removeEventListener('input', clampName));
            }
        }

        if (/^Quest|^CashShopIcon/.test(name)) {
            const style = document.createElement('style');
            style.textContent = `
                .quest-info-bottom-btn, .close-quest-container-btn, .cashshop-icon { position:relative }
                .quest-info-bottom-btn::after, .close-quest-container-btn::after, .cashshop-icon::after {
                    content:"关闭"; position:absolute; inset:1px; display:grid; place-items:center;
                    background:linear-gradient(#fff,#dedfe4); color:#222; border-radius:3px;
                    font:12px "Microsoft YaHei",sans-serif; pointer-events:none;
                }
                .cashshop-icon::after { content:"商城"; inset:1px 1px auto; height:19px; background:#4457ad; color:white }
            `;
            root.append(style);
            state.styles.add(style);
        }

        if (/^NpcBox$/i.test(name)) {
            const npcBoxStyle = document.createElement('style');
            npcBoxStyle.textContent = `
                /* 将旧式 <font size=N> 拉回正常字号，避免 NpcBox 对话框文字巨大化 */
                font[size] { font-size: 1em !important; line-height: 1.4 !important; }
                #NpcBox .btn { position: relative; }
                #NpcBox .btn.next::after, #NpcBox .btn.close::after {
                    position: absolute; inset: 1px; display: grid; place-items: center;
                    background: linear-gradient(#fff,#dedfe4); color: #222; border-radius: 2px;
                    font: 10px "Microsoft YaHei", sans-serif; pointer-events: none;
                }
                #NpcBox .btn.next::after { content: "下一步"; }
                #NpcBox .btn.close::after { content: "关闭"; }
            `;
            root.append(npcBoxStyle);
            state.styles.add(npcBoxStyle);
        }

        if (/^NpcStore/i.test(name)) {
            const npcStoreStyle = document.createElement('style');
            npcStoreStyle.textContent = `
                /* 商品名称、数量、价格改为弹性行布局，任意位数都不再互相覆盖 */
                #NpcStore .content .item:has(> .amount:not(:empty)) {
                    display: flex !important; align-items: center !important; gap: 3px;
                    padding-left: 4px !important; padding-right: 16px !important;
                    height: 32px !important; padding-top: 0 !important;
                }
                #NpcStore .content .item:has(> .amount:not(:empty)) > .icon { position: static !important; flex: 0 0 24px; width: 24px !important; height: 24px !important; margin: 0; }
                #NpcStore .content .item:has(> .amount:not(:empty)) > .amount { position: static !important; flex: 0 0 auto; left: auto !important; right: auto !important; text-align: right; white-space: nowrap; }
                #NpcStore .content .item:has(> .amount:not(:empty)) > .name { position: static !important; flex: 1 1 auto; min-width: 0; width: auto !important; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
                #NpcStore .content .item:has(> .amount:not(:empty)) > .price { position: static !important; flex: 0 0 auto; text-align: right; white-space: nowrap; }
                #NpcStore .content .item:has(> .amount:not(:empty)) > .unity { position: static !important; flex: 0 0 10px; width: 10px !important; }
            `;
            root.append(npcStoreStyle);
            state.styles.add(npcStoreStyle);
        }

        if (/^CashShop/i.test(name)) {
            const cashShopStyle = document.createElement('style');
            cashShopStyle.textContent = `
                /* 长道具名限制两行并裁切，避免挤到下方数量/价格 */
                #CashShop .item-desc-top { height: 20px !important; line-height: 10px !important; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; word-break: break-all; }
                #CashShop .panel-content .panel-items .item .top-con { height: 24px !important; line-height: 12px !important; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; word-break: break-all; padding-top: 1px !important; padding-bottom: 1px !important; }
            `;
            root.append(cashShopStyle);
            state.styles.add(cashShopStyle);
        }

        if (/^SkillList/i.test(name)) {
            const skillListStyle = document.createElement('style');
            skillListStyle.textContent = `
                #SkillListV2 .btn.apply, #SkillListV2 .btn.reset { position: relative; display: block !important; }
                #SkillListV2 .btn.apply::after, #SkillListV2 .btn.reset::after {
                    content: attr(data-ro-label); position: absolute; inset: 0; display: grid; place-items: center;
                    font: 10px "Microsoft YaHei", sans-serif; color: #1c2b44; pointer-events: none;
                    text-shadow: 0 0 2px #fff, 0 0 2px #fff, 0 0 2px #fff;
                }
            `;
            root.append(skillListStyle);
            state.styles.add(skillListStyle);
            const tag = () => {
                const a = root.querySelector('#SkillListV2 .btn.apply');
                const r = root.querySelector('#SkillListV2 .btn.reset');
                if (a) a.setAttribute('data-ro-label', '应用');
                if (r) r.setAttribute('data-ro-label', '重置');
            };
            tag();
            if (state.observer) {
                const mo = new MutationObserver(tag);
                mo.observe(root, { childList: true, subtree: true });
                state.listeners.push(() => mo.disconnect());
            }
        }

        if (name === 'ragnarok-controls') {
            const ctrlStyle = document.createElement('style');
            ctrlStyle.textContent = 'dialog .footer{position:sticky!important;bottom:-20px!important;background:inherit!important;padding:10px 0 8px!important;border-top:1px solid rgba(138,121,90,0.35)!important;z-index:2!important;}';
            root.append(ctrlStyle);
            state.styles.add(ctrlStyle);
        }

        // 按组件挂载观察器与字体样式，不观察全局文档
        attachRoot(root, state);
        if (host !== root && !state.isPlayerText) {
            bindImeListeners(host, state);
            if (state.observer && !state.observedRoots.has(host)) {
                state.observedRoots.add(host);
                state.observer.observe(host, OBSERVER_OPTIONS);
            }
        }

        if (!state.isPlayerText) {
            walkNode(root, state, states);
            if (host !== root) {
                walkNode(host, state, states);
            }
        }
    };

    const unmountByHost = (host) => {
        const state = host ? states.get(host) : null;
        if (!state) return;

        state.disposed = true;
        state.observer?.disconnect();
        state.observer = null;

        for (const removeListener of state.listeners) {
            removeListener();
        }
        state.listeners.length = 0;

        for (const style of state.styles) {
            style.remove();
        }
        state.styles.clear();

        for (const el of state.scopedElements) {
            el.removeAttribute(FONT_SCOPE_ATTR);
        }
        state.scopedElements.clear();

        state.composingTargets.clear();
        state.deferredElements.clear();
        states.delete(host);
    };

    const unmountComponent = (component) => {
        unmountByHost(component?.host ?? component?.root);
    };

    let bgStyleEl = null;
    if (typeof document !== 'undefined' && document.head) {
        bgStyleEl = document.head.querySelector(`style[${BG_STYLE_ATTR}="1"]`);
        if (!bgStyleEl) {
            bgStyleEl = document.createElement('style');
            bgStyleEl.setAttribute(BG_STYLE_ATTR, '1');
            bgStyleEl.textContent = BG_ASPECT_CSS;
            document.head.append(bgStyleEl);
        }
    }

    // Built-in & plugin windows mounted outside the game UI component tree.
    function mountExtras() {
        for (const name of ['ragnarok-controls', 'ragnarok-mobile']) {
            const host = document.getElementById(name);
            if (host?.shadowRoot) mountComponent({name, host, root:host.shadowRoot});
        }
        for (const host of document.querySelectorAll('div[data-plugin][data-window]')) {
            if (host.shadowRoot) mountComponent({name: `plugin:${host.dataset.window}`, host, root: host.shadowRoot});
        }
    }
    mountExtras();
    const unsubMap = api.on('map:enter', mountExtras);
    const unsubAppend = api.on('ui:append', mountComponent);
    const unsubRemove = api.on('ui:remove', unmountComponent);

    for (const component of getMountedComponents(api)) {
        mountComponent(component);
    }

    api.cleanup(() => {
        disposed = true;
        if (bgStyleEl) {
            bgStyleEl.remove();
            bgStyleEl = null;
        }
        if (typeof unsubMap === 'function') unsubMap();
        if (typeof unsubAppend === 'function') unsubAppend();
        if (typeof unsubRemove === 'function') unsubRemove();
        for (const host of Array.from(states.keys())) {
            unmountByHost(host);
        }
        states.clear();
    });
}


// 部分角色窗口使用图片按钮，保留原有元素、事件和键盘操作。
function labelCharacterControls(root, state) {
    const input = root.querySelector('#char_name');
    if (input) {
        input.placeholder = '角色名';
        input.setAttribute('aria-label', '角色名');
    }
    for (const [key, label] of Object.entries({
        ok:'进入', cancel:'取消', make:'创建', return:'返回', delete:'删除',
        canceldelete:'取消删除', finaldelete:'确认删除'
    })) {
        for (const node of root.querySelectorAll('.btn.' + key)) {
            node.setAttribute('aria-label', label);
            node.title = label;
            node.dataset.roLabel = label;
            // In mobile-ui flex rows (.btns .btn uses position:static!important), ensure
            // any ::after overlay stays confined inside its own button and never covers siblings.
            if (typeof getComputedStyle === 'function' && getComputedStyle(node).position === 'static') {
                node.style.setProperty('position', 'relative', 'important');
            }
        }
    }
    const style = document.createElement('style');
    style.textContent = '[data-ro-label]:empty::after{content:attr(data-ro-label);position:absolute;inset:0;display:grid;place-items:center;background:#245887;color:white;border-radius:4px;font:12px "Microsoft YaHei",sans-serif;pointer-events:none}';
    root.append(style);
    state.styles.add(style);
}
