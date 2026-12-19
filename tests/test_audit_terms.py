import tempfile
import unittest
from pathlib import Path

from tools.audit_terms import clean, index_terms, matches, quest_text
from tools.build_client import LOC, catalogs, read


class Terms(unittest.TestCase):
    def test_visible_longest(self):
        tree = index_terms(['knight', 'rune knight', 'izlude', 'hunt'])
        text = '^FF0000Rune Knight^000000 <NAVI>Hunting<INFO>izlude,1,2</INFO></NAVI>'
        self.assertEqual(list(matches(tree, clean(text))), ['rune knight'])

    def test_quest_fields(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/'quest.lub'
            path.write_text("""    [42] = {
                Title = "It\\'s here", Description = {"First", "Second"}, Summary = ""
            },
            [43] = {}
            """)
            self.assertEqual(quest_text(path, {'42'}), {'42': ["It's here", '', 'First\nSecond']})

    def test_cross_catalog(self):
        data = catalogs()
        terms = {k:v for g in read(LOC/'glossary/standard-terms.json').values() for k,v in g.items()}
        for group, rows in read(LOC/'sources.json').items():
            for key, source in rows.items():
                if source in terms:
                    overrides = {('monsters','Wanderer'): '邪骸浪人', ('monsters','Comodo'): '科摩多龙'}
                    expected = overrides.get((group,source), terms[source])
                    self.assertEqual(data[group][key], expected, (group,key,source))
        for name in ('Kafra Staff', 'Assassin Cross', 'Wizard', 'Mechanic', 'Agnes Roegenburg'):
            self.assertEqual(data['npc']['['+name+']'], '['+data['nameplates'][name]+']')
        for name in ('Rune Knight', 'Wanderer', 'Guillotine Cross', 'Warlock'):
            self.assertEqual(data['ui'][name], terms[name])
        for name in ('RuneKnight', 'ShadowChaser', 'RoyalGuard', 'GuillotineCross'):
            expanded = next(k for k in terms if k.replace(' ', '') == name)
            self.assertEqual(data['ui'][name], terms[expanded])
        self.assertIn('伊斯鲁得·艾琳', data['quests']['70012'][0])
        self.assertIn('伊斯鲁得岛', data['maps']['izlude_in'])
        self.assertTrue(all('咒术师龙马' not in s for s in data['quests']['5636']))
