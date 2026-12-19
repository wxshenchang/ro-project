"""Read-only terminology audit. Reports stay in runtime, never in the client."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

if __package__:
    from .build_client import ROOT, LOC, catalogs, read
else:
    from build_client import ROOT, LOC, catalogs, read

QUOTED = r'"(?:\\.|[^"\\])*"'
HIDDEN = re.compile(r'<INFO>.*?</INFO>|</?[A-Z_]+>|\^[\da-fA-F]{6}|\{[\w.]+\}', re.S)
WORDS = re.compile(r"[A-Za-z0-9_]+(?:['-][A-Za-z0-9_]+)*")


def quest_text(path, ids=None):
    text = re.sub(r'(?m)^[ \t]*--.*', '', path.read_text(encoding='latin1'))
    starts = list(re.finditer(r'(?m)^[ \t]*\[(\d+)\]\s*=\s*\{', text))
    result = {}
    for i, start in enumerate(starts):
        if ids is not None and start[1] not in ids:
            continue
        block = text[start.end():starts[i+1].start() if i+1 < len(starts) else None]
        fields = []
        for field in ('Title', 'Summary', 'Description'):
            match = re.search(r'\b'+field+r'\s*=\s*('+QUOTED+r'|\{(?:'+QUOTED+r'|[^"}])*\})', block)
            if not match:
                raise ValueError((start[1], field))
            fields.append('\n'.join(json.loads(s.replace("\\'", "'"), strict=False) for s in re.findall(QUOTED, match[1])))
        result[start[1]] = fields
    return result


def clean(text):
    return HIDDEN.sub('', text).strip()


def index_terms(entries):
    tree = {}
    for key in entries:
        if not WORDS.search(key):
            continue
        node = tree
        for word in WORDS.findall(key.lower()):
            node = node.setdefault(word, {})
        node.setdefault(None, []).append(key)
    return tree


def matches(tree, text):
    """Prefer a complete long name to its component words."""
    words = list(WORDS.finditer(text))
    i = 0
    while i < len(words):
        node = tree
        best = None
        for j in range(i, len(words)):
            node = node.get(words[j][0].lower())
            if node is None:
                break
            for key in node.get(None, ()):
                if text[words[i].start():words[j].end()].lower() == key.lower():
                    best = (j+1, key)
        if best:
            i, key = best
            yield key
        else:
            i += 1


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n')


def audit(quests, output):
    data = catalogs()
    standard = {k:v for group in read(LOC/'glossary/standard-terms.json').values()
                for k,v in group.items()}
    spellings = {}
    refs = defaultdict(lambda: defaultdict(set))
    def register(group, source, zh):
        if source and zh:
            spellings.setdefault(source.lower(), source)
            refs[source.lower()][zh].add(group)

    for k,v in standard.items():
        register('standard', k, v)
    sources = read(LOC/'sources.json')
    for group, rows in sources.items():
        for k,s in rows.items():
            register(group, s, data[group][k])
    for s,z in data['nameplates'].items():
        register('nameplates', clean(s), clean(z))
    for s,z in data['npc'].items():
        if re.fullmatch(r'\[[^][]+\]', clean(s)) and re.fullmatch(r'\[[^][]+\]', clean(z)):
            register('speaker', clean(s)[1:-1], clean(z)[1:-1])
    # Common lower-case prompt fragments like [from] are not proper names.
    tree = index_terms(k for k in refs if spellings[k][:1].isupper() or ' ' in k)
    speakers = {}
    for name, plate in data['nameplates'].items():
        label = data['npc'].get('['+name+']', '')
        if re.fullmatch(r'\[[^][]+\]', label) and label[1:-1] != plate:
            speakers[name] = [plate, label[1:-1]]
    output.mkdir(exist_ok=True, parents=True)
    reference = {k:{z:sorted(groups) for z,groups in v.items()} for k,v in sorted(refs.items())}
    save(output/'speakers.json', speakers)
    save(output/'conflicts.json', {k:v for k,v in reference.items() if len(v)>1})
    save(output/'glossary.json', {spellings[k]:next(iter(v)) for k,v in reference.items()
                                  if len(v)==1 and re.search('[一-鿿]', next(iter(v)))
                                  and (spellings[k][:1].isupper() or 'standard' in next(iter(v.values())))})
    variants = read(LOC/'glossary/review-variants.json')
    aliases = {a:term for term, names in variants.items() for a in names}
    pattern = re.compile('|'.join(map(re.escape, sorted(aliases, key=len, reverse=True))))
    variant_rows = []
    count, flags, freq = Counter(), Counter(), Counter()
    with (output/'review.jsonl').open('w') as report:
        def check(group, key, source, zh):
            count[group] += 1
            text, target = clean(source), clean(zh)
            for alias in sorted(set(pattern.findall(target))):
                term = aliases[alias]
                if standard[term] not in target:
                    variant_rows.append([group, key, term, standard[term], source, zh])
            for term in sorted(set(matches(tree, text))):
                values = reference[term]
                required = [z for z,g in values.items() if 'standard' in g]
                if not required and spellings[term] not in text:
                    continue
                if not required and len(term.split()) == 1 and text.strip('[]') != term and (
                        term in {'all','from','need','out','time','find','something','we','change','hunting'}
                        or len(term) < 3):
                    continue
                if group == 'monsters' and term == 'wanderer':
                    required = []
                if any(z in target for z in required or values):
                    continue
                kind = 'standard' if required else 'ambiguous' if len(values)>1 else 'reference'
                flags[kind] += 1
                freq[term] += 1
                row = dict(kind=kind, group=group, key=key, term=term, source=source,
                           zh=zh, expected=values)
                print(json.dumps(row, ensure_ascii=False), file=report)

        for group in ('npc','ui'):
            for path in sorted((LOC/group).glob('*.json')):
                for i,(s,z) in enumerate(read(path).items()):
                    check(str(path.relative_to(LOC)), i, s, z)
        for path in ['nameplates.json','admin/zh-CN.json','population/vendors.json']:
            for i,(s,z) in enumerate(read(LOC/path).items()):
                check(path, i, s, z)
        for group, rows in sources.items():
            for k,s in rows.items():
                check(group, k, s, data[group][k])
        original = quest_text(quests, data['quests'])
        for k,zh in data['quests'].items():
            for i,s in enumerate(original[k]):
                check('quests', f'{k}.{i}', s, zh[i])
    # Population includes extra Chinese-only lines. Do not pair it by upstream index.
    chat = read(LOC/'population/chat.json')
    save(output/'variants.json', variant_rows)
    chat_review = []
    for category, lines in chat.items():
        for i, line in enumerate(lines):
            count['population/chat.json'] += 1
            for name, aliases in variants.items():
                if any(a in line for a in aliases) and standard[name] not in line:
                    chat_review.append([category, i, line, name, standard[name]])
    save(output/'chat.json', chat_review)
    summary = dict(scanned=count, variants=len(variant_rows), speakers=len(speakers), chat_flags=len(chat_review), flags=flags, terms=len(refs),
                   conflicting=sum(len(v)>1 for v in refs.values()), top=freq.most_common(100))
    save(output/'summary.json', summary)
    print(sum(count.values()),flags,summary['conflicting'],freq.most_common(12))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--quests', type=Path, default=ROOT/'runtime/world/state/assets/.translation/SystemEN/OngoingQuests.lub')
    parser.add_argument('--output', type=Path, default=ROOT/'runtime/terms')
    options = parser.parse_args()
    audit(options.quests, options.output)
