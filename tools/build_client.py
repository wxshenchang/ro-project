"""Build a pinned, reproducible roBrowser UI overlay. Does not alter source GRFs."""
import argparse, datetime, gzip, hashlib, json, os, re, shutil, subprocess, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
WORLD = ROOT/'runtime/world'
BUNDLE = Path('vendor/roBrowserLegacy/dist/Web/Online.js')
SHA = '794afb2cbe9230a49f0f4af08174f5d4a30e483b15e299eb445b5ffc12fcfb58'
LOC = ROOT/'localization'

def read(p):
    def unique(items):
        d=dict(items)
        if len(items)!=len(d): raise ValueError(f'重复键 {p}')
        return d
    return json.loads(p.read_text(), object_pairs_hook=unique)

def catalogs():
    data = {}
    code = re.compile(r'\^[0-9a-fA-F]{6}|<INFO>.*?</INFO>|</?NAVI>|\{character_name\}|%[ds]')
    for group in ('ui','npc'):
        d={}
        for file in sorted((LOC/group).glob('*.json')):
            for k,v in read(file).items():
                if not v.strip() or not k.strip() or code.findall(k)!=code.findall(v):
                    raise ValueError(f'译文丢失标记 {file} {k}')
                if k in d and d[k]!=v: raise ValueError(f'译文冲突 {k}')
                d[k]=v
        data[group]=d
    for key,source in read(LOC/'sources.json').items():
        rows=read(LOC/key/'zh-CN.json')
        if set(source)!=set(rows) or not all(isinstance(v,str) and v.strip() for v in rows.values()):
            raise ValueError(f'ID 不匹配或空译文 {key}')
        data[key]=rows
    extra_items_path=LOC/'items/extra-zh-CN.json'
    if extra_items_path.is_file():
        for k,v in read(extra_items_path).items():
            if k not in data['items'] and isinstance(v,str) and v.strip():
                data['items'][k]=v
    item_names={}
    src_items=read(LOC/'sources.json').get('items',{})
    for iid,zh in data['items'].items():
        en=src_items.get(iid)
        if isinstance(en,str) and en and en not in item_names:
            item_names[en]=zh
    data['itemNames']=item_names
    for group in ('quests','nameplates'):
        data[group]=read(LOC/(group+'.json'))
    for key,entry in data['quests'].items():
        if not key.isdecimal() or not isinstance(entry,list) or len(entry)!=3 or not all(isinstance(x,str) and x.strip() for x in entry):
            raise ValueError('任务词条格式无效 '+key)
    signs=read(LOC/'maps/signs.json')
    if signs['titles'].keys()-data['maps'].keys():
        raise ValueError('地图横幅缺少地图 ID')
    for group in ('titles','subtitles'):
        if any(not key.strip() or not re.search('[一-鿿]',value) for key,value in signs[group].items()):
            raise ValueError('无效地图横幅 '+group)
    data['mapSigns']=signs
    guide_path=LOC/'quest_guide.json'
    if guide_path.is_file():
        data['questGuide']=read(guide_path)
    else:
        data['questGuide']={'q':{},'qi':{}}
    for key,rel,default in (
        ('skillDescs','skills/desc-zh-CN.json',{}),
        ('skillTypes','skills/types.json',{}),
        ('itemDescLines','items/desc-lines-zh-CN.json',{}),
        ('npcTemplates','dynamic_templates.json',[]),
        ('signboards','signboards.json',{}),
    ):
        p=LOC/rel
        data[key]=read(p) if p.is_file() else default
    if __package__:
        from .solo_text import apply_installed
    else:
        from solo_text import apply_installed
    apply_installed(data, WORLD)
    return data

def patch(source,data):
    if hashlib.sha256(source).hexdigest()!=SHA:
        raise ValueError('客户端与 v1.8.8 锁定版本不符，拒绝套用补丁')
    text=source.decode()
    # Translate at display boundaries, before NPC markup is rendered and after
    # decoding. Keep resources, protocol bytes, menu order and item stats intact.
    replacements={
        'static getQuestInfo(a){return QuestInfo[a]||':'static getQuestInfo(a){return roQuest(a,QuestInfo[a])||',
        'this.name.split("#")[0];Ge[1]="";':
        'this.name.split("#")[0];if(a===this.STYLE.NPC)Ge[0]=roNpcName(Ge[0]);Ge[1]="";',
        'let ll=" ea";if(el.Options':'let ll=" 个";if(el.Options',
        'let el=" ea";if((tl.type':'let el=" 个";if((tl.type',
        'll=" Quantity";const il=ul.getRoot()':'ll=" 件";const il=ul.getRoot()',
        'el=" Quantity";const ll=CartItems.getRoot()':'el=" 件";const ll=CartItems.getRoot()',
        'Ge.prefixName=Ge.prefixName||"";':
        'roItemDesc(a,Ge);Ge.prefixName=Ge.prefixName||"";',
        # CharSelectV4 selects the slot on mousedown. Open empty slots on
        # click, keeping double-click to connect only for existing characters.
        'if(tl)tl.addEventListener("mousedown",genericCanvasDown(Ge))}a.querySelectorAll("canvas").forEach(a=>{a.addEventListener("dblclick",()=>{if(gl[ul])connect();else create()});cl.push(a.getContext("2d"))})':
        'if(tl)tl.addEventListener("mousedown",genericCanvasDown(Ge))}a.querySelectorAll("canvas").forEach(a=>{'
        'a.addEventListener("click",e=>{if(e.detail<=1&&a.id==="slot"+ul&&ul<fl&&!gl[ul])create()});'
        'a.addEventListener("dblclick",()=>{if(gl[ul])connect()});cl.push(a.getContext("2d"))})',
        'fpslimit:-1,performanceMode:':'fpslimit:60,performanceMode:',
        'identifiedDisplayName:displayText(el),':'identifiedDisplayName:roZH.items[a]??displayText(el),',
        'SkillName:userStringDecoder.decode(tl,userCharpage),':'SkillName:roZH.skills[a]??userStringDecoder.decode(tl,userCharpage),',
        'al.addEventListener("click",()=>skillLevelSelectUp(0,tl))':
        'al.addEventListener("click",()=>{const n=sl.querySelector(".name");if(n)n.click()})',
        'static getSkillName(a){return ':'static getSkillName(a){if(roZH.skills[a])return roZH.skills[a];return ',
        '<td class="selectable type"><div class="consume">Passive</div></td>':
        '<td class="selectable type"><div class="consume">${roSkillActive(a)?\'主动\':\'被动\'}</div></td>',
        'static getSkillDescription(a){return ModSkillDescription[a]||SkillDescription[a]||"..."}':
        'static getSkillDescription(a){return ModSkillDescription[a]||(roZH.skillDescs&&roZH.skillDescs[a])||SkillDescription[a]||"..."}',
        'static getMonsterName(a){return ':'static getMonsterName(a){if(roZH.monsters[a])return roZH.monsters[a];return ',
        'static getMapInfo(a){return MapInfo[a]||null}':
        'static getMapInfo(a){return roMapInfo(a,MapInfo[a]||null)}',
        'static getMapName(a,Ge){':'static getMapName(a,Ge){const cn=roZH.maps[String(a).split(".")[0]];if(typeof cn==="string")return cn;',
        'static getTranslatedSignBoard(a){return SignBoardTranslatedTable[a]||a}':
        'static getTranslatedSignBoard(a){return roSignBoard(SignBoardTranslatedTable[a]||a,a)}',
        'Ge+=`<option value="${a.id}">${a.name}</option>`':
        'Ge+=`<option value="${a.id}">${roLabel(a.name)}</option>`',
        'el.className="mapname";el.innerHTML=Ge.name;':
        'el.className="mapname";el.innerHTML=roWorldMapName(Ge.id,Ge.name);',
        'if(al===1){const tl=Ge.name.replace(" 1","").trim();':
        'if(al===1){const tl=roWorldMapName(Ge.id,Ge.name.replace(" 1","").trim());',
        'function onGlobalAnnounce(a){':'function onGlobalAnnounce(a){a.msg=roNPC(a.msg);',
        'function onEntityTalkColor(a){':'function onEntityTalkColor(a){a.msg=roNPC(a.msg);',
        'function onEntityIdentity(a){const Ge=EntityManager.get(a.AID);if(Ge){':
        'function onEntityIdentity(a){const Ge=EntityManager.get(a.AID);if(Ge){if(Ge.objecttype===Ge.constructor.TYPE_MOB)a.CName=roMobName(Ge.job,a.CName);',
        'mobName:Ge.mobName||""':
        'mobName:roZH.monsters[Ge.mobGID]||Ge.mobName||""',
        'mobName:el.mobName||""':
        'mobName:roZH.monsters[el.mobGID]||el.mobName||""',
        'mobName:tl.mobName||""':
        'mobName:roZH.monsters[tl.mobGID]||tl.mobName||""',
        'NpcBox_default.setText(a.msg,a.NAID)':'NpcBox_default.setText(roNPC(a.msg),a.NAID)',
        'NpcMenu_default.setMenu(a.msg,a.NAID)':'NpcMenu_default.setMenu(a.msg.split(":").map(roNPC).join(":"),a.NAID)',
        'return MsgStringTable[a]}static getMessageEmotionCSV':'return roLabel(MsgStringTable[a])}static getMessageEmotionCSV',
        'Map_default=Preferences.get("Map",{fog:true,lightmap:true,smoothlight:1,effect:true,mineffect:false,miss:true,aura:1,footprintmine:false,showname:true},1.1)':
        'Map_default=Preferences.get("Map",{fog:false,lightmap:true,smoothlight:1,effect:true,mineffect:false,miss:true,aura:1,footprintmine:false,showname:true},1.2)',
        'sl.setQuestList=function setQuestList(a){rl=a;':
        'sl.setQuestList=function setQuestList(a){window._roQuestListRef=()=>rl;rl=a;',
        'sl.addQuest=function addQuest(a,Ge){rl[Ge]=a;':
        'sl.addQuest=function addQuest(a,Ge){window._roQuestListRef=()=>rl;rl[Ge]=a;',
        'Navigation.setNaviInfo=function setNaviInfo(a,Ge){const tl=a.split(",");if(tl.length<3)return;':
        'Navigation.setNaviInfo=function setNaviInfo(a,Ge){const tl=a.split(",");if(tl.length<3)return;const _nr=Navigation.getRoot();if(_nr){const _w=_nr.querySelector(".search-workspace"),_ac=_nr.querySelector(".search-actions"),_mc=_nr.querySelector(".map-container");if(_w)_w.style.display="none";if(_ac)_ac.style.display="none";if(_mc)_mc.style.display="flex";}',
        'Object.defineProperty(window,"roClientDiagnostics",{configurable:true,value:Object.freeze({snapshot:ExtensionRuntime_default.snapshot,lifecycle:ExtensionRuntime_default.diagnostics})})':
        'Object.defineProperty(window,"roClientDiagnostics",{configurable:true,value:Object.freeze({snapshot:ExtensionRuntime_default.snapshot,lifecycle:ExtensionRuntime_default.diagnostics})});Object.defineProperty(window,"roAutoHuntBridge",{configurable:true,value:roAutoHuntCreateBridge({Session:SessionStorage_default,EntityManager:EntityManager,PathFinding:PathFinding_default,UIManager:UIManager,SkillTargetSelection:SkillTargetSelection_default,Network:Network,PACKET:PACKET,PacketVerManager:PacketVerManager_default,DB:DB,Camera:Camera,isFriendly:isFriendly,inputState:inputState,ExtensionRuntime:ExtensionRuntime_default})});Object.defineProperty(window,"roQuestBridge",{configurable:true,value:roQuestCreateBridge({Session:SessionStorage_default,UIManager:UIManager,MapRenderer:MapRenderer,Camera:Camera,getQuestList:()=>window._roQuestListRef?window._roQuestListRef():null})})',
    }
    for old,new in replacements.items():
        if text.count(old)!=1: raise ValueError('补丁锚点变化 '+old)
        text=text.replace(old,new,1)
    # rAthena's modern SKILLINFO packet has inf=0 for every skill; use the
    # client skill table (skillTypes) for active/passive styling and labels.
    text=text.replace('a.type?"active":"passive"','roSkillActive(a)?"active":"passive"')
    text=text.replace('el?.type?"active":"passive"','roSkillActive(el)?"active":"passive"')
    text=text.replace('${a.type?`Sp : <span class="spcost">${a.spcost}</span>`:"Passive"}',
                      '${roSkillActive(a)?`Sp : <span class="spcost">${a.spcost}</span>`:"被动"}')
    now=datetime.datetime.now().astimezone()
    build={'version':now.strftime('%Y%m%d.%H%M'),'updated':now.strftime('%Y-%m-%d %H:%M')}
    return ('const roZH='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';'
            +'window.__RO_BUILD__='+json.dumps(build,ensure_ascii=False,separators=(',',':'))+';\n'
            +(ROOT/'client/display.js').read_text()+'\n'+text).encode()

def atomic(path,body):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        try:
            tmp.write(body)
            tmp.flush()
            os.fsync(tmp.fileno())
            os.replace(tmp.name,path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)

def swap_directory(source,dest):
    # Replace only the generated directory. Never merge old, unreferenced files.
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        stage,old=Path(temp)/'new',Path(temp)/'previous'
        shutil.copytree(source,stage)
        if dest.exists(): dest.rename(old)
        try: stage.rename(dest)
        except BaseException:
            if old.exists(): old.rename(dest)
            raise

def build(install=False):
    data=catalogs()
    original=ROOT/'runtime/bin/squashfs-root/resources/payload'/BUNDLE
    bundle=patch(original.read_bytes(),data)
    dest=ROOT/'runtime/build/ro-zh-cn'
    swap_directory(ROOT/'client/ro-zh-cn',dest)
    atomic(dest/'client/strings.js',('export default '+json.dumps(data['ui'],ensure_ascii=False)+';\n').encode())
    stack=ROOT/'tools/stack'
    subprocess.run([stack,'mod-check',dest],check=True)
    subprocess.run(['node','--input-type=module','--check','-'],input=bundle,check=True)
    if install:
        path=WORLD/'runtime'/BUNDLE
        if not path.is_file(): raise ValueError('尚未初始化运行时')
        brotli=subprocess.run(['node','-e',"""const z=require('node:zlib');process.stdout.write(z.brotliCompressSync(require('node:fs').readFileSync(0),{params:{[z.constants.BROTLI_PARAM_QUALITY]:5}}))"""],input=bundle,stdout=subprocess.PIPE,check=True).stdout
        changes=[(Path(str(path)+suffix),body) for suffix,body in
                 [('.br',brotli),('.gz',gzip.compress(bundle,mtime=0)),('',bundle)]]
        previous=[(p,p.read_bytes()) for p,_ in changes]
        try:
            for target,body in changes: atomic(target,body)
            api_html=WORLD/'runtime'/BUNDLE.parent/'api.html'
            if api_html.is_file():
                html=api_html.read_text(encoding='utf-8')
                ver=hashlib.sha256(bundle).hexdigest()[:12]
                html=re.sub(r"import\('./' \+ scriptFile(?:\?v=[0-9a-f]+)?\)",
                            f"import('./' + scriptFile + '?v={ver}')", html)
                atomic(api_html, html.encode())
            swap_directory(dest,WORLD/'state/mods/ro-zh-cn')
        except BaseException:
            for target,body in previous: atomic(target,body)
            raise
    print('简中词表', {k:len(v) for k,v in data.items()},'已安装' if install else '已校验')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--install',action='store_true')
    build(p.parse_args().install)
