"""Build a Renewal mod locally from unmodified server files. No live writes."""
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def amount(n, cap=5):
    return n if n <= 3 else min(cap, (n + 4) // 5)


def hunt_patch(quests, bosses, changes):
    body = []
    for q in quests:
        targets = q.get('Targets', [])
        patch = []
        for t in targets:
            if (q['Id'] == 7055 or t.get('Mob') in bosses or
                    any(k in bosses and v for k, v in t.get('MapMobTargets', {}).items())):
                continue
            n = t['Count']
            new = amount(n, 10 if len(targets) == 1 else 5)
            if new == n:
                continue
            key = 'Mob' if 'Mob' in t else 'Id'
            patch.append({key: t[key], 'Count': new})
            changes.setdefault(str(q['Id']), {}).setdefault('h', []).append([t[key], n, new])
        if patch:
            body.append({'Id': q['Id'], 'Targets': patch})
    return body


def edit(lines, row, item, old):
    """Negative line numbers mark shared check/payment call arguments."""
    k = abs(row)-1
    new = amount(old)
    patterns = [('arg', rf'(,{item},){old}(?=[,;])', new)] if row < 0 else [
        ('check', rf'(countitem\({item}\)\s*(?:>=|<)\s*){old}\b', new),
        ('check', rf'(countitem\({item}\)\s*>\s*){old-1}\b', new-1),
        ('pay', rf'(delitem\s+{item},\s*){old}(?=;)', new)]
    for kind, pattern, value in patterns:
        line, hits = re.subn(pattern, lambda m: m[1]+str(value), lines[k])
        if hits == 1:
            lines[k] = line
            return kind
    raise ValueError((row, item, old, lines[k]))


def build(source, dest):
    import yaml
    def db(name):
        return yaml.load((source/'db/re'/name).read_bytes(), Loader=yaml.CSafeLoader)['Body']
    bosses = {r['AegisName'] for r in db('mob_db.yml')
              if r.get('Class') in ('Boss', 'Guardian', 'Battlefield') or r.get('Modes', {}).get('Mvp')}
    changes = {}
    body = hunt_patch(db('quest_db.yml'), bosses, changes)
    spec = json.loads((ROOT/'server/solo_materials.json').read_text())
    scripts = {}
    for path, cfg in spec.items():
        raw = (source/path).read_bytes()
        if hashlib.sha256(raw).hexdigest() != cfg['sha256']:
            raise ValueError('需重新核对脚本版本 '+path)
        lines = raw.decode('latin1').split('\n')
        for q, item, n, rows in cfg['items']:
            kinds = {edit(lines, row, item, n) for row in rows}
            if kinds != {'arg'} and kinds != {'check', 'pay'} and not (
                    q in (18064, 18074) and kinds == {'check'}):
                raise ValueError((path, q, item, kinds))
            changes.setdefault(str(q), {}).setdefault('i', []).append([item, n, amount(n)])
        if path.endswith('/novice/academy.txt'):
            for k, line in enumerate(lines):
                lines[k] = line.replace('(.@quest_id==11344?"5":"10")', '(.@quest_id==11344?"1":"2")')
        scripts[path] = '\n'.join(lines).encode('latin1')
    dest.mkdir(parents=True, exist_ok=False)
    (dest/'mod.json').write_text(json.dumps(dict(name='ro-solo-quests', version='1.0.0',
        author='RO Project', description='Solo quest counts', requires=dict(app='>=1.8.8', era='renewal'))))
    (dest/'db').mkdir(parents=True)
    (dest/'db/quest_db.yml').write_text(yaml.safe_dump(
        {'Header': {'Type': 'QUEST_DB', 'Version': 3}, 'Body': body}, sort_keys=False))
    # The stack loads mods before stock scripts. rAthena deduplicates these paths.
    (dest/'stock-npc.txt').write_text(
        'npc/other/Global_Functions.txt\nnpc/re/other/Global_Functions.txt\nnpc/re/other/global_npcs.txt\n')
    (dest/'stock-npc-remove.txt').write_text(''.join(p+'\n' for p in scripts))
    (dest/'npc').mkdir()
    for p, raw in scripts.items():
        (dest/'npc'/p.replace('/', '__')).write_bytes(raw)
    (dest/'counts.json').write_text(json.dumps(changes, indent=1))
    print(len(changes), 'quests', len(body), 'hunts', len(scripts), 'scripts')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('dest', type=Path)
    args = parser.parse_args()
    build(args.source, args.dest)
