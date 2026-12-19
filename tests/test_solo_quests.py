import unittest

from tools.solo_quests import amount, edit, hunt_patch
from tools.solo_text import apply_counts, adjust


class SoloTests(unittest.TestCase):
    def test_limits(self):
        self.assertEqual([amount(i, 10) for i in (1, 2, 3, 4, 10, 15, 30, 1000)],
                         [1, 2, 3, 1, 2, 3, 6, 10])
        self.assertEqual(amount(300), 5)

    def test_only_counts(self):
        changes = {}
        db = [{'Id': 4, 'Targets': [{'Mob':'TEST','Count':50}, {'Id':2,'Count':10}],
               'Drops':[{'Count':12}]},
              {'Id': 5, 'Targets':[{'Mob':'BOSS','Count':20}]},
              {'Id': 7055, 'Targets':[{'Mob':'TEST','Count':10}]}]
        self.assertEqual(hunt_patch(db, {'BOSS'}, changes),
                         [{'Id':4,'Targets':[{'Mob':'TEST','Count':5},{'Id':2,'Count':2}]}])
        self.assertEqual(db[0]['Targets'][0]['Count'], 50)

    def test_check_and_payment(self):
        lines = ['if (countitem(123) > 9) delitem 123,10;', 'delitem 123,10;',
                 'callsub X,10000,123,10;']
        for k in (1, 2, -3):
            edit(lines, k, 123, 10)
        self.assertIn('> 1)', lines[0])
        self.assertEqual(lines[1:], ['delitem 123,2;', 'callsub X,10000,123,2;'])
        with self.assertRaises(ValueError):
            edit(lines, 2, 123, 10)

    def test_guide_and_summary(self):
        data = {'questGuide':{'q':{'1':{'h':[[33,10,10,'demo']]}}},
                'quests':{'1':['演示','打10只，交10个','^aabbcc10只<INFO>10,10</INFO>']},'npc':{}}
        apply_counts(data, {'1':{'h':[['TEST',10,2]],'i':[[52,10,2]]}})
        self.assertEqual(data['quests']['1'][1:], ['打2只，交2个','^aabbcc2只<INFO>10,10</INFO>'])
        self.assertEqual(data['questGuide']['q']['1'],{'h':[[33,10,2,'demo']],'i':[[52,2]]})
        self.assertEqual(adjust('打30只，交20个', {30:6}, {30:5}, '3250'), '打6只，交5个')
