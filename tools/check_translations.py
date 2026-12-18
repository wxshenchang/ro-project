"""Offline translation backlog for the pinned starter scripts and all component templates."""
from pathlib import Path
import re, json
from build_client import ROOT, catalogs
def extract():
    data=catalogs()
    sources=ROOT/'upstream'
    out={}
    scripts=['re/jobs/novice/academy.txt','re/quests/eden/eden_tutorial.txt']
    for name in scripts:
        source=(sources/'npc/npc'/name).read_text(errors='replace')
        entries=set(re.findall(r'(?m)^\s*(?:mes|npctalk)\s+"([^"\n]+)"\s*[;,]',source))
        out[name]=sorted(entries-data['npc'].keys())
        quest_ids=set(re.findall(r'(?m)^\s*setquest\s+(\d+)\s*;',source))
        out[name+' quests']=sorted(quest_ids-data['quests'].keys(),key=int)
        names=set(re.findall(r'(?m)^[\w@]+,\d+,\d+,\d+\t(?:script|duplicate\([^\n]*?\))\t([^#\t\n]+)',source))
        out[name+' NPCs']=sorted(n for n in names-data['nameplates'].keys() if not n.startswith('iz_int'))
    ui=sources/'client/src/UI/Components'
    for component in sorted(p.name for p in ui.iterdir() if p.is_dir()):
        labels=set()
        for f in (ui/component).rglob('*.html'):
            labels.update(t.strip() for t in re.findall(r'>([^<>]+)<',f.read_text()) if re.search('[A-Za-z]{2}',t))
        if labels: out[component]=sorted(labels-data['ui'].keys())
    path=ROOT/'runtime/build/missing.json'
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print('未命中静态文案（按组件去重）',sum(len(v) for k,v in out.items() if not k.startswith('re/')))
    print('脚本待核对项', {k:len(v) for k,v in out.items() if k.startswith('re/')})
if __name__=='__main__': extract()
