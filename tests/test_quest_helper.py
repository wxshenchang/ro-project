import json, subprocess, unittest
from pathlib import Path
from tools.build_client import catalogs

ROOT = Path(__file__).resolve().parents[1]


class QuestHelperTests(unittest.TestCase):
    def test_guide_catalog_and_manifest(self):
        guide = json.loads((ROOT / 'localization/quest_guide.json').read_text(encoding='utf-8'))
        self.assertGreaterEqual(len(guide['q']), 5000)
        with_npc = [r for r in guide['q'].values() if 'n' in r]
        self.assertGreaterEqual(len(with_npc), 5000)
        # Ensure no empty NPC name
        for r in with_npc:
            self.assertTrue(isinstance(r['n'][0], str) and r['n'][0].strip())
        # Ensure every whitelisted quest-only item links to >= 1 quest
        self.assertGreaterEqual(len(guide['qi']), 100)
        for iid, qids in guide['qi'].items():
            self.assertTrue(iid.isdigit())
            self.assertTrue(isinstance(qids, list) and len(qids) >= 1)

        mod = json.loads((ROOT / 'client/ro-quest-helper/mod.json').read_text(encoding='utf-8'))
        self.assertEqual(mod['name'], 'ro-quest-helper')
        npc = (ROOT / 'client/ro-quest-helper/npc/ro_quest_helper.txt').read_text(encoding='utf-8')
        self.assertIn('bindatcmd "roquest"', npc)
        self.assertIn('MF_NOWARPTO', npc)
        self.assertIn('ITEMINFO_TYPE) == IT_ETC', npc)
        self.assertIn('compare(.@map$, "@")', npc)
        self.assertFalse((ROOT / 'client/ro-quest-helper/conf/groups.yml').exists())

    def test_roquest_enrichment_bridge_and_obsolete_cleanup(self):
        data = catalogs()
        display_src = (ROOT / 'client/display.js').read_text(encoding='utf-8')
        mod_uri = (ROOT / 'client/ro-quest-helper/client/index.js').as_uri()
        script = f"""
import assert from 'node:assert/strict';
import {{
    findObsoleteQuestItems,
    safeBoundItemsForQuest,
    sortQuestsForDisplay,
    stripRoMarkup,
}} from {json.dumps(mod_uri)};

const roZH = {json.dumps(data, ensure_ascii=False)};
const loader = new Function('roZH', {json.dumps(display_src)} + '\\nreturn {{ roQuest, roQuestCreateBridge }};');
const {{ roQuest, roQuestCreateBridge }} = loader(roZH);

// 1. roQuest enriches quests missing <NAVI> without altering rewards or existing <NAVI>
const q7472 = roQuest(7472, {{ Title: 'First step', RewardEXP: 123, NpcPosX: 0, Description: [] }});
assert.equal(q7472.Title, '踏入世界的第一步');
assert.equal(q7472.RewardEXP, 123);
assert.ok(q7472.Description[0].includes('<NAVI>[克里图拉学院职员亨]<INFO>izlude,122,207</INFO></NAVI>'));
assert.equal(q7472.NpcNavi, 'izlude');
assert.equal(q7472.NpcPosX, 122);
assert.equal(q7472.NpcPosY, 207);

const q1100 = roQuest(1100, {{ Title: 'Sphinx', Description: [] }});
assert.ok(q1100.Description[0].includes('击杀目标'));
assert.ok(q1100.Description[0].includes('杰洛米'));
assert.ok(q1100.Description[0].includes('×20'));
assert.ok(roZH.questGuide.is['909'].d[0] === 1002 && roZH.questGuide.is['909'].d[1] === 1);

// Existing <NAVI> in 2293 is NOT duplicated
const q2293 = roQuest(2293, {{ Title: 'Companion', Description: [] }});
assert.equal((q2293.Description[0].match(/<NAVI>/g) || []).length, 1);

// 2. roQuestCreateBridge activeQuests, inventoryCounts, navigateTo
const navCalls = [];
let navAppended = false;
const rawQuests = {{
    7472: {{ questID: 7472, active: 1, hunt_list: [] }},
    1100: {{ questID: 1100, active: 1, hunt_list: {{ 1178: {{ mobGID: 1178, huntCount: 5, maxCount: 20, mobName: 'Zerom' }} }} }},
}};
const bridge = roQuestCreateBridge({{
    Session: {{ Entity: {{ position: [120, 150] }} }},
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
console.log('QUEST HELPER TESTS OK');
"""
        subprocess.run(['node', '--input-type=module', '-'], input=script, text=True, check=True)
