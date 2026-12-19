// RO Project — 养老任务助手模组 (ro-quest-helper)
// 功能：任务详细攻略卡片、交付NPC坐标、一键地面寻路、一键直达传送、
//       安全一键完成/放弃任务（主线防误操作确认）以及无用任务道具一键清理。

export function stripRoMarkup(text) {
    if (!text) return '';
    return String(text)
        .replace(/<NAVI>([^<]+)<INFO>[^<]*<\/INFO><\/NAVI>/g, '$1')
        .replace(/<ITEM>([^<]+)<INFO>[^<]*<\/INFO><\/ITEM>/g, '$1')
        .replace(/\^[0-9a-fA-F]{6}/g, '')
        .replace(/\s+\n/g, '\n')
        .trim();
}

/**
 * Pure helper: identify obsolete pure quest-only items in inventory.
 * Never selects items needed by any currently active quest or items outside the whitelist.
 */
export function findObsoleteQuestItems(activeQuests, inventoryCounts, questOnlyItems) {
    const activeQuestIds = new Set();
    const protectedItemIds = new Set();
    for (const q of activeQuests || []) {
        if (!q || q.active === 0) continue;
        activeQuestIds.add(Number(q.id));
        for (const it of q.guideItems || []) protectedItemIds.add(String(it.id));
        for (const bid of q.boundItems || []) protectedItemIds.add(String(bid));
    }
    const obsolete = [];
    for (const [idStr, count] of Object.entries(inventoryCounts || {})) {
        if (!count || count <= 0) continue;
        const meta = questOnlyItems?.[idStr];
        if (!meta) continue;
        if (protectedItemIds.has(idStr)) continue;
        const linked = Array.isArray(meta.quests) ? meta.quests : [];
        if (linked.some((qid) => activeQuestIds.has(Number(qid)))) continue;
        obsolete.push({
            id: Number(idStr),
            name: meta.name || `道具#${idStr}`,
            count: Number(count),
            questTitles: Array.isArray(meta.questTitles) ? meta.questTitles.slice(0, 2) : [],
        });
    }
    obsolete.sort((a, b) => a.id - b.id);
    return obsolete;
}

/**
 * Pure helper: compute bound items safe to clean when a specific quest is finished/abandoned
 * (excludes items still needed by any OTHER active quest).
 */
export function safeBoundItemsForQuest(quest, allActiveQuests, inventoryCounts) {
    if (!quest || !Array.isArray(quest.boundItems) || quest.boundItems.length === 0) return [];
    const neededElsewhere = new Set();
    for (const other of allActiveQuests || []) {
        if (!other || other.id === quest.id || other.active === 0) continue;
        for (const it of other.guideItems || []) neededElsewhere.add(Number(it.id));
        for (const bid of other.boundItems || []) neededElsewhere.add(Number(bid));
    }
    return quest.boundItems.filter((id) => {
        const cnt = Number(inventoryCounts?.[String(id)] || 0);
        return cnt > 0 && !neededElsewhere.has(Number(id));
    });
}

export function sortQuestsForDisplay(quests, currentMap = '') {
    const cur = String(currentMap || '').toLowerCase();
    return [...(quests || [])].sort((a, b) => {
        const aHere = cur && ((a.npc?.map === cur) || (a.guideHunts || []).some((h) => h.map === cur)) ? 1 : 0;
        const bHere = cur && ((b.npc?.map === cur) || (b.guideHunts || []).some((h) => h.map === cur)) ? 1 : 0;
        if (aHere !== bHere) return bHere - aHere;
        if (a.active !== b.active) return b.active - a.active;
        return a.id - b.id;
    });
}

export const AVAIL_CATEGORIES = [
    { id: 0, label: '全部' },
    { id: 1, label: '新手学院' },
    { id: 2, label: '乐园团' },
    { id: 3, label: '主线' },
    { id: 4, label: '支线' },
];

/**
 * Pure helper: filter and rank startable quests for the player's current level,
 * excluding any quest already in the player's quest log or confirmed completed by server.
 */
export function filterAvailableQuests(
    allAvail,
    activeQuests,
    playerLv = 1,
    catFilter = 0,
    keyword = '',
    currentMap = '',
    serverStatusMap = null
) {
    const lv = Math.max(1, Number(playerLv) || 1);
    const cat = Number(catFilter) || 0;
    const kw = String(keyword || '').trim().toLowerCase();
    const cur = String(currentMap || '').toLowerCase();

    const activeIds = new Set();
    for (const q of activeQuests || []) {
        if (q && q.id != null) activeIds.add(Number(q.id));
    }

    const isFit = (q) => q.minLv <= lv && (q.maxLv === 0 || lv <= q.maxLv);

    const out = [];
    for (const q of allAvail || []) {
        if (!q || activeIds.has(Number(q.id))) continue;
        if (serverStatusMap && serverStatusMap.get(Number(q.id)) === false) continue;
        if (cat > 0 && q.cat !== cat) continue;

        if (kw) {
            const hay = [q.title, q.summary, q.npc?.name, q.npc?.mapName, q.npc?.map]
                .filter(Boolean).join(' ').toLowerCase();
            if (!hay.includes(kw)) continue;
        } else if (cat === 0) {
            // In "全部" without keyword, focus on level-appropriate quests (within +5 levels)
            if (q.minLv > lv + 5) continue;
            if (q.maxLv > 0 && lv > q.maxLv + 10) continue;
        }

        out.push(q);
    }

    const catOrder = lv <= 20 ? { 1: 0, 2: 1, 3: 2, 4: 3 } : { 2: 0, 3: 1, 4: 2, 1: 3 };
    out.sort((a, b) => {
        const aFit = isFit(a) ? 1 : 0;
        const bFit = isFit(b) ? 1 : 0;
        if (aFit !== bFit) return bFit - aFit;

        const aHere = cur && a.npc?.map === cur ? 1 : 0;
        const bHere = cur && b.npc?.map === cur ? 1 : 0;
        if (aHere !== bHere) return bHere - aHere;

        if (lv <= 20) {
            const ao = catOrder[a.cat] ?? 9;
            const bo = catOrder[b.cat] ?? 9;
            if (ao !== bo) return ao - bo;
            if (a.minLv !== b.minLv) return a.minLv - b.minLv;
        } else {
            // Prefer quests whose minLv is closest to current player level (higher minLv first when <= lv)
            const aDist = a.minLv <= lv ? (lv - a.minLv) : (a.minLv - lv + 200);
            const bDist = b.minLv <= lv ? (lv - b.minLv) : (b.minLv - lv + 200);
            if (aDist !== bDist) return aDist - bDist;
            const ao = catOrder[a.cat] ?? 9;
            const bo = catOrder[b.cat] ?? 9;
            if (ao !== bo) return ao - bo;
        }
        return a.id - b.id;
    });
    return out;
}

const STYLE = `
:host {
    position: fixed;
    right: calc(env(safe-area-inset-right) + 145px);
    top: calc(env(safe-area-inset-top) + 126px);
    z-index: 9001;
    font: 13px/1.45 -apple-system, BlinkMacSystemFont, "Microsoft YaHei", "PingFang SC", sans-serif;
    color: #2c251b;
    user-select: none;
}
.launcher {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    border: 1px solid #8a795a;
    border-radius: 5px;
    background: rgba(246, 240, 223, 0.92);
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.28);
    padding: 3px 9px;
    font: bold 12px/1.3 inherit;
    color: #2c251b;
    cursor: pointer;
}
.launcher.hidden { display: none; }
.launcher:hover { background: #ebe1c8; }
.launcher .dot {
    display: inline-block;
    padding: 0 5px;
    border-radius: 999px;
    background: #c67c18;
    color: #fff;
    font-size: 11px;
    line-height: 1.4;
}

.panel {
    position: fixed;
    left: 20px;
    top: 72px;
    width: 430px;
    max-width: calc(100vw - 24px);
    max-height: calc(100dvh - 100px);
    display: flex;
    flex-direction: column;
    background: #fff9ec;
    border: 1px solid #8a795a;
    border-radius: 10px;
    box-shadow: 0 12px 30px rgba(0, 0, 0, 0.36);
    overflow: hidden;
}
.panel.hidden { display: none; }
.head {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 9px 12px;
    background: #efe4ca;
    border-bottom: 1px solid #d4c4a2;
    cursor: move;
}
.head h3 { margin: 0; font-size: 14px; font-weight: 700; }
.head-actions { margin-left: auto; display: flex; align-items: center; gap: 6px; }
.small-btn {
    border: 1px solid #a09276;
    background: #f6f0df;
    color: #322b1d;
    border-radius: 5px;
    padding: 2px 8px;
    font-size: 12px;
    cursor: pointer;
}
.small-btn:hover { background: #e8ddc1; }
.close-btn {
    border: 0;
    background: transparent;
    font-size: 18px;
    line-height: 1;
    color: #5c4e36;
    cursor: pointer;
    padding: 0 4px;
}
.close-btn:hover { color: #111; }

.tabs {
    display: flex;
    background: #f3ead5;
    border-bottom: 1px solid #d8caa9;
}
.tab {
    flex: 1;
    border: 0;
    border-bottom: 2px solid transparent;
    background: transparent;
    padding: 7px 10px;
    font: 600 12px inherit;
    color: #5c4e36;
    cursor: pointer;
}
.tab.active {
    color: #1f4e8c;
    border-bottom-color: #1f4e8c;
    background: #fff9ec;
}

.toolbar {
    display: flex;
    gap: 6px;
    padding: 8px 10px 6px;
    border-bottom: 1px solid #eadec2;
}
.toolbar input {
    flex: 1;
    border: 1px solid #b5a484;
    border-radius: 5px;
    background: #fffdf7;
    color: #2c251b;
    padding: 4px 8px;
    font: 12px inherit;
    user-select: text;
}
.toast {
    padding: 5px 10px;
    font-size: 12px;
    background: #e8f4fd;
    color: #0d47a1;
    border-bottom: 1px solid #c5dff6;
}
.toast.warn { background: #fff3cd; color: #8a5a00; border-bottom-color: #f0d78c; }
.toast.ok { background: #e8f5e9; color: #1b5e20; border-bottom-color: #c8e6c9; }
.toast.hidden { display: none; }

.list {
    padding: 8px 10px 10px;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 8px;
    min-height: 140px;
}
.empty {
    text-align: center;
    color: #7b6c52;
    padding: 28px 12px;
    font-size: 12px;
}

.card {
    border: 1px solid #d8caa9;
    border-radius: 7px;
    background: #fffdf7;
    padding: 8px 10px;
    display: flex;
    flex-direction: column;
    gap: 5px;
}
.card-head {
    display: flex;
    align-items: center;
    gap: 5px;
    flex-wrap: wrap;
}
.card-title { font-weight: 700; font-size: 13px; color: #241d12; }
.tag {
    font-size: 10px;
    font-weight: 600;
    padding: 1px 6px;
    border-radius: 999px;
}
.tag.here { background: #d6eaf8; color: #1b4f72; }
.tag.chain { background: #fdebd0; color: #9c640c; }
.tag.solo { background: #d5f5e3; color: #196f3d; }
.tag.lv { background: #ede7f6; color: #4527a0; }
.tag.cat1 { background: #e8f5e9; color: #1b5e20; }
.tag.cat2 { background: #e3f2fd; color: #0d47a1; }
.tag.cat3 { background: #fff3e0; color: #e65100; }
.tag.cat4 { background: #f3e5f5; color: #6a1b9a; }
.cat-bar {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 5px;
    padding: 6px 10px;
    background: #faf3e1;
    border-bottom: 1px solid #eadec2;
}
.cat-bar.hidden { display: none; }
.cat-pill {
    border: 1px solid #c5b595;
    background: #fffdf7;
    color: #5c4e36;
    border-radius: 999px;
    padding: 2px 9px;
    font: 600 11px inherit;
    cursor: pointer;
}
.cat-pill:hover { background: #efe4ca; }
.cat-pill.active {
    background: #1f4e8c;
    border-color: #1f4e8c;
    color: #fff;
}
.lv-badge {
    margin-left: auto;
    font-size: 11px;
    font-weight: 700;
    color: #5c4e36;
}
.card-summary { font-size: 12px; color: #4d4230; }
.card-desc {
    font-size: 11px;
    color: #74654a;
    white-space: pre-line;
    max-height: 62px;
    overflow-y: auto;
}
.meta-line {
    font-size: 12px;
    color: #2f281c;
    display: flex;
    flex-wrap: wrap;
    gap: 4px 10px;
}
.meta-line b { color: #5c4e36; font-weight: 600; }
.done-txt { color: #1e7e34; font-weight: 700; }
.need-txt { color: #b25000; font-weight: 600; }
.item-src-list {
    display: flex;
    flex-direction: column;
    gap: 4px;
    padding: 4px 6px;
    border-radius: 5px;
    background: #f8f2e2;
    border: 1px solid #e6dabf;
    font-size: 11px;
}
.item-src-row {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
}
.item-src-hint { color: #5c4e36; }
.mini-go {
    margin-left: auto;
    border: 1px solid #2e7d32;
    background: #e8f5e9;
    color: #1b5e20;
    border-radius: 4px;
    padding: 1px 6px;
    font-size: 10px;
    font-weight: 600;
    cursor: pointer;
}
.mini-go:hover { background: #d0ebd2; }

.card-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
    margin-top: 2px;
}
.act-btn {
    border: 1px solid #a09276;
    background: #f6f0df;
    color: #2c251b;
    border-radius: 5px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
}
.act-btn:hover { background: #e8ddc1; }
.act-btn.navi { border-color: #2e77b5; background: #e8f3fc; color: #154e82; }
.act-btn.navi:hover { background: #d2e8fa; }
.act-btn.warp { border-color: #2e7d32; background: #e8f5e9; color: #1b5e20; }
.act-btn.warp:hover { background: #d0ebd2; }
.act-btn.complete { border-color: #c67c18; background: #fff4e0; color: #8a4b00; }
.act-btn.complete:hover { background: #fde5b8; }
.act-btn.danger { border-color: #c62828; background: #fdecea; color: #9b1c1c; }
.act-btn.danger:hover { background: #f8d2ce; }

.confirm-box {
    margin-top: 4px;
    padding: 7px 8px;
    border-radius: 6px;
    background: #fff3cd;
    border: 1px solid #e6c66d;
    font-size: 11px;
    color: #6b4500;
    display: flex;
    flex-direction: column;
    gap: 6px;
}
.confirm-btns { display: flex; gap: 6px; justify-content: flex-end; }

.clean-row {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 6px 8px;
    border: 1px solid #e0d4b7;
    border-radius: 6px;
    background: #fffdf7;
    font-size: 12px;
}
.clean-row input { width: 15px; height: 15px; margin: 0; }
.clean-origin { font-size: 11px; color: #7a6b50; margin-left: auto; }
.clean-footer {
    padding: 8px 10px 10px;
    border-top: 1px solid #e5d8bc;
    display: flex;
    flex-direction: column;
    gap: 6px;
}
.primary-clean {
    border: 1px solid #c62828;
    background: #c62828;
    color: #fff;
    border-radius: 6px;
    padding: 7px 12px;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
}
.primary-clean:hover { background: #a81f1f; }
.primary-clean:disabled { opacity: 0.45; cursor: not-allowed; }
.foot-tip { font-size: 11px; color: #74654a; line-height: 1.4; }
`;

export default function init(parameters, api) {
    const bridge = window.roQuestBridge;
    if (!bridge) return;

    let inGame = false;
    let panelOpen = false;
    let activeTab = 'quests'; // 'quests' | 'avail' | 'clean'
    let filterText = '';
    let availCat = 0; // 0=全部, 1=新手学院, 2=乐园团, 3=主线, 4=支线
    let availStatus = new Map(); // qid -> true (unstarted) | false (started/completed)
    let availChecking = false;
    let pendingConfirm = null; // { qid, op: 'complete'|'erase', warn }
    let selectedCleanIds = new Set();
    let toastTimer = null;

    const host = document.createElement('div');
    host.id = 'ro-quest-helper';
    const root = host.attachShadow({ mode: 'open' });
    root.innerHTML = `<style>${STYLE}</style>
    <button class="launcher hidden" id="launcher" title="打开养老任务助手 (Alt+J)">
        <span>任务</span><span class="dot" id="launcherCount">0</span>
    </button>
    <div class="panel hidden" id="panel">
        <div class="head" id="dragHead">
            <h3>养老任务助手</h3>
            <div class="head-actions">
                <button class="small-btn" id="refreshBtn" title="刷新任务与背包状态">↻ 刷新</button>
                <button class="close-btn" id="closeBtn" title="收起面板">×</button>
            </div>
        </div>
        <div class="tabs">
            <button class="tab active" id="tabQuests">进行中 (0)</button>
            <button class="tab" id="tabAvail">可接任务</button>
            <button class="tab" id="tabClean">清理道具 (0)</button>
        </div>
        <div class="toolbar" id="searchBar">
            <input id="searchInput" type="search" placeholder="筛选任务名称、交付 NPC 或地图…" autocomplete="off">
        </div>
        <div class="cat-bar hidden" id="catBar"></div>
        <div class="toast hidden" id="toast"></div>
        <div class="list" id="contentList"></div>
        <div class="clean-footer" id="footerArea"></div>
    </div>`;
    document.body.append(host);
    api.cleanup(() => host.remove());

    for (const evName of ['mousedown', 'pointerdown', 'touchstart', 'wheel']) {
        root.addEventListener(evName, (e) => e.stopPropagation());
    }

    const $ = (id) => root.getElementById(id);

    const showToast = (msg, kind = 'info') => {
        const el = $('toast');
        el.textContent = msg;
        el.className = `toast ${kind === 'info' ? '' : kind}`;
        if (toastTimer) window.clearTimeout(toastTimer);
        toastTimer = window.setTimeout(() => {
            el.classList.add('hidden');
            toastTimer = null;
        }, 4500);
    };
    api.cleanup(() => { if (toastTimer) window.clearTimeout(toastTimer); });

    const doNavigate = (map, x, y, label) => {
        const ok = bridge.navigateTo(map, x, y, label);
        if (ok) {
            showToast(`已启动地面寻路 → ${label || map}`, 'ok');
        } else {
            showToast('寻路组件尚未就绪，请先进入野外或城镇地图重试。', 'warn');
        }
    };

    const doWarp = async (map, x, y, label) => {
        try {
            const reply = await api.server.request('roquest', `warp ${map} ${x | 0} ${y | 0}`);
            if (String(reply).startsWith('ok:')) {
                showToast(`已传送至 ${label || map}`, 'ok');
                return;
            }
            if (String(reply).includes('err:dead')) {
                showToast('角色处于阵亡状态，无法传送。', 'warn');
                return;
            }
            // Fallback to ground navigation for no-warp or instance maps
            showToast(`${label || map} 禁止直接传送，已自动切换为地面寻路！`, 'warn');
            doNavigate(map, x || 150, y || 150, label);
        } catch {
            showToast('传送请求超时，已尝试切换为地面寻路。', 'warn');
            doNavigate(map, x || 150, y || 150, label);
        }
    };

    const doQuestAction = async (q, op) => {
        const allActive = bridge.activeQuests();
        const inv = bridge.inventoryCounts();
        const bound = safeBoundItemsForQuest(q, allActive, inv);
        const csv = bound.join(',');
        try {
            const cmd = csv ? `${op} ${q.id} ${csv}` : `${op} ${q.id}`;
            const reply = await api.server.request('roquest', cmd);
            const str = String(reply || '');
            if (str.startsWith('ok:')) {
                const deleted = Number(str.split(':')[2] || 0);
                const verb = op === 'complete' ? '已一键完结' : '已放弃';
                showToast(`${verb}《${q.title}》${deleted > 0 ? `，并自动清理 ${deleted} 个绑定任务道具` : ''}。`, 'ok');
                pendingConfirm = null;
                window.setTimeout(render, 350);
            } else {
                showToast(`操作失败（${str || '任务已不在进行中'}），请刷新查看。`, 'warn');
            }
        } catch {
            showToast('任务操作超时，请稍后重试。', 'warn');
        }
    };

    const doCleanSelected = async (obsoleteItems) => {
        const ids = obsoleteItems.filter((it) => selectedCleanIds.has(it.id)).map((it) => it.id);
        if (!ids.length) return;
        let totalTypes = 0;
        let totalItems = 0;
        try {
            // Clean in batches of 25 IDs
            for (let i = 0; i < ids.length; i += 25) {
                const chunk = ids.slice(i, i + 25).join(',');
                const reply = await api.server.request('roquest', `clean ${chunk}`);
                const parts = String(reply || '').split(':');
                if (parts[0] === 'ok') {
                    totalTypes += Number(parts[1] || 0);
                    totalItems += Number(parts[2] || 0);
                }
            }
            showToast(`清理完成：共移除 ${totalTypes} 种、${totalItems} 个无用任务道具。`, 'ok');
            window.setTimeout(render, 350);
        } catch {
            showToast('清理任务道具时请求超时，请刷新背包确认。', 'warn');
        }
    };

    const checkAvailBatch = async (candidates) => {
        if (availChecking || !inGame) return;
        // Keep batch <= 12 IDs so "@roquest <req> avail <csv>" stays well under RO's chat packet limit
        const unchecked = candidates.filter((q) => !availStatus.has(q.id)).slice(0, 12);
        if (!unchecked.length) return;
        availChecking = true;
        const ids = unchecked.map((q) => q.id);
        let changed = false;
        try {
            const reply = await api.server.request('roquest', `avail ${ids.join(',')}`);
            const str = String(reply || '');
            if (str.startsWith('ok:')) {
                const openSet = new Set(
                    str.slice(3).split(',').map((s) => Number(s)).filter((n) => n > 0)
                );
                for (const id of ids) {
                    const isOpen = openSet.has(id);
                    availStatus.set(id, isOpen);
                    if (!isOpen) changed = true;
                }
            } else {
                // Mark as checked (keep visible) so we never spin in a retry loop
                for (const id of ids) availStatus.set(id, true);
            }
        } catch {
            // Mark as checked (keep visible) so transient errors never cause an infinite loop
            for (const id of ids) availStatus.set(id, true);
        } finally {
            availChecking = false;
            if (changed && panelOpen && activeTab === 'avail') render();
        }
    };

    const render = () => {
        const launcher = $('launcher');
        launcher.classList.toggle('hidden', !inGame);
        if (!inGame) return;

        const quests = sortQuestsForDisplay(bridge.activeQuests(), bridge.currentMap());
        const activeCount = quests.filter((q) => q.active !== 0).length;
        const inv = bridge.inventoryCounts();
        const qi = bridge.questOnlyItems();
        const obsolete = findObsoleteQuestItems(quests, inv, qi);

        $('launcherCount').textContent = String(activeCount);
        $('tabQuests').textContent = `进行中 (${activeCount})`;
        $('tabAvail').textContent = '可接任务';
        $('tabClean').textContent = `清理道具 (${obsolete.length})`;
        $('tabQuests').classList.toggle('active', activeTab === 'quests');
        $('tabAvail').classList.toggle('active', activeTab === 'avail');
        $('tabClean').classList.toggle('active', activeTab === 'clean');
        $('searchBar').style.display = (activeTab === 'quests' || activeTab === 'avail') ? 'flex' : 'none';
        $('searchInput').placeholder = activeTab === 'avail'
            ? '筛选可接任务名称、接取 NPC 或地图…'
            : '筛选任务名称、交付 NPC 或地图…';
        $('catBar').classList.toggle('hidden', activeTab !== 'avail');

        if (!panelOpen) return;

        const listEl = $('contentList');
        const footEl = $('footerArea');
        listEl.replaceChildren();
        footEl.replaceChildren();

        if (activeTab === 'quests') {
            const curMap = bridge.currentMap();
            const kw = filterText.trim().toLowerCase();
            const visible = quests.filter((q) => {
                if (q.active === 0) return false;
                if (!kw) return true;
                const hay = [
                    q.title, q.summary, q.npc?.name, q.npc?.mapName, q.npc?.map,
                    ...(q.guideHunts || []).map((h) => `${h.name} ${h.mapName}`),
                    ...(q.guideItems || []).map((i) => i.name),
                ].filter(Boolean).join(' ').toLowerCase();
                return hay.includes(kw);
            });

            if (!visible.length) {
                const empty = document.createElement('div');
                empty.className = 'empty';
                empty.textContent = kw ? '没有匹配筛选条件的任务。' : '当前没有进行中的任务。';
                listEl.append(empty);
            } else {
                for (const q of visible) {
                    const card = document.createElement('div');
                    card.className = 'card';

                    const head = document.createElement('div');
                    head.className = 'card-head';
                    const title = document.createElement('span');
                    title.className = 'card-title';
                    title.textContent = q.title;
                    head.append(title);

                    const isHere = curMap && ((q.npc?.map === curMap) || (q.guideHunts || []).some((h) => h.map === curMap));
                    if (isHere) {
                        const t = document.createElement('span');
                        t.className = 'tag here';
                        t.textContent = '当前地图';
                        head.append(t);
                    }
                    const typeTag = document.createElement('span');
                    typeTag.className = `tag ${q.chain ? 'chain' : 'solo'}`;
                    typeTag.textContent = q.chain ? '连锁/主线' : '独立任务';
                    head.append(typeTag);
                    card.append(head);

                    const summary = stripRoMarkup(q.summary);
                    if (summary) {
                        const sEl = document.createElement('div');
                        sEl.className = 'card-summary';
                        sEl.textContent = summary;
                        card.append(sEl);
                    }

                    const desc = stripRoMarkup(q.description);
                    if (desc && desc !== summary) {
                        const dEl = document.createElement('div');
                        dEl.className = 'card-desc';
                        dEl.textContent = desc;
                        card.append(dEl);
                    }

                    // Delivery NPC line
                    if (q.npc && q.npc.map) {
                        const line = document.createElement('div');
                        line.className = 'meta-line';
                        const b = document.createElement('b');
                        b.textContent = '交付 NPC：';
                        const span = document.createElement('span');
                        span.textContent = `${q.npc.name} · ${q.npc.mapName} (${q.npc.x}, ${q.npc.y})`;
                        line.append(b, span);
                        card.append(line);
                    }

                    // Live Hunt progress (merge live hunt_list with guideHunts)
                    const huntsToShow = q.hunts.length > 0 ? q.hunts : q.guideHunts.map((h) => ({
                        mobId: h.mobId, mobLv: h.mobLv, name: h.name, count: 0, max: h.count, map: h.map, mapName: h.mapName,
                    }));
                    if (huntsToShow.length > 0) {
                        const line = document.createElement('div');
                        line.className = 'meta-line';
                        const b = document.createElement('b');
                        b.textContent = '击杀目标：';
                        line.append(b);
                        for (const h of huntsToShow) {
                            const gMatch = (q.guideHunts || []).find((gh) => gh.mobId === h.mobId) || {};
                            const done = h.max > 0 && h.count >= h.max;
                            const s = document.createElement('span');
                            s.className = done ? 'done-txt' : 'need-txt';
                            const lv = h.mobLv || gMatch.mobLv || 0;
                            const loc = h.mapName || gMatch.mapName;
                            s.textContent = `${h.name}${lv > 0 ? ` Lv.${lv}` : ''} ${h.count}/${h.max}${done ? ' ✓' : ''}${loc ? ` (${loc})` : ''}`;
                            line.append(s);
                        }
                        card.append(line);
                    }

                    // Required items with live bag counts AND acquisition source (drop/shop/gather) + 1-click go
                    if (q.guideItems && q.guideItems.length > 0) {
                        const box = document.createElement('div');
                        box.className = 'item-src-list';
                        for (const it of q.guideItems) {
                            const have = Number(inv[String(it.id)] || 0);
                            const ok = have >= it.count;
                            const row = document.createElement('div');
                            row.className = 'item-src-row';

                            const qty = document.createElement('span');
                            qty.className = ok ? 'done-txt' : 'need-txt';
                            qty.textContent = `${it.name} ${have}/${it.count}${ok ? ' ✓' : ''}`;
                            row.append(qty);

                            const src = it.source;
                            if (src?.drop) {
                                const d = src.drop;
                                const hint = document.createElement('span');
                                hint.className = 'item-src-hint';
                                hint.textContent = `掉落：${d.mobName} Lv.${d.mobLv} (${d.rate}%) · ${d.mapName}`;
                                row.append(hint);
                                if (!ok && d.map) {
                                    const go = document.createElement('button');
                                    go.className = 'mini-go';
                                    go.textContent = '📍 刷材料';
                                    go.addEventListener('click', () => doWarp(d.map, 0, 0, `${d.mobName} (${d.mapName})`));
                                    row.append(go);
                                }
                            } else if (src?.shop) {
                                const sp = src.shop;
                                const hint = document.createElement('span');
                                hint.className = 'item-src-hint';
                                hint.textContent = `商店：${sp.mapName} (${sp.x}, ${sp.y})`;
                                row.append(hint);
                                if (!ok && sp.map) {
                                    const go = document.createElement('button');
                                    go.className = 'mini-go';
                                    go.textContent = '🛒 去购买';
                                    go.addEventListener('click', () => doWarp(sp.map, sp.x, sp.y, `商店 (${sp.mapName})`));
                                    row.append(go);
                                }
                            } else if (src?.gather) {
                                const g = src.gather;
                                const hint = document.createElement('span');
                                hint.className = 'item-src-hint';
                                hint.textContent = `采集/来源：${g.name} · ${g.mapName} (${g.x}, ${g.y})`;
                                row.append(hint);
                                if (!ok && g.map) {
                                    const go = document.createElement('button');
                                    go.className = 'mini-go';
                                    go.textContent = '🌿 去采集';
                                    go.addEventListener('click', () => doWarp(g.map, g.x, g.y, `${g.name} (${g.mapName})`));
                                    row.append(go);
                                }
                            }
                            box.append(row);
                        }
                        card.append(box);
                    }

                    // Action buttons
                    const acts = document.createElement('div');
                    acts.className = 'card-actions';
                    if (q.npc && q.npc.map) {
                        const navBtn = document.createElement('button');
                        navBtn.className = 'act-btn navi';
                        navBtn.textContent = '🧭 地面寻路';
                        navBtn.addEventListener('click', () => doNavigate(q.npc.map, q.npc.x, q.npc.y, `${q.npc.name} (${q.npc.mapName})`));
                        acts.append(navBtn);

                        const warpBtn = document.createElement('button');
                        warpBtn.className = 'act-btn warp';
                        warpBtn.textContent = '🚀 直达NPC';
                        warpBtn.addEventListener('click', () => doWarp(q.npc.map, q.npc.x, q.npc.y, `${q.npc.name} (${q.npc.mapName})`));
                        acts.append(warpBtn);
                    }
                    const firstHuntMap = (q.guideHunts || []).find((h) => h.map);
                    if (firstHuntMap) {
                        const huntBtn = document.createElement('button');
                        huntBtn.className = 'act-btn warp';
                        huntBtn.textContent = `📍 去刷怪(${firstHuntMap.mapName})`;
                        huntBtn.addEventListener('click', () => doWarp(firstHuntMap.map, 0, 0, firstHuntMap.mapName));
                        acts.append(huntBtn);
                    }

                    const compBtn = document.createElement('button');
                    compBtn.className = 'act-btn complete';
                    compBtn.textContent = '✔ 一键完成';
                    compBtn.addEventListener('click', () => {
                        if (q.chain) {
                            pendingConfirm = {
                                qid: q.id,
                                op: 'complete',
                                warn: '该任务属于连锁/主线步骤：直接完结不会触发 NPC 对话剧情与奖励，可能影响后续主线推进。建议优先点「🚀 直达NPC」当面交任务；若仍需跳过，请点确认。',
                            };
                            render();
                        } else {
                            doQuestAction(q, 'complete');
                        }
                    });
                    acts.append(compBtn);

                    const eraseBtn = document.createElement('button');
                    eraseBtn.className = 'act-btn danger';
                    eraseBtn.textContent = '✕ 放弃';
                    eraseBtn.addEventListener('click', () => {
                        pendingConfirm = {
                            qid: q.id,
                            op: 'erase',
                            warn: `确认放弃《${q.title}》并清理该任务绑定的专属任务道具吗？放弃后通常可回到对应 NPC 重新接取。`,
                        };
                        render();
                    });
                    acts.append(eraseBtn);
                    card.append(acts);

                    if (pendingConfirm && pendingConfirm.qid === q.id) {
                        const box = document.createElement('div');
                        box.className = 'confirm-box';
                        const p = document.createElement('div');
                        p.textContent = pendingConfirm.warn;
                        const btns = document.createElement('div');
                        btns.className = 'confirm-btns';
                        const cancel = document.createElement('button');
                        cancel.className = 'act-btn';
                        cancel.textContent = '取消';
                        cancel.addEventListener('click', () => { pendingConfirm = null; render(); });
                        const ok = document.createElement('button');
                        ok.className = 'act-btn danger';
                        ok.textContent = pendingConfirm.op === 'complete' ? '确认强制完结' : '确认放弃';
                        ok.addEventListener('click', () => doQuestAction(q, pendingConfirm.op));
                        btns.append(cancel, ok);
                        box.append(p, btns);
                        card.append(box);
                    }

                    listEl.append(card);
                }
            }

            const tip = document.createElement('div');
            tip.className = 'foot-tip';
            tip.textContent = '提示：原版 Alt+U 任务窗口保留原版中文描述方便核对。想拿完整任务经验/装备奖励请点「🚀 直达NPC」对话交付（快捷键 Alt+J）。';
            footEl.append(tip);
        } else if (activeTab === 'avail') {
            const playerLv = typeof bridge.playerLevel === 'function' ? bridge.playerLevel() : 1;
            const curMap = bridge.currentMap();
            const catBar = $('catBar');
            catBar.replaceChildren();
            for (const c of AVAIL_CATEGORIES) {
                const pill = document.createElement('button');
                pill.className = `cat-pill${availCat === c.id ? ' active' : ''}`;
                pill.textContent = c.label;
                pill.addEventListener('click', () => { availCat = c.id; render(); });
                catBar.append(pill);
            }
            const lvBadge = document.createElement('span');
            lvBadge.className = 'lv-badge';
            lvBadge.textContent = `当前 Lv.${playerLv}`;
            catBar.append(lvBadge);

            const allAvail = typeof bridge.availableQuests === 'function' ? bridge.availableQuests() : [];
            const candidates = filterAvailableQuests(allAvail, quests, playerLv, availCat, filterText, curMap, availStatus);
            const visible = candidates.slice(0, 25);
            const hasUnchecked = visible.some((q) => !availStatus.has(q.id));
            if (hasUnchecked && !availChecking) {
                // Defer to next tick so render() is never called re-entrantly
                window.setTimeout(() => checkAvailBatch(visible), 0);
            }

            const catNames = { 1: '新手学院', 2: '乐园团', 3: '主线', 4: '支线' };
            if (!visible.length) {
                const empty = document.createElement('div');
                empty.className = 'empty';
                empty.textContent = availChecking
                    ? '正在向服务端核对可接任务…'
                    : (filterText.trim() ? '没有匹配筛选条件的可接任务。' : '当前分类下暂无适合你等级的未接任务，可切换其他分类查看。');
                listEl.append(empty);
            } else {
                for (const q of visible) {
                    const card = document.createElement('div');
                    card.className = 'card';

                    const head = document.createElement('div');
                    head.className = 'card-head';
                    const title = document.createElement('span');
                    title.className = 'card-title';
                    title.textContent = q.title;
                    head.append(title);

                    const catTag = document.createElement('span');
                    catTag.className = `tag cat${q.cat || 4}`;
                    catTag.textContent = catNames[q.cat] || '支线';
                    head.append(catTag);

                    const lvTag = document.createElement('span');
                    lvTag.className = 'tag lv';
                    lvTag.textContent = q.maxLv > 0
                        ? `Lv.${q.minLv}~${q.maxLv}`
                        : (q.minLv > 1 ? `Lv.${q.minLv}+` : '全等级');
                    head.append(lvTag);

                    if (curMap && q.npc?.map === curMap) {
                        const hereTag = document.createElement('span');
                        hereTag.className = 'tag here';
                        hereTag.textContent = '当前地图';
                        head.append(hereTag);
                    }
                    card.append(head);

                    const summary = stripRoMarkup(q.summary);
                    if (summary) {
                        const sEl = document.createElement('div');
                        sEl.className = 'card-summary';
                        sEl.textContent = summary;
                        card.append(sEl);
                    }

                    if (q.npc && q.npc.map) {
                        const line = document.createElement('div');
                        line.className = 'meta-line';
                        const b = document.createElement('b');
                        b.textContent = '接取 NPC：';
                        const span = document.createElement('span');
                        span.textContent = `${q.npc.name} · ${q.npc.mapName} (${q.npc.x}, ${q.npc.y})`;
                        line.append(b, span);
                        card.append(line);

                        const acts = document.createElement('div');
                        acts.className = 'card-actions';
                        const navBtn = document.createElement('button');
                        navBtn.className = 'act-btn navi';
                        navBtn.textContent = '🧭 寻路去接';
                        navBtn.addEventListener('click', () => doNavigate(q.npc.map, q.npc.x, q.npc.y, `${q.npc.name} (${q.npc.mapName})`));
                        acts.append(navBtn);

                        const warpBtn = document.createElement('button');
                        warpBtn.className = 'act-btn warp';
                        warpBtn.textContent = '🚀 直达接任务';
                        warpBtn.addEventListener('click', () => doWarp(q.npc.map, q.npc.x, q.npc.y, `${q.npc.name} (${q.npc.mapName})`));
                        acts.append(warpBtn);
                        card.append(acts);
                    }
                    listEl.append(card);
                }
            }

            const tip = document.createElement('div');
            tip.className = 'foot-tip';
            const moreText = candidates.length > 25 ? `（共 ${candidates.length} 个匹配，仅展示最贴近等级的前 25 个）` : '';
            tip.textContent = `已自动过滤你正在进行或已完成的任务${moreText}。部分主线可能需要先完成前置章节。`;
            footEl.append(tip);
        } else {
            // Cleanup tab
            const validSet = new Set(obsolete.map((it) => it.id));
            // Auto-select newly discovered obsolete items
            for (const it of obsolete) {
                if (!selectedCleanIds.has(it.id)) selectedCleanIds.add(it.id);
            }
            for (const id of [...selectedCleanIds]) {
                if (!validSet.has(id)) selectedCleanIds.delete(id);
            }

            if (!obsolete.length) {
                const empty = document.createElement('div');
                empty.className = 'empty';
                empty.textContent = '背包很干净，当前没有可清理的过期专属任务道具。';
                listEl.append(empty);
            } else {
                for (const it of obsolete) {
                    const row = document.createElement('label');
                    row.className = 'clean-row';
                    const cb = document.createElement('input');
                    cb.type = 'checkbox';
                    cb.checked = selectedCleanIds.has(it.id);
                    cb.addEventListener('change', () => {
                        if (cb.checked) selectedCleanIds.add(it.id);
                        else selectedCleanIds.delete(it.id);
                        updateCleanButton();
                    });
                    const nm = document.createElement('span');
                    nm.textContent = `${it.name} × ${it.count}`;
                    const orig = document.createElement('span');
                    orig.className = 'clean-origin';
                    orig.textContent = it.questTitles.length ? `原属：${it.questTitles.join(' / ')}` : '过期任务道具';
                    row.append(cb, nm, orig);
                    listEl.append(row);
                }
            }

            const cleanBtn = document.createElement('button');
            cleanBtn.className = 'primary-clean';
            const updateCleanButton = () => {
                const n = obsolete.filter((it) => selectedCleanIds.has(it.id)).length;
                cleanBtn.disabled = n === 0;
                cleanBtn.textContent = n > 0 ? `🧹 确认清理所选 ${n} 种无用任务道具` : '无可清理道具';
            };
            updateCleanButton();
            cleanBtn.addEventListener('click', () => doCleanSelected(obsolete));

            const tip = document.createElement('div');
            tip.className = 'foot-tip';
            tip.textContent = '安全承诺：仅扫描已完成/未在进行中任务的专属杂物白名单（服务端二次校验为 Etc 类），绝不触碰装备、卡片、消耗品、币券或通用材料。';
            footEl.append(cleanBtn, tip);
        }
    };

    const setPanelOpen = (open) => {
        panelOpen = Boolean(open);
        $('panel').classList.toggle('hidden', !panelOpen);
        if (panelOpen) {
            pendingConfirm = null;
            render();
        }
    };

    $('launcher').addEventListener('click', () => setPanelOpen(!panelOpen));
    $('closeBtn').addEventListener('click', () => setPanelOpen(false));
    $('refreshBtn').addEventListener('click', () => {
        pendingConfirm = null;
        availStatus.clear();
        render();
        showToast('已刷新任务与背包状态。');
    });
    $('tabQuests').addEventListener('click', () => { activeTab = 'quests'; render(); });
    $('tabAvail').addEventListener('click', () => { activeTab = 'avail'; render(); });
    $('tabClean').addEventListener('click', () => { activeTab = 'clean'; render(); });
    let searchTimer = null;
    $('searchInput').addEventListener('input', (e) => {
        filterText = e.target.value;
        if (searchTimer) window.clearTimeout(searchTimer);
        searchTimer = window.setTimeout(() => { searchTimer = null; render(); }, 120);
    });
    api.cleanup(() => { if (searchTimer) window.clearTimeout(searchTimer); });

    // Draggable header
    let drag = null;
    $('dragHead').addEventListener('pointerdown', (e) => {
        if (e.target.closest('button')) return;
        const panel = $('panel');
        const rect = panel.getBoundingClientRect();
        drag = { dx: e.clientX - rect.left, dy: e.clientY - rect.top };
        e.preventDefault();
    });
    const onMove = (e) => {
        if (!drag) return;
        const panel = $('panel');
        const left = Math.min(Math.max(8, e.clientX - drag.dx), Math.max(8, window.innerWidth - panel.offsetWidth - 8));
        const top = Math.min(Math.max(8, e.clientY - drag.dy), Math.max(8, window.innerHeight - 60));
        panel.style.left = `${left}px`;
        panel.style.top = `${top}px`;
    };
    const onUp = () => { drag = null; };
    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
    api.cleanup(() => {
        window.removeEventListener('pointermove', onMove);
        window.removeEventListener('pointerup', onUp);
    });

    // Global Alt+J hotkey
    const onKeyDown = (e) => {
        if (e.altKey && !e.ctrlKey && !e.metaKey && e.code === 'KeyJ') {
            if (!inGame) return;
            e.preventDefault();
            setPanelOpen(!panelOpen);
        }
    };
    window.addEventListener('keydown', onKeyDown, true);
    api.cleanup(() => window.removeEventListener('keydown', onKeyDown, true));

    api.on('map:enter', () => {
        inGame = true;
        availStatus.clear();
        render();
    });
    api.on('exit', () => {
        inGame = false;
        setPanelOpen(false);
    });

    // Lightweight periodic refresh while open (skip 'avail' tab so scrolling stays smooth)
    const timer = window.setInterval(() => {
        if (!inGame) return;
        if (panelOpen && !pendingConfirm && activeTab !== 'avail') render();
        else {
            const activeCount = bridge.activeQuests().filter((q) => q.active !== 0).length;
            $('launcherCount').textContent = String(activeCount);
        }
    }, 2500);
    api.cleanup(() => window.clearInterval(timer));

    if (bridge.currentMap()) {
        inGame = true;
        render();
    }
}
