"""Build a text-only translation handoff, or validate returned batches offline."""
import argparse
import html
import json
import re
import shutil
import zipfile
from build_client import ROOT, LOC, catalogs, read
from check_translations import extract

BASE = ROOT/'runtime/deepseek'
INPUT, OUTPUT = BASE/'input', BASE/'output'
TOKEN = re.compile(r'\^[\da-fA-F]{6}|<INFO>.*?</INFO>|</?[A-Z_]+>|\{[\w.]+\}|%(?:\d+\$)?[-.\d]*[sdif]|\n|(?:Alt|Ctrl|Shift)\s*\+\s*(?:F\d+|[A-Za-z0-9\x27])')
QUOTED = r'"(?:[^"\\]|\\.)*"'


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf8')


def quest_sources(ids):
    file = ROOT/'runtime/world/runtime/vendor/ROenglishRE/Translation/Renewal/SystemEN/OngoingQuests.lub'
    blocks = dict(re.findall(r'(?ms)^\s*\[(\d+)\] = \{\n(.*?)^\t\},?$',file.read_text(encoding='latin1')))
    for key in sorted(ids,key=int):
        block = blocks[key]
        title, summary = [json.loads(re.search(field+' = ('+QUOTED+')',block)[1]) for field in ('Title','Summary')]
        desc = re.search(r'Description = \{(.*?)\}',block,re.S)[1]
        yield key,[title,summary,'\n'.join(map(json.loads,re.findall(QUOTED,desc)))]


def export():
    if INPUT.exists() or OUTPUT.exists() or BASE.with_suffix('.zip').exists():
        raise SystemExit('交接目录已存在，请先归档，避免覆盖翻译进度。')
    extract()
    raw = read(ROOT/'runtime/build/missing.json')
    data = catalogs()
    groups = {k:{} for k in ('ui','nameplates','quests','academy','eden')}
    seen = set()
    for path, entries in raw.items():
        if path.endswith(' quests'):
            for key, source in quest_sources(entries):
                groups['quests'][key]=(source,path.split()[0])
            continue
        for text in entries:
            if path.endswith(' NPCs'):
                group='nameplates'
                text=text.split('::')[0]
            elif path.endswith('.txt'):
                group='academy' if 'academy' in path else 'eden'
                if text in seen:
                    continue
                seen.add(text)
            else:
                group='ui'
                text=html.unescape(text).strip()
            if not re.search('[a-zA-Z]',text) or text in data.get(group,{}):
                continue
            contexts=groups[group].setdefault(text,(text,[]))[1]
            if path not in contexts:
                contexts.append(path)
    INPUT.mkdir(parents=True)
    OUTPUT.mkdir()
    shutil.copyfile(LOC/'handoff/README.md', BASE/'README.md')
    glossary = {key:data[key] for key in ('nameplates','ui')}
    std_terms = LOC/'glossary/standard-terms.json'
    if std_terms.is_file():
        glossary['standard_terms'] = read(std_terms)
    sources=read(LOC/'sources.json')
    for key, rows in sources.items():
        glossary[key]={name:data[key][i] for i,name in rows.items()}
    save(BASE/'glossary.json',glossary)
    for group, entries in groups.items():
        size=20 if group=='quests' else 60
        rows=[]
        for i,(key,(source,context)) in enumerate(entries.items(),1):
            rows.append(dict(id=key if group=='quests' else f'{group}-{i:04}',
                             context=context if isinstance(context,str) else ', '.join(context),
                             source=source,zh=['','',''] if group=='quests' else ''))
        for i in range(0,len(rows),size):
            save(INPUT/f'{group}-{1+i//size:03}.json',rows[i:i+size])
        print(group,len(rows))
    with zipfile.ZipFile(BASE.with_suffix('.zip'),'x',zipfile.ZIP_DEFLATED) as archive:
        for p in [BASE/'README.md',BASE/'glossary.json',*sorted(INPUT.glob('*.json'))]:
            archive.write(p,p.relative_to(BASE))
        archive.writestr('output/',b'')


def validate(original, result):
    if not isinstance(result,list) or len(result)!=len(original):
        raise ValueError('条数或数组格式不符')
    for row,translated in zip(original,result):
        if not isinstance(translated,dict) or translated | {'zh':row['zh']} != row or 'zh' not in translated:
            raise ValueError(f"原文、顺序或字段变化 {row['id']}")
        source, target=row['source'],translated['zh']
        if isinstance(source,list):
            if not isinstance(target,list) or len(target)!=3:
                raise ValueError('任务必须包含三个字段 '+row['id'])
        else:
            source,target=[source],[target]
        for a,b in zip(source,target):
            if not isinstance(b,str) or not b.strip() or TOKEN.findall(a)!=TOKEN.findall(b):
                raise ValueError('缺译或控制标记变化 '+row['id'])
            if re.search(r'<\s*/?\s*[a-zA-Z]+(?:\s+[^<>]*|/?)>',b) and b.count('<')>a.count('<'):
                raise ValueError('新增标签 '+row['id'])


def check():
    files={p.name:p for p in INPUT.glob('*.json')}
    returned=sorted(OUTPUT.glob('*.json'))
    if not returned:
        raise SystemExit('output 中还没有译文')
    groups={}
    for p in returned:
        if p.name not in files:
            raise ValueError('未知批次 '+p.name)
        group=p.stem.split('-')[0]
        rows=read(p)
        try:
            validate(read(files[p.name]),rows)
        except ValueError as e:
            raise ValueError(f'{p.name} {e}') from e
        bucket=groups.setdefault('npc' if group in ('eden','academy') else group,{})
        for row in rows:
            bucket[row['id'] if group=='quests' else row['source']]=row['zh']
    stage=BASE/'staging'
    stage.mkdir(exist_ok=True)
    for key in ('ui','npc','quests','nameplates'):
        save(stage/(key+'.json'),groups.get(key,{}))
    print('已校验',len(returned),'批，待交付',len(files)-len(returned),'批。候选词库目录',stage)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['export','check'])
    args=parser.parse_args()
    (export if args.mode=='export' else check)()
