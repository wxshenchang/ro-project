// RO Project — 全职业养老自动挂机模组 (ro-auto-hunt)
// 特性：自动寻怪、近战/法师双模式、指向/地面/自身技能自动施放、残血喝药/治愈/逃脱、
//       脱战坐下回血蓝、周期补状态、防卡怪黑名单、锚点巡逻、城镇与切图安全停机。

export const DEFAULT_CONFIG = Object.freeze({
    combatMode: 'hybrid',     // 'hybrid' (普攻+技能) | 'skill_only' (纯技能/法师)
    patrolMode: 'small',      // 'none' (定点) | 'small' (10格) | 'medium' (22格)
    autoLoot: true,
    autoPickup: true,
    autoRest: true,
    restBelowHp: 60,
    restBelowSp: 30,
    restUntilHp: 90,
    restUntilSp: 85,
    atkSkill1Slot: -1,
    atkSkill1Sec: 1.5,
    atkSkill2Slot: -1,
    atkSkill2Sec: 4.0,
    minSkillSpPct: 10,
    hpSlot: -1,
    hpPct: 55,
    spSlot: -1,
    spPct: 25,
    healSlot: -1,
    healPct: 65,
    escapeSlot: -1,
    escapePct: 20,
    buff1Slot: -1,
    buff1Sec: 120,
    buff2Slot: -1,
    buff2Sec: 180,
});

const clampNum = (v, min, max, fallback) => {
    const n = Number(v);
    if (!Number.isFinite(n)) return fallback;
    return Math.min(max, Math.max(min, n));
};

const clampSlot = (v) => {
    const n = Number(v);
    return Number.isInteger(n) && n >= 0 && n < 36 ? n : -1;
};

export function normalizeConfig(raw = {}) {
    const src = raw && typeof raw === 'object' ? raw : {};
    const restBelowHp = Math.round(clampNum(src.restBelowHp, 10, 90, DEFAULT_CONFIG.restBelowHp));
    const restBelowSp = Math.round(clampNum(src.restBelowSp, 5, 90, DEFAULT_CONFIG.restBelowSp));
    return {
        combatMode: src.combatMode === 'skill_only' ? 'skill_only' : 'hybrid',
        patrolMode: ['none', 'small', 'medium'].includes(src.patrolMode) ? src.patrolMode : 'small',
        autoLoot: src.autoLoot !== false,
        autoPickup: src.autoPickup !== false,
        autoRest: src.autoRest !== false,
        restBelowHp,
        restBelowSp,
        restUntilHp: Math.round(clampNum(src.restUntilHp, restBelowHp, 100, DEFAULT_CONFIG.restUntilHp)),
        restUntilSp: Math.round(clampNum(src.restUntilSp, restBelowSp, 100, DEFAULT_CONFIG.restUntilSp)),
        atkSkill1Slot: clampSlot(src.atkSkill1Slot),
        atkSkill1Sec: Math.round(clampNum(src.atkSkill1Sec, 0.5, 60, DEFAULT_CONFIG.atkSkill1Sec) * 10) / 10,
        atkSkill2Slot: clampSlot(src.atkSkill2Slot),
        atkSkill2Sec: Math.round(clampNum(src.atkSkill2Sec, 0.5, 120, DEFAULT_CONFIG.atkSkill2Sec) * 10) / 10,
        minSkillSpPct: Math.round(clampNum(src.minSkillSpPct, 0, 80, DEFAULT_CONFIG.minSkillSpPct)),
        hpSlot: clampSlot(src.hpSlot),
        hpPct: Math.round(clampNum(src.hpPct, 5, 95, DEFAULT_CONFIG.hpPct)),
        spSlot: clampSlot(src.spSlot),
        spPct: Math.round(clampNum(src.spPct, 5, 95, DEFAULT_CONFIG.spPct)),
        healSlot: clampSlot(src.healSlot),
        healPct: Math.round(clampNum(src.healPct, 10, 95, DEFAULT_CONFIG.healPct)),
        escapeSlot: clampSlot(src.escapeSlot),
        escapePct: Math.round(clampNum(src.escapePct, 5, 60, DEFAULT_CONFIG.escapePct)),
        buff1Slot: clampSlot(src.buff1Slot),
        buff1Sec: Math.round(clampNum(src.buff1Sec, 5, 600, DEFAULT_CONFIG.buff1Sec)),
        buff2Slot: clampSlot(src.buff2Slot),
        buff2Sec: Math.round(clampNum(src.buff2Sec, 5, 600, DEFAULT_CONFIG.buff2Sec)),
    };
}

const PATROL_RADIUS = { none: 0, small: 10, medium: 22 };
const normMap = (m) => String(m || '').replace(/\.(rsw|gat)$/i, '').toLowerCase();

/**
 * Pure deterministic auto-hunt engine (unit-testable without a browser).
 */
export function createAutoHuntEngine({
    bridge,
    movement,
    now = () => Date.now(),
    random = () => Math.random(),
    onStateChange = () => {},
    onAutoLoot = () => {},
}) {
    let config = normalizeConfig();
    let running = false;
    let status = 'idle';      // 'idle' | 'fighting' | 'patrolling' | 'resting' | 'paused' | 'stopped'
    let message = '未启动';
    let mapInfo = { map: '', isTown: false, isNoSkill: false };
    let startedAt = 0;
    let startedMap = '';
    let anchor = null;
    let kills = 0;

    // Cooldown & anti-stuck trackers
    let manualUntil = 0;
    let lastHpPotAt = 0;
    let lastSpPotAt = 0;
    let lastHealAt = 0;
    let lastEscapeAt = 0;
    let lastBuff1At = 0;
    let lastBuff2At = 0;
    let lastBuffAnyAt = 0;
    let lastSkill1At = 0;
    let lastSkill2At = 0;
    let lastAttackAt = 0;
    let lastSitToggleAt = 0;
    let lastHurtAt = 0;
    let lastDealDmgAt = 0;

    let trackedTargetId = 0;
    let trackedTargetSince = 0;
    let trackedTargetDealt = false;
    const stuckMobs = new Map(); // gid -> expireTs
    const triedItems = new Map(); // item gid -> expireTs
    let lastPickupAt = 0;

    let lastMobSeenAt = 0;
    let patrolActive = false;
    let patrolEndAt = 0;
    let patrolNextAt = 0;
    let patrolAngle = random() * Math.PI * 2;
    let patrolStartPos = null;

    const setStatus = (nextStatus, nextMsg) => {
        if (status !== nextStatus || message !== nextMsg) {
            status = nextStatus;
            message = nextMsg;
            onStateChange(getView());
        }
    };

    const stopPatrol = () => {
        if (patrolActive) {
            patrolActive = false;
            movement?.end?.();
        }
    };

    const stop = (reasonStatus = 'idle', reasonMsg = '已停止挂机') => {
        running = false;
        stopPatrol();
        trackedTargetId = 0;
        trackedTargetDealt = false;
        stuckMobs.clear();
        triedItems.clear();
        setStatus(reasonStatus, reasonMsg);
    };

    const start = () => {
        const st = bridge?.state?.();
        if (!st) {
            setStatus('paused', '尚未进入游戏世界');
            return false;
        }
        if (st.isDead) {
            setStatus('stopped', '角色处于阵亡状态，无法启动挂机');
            return false;
        }
        if (mapInfo.isTown) {
            setStatus('paused', '当前在城镇安全区，请出城后再开启挂机');
            return false;
        }
        running = true;
        startedAt = now();
        startedMap = normMap(st.map || mapInfo.map);
        anchor = [st.pos[0], st.pos[1]];
        kills = 0;
        stuckMobs.clear();
        trackedTargetId = 0;
        trackedTargetDealt = false;
        lastMobSeenAt = now();
        patrolNextAt = 0;
        lastBuff1At = 0;
        lastBuff2At = 0;
        if (config.autoLoot) {
            try { onAutoLoot(true); } catch {}
        }
        setStatus('fighting', '挂机运行中');
        return true;
    };

    const updateConfig = (partial) => {
        config = normalizeConfig({ ...config, ...partial });
        onStateChange(getView());
        return config;
    };

    const setMapInfo = (info) => {
        const prevMap = mapInfo.map;
        const nextMap = normMap(info?.map);
        mapInfo = {
            map: nextMap,
            isTown: Boolean(info?.isTown),
            isNoSkill: Boolean(info?.isNoSkill),
        };
        if (running && startedMap && nextMap && nextMap !== startedMap) {
            if (mapInfo.isTown) {
                stop('stopped', '已回到城镇安全区，挂机已自动停止');
            } else {
                stop('stopped', '检测到切换地图，为防误入危险区已自动停止');
            }
            return;
        }
        if (running && mapInfo.isTown) {
            stop('stopped', '已进入城镇安全区，挂机已自动停止');
        } else if (prevMap !== nextMap) {
            onStateChange(getView());
        }
    };

    const notifyManualAction = (graceMs = 2500) => {
        if (!running) return;
        stopPatrol();
        manualUntil = Math.max(manualUntil, now() + graceMs);
    };

    const notifyCombatDamage = (ev) => {
        if (!ev) return;
        const st = bridge?.state?.();
        const ts = now();
        if (st && ev.target === st.id && ev.amount > 0) {
            lastHurtAt = ts;
        }
        if (ev.own && ev.amount > 0) {
            lastDealDmgAt = ts;
            if (ev.target === trackedTargetId) {
                trackedTargetDealt = true;
                trackedTargetSince = ts;
            }
        }
    };

    const pruneStuck = (ts) => {
        for (const [gid, exp] of stuckMobs) {
            if (exp <= ts) stuckMobs.delete(gid);
        }
        for (const [gid, exp] of triedItems) {
            if (exp <= ts) triedItems.delete(gid);
        }
    };

    const tick = () => {
        if (!running) return;
        const ts = now();
        const st = bridge?.state?.();
        if (!st) {
            stop('stopped', '已离开游戏地图，挂机已停止');
            return;
        }

        // 0. Hard safety checks
        if (st.isDead) {
            stop('stopped', '角色已阵亡，挂机已自动停止');
            return;
        }
        const curMap = normMap(st.map);
        if (startedMap && curMap && curMap !== startedMap) {
            stop('stopped', '检测到切换地图，为防误入危险区已自动停止');
            return;
        }
        if (mapInfo.isTown) {
            stop('stopped', '当前处于城镇安全区，挂机已自动停止');
            return;
        }

        // Track kills when a damaged tracked mob dies or vanishes
        if (trackedTargetId && (!st.target || st.target.id !== trackedTargetId || !st.target.isLivingMob)) {
            if (trackedTargetDealt && ts - lastDealDmgAt <= 5000) {
                kills += 1;
                onStateChange(getView());
            }
            trackedTargetId = 0;
            trackedTargetDealt = false;
        }

        const hpPct = st.maxHp > 0 ? (st.hp * 100) / st.maxHp : 100;
        const spPct = st.maxSp > 0 ? (st.sp * 100) / st.maxSp : 100;

        // 1. Survival — runs even during casting or brief pauses (as long as alive).
        // Skip routine potion use while peacefully sitting out of combat (unless critically low).
        const restingSafely = st.isSitting && (ts - lastHurtAt >= 2000);
        if (config.escapeSlot >= 0 && hpPct <= config.escapePct && ts - lastEscapeAt >= 3000) {
            lastEscapeAt = ts;
            stopPatrol();
            bridge.castShortcut(config.escapeSlot, 'item');
            setStatus('paused', `HP 低于 ${config.escapePct}%，已触发紧急逃脱`);
            return;
        }
        if (config.hpSlot >= 0 && hpPct <= config.hpPct && (!restingSafely || hpPct <= 25) && ts - lastHpPotAt >= 900) {
            lastHpPotAt = ts;
            bridge.castShortcut(config.hpSlot, 'item');
        }
        if (config.healSlot >= 0 && hpPct <= config.healPct && !st.isCasting && !st.isSitting
            && spPct >= 5 && ts - lastHealAt >= 1600 && !mapInfo.isNoSkill) {
            lastHealAt = ts;
            bridge.castShortcut(config.healSlot, 'self');
            return;
        }
        if (config.spSlot >= 0 && spPct <= config.spPct && !restingSafely && ts - lastSpPotAt >= 1500) {
            lastSpPotAt = ts;
            bridge.castShortcut(config.spSlot, 'item');
        }

        // Human interaction / UI dialog / hidden tab pause
        const input = st.input || {};
        if (input.editing || input.composing || input.capturing) {
            stopPatrol();
            setStatus('paused', '暂停（聊天/对话/界面操作中）');
            return;
        }
        if (!st.isSitting && input.canMove === false) {
            stopPatrol();
            setStatus('paused', '暂停（窗口切换至后台或无法移动）');
            return;
        }
        if (ts < manualUntil) {
            setStatus('paused', '暂停（手动操作优先让路）');
            return;
        }

        // 2. Cast bar protection — never interrupt an active spell cast
        if (st.isCasting) {
            stopPatrol();
            setStatus('fighting', '咏唱技能中……');
            return;
        }

        // 3. Sit-to-rest management
        if (st.isSitting) {
            const underAttack = ts - lastHurtAt < 2000;
            const recovered = hpPct >= config.restUntilHp && spPct >= config.restUntilSp;
            if (!config.autoRest || underAttack || recovered) {
                if (ts - lastSitToggleAt >= 800) {
                    lastSitToggleAt = ts;
                    bridge.setSit(false);
                }
                setStatus('fighting', underAttack ? '遭到攻击，立即起身迎战' : '恢复完成，起身继续挂机');
                return;
            }
            setStatus('resting', `坐下恢复中（HP ${Math.round(hpPct)}%→${config.restUntilHp}% / SP ${Math.round(spPct)}%→${config.restUntilSp}%）`);
            return;
        }

        const outOfCombat = (ts - lastHurtAt >= 3000) && (ts - lastDealDmgAt >= 2000) && !trackedTargetId;
        if (config.autoRest && outOfCombat
            && (hpPct < config.restBelowHp || spPct < config.restBelowSp)
            && ts - lastSitToggleAt >= 2000) {
            stopPatrol();
            lastSitToggleAt = ts;
            bridge.setSit(true);
            setStatus('resting', `坐下恢复中（HP ${Math.round(hpPct)}%→${config.restUntilHp}% / SP ${Math.round(spPct)}%→${config.restUntilSp}%）`);
            return;
        }

        // 4. Periodic self-buffs (staggered by 1.2s)
        if (!mapInfo.isNoSkill && ts - lastBuffAnyAt >= 1200) {
            if (config.buff1Slot >= 0 && spPct >= config.minSkillSpPct
                && (lastBuff1At === 0 || ts - lastBuff1At >= config.buff1Sec * 1000)) {
                lastBuff1At = ts;
                lastBuffAnyAt = ts;
                stopPatrol();
                bridge.castShortcut(config.buff1Slot, 'self');
                return;
            }
            if (config.buff2Slot >= 0 && spPct >= config.minSkillSpPct
                && (lastBuff2At === 0 || ts - lastBuff2At >= config.buff2Sec * 1000)) {
                lastBuff2At = ts;
                lastBuffAnyAt = ts;
                stopPatrol();
                bridge.castShortcut(config.buff2Slot, 'self');
                return;
            }
        }

        // 4.5 Ground item / treasure chest pickup between kills (when not being hit)
        pruneStuck(ts);
        if (config.autoPickup && !trackedTargetId && (ts - lastHurtAt >= 1500)
            && (st.nearbyItemCount || 0) > 0 && ts - lastPickupAt >= 1200
            && typeof bridge.pickupNearestItem === 'function') {
            const picked = bridge.pickupNearestItem([...triedItems.keys()], 10);
            if (picked) {
                lastPickupAt = ts;
                triedItems.set(picked.id, ts + 12000);
                stopPatrol();
                setStatus('fighting', `拾取地面掉落/宝箱中 (击杀 ${kills})`);
                return;
            }
        }

        // 5. Combat — acquire target, blacklist stuck mobs, cast skills / auto-attack

        if (trackedTargetId && ts - trackedTargetSince > 10000 && !trackedTargetDealt) {
            stuckMobs.set(trackedTargetId, ts + 15000);
            trackedTargetId = 0;
        }

        let targetId = 0;
        if (st.target && st.target.isLivingMob && !stuckMobs.has(st.target.id) && st.target.dist <= 18) {
            targetId = st.target.id;
        } else {
            const stopRange = config.combatMode === 'skill_only' ? 9 : 0;
            const found = bridge.focusNearestMob([...stuckMobs.keys()], 18, stopRange);
            if (found) {
                targetId = found.id;
            }
        }

        if (targetId) {
            lastMobSeenAt = ts;
            stopPatrol();
            if (targetId !== trackedTargetId) {
                trackedTargetId = targetId;
                trackedTargetSince = ts;
                trackedTargetDealt = false;
                lastAttackAt = 0;
            }

            const canCastSkill = !mapInfo.isNoSkill && spPct >= config.minSkillSpPct;
            if (canCastSkill && config.atkSkill2Slot >= 0 && ts - lastSkill2At >= config.atkSkill2Sec * 1000) {
                lastSkill2At = ts;
                const res = bridge.castShortcut(config.atkSkill2Slot, 'enemy', targetId);
                if (res && res.startsWith('cast')) {
                    setStatus('fighting', `战斗中 · 施放副攻技能 (击杀 ${kills})`);
                    return;
                }
            }
            if (canCastSkill && config.atkSkill1Slot >= 0 && ts - lastSkill1At >= config.atkSkill1Sec * 1000) {
                lastSkill1At = ts;
                const res = bridge.castShortcut(config.atkSkill1Slot, 'enemy', targetId);
                if (res && res.startsWith('cast')) {
                    setStatus('fighting', `战斗中 · 施放主攻技能 (击杀 ${kills})`);
                    return;
                }
            }

            const needBasicAttack = config.combatMode === 'hybrid'
                || (config.atkSkill1Slot < 0 && config.atkSkill2Slot < 0);
            if (needBasicAttack && (ts - lastAttackAt >= 1800 || st.action === 0)) {
                lastAttackAt = ts;
                bridge.attackMob(targetId);
            }
            setStatus('fighting', `战斗中 (击杀 ${kills})`);
            return;
        }

        // 6. Anchor patrol when no monsters are in sight
        const radius = PATROL_RADIUS[config.patrolMode] || 0;
        if (radius <= 0) {
            stopPatrol();
            setStatus('patrolling', `定点待机寻怪中 (击杀 ${kills})`);
            return;
        }

        if (patrolActive) {
            if (ts >= patrolEndAt) {
                stopPatrol();
                // Rotate next angle sharply if we barely moved (wall/tree)
                if (patrolStartPos && Math.hypot(st.pos[0] - patrolStartPos[0], st.pos[1] - patrolStartPos[1]) < 1.5) {
                    patrolAngle += (Math.PI * 2) / 3;
                } else {
                    patrolAngle += (random() - 0.5) * 1.4;
                }
                patrolNextAt = ts + 1400;
                setStatus('patrolling', `巡逻扫描魔物中 (击杀 ${kills})`);
            }
            return;
        }

        if (ts - lastMobSeenAt >= 2200 && ts >= patrolNextAt && movement) {
            let dx, dy;
            if (anchor) {
                const distFromAnchor = Math.hypot(st.pos[0] - anchor[0], st.pos[1] - anchor[1]);
                if (distFromAnchor > radius) {
                    dx = anchor[0] - st.pos[0];
                    dy = anchor[1] - st.pos[1];
                }
            }
            if (dx === undefined) {
                dx = Math.cos(patrolAngle);
                dy = Math.sin(patrolAngle);
            }
            patrolStartPos = [st.pos[0], st.pos[1]];
            if (movement.begin(dx, dy)) {
                patrolActive = true;
                patrolEndAt = ts + 1000;
                setStatus('patrolling', `锚点范围内巡逻寻怪中 (击杀 ${kills})`);
            }
        } else {
            setStatus('patrolling', `等待刷怪中 (击杀 ${kills})`);
        }
    };

    const getView = () => ({
        running,
        status,
        message,
        kills,
        elapsedSec: running && startedAt ? Math.max(0, Math.floor((now() - startedAt) / 1000)) : 0,
        config: { ...config },
        mapInfo: { ...mapInfo },
    });

    return {
        start,
        stop,
        tick,
        updateConfig,
        setMapInfo,
        notifyManualAction,
        notifyCombatDamage,
        getView,
    };
}

function formatDuration(sec) {
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}

const STYLE = `
:host {
    position: fixed;
    right: calc(env(safe-area-inset-right) + 145px);
    top: calc(env(safe-area-inset-top) + 96px);
    z-index: 9000;
    font: 13px/1.4 -apple-system, BlinkMacSystemFont, "Microsoft YaHei", "PingFang SC", sans-serif;
    color: #2c251b;
    user-select: none;
}
.launcher {
    display: inline-flex;
    align-items: center;
    border: 1px solid #8a795a;
    border-radius: 5px;
    background: rgba(246, 240, 223, 0.92);
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.28);
    overflow: hidden;
}
.launcher.hidden { display: none; }
.launcher button {
    border: 0;
    background: transparent;
    color: #2c251b;
    padding: 3px 7px;
    font: bold 12px/1.3 inherit;
    cursor: pointer;
}
.launcher button:hover { background: rgba(138, 121, 90, 0.18); }
.launcher #quickToggle {
    border-right: 1px solid rgba(138, 121, 90, 0.45);
    min-width: 24px;
}
.launcher #storageBtn {
    border-left: 1px solid rgba(138, 121, 90, 0.45);
}
.launcher.running {
    border-color: #2e7d32;
    background: rgba(232, 245, 233, 0.96);
}
.launcher.running #quickToggle { color: #c62828; }
.launcher.running #openPanel { color: #1b5e20; }

.panel {
    position: fixed;
    right: 196px;
    top: 66px;
    width: 344px;
    max-width: calc(100vw - 24px);
    max-height: calc(100dvh - 90px);
    display: flex;
    flex-direction: column;
    background: #fff9ec;
    border: 1px solid #8a795a;
    border-radius: 10px;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.35);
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
.badge {
    margin-left: auto;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 600;
    background: #e0d6be;
    color: #5c4e36;
}
.badge.fighting { background: #c8e6c9; color: #1b5e20; }
.badge.patrolling { background: #bbdefb; color: #0d47a1; }
.badge.resting { background: #fff3cd; color: #8a5a00; }
.badge.paused { background: #ffe0b2; color: #b25000; }
.badge.stopped { background: #ffcdd2; color: #b71c1c; }
.close-btn {
    border: 0;
    background: transparent;
    font-size: 17px;
    line-height: 1;
    color: #5c4e36;
    cursor: pointer;
    padding: 0 4px;
}
.close-btn:hover { color: #111; }

.body {
    padding: 10px 12px 12px;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 9px;
}
.status-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 6px 9px;
    border-radius: 6px;
    background: #f5eedb;
    border: 1px solid #e2d5b8;
    font-size: 12px;
}
.main-actions { display: flex; gap: 8px; }
.primary-btn {
    flex: 1;
    border: 1px solid #2e7d32;
    background: #2e7d32;
    color: #fff;
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
}
.primary-btn:hover { background: #256628; }
.primary-btn.stop { border-color: #c62828; background: #c62828; }
.primary-btn.stop:hover { background: #a81f1f; }
.ghost-btn {
    border: 1px solid #a09276;
    background: #f6f0df;
    color: #322b1d;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 12px;
    cursor: pointer;
}
.ghost-btn:hover { background: #ebe1c8; }

.group {
    border-top: 1px dashed #d8caa9;
    padding-top: 8px;
    display: flex;
    flex-direction: column;
    gap: 6px;
}
.group-title {
    font-size: 12px;
    font-weight: 700;
    color: #6b5a3e;
}
.row {
    display: grid;
    grid-template-columns: 78px 1fr auto;
    align-items: center;
    gap: 6px;
}
.row.two { grid-template-columns: 78px 1fr; }
.row label { font-size: 12px; color: #3d3324; }
select, input[type="number"] {
    border: 1px solid #b5a484;
    border-radius: 5px;
    background: #fffdf7;
    color: #2c251b;
    padding: 4px 6px;
    font: 12px inherit;
}
select { width: 100%; min-width: 0; }
input[type="number"] { width: 52px; text-align: center; }
.unit { font-size: 11px; color: #6b5a3e; white-space: nowrap; display: inline-flex; align-items: center; gap: 3px; }
.check-row {
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 12px;
    cursor: pointer;
}
.check-row input { width: 15px; height: 15px; margin: 0; cursor: pointer; }
.rest-nums {
    display: flex;
    flex-wrap: wrap;
    gap: 6px 10px;
    padding-left: 22px;
    font-size: 11px;
    color: #5c4e36;
}
.tip {
    font-size: 11px;
    color: #74654a;
    line-height: 1.45;
    border-top: 1px solid #e5d8bc;
    padding-top: 7px;
}
`;

export default function init(parameters, api) {
    const bridge = window.roAutoHuntBridge;
    if (!bridge) return;

    const movement = api.movement.register('autohunt', (reason) => {
        if (reason !== 'attack' && reason !== 'released' && reason !== 'disposed') {
            engine.notifyManualAction(2200);
        }
    });

    let saved = normalizeConfig(api.preferences.get('config', DEFAULT_CONFIG));
    let inGame = false;
    let panelOpen = false;

    const host = document.createElement('div');
    host.id = 'ro-auto-hunt';
    const root = host.attachShadow({ mode: 'open' });
    root.innerHTML = `<style>${STYLE}</style>
    <div class="launcher hidden" id="launcher">
        <button id="quickToggle" title="一键开始/停止挂机">▶</button>
        <button id="openPanel" title="打开自动挂机设置 (Alt+H)">挂机</button>
        <button id="storageBtn" title="随时打开 600 格个人随身仓库">仓库</button>
    </div>
    <div class="panel hidden" id="panel">
        <div class="head" id="dragHead">
            <h3>自动挂机助手</h3>
            <span class="badge" id="statusBadge">未启动</span>
            <button class="close-btn" id="closePanel" title="收起面板">×</button>
        </div>
        <div class="body">
            <div class="status-bar">
                <span id="statusMsg">未启动</span>
                <span id="statsText">击杀 0 · 00:00</span>
            </div>
            <div class="main-actions">
                <button class="primary-btn" id="startStopBtn">▶ 开始挂机</button>
                <button class="ghost-btn" id="panelStorageBtn" title="打开随身仓库">仓库</button>
                <button class="ghost-btn" id="refreshSlotsBtn" title="重新读取游戏快捷栏 F1-F9">↻ 快捷栏</button>
            </div>

            <div class="group">
                <div class="group-title">基础策略</div>
                <div class="row two">
                    <label for="combatMode">战斗模式</label>
                    <select id="combatMode">
                        <option value="hybrid">普攻 + 技能（近战/弓手）</option>
                        <option value="skill_only">纯技能输出（法师/远程）</option>
                    </select>
                </div>
                <div class="row two">
                    <label for="patrolMode">寻怪方式</label>
                    <select id="patrolMode">
                        <option value="small">小范围巡逻（10格，推荐）</option>
                        <option value="medium">中范围巡逻（22格）</option>
                        <option value="none">原地定点不动</option>
                    </select>
                </div>
                <label class="check-row"><input type="checkbox" id="autoLoot"> 开启挂机时自动打开全拾取（@autoloot）</label>
                <label class="check-row"><input type="checkbox" id="autoPickup"> 自动拾取地面掉落与宝箱</label>
                <label class="check-row"><input type="checkbox" id="autoRest"> 脱战自动坐下回血/回蓝（受击立即起身）</label>
                <div class="rest-nums">
                    <span class="unit">HP &lt; <input type="number" id="restBelowHp" min="10" max="90">% 坐下</span>
                    <span class="unit">回至 <input type="number" id="restUntilHp" min="15" max="100">% 起身</span>
                </div>
                <div class="rest-nums">
                    <span class="unit">SP &lt; <input type="number" id="restBelowSp" min="5" max="90">% 坐下</span>
                    <span class="unit">回至 <input type="number" id="restUntilSp" min="10" max="100">% 起身</span>
                </div>
            </div>

            <div class="group">
                <div class="group-title">攻击技能（支持指向、范围与自身技能）</div>
                <div class="row">
                    <label for="atkSkill1Slot">主攻技能</label>
                    <select id="atkSkill1Slot"></select>
                    <span class="unit">每 <input type="number" id="atkSkill1Sec" min="0.5" max="60" step="0.5"> 秒</span>
                </div>
                <div class="row">
                    <label for="atkSkill2Slot">副攻/群攻</label>
                    <select id="atkSkill2Slot"></select>
                    <span class="unit">每 <input type="number" id="atkSkill2Sec" min="0.5" max="120" step="0.5"> 秒</span>
                </div>
            </div>

            <div class="group">
                <div class="group-title">补给与保命</div>
                <div class="row">
                    <label for="hpSlot">自动喝红</label>
                    <select id="hpSlot"></select>
                    <span class="unit">&lt; <input type="number" id="hpPct" min="5" max="95">%</span>
                </div>
                <div class="row">
                    <label for="spSlot">自动喝蓝</label>
                    <select id="spSlot"></select>
                    <span class="unit">&lt; <input type="number" id="spPct" min="5" max="95">%</span>
                </div>
                <div class="row">
                    <label for="healSlot">自身治愈</label>
                    <select id="healSlot"></select>
                    <span class="unit">&lt; <input type="number" id="healPct" min="10" max="95">%</span>
                </div>
                <div class="row">
                    <label for="escapeSlot">紧急逃脱</label>
                    <select id="escapeSlot"></select>
                    <span class="unit">&lt; <input type="number" id="escapePct" min="5" max="60">%</span>
                </div>
            </div>

            <div class="group">
                <div class="group-title">周期增益（天赐/加速/霸体等）</div>
                <div class="row">
                    <label for="buff1Slot">状态 1</label>
                    <select id="buff1Slot"></select>
                    <span class="unit">每 <input type="number" id="buff1Sec" min="5" max="600"> 秒</span>
                </div>
                <div class="row">
                    <label for="buff2Slot">状态 2</label>
                    <select id="buff2Slot"></select>
                    <span class="unit">每 <input type="number" id="buff2Sec" min="5" max="600"> 秒</span>
                </div>
            </div>

            <div class="tip">
                提示：城镇、室内、切图或角色阵亡会自动停机；手动移动、聊天或对话时自动让路。配合「同伴」面板召满 4 个同伴养老更安逸（快捷键 Alt+H）。
            </div>
        </div>
    </div>`;
    document.body.append(host);
    api.cleanup(() => host.remove());

    // Prevent clicks inside panel from walking the character on canvas
    for (const evName of ['mousedown', 'pointerdown', 'touchstart', 'wheel']) {
        root.addEventListener(evName, (e) => e.stopPropagation());
    }

    const $ = (id) => root.getElementById(id);
    const SLOT_IDS = ['atkSkill1Slot', 'atkSkill2Slot', 'hpSlot', 'spSlot', 'healSlot', 'escapeSlot', 'buff1Slot', 'buff2Slot'];
    const STATUS_LABELS = {
        idle: '未启动',
        fighting: '战斗中',
        patrolling: '寻怪中',
        resting: '恢复中',
        paused: '已暂停',
        stopped: '已停止',
    };

    const renderView = (view) => {
        const launcher = $('launcher');
        launcher.classList.toggle('hidden', !inGame);
        launcher.classList.toggle('running', view.running);
        $('quickToggle').textContent = view.running ? '■' : '▶';
        $('openPanel').textContent = view.running ? '挂机中' : '挂机';

        const badge = $('statusBadge');
        badge.className = `badge ${view.status}`;
        badge.textContent = STATUS_LABELS[view.status] || '未启动';
        $('statusMsg').textContent = view.message;
        $('statsText').textContent = `击杀 ${view.kills} · ${formatDuration(view.elapsedSec)}`;

        const btn = $('startStopBtn');
        btn.classList.toggle('stop', view.running);
        btn.textContent = view.running ? '■ 停止挂机' : '▶ 开始挂机';
    };

    const engine = createAutoHuntEngine({
        bridge,
        movement,
        onStateChange: renderView,
        onAutoLoot: async (enable) => {
            try {
                await api.server.request('roautohunt', `autoloot ${enable ? 1 : 0}`);
            } catch {}
        },
    });
    engine.updateConfig(saved);

    const populateSlotSelects = () => {
        const slots = bridge.slots(18);
        const cfg = engine.getView().config;
        for (const id of SLOT_IDS) {
            const sel = $(id);
            sel.replaceChildren();
            const noneOpt = document.createElement('option');
            noneOpt.value = '-1';
            noneOpt.textContent = '不启用';
            sel.append(noneOpt);
            for (const s of slots) {
                const opt = document.createElement('option');
                opt.value = String(s.index);
                opt.textContent = s.empty
                    ? `${s.key}（空）`
                    : `${s.key} · ${s.name}${s.isSkill && s.level > 0 ? ` Lv.${s.level}` : ''}`;
                sel.append(opt);
            }
            sel.value = String(cfg[id]);
        }
    };

    const syncFormFromConfig = () => {
        const cfg = engine.getView().config;
        populateSlotSelects();
        $('combatMode').value = cfg.combatMode;
        $('patrolMode').value = cfg.patrolMode;
        $('autoLoot').checked = cfg.autoLoot;
        $('autoPickup').checked = cfg.autoPickup;
        $('autoRest').checked = cfg.autoRest;
        for (const numId of ['restBelowHp', 'restUntilHp', 'restBelowSp', 'restUntilSp', 'atkSkill1Sec', 'atkSkill2Sec', 'hpPct', 'spPct', 'healPct', 'escapePct', 'buff1Sec', 'buff2Sec']) {
            $(numId).value = String(cfg[numId]);
        }
    };

    const savePatch = (patch) => {
        const next = engine.updateConfig(patch);
        try { api.preferences.set('config', next); } catch {}
    };

    for (const id of SLOT_IDS) {
        $(id).addEventListener('change', (e) => savePatch({ [id]: Number(e.target.value) }));
    }
    $('combatMode').addEventListener('change', (e) => savePatch({ combatMode: e.target.value }));
    $('patrolMode').addEventListener('change', (e) => savePatch({ patrolMode: e.target.value }));
    $('autoLoot').addEventListener('change', (e) => savePatch({ autoLoot: e.target.checked }));
    $('autoPickup').addEventListener('change', (e) => savePatch({ autoPickup: e.target.checked }));
    $('autoRest').addEventListener('change', (e) => savePatch({ autoRest: e.target.checked }));
    for (const numId of ['restBelowHp', 'restUntilHp', 'restBelowSp', 'restUntilSp', 'atkSkill1Sec', 'atkSkill2Sec', 'hpPct', 'spPct', 'healPct', 'escapePct', 'buff1Sec', 'buff2Sec']) {
        $(numId).addEventListener('change', (e) => {
            savePatch({ [numId]: Number(e.target.value) });
            syncFormFromConfig();
        });
    }

    const queryServerMapStatus = async (mapName = '') => {
        try {
            const reply = await api.server.request('roautohunt', 'status');
            const [town, noSkill, srvMap] = String(reply || '').split('|');
            engine.setMapInfo({
                map: srvMap || mapName,
                isTown: town === '1',
                isNoSkill: noSkill === '1',
            });
        } catch {
            engine.setMapInfo({ map: mapName, isTown: false, isNoSkill: false });
        }
    };

    let starting = false;
    const toggleRun = async () => {
        if (starting) return;
        if (engine.getView().running) {
            engine.stop('idle', '已手动停止挂机');
            return;
        }
        starting = true;
        try {
            await queryServerMapStatus(bridge.state()?.map || '');
            engine.start();
        } finally {
            starting = false;
        }
    };

    const setPanelOpen = (open) => {
        panelOpen = Boolean(open);
        $('panel').classList.toggle('hidden', !panelOpen);
        if (panelOpen) syncFormFromConfig();
    };

    const openStorage = async () => {
        try {
            await api.server.request('roautohunt', 'storage');
        } catch {}
    };

    $('openPanel').addEventListener('click', () => setPanelOpen(!panelOpen));
    $('closePanel').addEventListener('click', () => setPanelOpen(false));
    $('quickToggle').addEventListener('click', toggleRun);
    $('startStopBtn').addEventListener('click', toggleRun);
    $('storageBtn').addEventListener('click', openStorage);
    $('panelStorageBtn').addEventListener('click', openStorage);
    $('refreshSlotsBtn').addEventListener('click', populateSlotSelects);

    // Draggable header
    let dragState = null;
    $('dragHead').addEventListener('pointerdown', (e) => {
        if (e.target.closest('button')) return;
        const panel = $('panel');
        const rect = panel.getBoundingClientRect();
        dragState = { dx: e.clientX - rect.left, dy: e.clientY - rect.top };
        e.preventDefault();
    });
    const onPointerMove = (e) => {
        if (!dragState) return;
        const panel = $('panel');
        const left = Math.min(Math.max(8, e.clientX - dragState.dx), Math.max(8, window.innerWidth - panel.offsetWidth - 8));
        const top = Math.min(Math.max(8, e.clientY - dragState.dy), Math.max(8, window.innerHeight - 60));
        panel.style.left = `${left}px`;
        panel.style.top = `${top}px`;
        panel.style.right = 'auto';
    };
    const onPointerUp = () => { dragState = null; };
    window.addEventListener('pointermove', onPointerMove);
    window.addEventListener('pointerup', onPointerUp);
    api.cleanup(() => {
        window.removeEventListener('pointermove', onPointerMove);
        window.removeEventListener('pointerup', onPointerUp);
    });

    // Global Alt+H hotkey to toggle panel & manual steering yield
    const onKeyDown = (e) => {
        if (e.altKey && !e.ctrlKey && !e.metaKey && e.code === 'KeyH') {
            if (!inGame) return;
            e.preventDefault();
            setPanelOpen(!panelOpen);
            return;
        }
        if (['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.code)) {
            engine.notifyManualAction(2200);
        }
    };
    const onCanvasPointerDown = (e) => {
        if (e.target && e.target.tagName === 'CANVAS') {
            engine.notifyManualAction(2500);
        }
    };
    window.addEventListener('keydown', onKeyDown, true);
    window.addEventListener('pointerdown', onCanvasPointerDown, true);
    api.cleanup(() => {
        window.removeEventListener('keydown', onKeyDown, true);
        window.removeEventListener('pointerdown', onCanvasPointerDown, true);
    });

    // Game events
    api.on('map:enter', (ev) => {
        inGame = true;
        renderView(engine.getView());
        window.setTimeout(() => queryServerMapStatus(ev?.name || ''), 450);
    });
    api.on('map:leave', () => {
        if (engine.getView().running) {
            engine.stop('stopped', '已切换地图，挂机自动停止');
        }
    });
    api.on('exit', () => {
        inGame = false;
        setPanelOpen(false);
        engine.stop('idle', '未启动');
    });
    api.on('combat:damage', (ev) => engine.notifyCombatDamage(ev));

    // Main loop (350ms cadence: responsive survival without spamming packets)
    const tickTimer = window.setInterval(() => {
        engine.tick();
        if (panelOpen && engine.getView().running) {
            renderView(engine.getView());
        }
    }, 350);
    api.cleanup(() => {
        window.clearInterval(tickTimer);
        engine.stop('idle', '已卸载');
    });

    if (bridge.state()) {
        inGame = true;
        queryServerMapStatus(bridge.state().map || '');
    }
    syncFormFromConfig();
    renderView(engine.getView());
}
