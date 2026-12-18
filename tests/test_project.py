import json, unittest, subprocess
from agents.dispatch import route, POLICY
from tools.build_client import catalogs, patch, ROOT

class Checks(unittest.TestCase):
    def test_policy(self):
        allowed={'gpt-6.3-astra','gpt-6-luna','gemini-4-neon-high','gemini-4-neon-xhigh',
                 'gemini-4-hydrogen-high','gemini-4-hydrogen-medium'}
        self.assertEqual(set(sum(POLICY['models'].values(),[])),allowed)
        for role, (_, *models) in POLICY['roles'].items():
            for model in models:
                self.assertIn(model,allowed)
                self.assertIn(route(role,model),('chatgpt','agy'))
        for model in ('gpt-6-astra','gpt-6.2-astra','auto','gemini-4-carbon-high','gpt-6-luna'):
            with self.assertRaises(ValueError): route('00',model)
    def test_version_guard(self):
        with self.assertRaises(ValueError): patch(b'new client',{})
    def test_display(self):
        data=catalogs()
        self.assertEqual(data['monsters']['1002'],'波利')
        self.assertEqual(data['items']['501'],'红色药水')
        self.assertEqual(data['skills']['5'],'狂击')
        code='const roZH='+json.dumps(data,ensure_ascii=False)+';\n'+(ROOT/'client/display.js').read_text()
        code+="""
const assert = require('node:assert/strict');
const quest = {Title:'First step to the world',RewardEXP:123,NpcPosX:122,Description:[]};
const cn = roQuest(7472,quest);
assert.equal(cn.Title,'踏入世界的第一步');
assert.equal(cn.Summary,'与亨先生交谈');
assert.equal(cn.NpcPosX,122);
assert.equal(cn.RewardEXP,123);
assert.equal(roQuest(999999,quest),quest);
assert.equal(quest.Title,'First step to the world');
assert.equal(roZH.nameplates['Con-Chliina Crewman'],'康奇利纳号船员');
assert.equal(roZH.items[23484],'急救箱（5级）');
assert.equal(roAidBox('1x First Aid Box(10)'),'急救箱（10级） × 1');
assert.equal(roNPC('I am Alice!'),'我叫Alice！');
assert.equal(roNPC('Wow! Thanks a lot!'),'哇！太感谢你了！');
assert.equal(roNPC('other line'),'other line');
assert.equal(roLabel('toString'),'toString');
assert.equal(roLabel('Inventory'),'物品栏');
assert.equal(roNPC('I am $&!'),'我叫$&！');
assert.equal(roNPC('I am <player>!'),'I am <player>!');
"""
        subprocess.run(['node','-'],input=code,text=True,check=True)
