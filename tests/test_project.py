import json, unittest, subprocess
from agents.dispatch import route, POLICY
from tools.build_client import catalogs, patch, ROOT

class Checks(unittest.TestCase):
    def test_policy(self):
        allowed={'gpt-6.3-astra','gpt-6-luna','gemini-4-neon','gemini-4-hydrogen'}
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
// DeepSeek 第一批简中词库回归：UI、含导航标签的 NPC 句子、名牌与任务三字段
assert.equal(roLabel('Base Lv.'),'基本等级');
assert.equal(roLabel('HP.'),'HP.');
assert.equal(roLabel('SP.'),'SP.');
assert.equal(roLabel('Read'),'阅读');
assert.equal(roLabel('Auto Read'),'自动阅读');
assert.equal(roLabel('__unmatched_ui_key__'),'__unmatched_ui_key__');
assert.equal(
  roNPC('<NAVI>[Battle Trainer Subino]<INFO>iz_ac01,59,83</INFO></NAVI> will give you several battle missions.'),
  '<NAVI>[战斗教官苏比诺]<INFO>iz_ac01,59,83</INFO></NAVI>会给你几项战斗任务。'
);
assert.equal(roZH.nameplates['Tutorial Instructor'],'教程教官');
assert.equal(roZH.nameplates['[Swordman Classroom]'],'[剑士教室]');
const q2293 = {Title:"Adventurer's Companion",RewardEXP:456,NpcPosX:45,Description:[]};
const cn2293 = roQuest(2293,q2293);
assert.equal(cn2293.Title,'冒险者的伙伴');
assert.equal(cn2293.Summary,'与资深冒险者交谈');
assert.deepEqual(cn2293.Description,['在克里图拉学院与<NAVI>[资深冒险者]<INFO>iz_ac01.gat,45,80,0,101,0</INFO></NAVI>交谈。']);
assert.equal(cn2293.RewardEXP,456);
assert.equal(cn2293.NpcPosX,45);
const cn13102 = roQuest(13102,{Title:'Spinning kick',Description:[]});
assert.equal(cn13102.Title,'回旋踢');
assert.equal(cn13102.Summary,'回旋踢');
assert.ok(cn13102.Description[0].startsWith('回旋踢'));
assert.ok(cn13102.Description[0].includes('<NAVI>'));
// DeepSeek 第二批核心体验包回归：UI 属性、MsgStringTable、NPC 菜单选项、卡普拉与名牌
assert.equal(roLabel('Item Search'),'物品搜索');
assert.equal(roLabel('Failed to Connect to Server.'),'无法连接服务器。');
assert.equal(roNPC('Let me get on the ship!'),'让我上船吧！');
assert.equal(roNPC('[ Kafra Employee ]'),'[ 卡普拉服务人员 ]');
assert.equal(roZH.nameplates['Kafra Service'],'卡普拉服务');
assert.equal(roZH.nameplates['Hugel Guide Granny'],'毁葛向导婆婆');
// DeepSeek 第三批主城与商店功能 NPC 回归（含碎片跳过校验）
assert.equal(roNPC('[Spectator]'),'[观众]');
assert.equal(roNPC('s'),'s');
assert.equal(roZH.nameplates['Pet Enthusiast'],'宠物爱好者');
// 第五批全量地图、技能与魔物名称回归
assert.equal(roZH.maps['hugel'],'田园小镇毁葛');
assert.equal(roZH.maps['xmas'],'雪之村姜饼城');
assert.equal(roZH.skills['526'],'投掷赞尼');
assert.equal(roZH.monsters['1039'],'巴风特');
// 第六批全量物品与常用公共 NPC 回归
assert.equal(roZH.items['4001'],'波利卡片');
assert.equal(roZH.items['984'],'神之金属');
assert.equal(roZH.items['985'],'铝');
assert.equal(roNPC('[Airship Crew]'),'[飞空艇船员]');
// 第四批全职业转职 NPC、名牌与任务三字段回归
assert.equal(roNPC('[Father Mareusis]'),'[马鲁西斯神父]');
assert.equal(roZH.nameplates['Job Repair'],'转职修复');
const cn70250 = roQuest(70250,{Title:'Raffle Cool Time',Description:[]});
assert.equal(cn70250.Title,'抽奖冷却');
assert.equal(cn70250.Summary,'等待计时结束');
// 第七批回忆副本与经典主城 NPC 回归
assert.equal(
  roNPC('The Assassin and Rogue Guilds share the same root. Of course, we cooperate with each other.'),
  '刺客公会和流氓公会同出一源。当然，我们彼此合作。'
);
assert.equal(roZH.nameplates['Captain of the Guard'],'卫队长');
assert.equal(roNPC('Master Varmundt is not detected within the network.'),'网络范围内未检测到霸肋门德大人。');
// 第 1～8 批全量复核回归：魔物逐字母乱译修复、技能/地图空格清理、物品官译修复与署名统一
assert.equal(roZH.monsters['2415'],'骑士领主赛依连');
assert.equal(roZH.monsters['2416'],'十字刺客艾勒梅斯');
assert.equal(roZH.monsters['2916'],'大本钟');
assert.equal(roZH.monsters['3074'],'时间支配者');
assert.equal(roZH.skills['158'],'穿刺攻击');
assert.equal(roZH.skills['5338'],'全面保护');
assert.equal(roZH.skills['5405'],'午夜警戒');
assert.equal(roZH.maps['harboro2'],'地下水道');
assert.equal(roZH.maps['lasa_in01'],'拉萨尼亚室内');
assert.equal(roZH.items['1191'],'海鹰召唤者');
assert.equal(roZH.items['2239'],'单眼眼镜');
assert.equal(roZH.items['16007'],'雷神之锤');
assert.equal(roZH.items['11520'],'穆拉柑橘');
assert.equal(roZH.nameplates['Miriam'],'米莉安');
assert.equal(roZH.nameplates['Charleston 1'],'查尔斯顿1号');
// 世界地图标签、导航/同伴面板 UI 与学院接待员变量菜单回归
assert.equal(roWorldMapName('prontera','Prontera City'),'普隆德拉');
assert.equal(roWorldMapName('unknown_id','Midgard'),'米德加尔特大陆');
assert.equal(roLabel('Companions'),'同伴');
assert.equal(roLabel('Coordinates'),'坐标');
assert.equal(roNPC('Register for the Academy'),'报名加入学院');
assert.equal(roNPC('Coversation finished'),'结束对话');
// 动态角色名模板匹配 + 内置客户端插件（同伴全页签/造型师/UI缩放/资料库）回归
assert.equal(roNPC('Let me see... Your name is... test14564561ff.','test14564561ff'),'让我看看……你的名字是……test14564561ff。');
assert.equal(roLabel('% / emergency'),'% / 紧急');
assert.equal(roLabel('% / until'),'% / 恢复至');
assert.equal(roLabel('No saved companions yet.'),'暂无已保存的同伴。');
assert.equal(roLabel('No companion is summoned right now.'),'当前没有已召唤的同伴。');
assert.equal(roLabel('Stylist'),'造型师');
assert.equal(roLabel('UI Scale'),'界面缩放');
assert.equal(roLabel('Database'),'资料库');
// common-npcs（治疗师/造型师/转职大师/传送员）名牌、静态菜单与动态句式回归
assert.equal(roZH.nameplates['Healer'],'治疗师');
assert.equal(roZH.nameplates['Job Master'],'转职大师');
assert.equal(roZH.nameplates['Warper'],'传送员');
assert.equal(roNPC('Healing costs 5,000 Zeny.'),'治疗需要 5,000 赞尼。');
assert.equal(roNPC('This is style #12.'),'当前为第 12 号样式。');
assert.equal(roNPC('~ Next (^0055FF3^000000)'),'~ 下一个 (^0055FF3^000000)');
assert.equal(roNPC('Do you want to change into ^0055FFKnight^000000 class?'),'确定要转职为 ^0055FF骑士^000000 吗？');
assert.equal(roNPC('~ Change into ^0055FFKnight^000000 class'),'~ 转职为 ^0055FF骑士^000000');
assert.equal(roNPC('Last Warp ^777777[Prontera Field 8]^000000'),'上次传送 ^777777[普隆德拉郊外 8]^000000');
assert.equal(roNPC('Warper > Payon Dungeon 1'),'传送员 > 斐扬洞穴 1');
assert.equal(roNPC('~ Dungeons'),'~ 地下城 / 迷宫');
// 第 9～12 批回归：技能多行说明、物品多行介绍、动态模板、新增任务/物品/名牌/UI
assert.ok(roZH.skillDescs['1'].includes('基本技能') && roZH.skillDescs['1'].includes('等级上限：9'));
const sampleItem = {identifiedDescriptionName:'An egg in which a Child Admin Beta Pet rests.'};
roItemDesc(1,sampleItem);
assert.equal(sampleItem.identifiedDescriptionName,'一颗栖息着幼年管理员测试宠物的蛋。');
assert.equal(roZH.items['1'],'儿童管理员测试蛋');
assert.equal(roQuest(2187,{Title:'x',Description:[]}).Title,'转职为大主教');
assert.equal(roNPC('A total of ^FF00005^000000 Apples'),'共计 ^FF00005^000000 个苹果');
assert.equal(roZH.nameplates['Sewer Pipe'],'下水道管道');
assert.equal(roLabel('Select an achievement'),'选择成就');
"""
        subprocess.run(['node','-'],input=code,text=True,check=True)
