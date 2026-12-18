"""Offline translation backlog for the pinned starter scripts and core UI."""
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
    ui=sources/'client/src/UI/Components'
    for component in ('WinLogin','CharSelect','CharCreate','Inventory','GraphicsOption','Equipment','Party','SkillList'):
        labels=set()
        for f in (ui/component).rglob('*.html'):
            labels.update(t.strip() for t in re.findall(r'>([^<>]+)<',f.read_text()) if re.search('[A-Za-z]{2}',t))
        if labels: out[component]=sorted(labels-data['ui'].keys())
    path=ROOT/'runtime/build/missing.json'
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print('未命中静态文案', {k:len(v) for k,v in out.items()})
if __name__=='__main__': extract()
