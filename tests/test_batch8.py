import re
import unittest

import yaml

from tools.build_client import ROOT, LOC, read
from tools.population_bundle import ENTRY


class Batch8(unittest.TestCase):
    def test_dialogue(self):
        seen = set()
        for module,count in {'jobs':9688,'other':6029,'events':3305,'re-custom':2663,
                             're-quests':53598,'quests-npc':84926}.items():
            rows = read(LOC/'npc'/f'deepseek-08-{module}.json')
            self.assertEqual(len(rows), count)
            self.assertFalse(seen.intersection(rows))
            seen.update(rows)
            for source,zh in rows.items():
                if re.fullmatch('[A-Za-z]',source.strip()):
                    self.fail(source)
                prose = re.sub(r'<INFO>.*?</INFO>|\^A9A9A9.*?\^000000|THE SUNS','',zh)
                if re.search('[一-鿿]',prose) and re.search(r'(?i)(?<![a-z])(?:of|the|and|with)(?![a-z])',prose):
                    self.fail(source)
        names = read(LOC/'nameplates.json')
        self.assertTrue({'K','R'}.isdisjoint(names))
        self.assertEqual(names['MealConversation Trigger'],'用餐对话触发器')

    def test_population(self):
        db = ROOT/'client/ro-population-zh/db'
        for table in ('chat','vendors'):
            data = yaml.safe_load((db/f'population_{table}.yml').read_text())
            self.assertNotIn('Footer', data, 'import overlays must never import themselves')
            self.assertEqual(data['Header']['Version'],1)
            if table=='vendors':
                vendors = read(LOC/'population/vendors.json')
                self.assertCountEqual([v['Title'] for v in data['Body']], vendors.values())
                self.assertEqual(len({v['VendorKey'] for v in data['Body']}),6)
                continue
            categories = data['Body'][0]['ChatGlobal']['Categories']
            self.assertEqual(categories,read(LOC/'population/chat.json'))
            self.assertEqual(sum(map(len,categories.values())),484)
            self.assertIn('default',[p['ChatProfile'] for p in data['Body'][1:]])
            for profile in data['Body'][1:]:
                for key in profile['Categories']:
                    self.assertTrue(categories[key])
            for lines in categories.values():
                for line in lines:
                    self.assertLess(len(line.encode()),256)
                    self.assertFalse(set(re.findall(r'{(.*?)}',line))-{'item','price','map','job','name'})

    def test_overlay_switch(self):
        import subprocess, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/'db'
            (db/'import').mkdir(parents=True)
            target=db/'population_chat.yml'
            target.write_text('stock')
            for present in (False,True):
                if present:
                    (db/'import/population_chat.yml').write_text('中文')
                # Substitute a harmless command for the final exec.
                cmd=ENTRY.copy()
                cmd[2]=cmd[2].replace('exec "$@"','true')
                subprocess.run([*cmd,'/rathena/map-server'],cwd=tmp,check=True,capture_output=True)
                self.assertEqual(target.read_text(),'中文' if present else 'stock')
