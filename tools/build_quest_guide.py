"""Build compact quest guide & pure quest-item whitelist from pinned rAthena data."""
import argparse, json, os, re, subprocess, tarfile, tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOC = ROOT / 'localization'
WORLD = ROOT / 'runtime/world'
# Fallback to main repo's runtime when invoked inside a git worktree
MAIN_WORLD = ROOT.parents[1] / 'runtime/world' if ROOT.parent.name == '.worktrees' else WORLD

EXCLUDE_ITEM_RE = re.compile(
    r'(?:^|_)(?:coin|token|ticket|voucher|coupon|medal|badge|pass|key|card|box|egg|'
    r'stone|ore|elunium|oridecon|bradium|carnium|zeny|cash|event|merit|valor|bravery|'
    r'nyangvine|kafra|gym|reset|refine|shadow|enchant|costume|scroll|manual|bubble|'
    r'wing|potion|berry|seed|gemstone|crystal|bar|ingot|point|credit|certificate|'
    r'emblem|crest|seal|rune|essence|soul|piece|fragment|shard|blueprint|recipe|'
    r'splendide|manuk|mora|eclage|malang|amethyst|diamond|ruby|sapphire|emerald|'
    r'topaz|opal|zircon|pearl|gold|silver|mithril|steel|iron|coal|phracon|emveretarcon)(?:$|_)',
    re.I,
)
EXCLUDE_ZH_RE = re.compile(
    r'(?:币|硬币|代币|兑换券|优惠券|礼券|通行证|会员券|徽章|勋章|卡片|宝箱|礼盒|蛋|'
    r'神之金属|铝|魔力之石|混沌金属|精炼|附魔|影子|服饰|时装|药水|翅膀|卷轴|钥匙|点数)'
)


def world_root():
    if (WORLD / 'runtime/bin/docker-slim').exists():
        return WORLD
    if (MAIN_WORLD / 'runtime/bin/docker-slim').exists():
        return MAIN_WORLD
    raise FileNotFoundError('未找到 runtime/world 运行时目录')


def norm_map(name):
    return re.sub(r'\.(rsw|gat)$', '', str(name or '').strip(), flags=re.I).lower()


def load_mob_index(world):
    """Parse mob-index.tsv -> aegis->mobId, mobId->level, mobId->mvp, and mobId->best spawn map."""
    path = world / 'runtime/mods/navigation-server-monsters/mob-index.tsv'
    aegis_to_id = {}
    mob_level = {}
    mob_mvp = set()
    mob_spawns = defaultdict(lambda: defaultdict(int))
    if not path.is_file():
        return aegis_to_id, mob_level, mob_mvp, {}, {}
    for line in path.read_text(encoding='utf-8', errors='ignore').splitlines():
        if not line or line.startswith('#'):
            continue
        parts = line.split('\t')
        kind = parts[0]
        if kind == 'mob' and len(parts) >= 10 and parts[1] == 'renewal':
            try:
                mid = int(parts[2])
                lv = int(parts[4])
            except ValueError:
                continue
            aegis_to_id[parts[3].upper()] = mid
            mob_level[mid] = lv
            if parts[9] == '1':
                mob_mvp.add(mid)
        elif kind == 'spawn' and len(parts) >= 4:
            m = norm_map(parts[1])
            if not m or '@' in m:
                continue
            raw_mob = parts[2].strip()
            mid = int(raw_mob) if raw_mob.isdigit() else aegis_to_id.get(raw_mob.upper())
            if not mid:
                continue
            try:
                cnt = int(parts[3])
            except ValueError:
                cnt = 1
            mob_spawns[mid][m] += max(1, cnt)
    best_map = {}
    best_count = {}
    for mid, mcounts in mob_spawns.items():
        best = max(mcounts.items(), key=lambda kv: (0 if kv[0].startswith(('pvp_', 'gvg_', 'guild_')) else 1, kv[1]))
        best_map[mid] = best[0]
        best_count[mid] = best[1]
    return aegis_to_id, mob_level, mob_mvp, best_map, best_count, mob_spawns


def parse_item_aegis_map(paths):
    """Extract AegisName -> Id across item_db_*.yml."""
    aegis_to_id = {}
    for path in paths:
        if not path.is_file():
            continue
        cur_id = 0
        for raw in path.read_text(encoding='utf-8', errors='ignore').splitlines():
            m = re.match(r'^  - Id:\s*(\d+)', raw)
            if m:
                cur_id = int(m.group(1))
                continue
            if cur_id and raw.startswith('    AegisName:'):
                aegis = raw.split(':', 1)[1].strip().strip('"').strip("'")
                if aegis:
                    aegis_to_id[aegis.upper()] = cur_id
    return aegis_to_id


def parse_mob_drops(path, item_aegis, mob_level, mob_mvp, mob_best_map, mob_best_count):
    """Parse db/re/mob_db.yml -> itemId -> best drop [mobId, mobLv, ratePct, spawnMap]."""
    if not path.is_file():
        return {}
    candidates = defaultdict(list)  # itemId -> [(score, mobId, lv, ratePct, map)]
    cur_id = 0
    cur_lv = 1
    in_drops = False
    cur_drop_item = 0
    cur_drop_rate = 0

    def flush_drop():
        nonlocal cur_drop_item, cur_drop_rate
        if cur_id and cur_drop_item and cur_drop_rate > 0:
            sp_map = mob_best_map.get(cur_id, '')
            if sp_map:
                if sp_map.startswith(('bossnia', 'pvp_', 'gvg_', 'guild_', 'new_1-', 'iz_int')):
                    cur_drop_item = 0
                    cur_drop_rate = 0
                    return
                is_mvp = cur_id in mob_mvp
                lv = mob_level.get(cur_id, cur_lv) or 1
                sp_cnt = mob_best_count.get(cur_id, 1)
                rate_pct = round(cur_drop_rate / 100.0, 1)
                if rate_pct >= 1:
                    rate_pct = int(round(rate_pct)) if rate_pct == int(rate_pct) else rate_pct
                # Prefer non-MVP, abundant spawns (>=5), high expected drop rate, lower level
                abundant = 1 if sp_cnt >= 5 else 0
                score = (0 if is_mvp else 1, abundant, cur_drop_rate * min(sp_cnt, 40), min(cur_drop_rate, 10000), -lv)
                candidates[cur_drop_item].append((score, cur_id, lv, rate_pct, sp_map))
        cur_drop_item = 0
        cur_drop_rate = 0

    for raw in path.read_text(encoding='utf-8', errors='ignore').splitlines():
        line = raw.rstrip()
        if not line or line.lstrip().startswith('#'):
            continue
        m = re.match(r'^  - Id:\s*(\d+)', line)
        if m:
            flush_drop()
            cur_id = int(m.group(1))
            cur_lv = 1
            in_drops = False
            continue
        if not cur_id:
            continue
        if line.startswith('    Level:'):
            v = line.split(':', 1)[1].strip()
            if v.isdigit():
                cur_lv = int(v)
                mob_level.setdefault(cur_id, cur_lv)
            continue
        if line.startswith('    Drops:'):
            in_drops = True
            continue
        if line.startswith('    ') and not line.startswith('      '):
            if in_drops:
                flush_drop()
                in_drops = False
            continue
        if in_drops:
            if line.startswith('      - '):
                flush_drop()
                rest = line[8:].strip()
            else:
                rest = line.strip()
            kv = re.match(r'^([A-Za-z]+):\s*(.+)$', rest)
            if kv:
                k, v = kv.group(1), kv.group(2).strip().strip('"').strip("'")
                if k == 'Item':
                    cur_drop_item = int(v) if v.isdigit() else item_aegis.get(v.upper(), 0)
                elif k == 'Rate' and v.isdigit():
                    cur_drop_rate = int(v)
    flush_drop()

    best_drop = {}
    for iid, cands in candidates.items():
        best = max(cands, key=lambda x: x[0])
        best_drop[iid] = [best[1], best[2], best[3], best[4]]
    return best_drop


def parse_item_db_etc(path):
    """Lightweight parser for rAthena db/re/item_db_etc.yml."""
    items = {}
    aegis_to_id = {}
    cur = None
    in_trade = False
    for raw in path.read_text(encoding='utf-8', errors='ignore').splitlines():
        line = raw.rstrip()
        if not line or line.lstrip().startswith('#'):
            continue
        m = re.match(r'^  - Id:\s*(\d+)', line)
        if m:
            if cur:
                items[cur['id']] = cur
            cur = {'id': int(m.group(1)), 'aegis': '', 'name': '', 'buy': 0, 'sell': 0, 'weight': 0,
                   'no_drop': False, 'no_trade': False, 'no_sell': False}
            in_trade = False
            continue
        if not cur:
            continue
        if line.startswith('    Trade:'):
            in_trade = True
            continue
        if not line.startswith('      '):
            in_trade = False
        if in_trade:
            if 'NoDrop: true' in line:
                cur['no_drop'] = True
            elif 'NoTrade: true' in line:
                cur['no_trade'] = True
            elif 'NoSell: true' in line:
                cur['no_sell'] = True
            continue
        kv = re.match(r'^    ([A-Za-z]+):\s*(.+)$', line)
        if kv:
            k, v = kv.group(1), kv.group(2).strip().strip('"').strip("'")
            if k == 'AegisName':
                cur['aegis'] = v
                aegis_to_id[v.upper()] = cur['id']
            elif k == 'Name':
                cur['name'] = v
            elif k == 'Buy' and v.isdigit():
                cur['buy'] = int(v)
            elif k == 'Sell' and v.isdigit():
                cur['sell'] = int(v)
            elif k == 'Weight' and v.isdigit():
                cur['weight'] = int(v)
    if cur:
        items[cur['id']] = cur
    return items, aegis_to_id


def parse_quest_db(path, mob_aegis, item_aegis):
    """Lightweight parser for rAthena db/re/quest_db.yml."""
    quests = {}
    cur = None
    section = None
    sub = None
    for raw in path.read_text(encoding='utf-8', errors='ignore').splitlines():
        line = raw.rstrip()
        if not line or line.lstrip().startswith('#'):
            continue
        m = re.match(r'^  - Id:\s*(\d+)', line)
        if m:
            if cur:
                quests[cur['id']] = cur
            cur = {'id': int(m.group(1)), 'targets': [], 'drops': []}
            section = None
            sub = None
            continue
        if not cur:
            continue
        if line.startswith('    Targets:'):
            section = 'targets'
            sub = None
            continue
        if line.startswith('    Drops:'):
            section = 'drops'
            sub = None
            continue
        if line.startswith('    ') and not line.startswith('      '):
            section = None
            sub = None
            continue
        if section == 'targets':
            if line.startswith('      - '):
                sub = {'mob': 0, 'count': 0, 'loc': ''}
                cur['targets'].append(sub)
                rest = line[8:].strip()
            else:
                rest = line.strip()
            if sub is not None:
                kv = re.match(r'^([A-Za-z]+):\s*(.+)$', rest)
                if kv:
                    k, v = kv.group(1), kv.group(2).strip().strip('"').strip("'")
                    if k == 'Mob':
                        sub['mob'] = int(v) if v.isdigit() else mob_aegis.get(v.upper(), 0)
                    elif k == 'Count' and v.isdigit():
                        sub['count'] = int(v)
                    elif k == 'Location':
                        sub['loc'] = norm_map(v)
        elif section == 'drops':
            if line.startswith('      - '):
                sub = {'mob': 0, 'item': 0, 'count': 1}
                cur['drops'].append(sub)
                rest = line[8:].strip()
            else:
                rest = line.strip()
            if sub is not None:
                kv = re.match(r'^([A-Za-z]+):\s*(.+)$', rest)
                if kv:
                    k, v = kv.group(1), kv.group(2).strip().strip('"').strip("'")
                    if k == 'Mob':
                        sub['mob'] = int(v) if v.isdigit() else mob_aegis.get(v.upper(), 0)
                    elif k == 'Item':
                        sub['item'] = int(v) if v.isdigit() else item_aegis.get(v.upper(), 0)
                    elif k == 'Count' and v.isdigit():
                        sub['count'] = int(v)
    if cur:
        quests[cur['id']] = cur
    return quests


def parse_ongoing_quests_lua(world):
    """Extract NpcNavi, NpcPosX, NpcPosY from ROenglishRE OngoingQuests.lub."""
    path = world / 'runtime/vendor/ROenglishRE/Translation/Renewal/SystemEN/OngoingQuests.lub'
    out = {}
    if not path.is_file():
        return out
    text = path.read_text(encoding='utf-8', errors='ignore')
    for m in re.finditer(r'\[(\d+)\]\s*=\s*\{(.*?)\n\t\},', text, re.S):
        qid = int(m.group(1))
        body = m.group(2)
        navi = re.search(r'NpcNavi\s*=\s*"([^"]+)"', body)
        px = re.search(r'NpcPosX\s*=\s*(\d+)', body)
        py = re.search(r'NpcPosY\s*=\s*(\d+)', body)
        if navi and px and py:
            mp = norm_map(navi.group(1))
            x, y = int(px.group(1)), int(py.group(1))
            if mp and (x > 0 or y > 0):
                out[qid] = (mp, x, y)
    return out


def parse_npc_scripts(npc_root, item_aegis, nameplates):
    """Scan rAthena npc scripts for delivery NPC coordinates, turn-in items, bound items, and chains."""
    # Map script unique name -> list of (map, x, y, displayName)
    npc_defs = {}
    npc_dups = defaultdict(list)

    # First pass: collect all script & duplicate placements
    files = []
    for sub in ('re', 'quests', 'kafras', 'merchants', 'cities', 'other'):
        d = npc_root / sub
        if d.is_dir():
            files.extend(sorted(d.rglob('*.txt')))

    header_re = re.compile(
        r'^([A-Za-z0-9_@.-]+),(\d+),(\d+),\d+\t(script|duplicate\(([^)]+)\))\t([^\t]+)\t',
        re.M,
    )
    floating_re = re.compile(r'^-\tscript\t([^\t]+)\t-1,\{', re.M)

    script_blocks = []  # (npc_key, display_name, placement_or_none, body, rel_path)
    for fp in files:
        rel_path = str(fp.relative_to(npc_root)).replace('\\', '/')
        txt = fp.read_text(encoding='utf-8', errors='ignore')
        matches = []
        for m in header_re.finditer(txt):
            matches.append((m.start(), 'header', m))
        for m in floating_re.finditer(txt):
            matches.append((m.start(), 'float', m))
        matches.sort(key=lambda x: x[0])

        for idx, (pos, kind, m) in enumerate(matches):
            end = matches[idx + 1][0] if idx + 1 < len(matches) else len(txt)
            body = txt[pos:end]
            if kind == 'header':
                mp = norm_map(m.group(1))
                x, y = int(m.group(2)), int(m.group(3))
                if m.group(4).startswith('duplicate('):
                    target_key = m.group(5).strip()
                    disp = m.group(6).split('#')[0].strip()
                    if mp and '@' not in mp:
                        npc_dups[target_key].append((disp, mp, x, y))
                else:
                    full_name = m.group(6).strip()
                    disp = full_name.split('#')[0].strip()
                    placement = (disp, mp, x, y) if (mp and '@' not in mp) else None
                    npc_defs[full_name] = placement
                    script_blocks.append((full_name, disp, placement, body, rel_path))
            else:
                full_name = m.group(1).strip()
                disp = full_name.split('#')[0].strip()
                script_blocks.append((full_name, disp, None, body, rel_path))

    # Second pass: analyze quest completions, changes, items, shops, gather points, and quest givers
    quest_npc = {}          # qid -> (zh_name, map, x, y)
    quest_giver = {}        # qid -> (zh_name, map, x, y, min_lv, max_lv, cat)
    change_targets = set()  # qids that are mid-chain targets of changequest
    quest_chain = set()     # qids part of multi-step chains
    quest_items = defaultdict(dict)   # qid -> {itemId: count}
    quest_bound = defaultdict(set)    # qid -> set(itemId)
    item_shop = {}          # itemId -> [map, x, y]
    item_gather = {}        # itemId -> [npcName, map, x, y]

    def classify_script(rel_path):
        rp = rel_path.lower()
        if 'academy' in rp or 'novice' in rp:
            return 1  # 新手学院
        if 'eden' in rp:
            return 2  # 乐园团
        if re.search(r'quests_(?:1[3-9]|2\d)|episode|ep1[3-9]|new_world', rp):
            return 3  # 主线章节
        return 4      # 支线任务

    ge_lv_re = re.compile(r'BaseLevel\s*>=\s*(\d+)')
    gt_lv_re = re.compile(r'BaseLevel\s*>\s*(\d+)')
    le_lv_re = re.compile(r'BaseLevel\s*<=\s*(\d+)')
    # Distinguish "if (BaseLevel < N) { ... close/end }" (minLv=N) vs "if (BaseLevel < N && ...)" (maxLv=N-1)
    lt_guard_re = re.compile(r'if\s*\(\s*BaseLevel\s*<\s*(\d+)\s*\)[^{;]*\{[^}]{0,260}\b(?:close|end|return)\b', re.S)
    lt_cap_re = re.compile(r'BaseLevel\s*<\s*(\d+)\s*&&')
    eden_lv_re = re.compile(r'(?:eden[_/](\d+)[_-](\d+)|/(\d+)-(\d+)\.txt)', re.I)

    def extract_lv_bounds(snippet):
        mins = [int(x) for x in ge_lv_re.findall(snippet)]
        mins += [int(x) + 1 for x in gt_lv_re.findall(snippet)]
        mins += [int(x) for x in lt_guard_re.findall(snippet)]
        maxs = [int(x) for x in le_lv_re.findall(snippet)]
        maxs += [int(x) - 1 for x in lt_cap_re.findall(snippet)]
        return mins, maxs
    ep_floor_rules = [
        (re.compile(r'quests_20|ep20', re.I), 215),
        (re.compile(r'quests_19|ep19', re.I), 200),
        (re.compile(r'quests_18|ep18', re.I), 170),
        (re.compile(r'quests_17_2|ep17_2', re.I), 130),
        (re.compile(r'quests_17_1|ep17_1', re.I), 110),
        (re.compile(r'quests_16|ep16', re.I), 100),
        (re.compile(r'quests_15|ep15', re.I), 140),
        (re.compile(r'quests_14|ep14', re.I), 90),
        (re.compile(r'quests_13|ep13|new_world', re.I), 70),
    ]
    mid_step_var_re = re.compile(r'\b[a-z][a-z0-9_]{2,}\s*=\s*([2-9]|[1-9]\d+)\b')
    prereq_quest_re = re.compile(r'\b(?:isbegin_quest|checkquest)\s*\(\s*(\d+)\s*(?:,[^)]*)?\)\s*(?:==|>=|>)\s*[12]\b')
    prev_qop_re = re.compile(r'\b(?:erasequest|completequest)\s*\(?\s*(\d+)')

    shop_re = re.compile(r'^([A-Za-z0-9_.-]+),(\d+),(\d+),\d+\tshop\t[^\t]+\t[^,]+,(.+)$', re.M)
    for fp in files:
        txt = fp.read_text(encoding='utf-8', errors='ignore')
        for sm in shop_re.finditer(txt):
            mp = norm_map(sm.group(1))
            if not mp or '@' in mp:
                continue
            x, y = int(sm.group(2)), int(sm.group(3))
            for tok in sm.group(4).split(','):
                iid_s = tok.split(':')[0].strip()
                if iid_s.isdigit():
                    iid = int(iid_s)
                    item_shop.setdefault(iid, [mp, x, y])

    def resolve_item(token):
        t = token.strip().strip('"').strip("'")
        if t.isdigit():
            return int(t)
        return item_aegis.get(t.upper(), 0)

    def translate_npc(name):
        cleaned = (name or '').strip()
        if not cleaned:
            return '任务NPC'
        return nameplates.get(cleaned) or cleaned

    q_op_re = re.compile(r'\b(completequest|changequest|erasequest|setquest)\s*\(?\s*(\d+)(?:\s*,\s*(\d+))?')
    delitem_re = re.compile(r'\bdelitem\s+([A-Za-z0-9_]+)\s*,\s*(\d+)')
    countitem_re = re.compile(r'\bcountitem\s*\(\s*([A-Za-z0-9_]+)\s*\)\s*(?:>=|>|<)\s*(\d+)')
    getitem_re = re.compile(r'\bgetitem\s+([A-Za-z0-9_]+)\s*,\s*(\d+)')

    for full_name, disp, placement, body, rel_path in script_blocks:
        if not placement and full_name in npc_dups:
            placement = npc_dups[full_name][0]

        cat = classify_script(rel_path)
        block_head = '\n'.join(l.split('//')[0] for l in body.splitlines()[:40])
        head_mins, head_maxs = extract_lv_bounds(block_head)
        eden_m = eden_lv_re.search(rel_path)
        if eden_m:
            g1, g2 = (eden_m.group(1), eden_m.group(2)) if eden_m.group(1) else (eden_m.group(3), eden_m.group(4))
            head_mins.append(int(g1))
            head_maxs.append(int(g2))
        ep_floor = 1
        for pat, flv in ep_floor_rules:
            if pat.search(rel_path):
                ep_floor = max(ep_floor, flv)
                break
        if ep_floor > 1:
            head_mins.append(ep_floor)
        # Skip NPCs that start disabled/hidden by default (only appear mid-story)
        npc_starts_disabled = bool(re.search(r'OnInit\s*:[\s\S]{0,160}\b(?:disablenpc|cloakonnpc)\b', body))

        # Track lines for local context extraction around each quest operation
        lines = body.splitlines()
        for li, line in enumerate(lines):
            code = line.split('//')[0]
            if not code:
                continue
            for m in q_op_re.finditer(code):
                op, q1 = m.group(1), int(m.group(2))
                q2 = int(m.group(3)) if m.group(3) else 0

                if op == 'changequest':
                    quest_chain.add(q1)
                    if q2:
                        quest_chain.add(q2)
                        change_targets.add(q2)
                if op in ('completequest', 'changequest'):
                    if placement and q1 not in quest_npc:
                        # Skip legacy novice ground if a newer placement may exist later
                        if not placement[1].startswith('new_1-'):
                            quest_npc[q1] = [translate_npc(placement[0]), placement[1], placement[2], placement[3]]
                    # Inspect nearby lines (-18 .. +8) for delitem/countitem and script variables
                    win_start = max(0, li - 18)
                    win_end = min(len(lines), li + 8)
                    window = '\n'.join(l.split('//')[0] for l in lines[win_start:win_end])
                    for dm in delitem_re.finditer(window):
                        iid = resolve_item(dm.group(1))
                        cnt = int(dm.group(2))
                        if iid and 1 <= cnt <= 999:
                            quest_items[q1][iid] = max(quest_items[q1].get(iid, 0), cnt)
                            quest_bound[q1].add(iid)
                    for cm in countitem_re.finditer(window):
                        iid = resolve_item(cm.group(1))
                        cnt = int(cm.group(2))
                        if iid and 1 <= cnt <= 999:
                            quest_items[q1][iid] = max(quest_items[q1].get(iid, 0), cnt)
                    # Heuristic: if setting a persistent character variable (e.g., ep16_main = 5)
                    # right next to completequest, mark as chain for safety warning
                    if re.search(r'(?:^|[;\s])[a-z][a-z0-9_]{3,}\s*(?:=|\+=)\s*\d+\s*;', window):
                        if not re.search(r'(?:^|[;\s])(?:ep|main|quest|story|job|change|academy|eden)', window, re.I):
                            pass
                        else:
                            quest_chain.add(q1)
                elif op == 'setquest':
                    # Record ONLY genuinely startable entry-point quest givers (exclude mid-chain steps, hidden NPCs & GM maps)
                    if placement and not npc_starts_disabled and not placement[1].startswith(('new_1-', 'sec_in', 'sec_pri')) and q1 not in quest_giver:
                        near_before = '\n'.join(l.split('//')[0] for l in lines[max(0, li - 8):li + 1])
                        near_after = '\n'.join(l.split('//')[0] for l in lines[li:min(len(lines), li + 6)])
                        prev_ctx = '\n'.join(l.split('//')[0] for l in lines[max(0, li - 25):li + 1])
                        is_mid_chain = False
                        # 1. Preceded/accompanied by erasequest/completequest of another quest
                        for pm in prev_qop_re.finditer(near_before + '\n' + near_after):
                            if int(pm.group(1)) != q1:
                                is_mid_chain = True
                                break
                        # 2. Sets a progress variable to >= 2 right after setquest (e.g. ep19_side_saint = 8)
                        if not is_mid_chain and mid_step_var_re.search(near_after):
                            is_mid_chain = True
                        # 3. Requires another quest to be active/completed in the preceding branch
                        if not is_mid_chain:
                            for pr in prereq_quest_re.finditer(prev_ctx):
                                if int(pr.group(1)) != q1:
                                    is_mid_chain = True
                                    break
                        if not is_mid_chain:
                            win_lv = '\n'.join(l.split('//')[0] for l in lines[max(0, li - 35):li + 2])
                            w_mins, w_maxs = extract_lv_bounds(win_lv)
                            mins = w_mins + head_mins
                            maxs = w_maxs + head_maxs
                            min_lv = max([x for x in mins if 1 <= x <= 250], default=1)
                            max_lv = min([x for x in maxs if x >= min_lv and x <= 250], default=0)
                            if cat == 1 and max_lv == 0:
                                max_lv = 20
                            quest_giver[q1] = [translate_npc(placement[0]), placement[1], placement[2], placement[3], min_lv, max_lv, cat]
                    # Capture quest items given at quest start
                    win_end = min(len(lines), li + 8)
                    window = '\n'.join(l.split('//')[0] for l in lines[li:win_end])
                    for gm in getitem_re.finditer(window):
                        iid = resolve_item(gm.group(1))
                        if iid:
                            quest_bound[q1].add(iid)
        # Also detect gathering / collectible NPCs (placed NPCs that call getitem)
        if placement:
            for gm in getitem_re.finditer(body):
                iid = resolve_item(gm.group(1))
                if iid and iid not in item_gather:
                    item_gather[iid] = [translate_npc(placement[0]), placement[1], placement[2], placement[3]]

    # Remove mid-chain changequest targets from startable quest_giver list
    for mid_q in change_targets:
        quest_giver.pop(mid_q, None)

    return quest_npc, quest_chain, quest_items, quest_bound, item_shop, item_gather, quest_giver


def extract_rathena_files(world, tmp_dir):
    env = os.environ.copy()
    env['RAGNAROK_OFFLINE_HOME'] = str(world)
    env['RAGNAROKMAC_STATE'] = str(world / 'state')
    env['NEBULA_HOME'] = str(world / 'nebula')
    env['PATH'] = f"{world / 'runtime/bin'}:{env.get('PATH', '')}"
    docker = str(world / 'runtime/bin/docker-slim')
    cmd = [
        docker, 'exec', 'ragnarok-map', 'tar', '-cf', '-', '-C', '/rathena',
        'db/re/quest_db.yml', 'db/re/mob_db.yml',
        'db/re/item_db_etc.yml', 'db/re/item_db_usable.yml', 'db/re/item_db_equip.yml',
        'npc/re', 'npc/quests', 'npc/kafras', 'npc/merchants', 'npc/cities', 'npc/other',
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
    with tarfile.open(fileobj=proc.stdout, mode='r|*') as tf:
        tf.extractall(tmp_dir, filter='data')
    _, err = proc.communicate(timeout=60)
    if proc.returncode != 0:
        raise RuntimeError(f'提取 rAthena 数据失败: {err.decode(errors="ignore")}')


def build(output_path=LOC / 'quest_guide.json'):
    world = world_root()
    quests_zh = json.loads((LOC / 'quests.json').read_text(encoding='utf-8'))
    items_zh = json.loads((LOC / 'items/zh-CN.json').read_text(encoding='utf-8'))
    nameplates = json.loads((LOC / 'nameplates.json').read_text(encoding='utf-8'))

    mob_aegis, mob_level, mob_mvp, mob_best_map, mob_best_count, mob_spawns = load_mob_index(world)

    def pick_hunt_map(mob_id, npc_map=''):
        if npc_map:
            prefix = re.sub(r'\d+$', '', npc_map)
            if len(prefix) >= 4 and mob_id in mob_spawns:
                same_region = [
                    (mp, cnt) for mp, cnt in mob_spawns[mob_id].items()
                    if mp.startswith(prefix) and not mp.startswith(('pvp_', 'gvg_', 'guild_'))
                ]
                if same_region:
                    return max(same_region, key=lambda kv: kv[1])[0]
        return mob_best_map.get(mob_id, '')
    ongoing_coords = parse_ongoing_quests_lua(world)

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        extract_rathena_files(world, tmp)
        etc_items, etc_aegis = parse_item_db_etc(tmp / 'db/re/item_db_etc.yml')
        item_aegis = parse_item_aegis_map([
            tmp / 'db/re/item_db_etc.yml',
            tmp / 'db/re/item_db_usable.yml',
            tmp / 'db/re/item_db_equip.yml',
        ])
        item_aegis.update(etc_aegis)
        qdb = parse_quest_db(tmp / 'db/re/quest_db.yml', mob_aegis, item_aegis)
        item_drops = parse_mob_drops(tmp / 'db/re/mob_db.yml', item_aegis, mob_level, mob_mvp, mob_best_map, mob_best_count)
        script_npc, script_chain, script_items, script_bound, item_shop, item_gather, quest_giver = parse_npc_scripts(tmp / 'npc', item_aegis, nameplates)

    # Also record quest-specific drops from quest_db.yml (higher priority for quest-only drops)
    quest_drops_by_item = {}
    for qid, qentry in qdb.items():
        for dr in qentry['drops']:
            if dr['item'] and dr['mob'] and dr['item'] not in quest_drops_by_item:
                sp_map = mob_best_map.get(dr['mob'], '')
                if sp_map:
                    quest_drops_by_item[dr['item']] = [dr['mob'], mob_level.get(dr['mob'], 1), 100, sp_map]

    # Determine strict pure quest-item whitelist
    item_to_quests = defaultdict(set)
    for qid, entry in qdb.items():
        for dr in entry['drops']:
            if dr['item']:
                item_to_quests[dr['item']].add(qid)
    for qid, iids in script_bound.items():
        for iid in iids:
            item_to_quests[iid].add(qid)

    quest_only_items = {}
    for iid, info in etc_items.items():
        qids = sorted(item_to_quests.get(iid, set()))
        if not qids:
            continue
        bound_flag = info['no_drop'] or info['no_trade'] or info['no_sell']
        zero_val_quest = (info['buy'] == 0 and info['sell'] == 0 and info['weight'] == 0)
        if not (bound_flag or zero_val_quest):
            continue
        if EXCLUDE_ITEM_RE.search(info['aegis']):
            continue
        zh_name = items_zh.get(str(iid), '')
        if zh_name and EXCLUDE_ZH_RE.search(zh_name):
            continue
        quest_only_items[str(iid)] = qids

    # Assemble per-quest guide records across all quests present in quests.json or qdb or scripts
    all_qids = set(int(k) for k in quests_zh.keys() if k.isdigit()) | set(qdb.keys()) | set(script_npc.keys())
    navi_re = re.compile(r'<NAVI>([^<]+)<INFO>([A-Za-z0-9_@.-]+),(\d+),(\d+)')

    guides = {}
    for qid in sorted(all_qids):
        rec = {}
        # 1. Delivery NPC priority:
        #    (1) Official <NAVI> tag in quests.json
        #    (2) Official OngoingQuests.lub NpcNavi/NpcPosX/NpcPosY
        #    (3) Fallback to script completequest/changequest NPC
        npc = None
        qz = quests_zh.get(str(qid))
        if qz:
            nm = navi_re.search(qz[2]) or navi_re.search(qz[1])
            if nm:
                mp = norm_map(nm.group(2))
                if mp and '@' not in mp:
                    npc = [nm.group(1).strip('[]'), mp, int(nm.group(3)), int(nm.group(4))]
        if not npc and qid in ongoing_coords:
            mp, x, y = ongoing_coords[qid]
            if '@' not in mp:
                sn = script_npc.get(qid)
                nname = sn[0] if (sn and sn[1] == mp) else '任务目标'
                npc = [nname, mp, x, y]
        if not npc:
            npc = script_npc.get(qid)
        if npc:
            if not npc[0]:
                npc[0] = '任务NPC'
            rec['n'] = npc

        # 2. Hunting targets from quest_db.yml + real spawn maps + monster level
        qentry = qdb.get(qid)
        if qentry and qentry['targets']:
            hunts = []
            npc_map = npc[1] if npc else ''
            for t in qentry['targets']:
                if t['mob'] and t['count'] > 0:
                    sp_map = t['loc'] or pick_hunt_map(t['mob'], npc_map)
                    hunts.append([t['mob'], mob_level.get(t['mob'], 0), t['count'], sp_map])
            if hunts:
                rec['h'] = hunts

        # 3. Required items (from script countitem/delitem + quest_db drops)
        req = dict(script_items.get(qid, {}))
        if qentry and qentry['drops']:
            for dr in qentry['drops']:
                if dr['item']:
                    req[dr['item']] = max(req.get(dr['item'], 0), dr['count'])
        if req:
            rec['i'] = [[iid, cnt] for iid, cnt in sorted(req.items())]

        # 4. Pure bound quest items safe to clean when completing/erasing this quest
        bound_clean = sorted(iid for iid in (script_bound.get(qid, set()) | set(req.keys())) if str(iid) in quest_only_items)
        if bound_clean:
            rec['b'] = bound_clean

        # 5. Chain indicator
        if qid in script_chain:
            rec['c'] = 1

        if rec:
            guides[str(qid)] = rec

    # Build compact item source index ONLY for items required by quests
    needed_item_ids = set()
    for rec in guides.values():
        for iid, _ in rec.get('i', []):
            needed_item_ids.add(iid)

    item_sources = {}
    for iid in sorted(needed_item_ids):
        src = {}
        if iid in quest_drops_by_item:
            src['d'] = quest_drops_by_item[iid]
        elif iid in item_drops:
            src['d'] = item_drops[iid]
        if iid in item_shop:
            src['s'] = item_shop[iid]
        if 'd' not in src and 's' not in src and iid in item_gather:
            src['g'] = item_gather[iid]
        if src:
            item_sources[str(iid)] = src

    # Build compact available quest-giver list (only quests with Chinese title in quests.json,
    # deduplicated by (title, npc, map) so multi-branch same-NPC quests appear once cleanly)
    avail_list = []
    seen_avail = set()
    for qid in sorted(quest_giver.keys()):
        qentry = quests_zh.get(str(qid))
        if not qentry or not isinstance(qentry, list) or not qentry[0]:
            continue
        npc_nm, mp, x, y, min_lv, max_lv, cat = quest_giver[qid]
        dedup_key = (qentry[0].strip(), npc_nm, mp)
        if dedup_key in seen_avail:
            continue
        seen_avail.add(dedup_key)
        avail_list.append([qid, npc_nm, mp, x, y, min_lv, max_lv, cat])

    out = {'q': guides, 'qi': quest_only_items, 'is': item_sources, 'av': avail_list}
    output_path.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    stats = {
        'total_guides': len(guides),
        'with_npc': sum(1 for r in guides.values() if 'n' in r),
        'with_hunts': sum(1 for r in guides.values() if 'h' in r),
        'with_items': sum(1 for r in guides.values() if 'i' in r),
        'with_bound_items': sum(1 for r in guides.values() if 'b' in r),
        'chain_quests': sum(1 for r in guides.values() if r.get('c')),
        'quest_only_items': len(quest_only_items),
        'item_sources': len(item_sources),
        'available_quests': len(avail_list),
        'size_kb': round(output_path.stat().st_size / 1024, 1),
    }
    return stats


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--stats', action='store_true')
    args = p.parse_args()
    stats = build()
    print('quest_guide.json 生成完成:', stats)
