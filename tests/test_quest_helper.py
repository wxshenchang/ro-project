import json, subprocess, unittest
from pathlib import Path
from tools.build_client import catalogs

ROOT = Path(__file__).resolve().parents[1]


class QuestHelperTests(unittest.TestCase):
    def test_guide_catalog_and_manifest(self):
        guide = json.loads((ROOT / 'localization/quest_guide.json').read_text(encoding='utf-8'))
        self.assertGreaterEqual(len(guide['q']), 5000)
        with_npc = [r for r in guide['q'].values() if 'n' in r]
        self.assertGreaterEqual(len(with_npc), 4500)
        # Ensure no empty NPC name
        for r in with_npc:
            self.assertTrue(isinstance(r['n'][0], str) and r['n'][0].strip())
        # Ensure every whitelisted quest-only item links to >= 1 quest
        self.assertGreaterEqual(len(guide['qi']), 100)
        for iid, qids in guide['qi'].items():
            self.assertTrue(iid.isdigit())
            self.assertTrue(isinstance(qids, list) and len(qids) >= 1)

        # Ensure available quest givers catalog is populated and excludes mid-chain/GM-map traps
        self.assertGreaterEqual(len(guide['av']), 800)
        av_ids = {row[0] for row in guide['av']}
        self.assertNotIn(11800, av_ids)  # mid-chain EP19 step
        self.assertNotIn(14485, av_ids)  # mid-chain EP16 step
        for row in guide['av']:
            self.assertFalse(row[2].startswith(('new_1-', 'sec_in', 'sec_pri')))
        for row in guide['av'][:50]:
            self.assertEqual(len(row), 8)
            self.assertIsInstance(row[0], int)
            self.assertTrue(isinstance(row[1], str) and row[1].strip())
            self.assertTrue(isinstance(row[2], str) and row[2].strip())
            self.assertIn(row[7], (1, 2, 3, 4))

        mod = json.loads((ROOT / 'client/ro-quest-helper/mod.json').read_text(encoding='utf-8'))
        self.assertEqual(mod['name'], 'ro-quest-helper')
        npc = (ROOT / 'client/ro-quest-helper/npc/ro_quest_helper.txt').read_text(encoding='utf-8')
        self.assertIn('bindatcmd "roquest"', npc)
        self.assertIn('MF_PVP', npc)
        self.assertIn('ITEMINFO_TYPE) == IT_ETC', npc)
        self.assertIn('compare(.@map$, "@")', npc)
        self.assertIn('.@op$ == "avail"', npc)
        self.assertIn('getarraysize(.@ids$)', npc)
        self.assertNotIn('= explode(', npc)
        self.assertFalse((ROOT / 'client/ro-quest-helper/conf/groups.yml').exists())

    def test_roquest_enrichment_bridge_and_obsolete_cleanup(self):
        data = catalogs()
        display_src = (ROOT / 'client/display.js').read_text(encoding='utf-8')
        mod_uri = (ROOT / 'client/ro-quest-helper/client/index.js').as_uri()
        script = f"""
import assert from 'node:assert/strict';
import {{
    filterAvailableQuests,
    findObsoleteQuestItems,
    safeBoundItemsForQuest,
    sortQuestsForDisplay,
    stripRoMarkup,
}} from {json.dumps(mod_uri)};

const roZH = {json.dumps(data, ensure_ascii=False)};
const loader = new Function('roZH', {json.dumps(display_src)} + '\\nreturn {{ roQuest, roMobName, roSignBoard, roNPC, roQuestCreateBridge }};');
const {{ roQuest, roMobName, roSignBoard, roNPC, roQuestCreateBridge }} = loader(roZH);

// 0. roMobName, roSignBoard, and padded/menu roNPC translations
assert.equal(roMobName(1175, 'Tarou'), '白鼠');
assert.equal(roMobName(1175, 'Lv.22 Tarou (356/356)'), 'Lv.22 白鼠 (356/356)');
assert.equal(roMobName(1002, 'Lv.1 Poring (55/55 | 100%)'), 'Lv.1 波利 (55/55 | 100%)');
assert.equal(roSignBoard('  Paramarket', '  파라마켓'), '  帕拉市场');
assert.equal(roSignBoard('낙원단 주화서비스', '낙원단 주화서비스'), '乐园团硬币服务');
assert.equal(roNPC(' ~ Towns'), ' ~ 城镇');
assert.equal(roNPC('Shop types'), '商店类型');
assert.ok(roNPC('Last Warp ^777777[moc_para01]^000000').startsWith('上次传送 ^777777[') && !roNPC('Last Warp ^777777[moc_para01]^000000').includes('moc_para01'));
assert.equal(roZH.questGuide.q['7135'].h[0][3], 'prt_sewb2');

// 1. roQuest preserves original clean Chinese description in native Alt+U window
const q7472 = roQuest(7472, {{ Title: 'First step', RewardEXP: 123, NpcPosX: 0, Description: [] }});
assert.equal(q7472.Title, '踏入世界的第一步');
assert.equal(q7472.RewardEXP, 123);
assert.equal(q7472.Description[0], '去见克里图拉学院的工作人员亨。');

// Official <NAVI> takes priority over legacy script placements (e.g., 2294 -> prt_fild08, not new_1-3)
assert.equal(roZH.questGuide.q['2294'].n[1], 'prt_fild08');
assert.ok(roZH.questGuide.is['909'].d[0] === 1002 && roZH.questGuide.is['909'].d[1] === 1);

// 2. roQuestCreateBridge activeQuests, inventoryCounts, navigateTo
const navCalls = [];
let navAppended = false;
const rawQuests = {{
    7472: {{ questID: 7472, active: 1, hunt_list: [] }},
    1100: {{ questID: 1100, active: 1, hunt_list: {{ 1178: {{ mobGID: 1178, huntCount: 5, maxCount: 20, mobName: 'Zerom' }} }} }},
}};
const bridge = roQuestCreateBridge({{
    Session: {{ Entity: {{ position: [120, 150], clevel: 12 }} }},
    MapRenderer: {{ currentMap: 'izlude.rsw' }},
    Camera: {{ currentMap: 'izlude.rsw' }},
    getQuestList: () => rawQuests,
    UIManager: {{
        getComponent: (name) => {{
            if (name === 'Inventory') {{
                return {{
                    list: [
                        {{ ITID: 6029, count: 2, WearState: 0 }},  // bound quest item for 7018 (completed)
                        {{ ITID: 909, count: 50, WearState: 0 }},  // normal Jellopy (NOT in whitelist)
                        {{ ITID: 2301, count: 1, WearState: 16 }}, // equipped armor (WearState > 0)
                        {{ ITID: 6036, count: 1, WearState: 0 }},  // bound quest item for 8198
                    ],
                }};
            }}
            if (name === 'Navigation') {{
                return {{
                    __active: navAppended,
                    append: () => {{ navAppended = true; }},
                    getRoot: () => null,
                    navigateTo: (arg) => navCalls.push(arg),
                }};
            }}
            return null;
        }},
    }},
}});

assert.equal(bridge.currentMap(), 'izlude');
const inv = bridge.inventoryCounts();
assert.equal(inv['6029'], 2);
assert.equal(inv['2301'], undefined); // equipped gear excluded

const active = bridge.activeQuests();
assert.equal(active.length, 2);
const sorted = sortQuestsForDisplay(active, 'izlude');
assert.equal(sorted[0].id, 7472); // current map quest prioritized first

assert.equal(bridge.navigateTo('izlude', 122, 207, '亨先生'), true);
assert.equal(navAppended, true);
assert.equal(navCalls[0].endMap, 'izlude');
assert.equal(navCalls[0].endX, 122);

// 3. Obsolete quest item scanner safety
const qi = bridge.questOnlyItems();
// With 7018 & 8198 NOT active: both 6029 and 6036 are detected; 909 (Jellopy) is NEVER detected!
const obs1 = findObsoleteQuestItems(active, inv, qi);
assert.deepEqual(obs1.map((x) => x.id), [6029, 6036]);

// If 8198 IS active, 6036 must be protected and NOT listed as obsolete!
const obs2 = findObsoleteQuestItems([...active, {{ id: 8198, active: 1, guideItems: [], boundItems: [6036] }}], inv, qi);
assert.deepEqual(obs2.map((x) => x.id), [6029]);

// safeBoundItemsForQuest protects items shared with another active quest
const qA = {{ id: 8204, active: 1, boundItems: [6038] }};
const qB = {{ id: 8209, active: 1, boundItems: [6038] }};
assert.deepEqual(safeBoundItemsForQuest(qA, [qA, qB], {{ '6038': 1 }}), []);
assert.deepEqual(safeBoundItemsForQuest(qA, [qA], {{ '6038': 1 }}), [6038]);

assert.equal(stripRoMarkup('^0055FF交付：^000000<NAVI>[亨]<INFO>izlude,122,207</INFO></NAVI>'), '交付：[亨]');

// 4. Available quests discovery & filtering
assert.equal(bridge.playerLevel(), 12);
const allAvail = bridge.availableQuests();
assert.ok(allAvail.length >= 800);
// Exclude active quest 1100 and server-confirmed completed quest 4269
const statusMap = new Map([[4269, false], [1237, true]]);
const lv12Avail = filterAvailableQuests(allAvail, active, 12, 0, '', 'izlude', statusMap);
assert.ok(lv12Avail.length > 0);
assert.ok(!lv12Avail.some((q) => q.id === 1100)); // active excluded
assert.ok(!lv12Avail.some((q) => q.id === 4269)); // server-completed excluded
assert.ok(!lv12Avail.some((q) => q.minLv > 12));  // above-level quests excluded
assert.ok(!lv12Avail.some((q) => q.maxLv > 0 && 12 > q.maxLv)); // expired quests excluded
assert.equal(lv12Avail[0].npc.map, 'izlude');     // current map prioritized first
const acadLv12 = filterAvailableQuests(allAvail, active, 12, 1, '', 'iz_ac01', statusMap);
assert.ok(acadLv12.length > 0 && acadLv12.every((q) => q.cat === 1));
const acadLv22 = filterAvailableQuests(allAvail, active, 22, 1, '', 'izlude', statusMap);
assert.equal(acadLv22.length, 0);                 // Lv.22 has graduated from Lv.1~20 Academy quests
const lv150Main = filterAvailableQuests(allAvail, active, 150, 3, '', '', null);
assert.ok(lv150Main.length > 0 && lv150Main[0].minLv >= 100 && lv150Main.every((q) => q.minLv <= 150));
console.log('QUEST HELPER TESTS OK');
"""
        subprocess.run(['node', '--input-type=module', '-'], input=script, text=True, check=True)
