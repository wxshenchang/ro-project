import json
import subprocess
import unittest

from tools.build_client import ROOT, catalogs


class MapSigns(unittest.TestCase):
    def test_banner_and_world_map(self):
        data = catalogs()
        bundle = {name: data[name] for name in ('maps', 'mapSigns')}
        script = 'const roZH=' + json.dumps(bundle, ensure_ascii=False) + ';\n'
        script += (ROOT/'client/display.js').read_text()
        script += """
const assert = require('node:assert/strict');
const info = Object.freeze({
  displayName: 'Prontera, Capital of Rune Midgard', notifyEnter: true,
  backgroundBmp: 'village',
  signName: Object.freeze({mainTitle:'Prontera', subTitle:'Capital of the Rune-Midgarts Kingdom'})
});
const town = roMapInfo('prontera.rsw', info);
assert.equal(town.displayName, '普隆德拉');
assert.equal(town.signName.mainTitle, '普隆德拉');
assert.equal(town.signName.subTitle, '卢恩·米德加尔特王国首都');
assert.equal(town.notifyEnter, true);
assert.equal(town.backgroundBmp, 'village');
assert.equal(info.signName.mainTitle, 'Prontera');
const snow = roMapInfo('xmas.gat', {signName:{mainTitle:'Lutie', subTitle:'Snow Village'}});
assert.equal(snow.signName.mainTitle, '姜饼城');
assert.equal(snow.signName.subTitle, '雪之村');
assert.equal(snow.displayName, '雪之村姜饼城');
const library = roMapInfo('prt_elib.rsw', {
  displayName:'Prontera East Library', signName:{mainTitle:null,subTitle:'Prontera East Library'}
});
assert.equal(library.signName.mainTitle, null);
assert.equal(library.signName.subTitle, '普隆德拉东部图书馆');
assert.equal(roMapInfo('izlude.rsw', {signName:null}).signName, null);
assert.equal(roMapInfo('silk_lair.rsw', {notifyEnter:true}).signName.mainTitle, '巨蟒巢穴');
assert.equal(roMapInfo('new_area.rsw', info), info);
assert.equal(roMapInfo('prontera.rsw', null), null);
"""
        subprocess.run(['node', '-'], input=script, text=True, check=True)

    def test_item_names(self):
        data = catalogs()
        for key in ('1116','1117','1118'):
            self.assertEqual(data['items'][key], '武士刀')
        self.assertEqual(data['items']['501'], '红色药水')

    def test_monsters_and_cards(self):
        data = catalogs()
        for monster, card, name in [('1026','4090','僵尸'), ('1170','4100','鬼女'),
                                    ('1188','4212','妖道')]:
            self.assertEqual(data['monsters'][monster], name)
            self.assertEqual(data['items'][card], name+'卡片')
        self.assertEqual(data['monsters']['1046'], '死灵')
        self.assertEqual(data['monsters']['1272'], '黑暗之王')
        self.assertEqual(data['skills']['3036'], data['skills']['321'])
