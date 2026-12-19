import json, subprocess, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class AutoHuntTests(unittest.TestCase):
    def test_mod_manifest_and_npc_script(self):
        mod = json.loads((ROOT / 'client/ro-auto-hunt/mod.json').read_text(encoding='utf-8'))
        self.assertEqual(mod['name'], 'ro-auto-hunt')
        self.assertIn('挂机', mod['description'])
        npc = (ROOT / 'client/ro-auto-hunt/npc/ro_autohunt.txt').read_text(encoding='utf-8')
        self.assertIn('bindatcmd "roautohunt"', npc)
        self.assertIn('MF_TOWN', npc)
        self.assertIn('@autoloot 100', npc)
        self.assertIn('openstorage;', npc)
        self.assertIn('ALL_INCCARRY', npc)
        # Never ship conf/groups.yml so it cannot conflict with player-commands
        self.assertFalse((ROOT / 'client/ro-auto-hunt/conf/groups.yml').exists())

    def test_bridge_and_state_machine(self):
        display_src = (ROOT / 'client/display.js').read_text(encoding='utf-8')
        mod_path = (ROOT / 'client/ro-auto-hunt/client/index.js').as_uri()
        script = f"""
import assert from 'node:assert/strict';
import {{ createAutoHuntEngine, normalizeConfig }} from {json.dumps(mod_path)};

// 1. Test roAutoHuntCreateBridge from client/display.js
const roZH = {{ ui: {{}}, npc: {{}}, maps: {{}}, quests: {{}}, mapSigns: {{ titles: {{}}, subtitles: {{}} }} }};
const loadBridge = new Function('roZH', {json.dumps(display_src)} + '\\nreturn roAutoHuntCreateBridge;');
const roAutoHuntCreateBridge = loadBridge(roZH);

const sentPackets = [];
const castLog = [];
let targetSelFlag = 0;
let targetSelSkill = null;
let targetSelRemoved = 0;

const ACTION = {{ IDLE: 0, WALK: 1, SIT: 2, DIE: 8 }};
const pc = {{
    GID: 1001,
    objecttype: 1,
    ACTION,
    action: ACTION.IDLE,
    attack_range: 1,
    position: [100, 100],
    life: {{ hp: 500, hp_max: 1000, sp: 200, sp_max: 200 }},
    cast: {{ display: false }},
    constructor: {{ TYPE_MOB: 5, TYPE_ITEM: 6 }},
}};
const groundChest = {{
    GID: 3001, objecttype: 6, remove_tick: 0, position: [104, 100],
}};
const mobAlive = {{
    GID: 2001, objecttype: 5, ACTION, action: ACTION.IDLE, remove_tick: 0,
    position: [103, 100], life: {{ hp: -1, hp_max: -1 }}, display: {{ name: '波利' }}, isVisible: () => true,
}};
const mobDead = {{
    GID: 2002, objecttype: 5, ACTION, action: ACTION.DIE, remove_tick: 0,
    position: [101, 100], life: {{ hp: 0, hp_max: 50 }}, display: {{ name: '波利' }}, isVisible: () => true,
}};
const mobFriendly = {{
    GID: 2003, objecttype: 5, ACTION, action: ACTION.IDLE, remove_tick: 0,
    position: [101, 101], life: {{ hp: 100, hp_max: 100 }}, display: {{ name: '友方' }}, isVisible: () => true,
}};
let focusEntity = null;
const entityMap = new Map([[2001, mobAlive], [2002, mobDead], [2003, mobFriendly]]);

const shortcutList = [
    {{ isSkill: true, ID: 5, count: 10 }},     // F1: 狂击 (ENEMY)
    {{ isSkill: false, ID: 501, count: 1 }},   // F2: 红色药水 (ITEM)
    {{ isSkill: true, ID: 28, count: 10 }},    // F3: 治愈术 (FRIEND)
    {{ isSkill: true, ID: 89, count: 10 }},    // F4: 暴风雪 (PLACE)
];

const bridge = roAutoHuntCreateBridge({{
    Session: {{ Entity: pc, moveAction: null }},
    EntityManager: {{
        get: (id) => entityMap.get(id) || null,
        getFocusEntity: () => focusEntity,
        setFocusEntity: (e) => {{ focusEntity = e; }},
        getEntitiesSortedByDistance: (self, type) => (type === 6 ? [groundChest] : [mobDead, mobFriendly, mobAlive]),
    }},
    PathFinding: {{
        search: (x0, y0, x1, y1, r, out) => {{ out.push(x0, y0, x1, y1); return 2; }},
    }},
    UIManager: {{
        components: {{
            ShortCut: {{
                getList: () => shortcutList,
                onShortCut: ({{ cmd }}) => {{
                    const idx = Number(cmd.replace('EXECUTE', ''));
                    if (idx === 0) {{ targetSelFlag = 1; targetSelSkill = {{ SKID: 5, level: 10 }}; }}
                    else if (idx === 1) {{ targetSelFlag = 0; targetSelSkill = null; castLog.push('item:501'); }}
                    else if (idx === 2) {{ targetSelFlag = 16; targetSelSkill = {{ SKID: 28, level: 10 }}; }}
                    else if (idx === 3) {{ targetSelFlag = 2; targetSelSkill = {{ SKID: 89, level: 10 }}; }}
                }},
            }},
        }},
    }},
    SkillTargetSelection: {{
        getFlag: () => targetSelFlag,
        getSkill: () => targetSelSkill,
        onUseSkillToId: (skid, lv, gid) => castLog.push(`id:${{skid}}:${{lv}}:${{gid}}`),
        onUseSkillToPos: (skid, lv, x, y) => castLog.push(`pos:${{skid}}:${{lv}}:${{x}},${{y}}`),
        remove: () => {{ targetSelFlag = 0; targetSelSkill = null; targetSelRemoved++; }},
    }},
    Network: {{ sendPacket: (p) => sentPackets.push(p) }},
    PACKET: {{ CZ: {{ REQUEST_ACT: function(){{}}, REQUEST_ACT2: function(){{}}, REQUEST_MOVE: function(){{ this.dest = [0, 0]; }}, REQUEST_MOVE2: function(){{ this.dest = [0, 0]; }}, ITEM_PICKUP: function(){{}}, ITEM_PICKUP2: function(){{}} }} }},
    PacketVerManager: {{ value: 20221005 }},
    DB: {{
        getSkillName: (id) => ({{ 5: '狂击', 28: '治愈术', 89: '暴风雪' }}[id] || ''),
        getItemInfo: (id) => ({{ 501: {{ identifiedDisplayName: '红色药水' }} }}[id] || null),
    }},
    Camera: {{ currentMap: 'prt_fild08.rsw' }},
    isFriendly: (e) => e.GID === 2003,
    inputState: () => ({{ canMove: true, editing: false, composing: false, capturing: false }}),
    ExtensionRuntime: {{ movement: {{ clear: () => {{}} }} }},
}});

const st0 = bridge.state();
assert.equal(st0.map, 'prt_fild08');
assert.equal(st0.nearbyMobCount, 1);

const slots = bridge.slots(4);
assert.equal(slots[0].name, '狂击');
assert.equal(slots[1].name, '红色药水');

// focusNearestMob skips dead & friendly mobs
const found = bridge.focusNearestMob([], 18);
assert.equal(found.id, 2001);
assert.equal(bridge.focusNearestMob([2001], 18), null);

// Cast enemy target skill, ground AoE, self-friend buff, instant item, and safe cancel on item mismatch
assert.equal(bridge.castShortcut(0, 'enemy', 2001), 'cast-enemy');
assert.equal(bridge.castShortcut(3, 'enemy', 2001), 'cast-ground');
assert.equal(bridge.castShortcut(2, 'self'), 'cast-self');
assert.equal(bridge.castShortcut(1, 'item'), 'cast');
assert.equal(bridge.castShortcut(0, 'item'), 'cancelled');
assert.equal(targetSelFlag, 0);
assert.deepEqual(castLog, ['id:5:10:2001', 'pos:89:10:103,100', 'id:28:10:1001', 'item:501']);

// Sit / Stand toggle
assert.equal(bridge.setSit(false), false); // already standing
assert.equal(bridge.setSit(true), true);
assert.equal(sentPackets.at(-1).action, 2);
pc.action = ACTION.SIT;
assert.equal(bridge.setSit(false), true);
assert.equal(sentPackets.at(-1).action, 3);
pc.action = ACTION.IDLE;

// Ground item / treasure chest pickup (walk + pickup moveAction when dist > 2)
assert.equal(st0.nearbyItemCount, 1);
const picked = bridge.pickupNearestItem([], 10);
assert.equal(picked.id, 3001);
assert.equal(bridge.pickupNearestItem([3001], 10), null);

// 2. Test createAutoHuntEngine deterministic state machine
let fakeNow = 10000;
const actions = [];
let mockState = {{
    id: 1001, hp: 950, maxHp: 1000, sp: 180, maxSp: 200,
    action: 0, isDead: false, isSitting: false, isCasting: false,
    map: 'prt_fild08', pos: [100, 100], nearbyMobCount: 1,
    input: {{ canMove: true, editing: false, composing: false, capturing: false }},
    target: {{ id: 2001, dist: 3, isMob: true, isLivingMob: true }},
}};
let patrolMoved = null;
const mockMovement = {{
    begin: (dx, dy) => {{ patrolMoved = [dx, dy]; return true; }},
    end: () => {{ patrolMoved = null; }},
}};
const mockBridge = {{
    state: () => mockState,
    focusNearestMob: (excl) => (mockState.nearbyMobCount > 0 && !excl.includes(2001) ? {{ id: 2001, dist: 3, x: 103, y: 100 }} : null),
    attackMob: (id) => {{ actions.push(`atk:${{id}}`); return true; }},
    castShortcut: (idx, mode, tid) => {{ actions.push(`sc:${{idx}}:${{mode}}:${{tid || 0}}`); return 'cast-enemy'; }},
    setSit: (want) => {{ actions.push(`sit:${{want}}`); mockState.isSitting = want; return true; }},
}};

const engine = createAutoHuntEngine({{
    bridge: mockBridge,
    movement: mockMovement,
    now: () => fakeNow,
    random: () => 0.5,
    onAutoLoot: (on) => actions.push(`loot:${{on}}`),
}});
engine.updateConfig({{ hpSlot: 1, hpPct: 55, atkSkill1Slot: 0, atkSkill1Sec: 1.5, buff1Slot: 2, buff1Sec: 120, autoRest: true }});

// Refuse start in town
engine.setMapInfo({{ map: 'prontera', isTown: true }});
assert.equal(engine.start(), false);

// Start in field -> enables autoloot; same map with .rsw does NOT false-stop
engine.setMapInfo({{ map: 'prt_fild08', isTown: false }});
assert.equal(engine.start(), true);
assert.equal(actions.includes('loot:true'), true);
engine.setMapInfo({{ map: 'prt_fild08.rsw', isTown: false }});
assert.equal(engine.getView().running, true);

// Tick 1: casts buff1 first
actions.length = 0;
fakeNow += 2000;
engine.tick();
assert.deepEqual(actions, ['sc:2:self:0']);

// Tick 2: casts primary attack skill on enemy
actions.length = 0;
fakeNow += 2000;
engine.tick();
assert.deepEqual(actions, ['sc:0:enemy:2001']);

// Cast bar protection: skips attack while casting, STILL drinks emergency HP pot!
actions.length = 0;
mockState.isCasting = true;
mockState.hp = 400; // 40% < 55%
fakeNow += 2000;
engine.tick();
assert.deepEqual(actions, ['sc:1:item:0']);
mockState.isCasting = false;
mockState.hp = 950;

// Kill counting + out-of-combat sit-to-rest + no potion waste while safely sitting + wake up on hit
engine.notifyCombatDamage({{ own: true, target: 2001, amount: 120 }});
mockState.target = null;
mockState.nearbyMobCount = 0;
mockState.hp = 580; // 58%: above hpPct(55), below restBelowHp(60)
fakeNow += 3500;
actions.length = 0;
engine.tick();
assert.equal(engine.getView().kills, 1);
assert.deepEqual(actions, ['sit:true']);
assert.equal(engine.getView().status, 'resting');

// While safely sitting at 50% HP, does NOT waste HP potion
mockState.hp = 500;
fakeNow += 1500;
actions.length = 0;
engine.tick();
assert.deepEqual(actions, []);

// Hit while sitting -> immediately stands up!
engine.notifyCombatDamage({{ own: false, target: 1001, amount: 30 }});
fakeNow += 1000;
actions.length = 0;
engine.tick();
assert.equal(actions.includes('sit:false'), true);

// Map transition -> auto-stop safety
engine.setMapInfo({{ map: 'prt_fild07', isTown: false }});
assert.equal(engine.getView().running, false);
assert.equal(engine.getView().status, 'stopped');

// Death -> auto-stop safety
engine.setMapInfo({{ map: 'prt_fild08', isTown: false }});
mockState.hp = 950;
mockState.isSitting = false;
assert.equal(engine.start(), true);
mockState.isDead = true;
mockState.hp = 0;
fakeNow += 500;
engine.tick();
assert.equal(engine.getView().running, false);

// Config normalization clamps invalid values
const cfg = normalizeConfig({{ hpPct: 999, atkSkill1Slot: 99, combatMode: 'invalid' }});
assert.equal(cfg.hpPct, 95);
assert.equal(cfg.atkSkill1Slot, -1);
assert.equal(cfg.combatMode, 'hybrid');

console.log('AUTO HUNT BRIDGE & STATE MACHINE TESTS OK');
"""
        subprocess.run(['node', '--input-type=module', '-'], input=script, text=True, check=True)
