"""Apply installed solo counts at bundle time, leaving base translations intact."""
import json
import re

# Skip color codes, navigation, prices, ranges, and item/monster IDs.
NUMBER = re.compile(r'\^[0-9a-fA-F]{6}|<INFO>.*?</INFO>|\d{1,3}(?:,\d{3})+|\d+', re.S)
UNITS = re.compile(r'\s*(?:\^[0-9a-fA-F]{6})?(只|个|条|枚|份|件|张|块|粒|朵|根|片|瓶|株|颗|支|本|滴|对|包|组|头|名|位|匹|把|罐|卷|盒|双|袋|串|具|棵|束|杯|台|斤|次|尾|批|簇|撮|捆)')


def adjust(text, hunts, items, qid='', by_item=None):
    def replace(m):
        if not m[0][0].isdigit():
            return m[0]
        n = int(m[0].replace(',', ''))
        after = text[m.end():]
        if qid in ('11339','11340','11341','11342','11344') and after.startswith(')'):
            return str((items if '、' in text[:m.start()] else hunts).get(n, m[0]))
        unit = UNITS.match(after)
        if not unit or after.startswith(('点', '种', '个小时', '个月')):
            return m[0]
        link = re.match(r'\s*<ITEM>[^<]*<INFO>(\d+)</INFO>', after[unit.end():])
        if link and by_item is not None:
            return str(by_item.get(int(link[1]), m[0]))
        if qid == '3250' and n == 20:
            return '5'
        if qid == '2021' and n == 10 and '狸猫' in after[:8]:
            return '1'
        if qid == '12091' and '印记' in after[:12]:
            return m[0]
        first, second = (hunts, items) if unit[1] in ('只','头','名','匹','具','位','次') else (items, hunts)
        return str(first.get(n, second.get(n, m[0])))
    return NUMBER.sub(replace, text)


def apply_counts(data, changes):
    guides = data['questGuide']['q']
    for qid, diff in changes.items():
        hunts = {old: new for _, old, new in diff.get('h', [])}
        items = {old: new for _, old, new in diff.get('i', [])}
        guide = guides.setdefault(qid, {})
        for row in guide.get('h', []):
            row[2] = hunts.get(row[2], row[2])
        for iid, old, new in diff.get('i', []):
            rows = guide.setdefault('i', [])
            matched = [row for row in rows if row[0] == iid]
            if matched:
                for row in matched:
                    row[1] = new
            else:
                rows.append([iid, new])
        entry = data['quests'][qid]
        by_item = {iid:new for iid, _, new in diff.get('i', [])}
        entry[1:] = [adjust(s, hunts, items, qid, by_item) for s in entry[1:]]
    for key, value in data['npc'].items():
        if '30 Mummies and bring 30' in key or 'hunt 30 Marionettes' in key:
            data['npc'][key] = adjust(value, {30:6}, {30:5})
        elif re.search(r'300 Jellop', key, re.I):
            data['npc'][key] = adjust(value, {}, {300:5})
        elif '100 Burning Hearts' in key and ('Sacred' in key or 'forget to bring' in key):
            data['npc'][key] = adjust(value, {}, {100:5}, '12091')
        elif '1,000' in key and any(s in key for s in ('warnings', 'Hunt 1,000', 'hunted 1,000', 'times despair', 'times no more')):
            data['npc'][key] = value.replace('1,000','10').replace('1000','10')
        elif re.search(r'^(?: - |and | )*(?:Hunt|hunt) (10|20|30) ', key) and '^4d4dff' in key:
            data['npc'][key] = adjust(value, {10:2,20:4,30:6}, {})
        elif any(s in key for s in ('Grasshopper\'s Legs^000000. -', 'Chrysalis^000000. -', 'Poison Spores^000000. -', 'Fine Sand and 30 Grit', '30 Sticky Webfoots', '40 Huge Leafs', '40 Maneater Blossom', '30 Dokebi Horns and 30 Trunks', 'Bear\'s Footskins', '20 Worm Peelings', '10 Yoyo Tails', '5 Well-baked Cookies', '5 Mole Whiskers')):
            data['npc'][key] = adjust(value, {}, {5:1,10:2,20:4,30:5,40:5})


def apply_installed(data, world):
    mods = world/'state/mods'
    source = mods/'ro-solo-quests/counts.json'
    if source.is_file() and 'ro-solo-quests' in (mods/'enabled.txt').read_text().splitlines():
        apply_counts(data, json.loads(source.read_text()))
