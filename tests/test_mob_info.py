import json
import unittest
from pathlib import Path


class MobInfoTests(unittest.TestCase):
    def test_standalone_battle_layer(self):
        mod = Path(__file__).resolve().parents[1] / 'server/ro-mob-info'
        manifest = json.loads((mod/'mod.json').read_text())
        self.assertEqual(manifest['name'], mod.name)
        self.assertEqual({p.relative_to(mod).as_posix() for p in mod.rglob('*') if p.is_file()},
                         {'mod.json', 'conf/battle_conf.txt'})
        # rAthena flags 4 = level and 1 = absolute HP, with no other overrides.
        self.assertEqual((mod/'conf/battle_conf.txt').read_text().splitlines(),
                         [f'show_mob_info: {4 | 1}'])
