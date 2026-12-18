import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from translation_pack import validate


class TranslationPack(unittest.TestCase):
    def test_protected_text(self):
        row = dict(id='a',context='academy',source='^0000FF<NAVI>[Hun]<INFO>izlude,122,207</INFO></NAVI>^000000 %s',zh='')
        good = dict(row,zh=row['source'].replace('Hun','亨'))
        validate([row],[good])
        for bad in ([],[row],[dict(good,id='b')],[dict(good,source='new')],
                    [dict(good,zh=good['zh'].replace('122','123'))],
                    [dict(good,zh=good['zh'].replace('%s','%d'))]):
            with self.assertRaises(ValueError):
                validate([row],bad)

    def test_quest(self):
        row = dict(id='13102',context='academy',source=['Spinning kick','',''],zh=['','',''])
        validate([row],[dict(row,zh=['回旋踢']*3)])
        with self.assertRaises(ValueError):
            validate([row],[dict(row,zh=['回旋踢']*2)])
