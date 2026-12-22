// Injected in the pinned bundle. No DOM, remote services or player chat access.
function roSkillActive(skill) {
  const tbl = roZH.skillTypes || {};
  if (skill && typeof skill === 'object') {
    if (Object.hasOwn(tbl, skill.SKID)) return tbl[skill.SKID];
    return skill.type;
  }
  return Object.hasOwn(tbl, skill) ? tbl[skill] : 0;
}
function roItemName(raw) {
  const t = roZH.itemNames || {};
  return typeof raw === 'string' && Object.hasOwn(t, raw) ? t[raw] : raw;
}
let _roShortNpcNames = null;
function roNpcName(raw) {
  const t = roZH.nameplates || {};
  if (!raw) return raw;
  if (Object.hasOwn(t, raw)) return t[raw];
  if (!_roShortNpcNames) {
    _roShortNpcNames = new Map();
    for (const k of Object.keys(t)) {
      if (k.length > 23) {
        const p = k.slice(0, 23);
        if (!_roShortNpcNames.has(p)) _roShortNpcNames.set(p, t[k]);
      }
    }
  }
  return _roShortNpcNames.get(raw) || raw;
}
function roLabel(text) {
  return Object.hasOwn(roZH.ui, text) ? roZH.ui[text] : text;
}
function roMobName(job, raw) {
  const zh = roZH.monsters?.[job];
  if (!zh) return raw;
  if (typeof raw !== 'string') return zh;
  // Preserve rAthena show_mob_info prefix ("Lv.XX ") and/or HP suffix (" (HP/MaxHP...)" or " HP/MaxHP")
  const m = /^(Lv\.\d+\s+)?(.*?)(\s*(?:\([^)]*\)|\d+\/\d+.*))?$/i.exec(raw);
  if (m && (m[1] || m[3])) return `${m[1] || ''}${zh}${m[3] || ''}`;
  return zh;
}
function roSignBoard(translated, raw) {
  const tbl = roZH.signboards;
  if (!tbl) return translated;
  for (const cand of [raw, translated]) {
    if (typeof cand !== 'string' || !cand) continue;
    const trimmed = cand.trim();
    if (trimmed && Object.hasOwn(tbl, trimmed)) {
      const m = /^(\s*)/.exec(cand);
      return `${m ? m[1] : ''}${tbl[trimmed]}`;
    }
  }
  return translated;
}
function roNpcLookup(key) {
  if (Object.hasOwn(roZH.npc, key)) return roZH.npc[key];
  if (Object.hasOwn(roZH.ui, key)) return roZH.ui[key];
  return null;
}

function roNpcPlace(raw) {
  const exact = roNpcLookup(raw);
  if (exact !== null) return exact;
  const mapKey = String(raw || '').trim().replace(/\.(rsw|gat)$/i, '').toLowerCase();
  if (mapKey && roZH.maps && Object.hasOwn(roZH.maps, mapKey)) return roZH.maps[mapKey];
  const m = /^(.+?)\s+(F?\d+|Level \d+)$/.exec(raw);
  if (m) {
    const base = roNpcLookup(m[1]);
    if (base !== null) {
      const suffix = m[2].startsWith('Level ') ? `第${m[2].slice(6)}层` : m[2];
      return `${base} ${suffix}`;
    }
  }
  return raw;
}

function roCommonNpcDynamic(text) {
  let m;
  if ((m = /^Healing costs ([\d,]+) Zeny\.$/.exec(text))) return `治疗需要 ${m[1]} 赞尼。`;
  if ((m = /^My fee is (.+?)\.$/.exec(text))) return `费用是 ${m[1].replace(/\bzeny\b/i, '赞尼')}。`;
  if ((m = /^A (.+?)\? Let me see who's free\.\.\.$/.exec(text))) return `${roNpcLookup(m[1]) ?? m[1]}？我看看谁有空……`;
  if ((m = /^This is style #(\d+)\.$/.exec(text))) return `当前为第 ${m[1]} 号样式。`;
  if ((m = /^~ Next \(\^0055FF(\d+)\^000000\)$/.exec(text))) return `~ 下一个 (^0055FF${m[1]}^000000)`;
  if ((m = /^~ Previous \(\^0055FF(\d+)\^000000\)$/.exec(text))) return `~ 上一个 (^0055FF${m[1]}^000000)`;
  if ((m = /^~ Revert to original \(\^0055FF(\d+)\^000000\)$/.exec(text))) return `~ 恢复初始样式 (^0055FF${m[1]}^000000)`;
  if ((m = /^Choose a style between 1 - (\d+)\.$/.exec(text))) return `请选择 1 - ${m[1]} 之间的样式编号。`;
  if ((m = /^Do you want to change into \^0055FF(.+?)\^000000 class\?$/.exec(text))) {
    return `确定要转职为 ^0055FF${roNpcLookup(m[1]) ?? m[1]}^000000 吗？`;
  }
  if ((m = /^~ Change into \^0055FF(.+?)\^000000 class$/.exec(text))) {
    return `~ 转职为 ^0055FF${roNpcLookup(m[1]) ?? m[1]}^000000`;
  }
  if ((m = /^A base level of (\d+) is required to turn into (?:a|an) (.+?)\.$/.exec(text))) {
    return `转职为 ${roNpcLookup(m[2]) ?? m[2]} 需要基本等级达到 ${m[1]} 级。`;
  }
  if (text === 'Level requirement:') return '等级要求：';
  if ((m = /^(?:\^bb0000(\d+)\^000000 \(\^bb0000Base\^000000\) \/ )?\^00bb00(\d+)\^000000 \(\^00bb00Job\^000000\)$/.exec(text))) {
    return (m[1] ? `^bb0000${m[1]}^000000 (^bb0000基本^000000) / ` : '') + `^00bb00${m[2]}^000000 (^00bb00职业^000000)`;
  }
  if ((m = /^Level requirement: \^0055FF(\d+)\^000000 \(\^bb0000Base\^000000\) \/ \^0055FF(\d+)\^000000 \(\^00bb00Job\^000000\)$/.exec(text))) {
    return `等级要求：^0055FF${m[1]}^000000 (^bb0000基本^000000) / ^0055FF${m[2]}^000000 (^00bb00职业^000000)`;
  }
  if ((m = /^You need \^0055FF(\d+)\^000000 more (base|job) levels? to continue\.$/.exec(text))) {
    return `还需要 ^0055FF${m[1]}^000000 级${m[2] === 'base' ? '基本' : '职业'}等级才能继续。`;
  }
  if ((m = /^You need (?:\^bb0000(\d+)\^000000 more base levels (?:and )?)?(?:\^00bb00(\d+)\^000000 more job levels )?to continue\.$/.exec(text)) && (m[1] || m[2])) {
    if (m[1] && m[2]) return `还需要 ^bb0000${m[1]}^000000 级基础等级和 ^00bb00${m[2]}^000000 级职业等级才能继续。`;
    if (m[1]) return `还需要 ^bb0000${m[1]}^000000 级基础等级才能继续。`;
    return `还需要 ^00bb00${m[2]}^000000 级职业等级才能继续。`;
  }
  if ((m = /^Please remove your (.+?) before proceeding\.$/.exec(text))) {
    const mount = { Peco: '大嘴鸟', Falcon: '猎鹰', Cart: '手推车', Riding: '坐骑' }[m[1]] || m[1];
    return `继续之前请先解除你的${mount}。`;
  }
  if ((m = /^Last Warp \^777777\[(.+?)\]\^000000$/.exec(text))) {
    return `上次传送 ^777777[${roNpcPlace(m[1])}]^000000`;
  }
  if ((m = /^Warpe?r > (.+)$/.exec(text))) {
    return `传送员 > ${roNpcPlace(m[1])}`;
  }
  const place = roNpcPlace(text);
  if (place !== text) return place;
  return null;
}

let _roDynIdx = null;
function roNpcTemplateMatch(text) {
  const list = roZH.npcTemplates;
  if (!Array.isArray(list) || !list.length) return null;
  if (!_roDynIdx) {
    _roDynIdx = new Map();
    const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    for (const [en, zh] of list) {
      const names = [];
      let firstLit = '';
      const parts = en.split(/(\{arg\d+\})/g);
      let reStr = '^';
      for (const p of parts) {
        if (/^\{arg\d+\}$/.test(p)) {
          names.push(p);
          reStr += '(.+?)';
        } else if (p) {
          if (!firstLit && names.length === 0) firstLit = p;
          reStr += esc(p);
        }
      }
      reStr += '$';
      if (!names.length) continue;
      let re;
      try { re = new RegExp(reStr, 'u'); } catch { continue; }
      const key = firstLit.length >= 3 ? firstLit.slice(0, 3) : '*';
      let bucket = _roDynIdx.get(key);
      if (!bucket) { bucket = []; _roDynIdx.set(key, bucket); }
      bucket.push([re, names, zh]);
    }
  }
  const buckets = [];
  if (text.length >= 3) {
    const b = _roDynIdx.get(text.slice(0, 3));
    if (b) buckets.push(b);
  }
  const star = _roDynIdx.get('*');
  if (star) buckets.push(star);
  for (const b of buckets) {
    for (const [re, names, zh] of b) {
      const m = re.exec(text);
      if (!m) continue;
      let out = zh;
      for (let i = 0; i < names.length; i++) {
        out = out.replace(names[i], () => roItemName(m[i + 1]));
      }
      return out;
    }
  }
  return null;
}

function roNpcCore(text, charName) {
  if (Object.hasOwn(roZH.npc, text)) return roZH.npc[text];
  const name = typeof charName === 'string' && charName
    ? charName
    : (typeof SessionStorage_default !== 'undefined' && SessionStorage_default?.Entity?.display?.name) || '';
  if (name && text.includes(name)) {
    const templated = text.replaceAll(name, '{character_name}');
    if (Object.hasOwn(roZH.npc, templated)) {
      return roZH.npc[templated].replaceAll('{character_name}', () => name);
    }
  }
  const match = /^I am ([^<>\r\n]{1,24})!$/u.exec(text);
  if (match) return roZH.npc['I am {character_name}!'].replace('{character_name}', () => match[1]);
  const dyn = roCommonNpcDynamic(text);
  if (dyn !== null) return dyn;
  const tmpl = roNpcTemplateMatch(text);
  if (tmpl !== null) return tmpl;
  return null;
}

function roNPC(text, charName) {
  if (typeof text !== 'string' || !text) return text;
  const direct = roNpcCore(text, charName);
  if (direct !== null) return direct;
  const m = /^(\s*)([\s\S]*?)(\s*)$/.exec(text);
  if (m && (m[1] || m[3]) && m[2]) {
    const trimmedHit = roNpcCore(m[2], charName);
    if (trimmedHit !== null) return `${m[1]}${trimmedHit}${m[3]}`;
  }
  if (text.includes('\n')) {
    const lines = text.split('\n');
    let changed = false;
    const out = lines.map((line) => {
      const tr = roNPC(line, charName);
      if (tr !== line) changed = true;
      return tr;
    });
    if (changed) return out.join('\n');
  }
  return text;
}

// Keep the server's quest IDs, navigation targets, rewards and counters intact.
// Preserve original quest descriptions untouched in native Alt+U window for easy cross-checking.
function roQuest(id, quest) {
  const entry = roZH.quests[id];
  if (!quest || !Array.isArray(entry)) return quest;
  const [Title, Summary, description] = entry;
  return {...quest, Title, Summary, Description: [description]};
}

function roTranslateDescLines(text) {
  const dict = roZH.itemDescLines;
  if (typeof text !== 'string' || !dict) return text;
  return text.split('\n').map(line => {
    if (Object.hasOwn(dict, line)) return dict[line];
    const trimmed = line.trim();
    if (trimmed && Object.hasOwn(dict, trimmed)) {
      const m = /^(\s*)([\s\S]*?)(\s*)$/.exec(line);
      return m ? `${m[1]}${dict[trimmed]}${m[3]}` : dict[trimmed];
    }
    return line;
  }).join('\n');
}

function roItemDesc(id, info) {
  if (!info || typeof info !== 'object') return;
  if (id >= 23484 && id <= 23502 && typeof info.identifiedDescriptionName === 'string') {
    info.identifiedDescriptionName = roAidBox(info.identifiedDescriptionName);
    return;
  }
  if (typeof info.identifiedDescriptionName === 'string') {
    info.identifiedDescriptionName = roTranslateDescLines(info.identifiedDescriptionName);
  }
  if (typeof info.unidentifiedDescriptionName === 'string') {
    info.unidentifiedDescriptionName = roTranslateDescLines(info.unidentifiedDescriptionName);
  }
}

function roAidBox(text) {
  return text.split('\n').map(line => {
    const count = /^(\d+)x (.+)$/.exec(line);
    if (count) {
      const label = count[2].replace(/^\[NotForSale\] /, '');
      const box = /^First Aid Box\((\d+)\)$/.exec(label);
      const name = box ? '急救箱（' + box[1] + '级）' : roLabel(label);
      if (name !== label) return name + ' × ' + count[1] + (label !== count[2] ? '（非卖品）' : '');
    }
    return roLabel(line).replace(/^Base Level (\d+)$/, '基本等级 $1 级')
      .replace('^0000CCRequirement:', '^0000CC使用条件：')
      .replace('^0000CCWeight:', '^0000CC重量：')
      .replace("Caution - Items may be lost if you've exceeded the weight or carrying amount when you open the box!", '注意：开启时若负重或物品数量超限，物品可能丢失！');
  }).join('\n');
}

// The entrance banner uses signName, while the world map reads displayName.
// Return a view so the upstream map table remains available to other consumers.
function roMapInfo(file, info) {
  if (!info || typeof file !== 'string') return info;
  const id = file.replace(/\.(rsw|gat)$/i, '');
  if (!Object.hasOwn(roZH.maps, id)) return info;
  const displayName = roZH.maps[id];
  const sign = info.signName || (info.notifyEnter ? {} : null);
  if (!sign) return {...info, displayName};
  const {titles, subtitles} = roZH.mapSigns;
  const title = titles[id] || displayName;
  const sub = sign.subTitle?.trim();
  let subTitle = sub && Object.hasOwn(subtitles, sub) ? subtitles[sub] : sign.subTitle;
  if (sub && !sign.mainTitle && sub === info.displayName) subTitle = displayName;
  if (id === 'izlude' && sub) subTitle = '卢恩·米德加尔特王国·普隆德拉卫星城';
  const mainTitle = sign.mainTitle || (info.notifyEnter && !sub) ? title : sign.mainTitle;
  if (mainTitle && mainTitle === subTitle) subTitle = '';
  return {...info, displayName, signName: {...sign, mainTitle, subTitle}};
}

function roWorldMapName(id, fallback) {
  if (typeof id === 'string') {
    const key = id.replace(/\.(rsw|gat)$/i, '');
    if (Object.hasOwn(roZH.maps, key)) return roZH.maps[key];
  }
  return roLabel(fallback);
}

// Safe read/action bridge for the optional ro-auto-hunt mod. Dormant unless the mod is enabled.
function roAutoHuntCreateBridge(deps) {
  const {
    Session, EntityManager, PathFinding, UIManager, SkillTargetSelection,
    Network, PACKET, PacketVerManager, DB, Camera, isFriendly, inputState, ExtensionRuntime,
  } = deps;
  const dist2d = (a, b) => Math.hypot((a[0] || 0) - (b[0] || 0), (a[1] || 0) - (b[1] || 0));
  const isLivingMob = (entity, pc) => {
    if (!entity || !pc) return false;
    if (entity.objecttype !== pc.constructor.TYPE_MOB) return false;
    if (entity.action === entity.ACTION.DIE || entity.remove_tick !== 0) return false;
    if (typeof entity.isVisible === 'function' && !entity.isVisible()) return false;
    if (isFriendly && isFriendly(entity)) return false;
    return true;
  };
  const getShortCut = () => UIManager?.components?.ShortCut || null;

  return Object.freeze({
    state() {
      const pc = Session?.Entity;
      if (!pc) return null;
      const focus = EntityManager?.getFocusEntity?.() || null;
      const mobType = pc.constructor.TYPE_MOB;
      const mobs = EntityManager?.getEntitiesSortedByDistance?.(pc, mobType) || [];
      let nearbyMobCount = 0;
      for (const m of mobs) {
        if (isLivingMob(m, pc) && dist2d(pc.position, m.position) <= 18) nearbyMobCount++;
      }
      const focusLivingMob = isLivingMob(focus, pc);
      const itemType = pc.constructor.TYPE_ITEM;
      const items = EntityManager?.getEntitiesSortedByDistance?.(pc, itemType) || [];
      let nearbyItemCount = 0;
      for (const it of items) {
        if (it && it.remove_tick === 0 && dist2d(pc.position, it.position) <= 10) nearbyItemCount++;
      }
      const map = String(Camera?.currentMap || '').replace(/\.(rsw|gat)$/i, '').toLowerCase();
      return {
        id: pc.GID,
        hp: pc.life?.hp | 0,
        maxHp: pc.life?.hp_max | 0,
        sp: pc.life?.sp | 0,
        maxSp: pc.life?.sp_max | 0,
        action: pc.action,
        isDead: pc.action === pc.ACTION.DIE || (pc.life?.hp | 0) <= 0,
        isSitting: pc.action === pc.ACTION.SIT,
        isCasting: Boolean(pc.cast?.display),
        map,
        pos: [pc.position?.[0] | 0, pc.position?.[1] | 0],
        input: inputState ? inputState() : { canMove: false },
        nearbyMobCount,
        nearbyItemCount,
        target: focus ? {
          id: focus.GID,
          name: String(focus.display?.name || ''),
          hp: focus.life?.hp | 0,
          maxHp: focus.life?.hp_max | 0,
          dist: dist2d(pc.position, focus.position),
          isMob: focus.objecttype === mobType,
          isLivingMob: focusLivingMob,
        } : null,
      };
    },
    slots(maxCount = 18) {
      const sc = getShortCut();
      const list = sc?.getList?.() || [];
      const out = [];
      const total = Math.min(Math.max(1, maxCount | 0), 36);
      for (let i = 0; i < total; i++) {
        const entry = list[i];
        const row = Math.floor(i / 9) + 1;
        const col = (i % 9) + 1;
        const key = row === 1 ? `F${col}` : `第${row}排-${col}`;
        if (!entry || !entry.ID) {
          out.push({ index: i, key, empty: true, isSkill: false, id: 0, name: '', level: 0 });
          continue;
        }
        let name = '';
        if (entry.isSkill) {
          name = String(DB?.getSkillName?.(entry.ID) || `技能#${entry.ID}`);
        } else {
          const item = DB?.getItemInfo?.(entry.ID);
          name = String(item?.identifiedDisplayName || `物品#${entry.ID}`);
        }
        out.push({
          index: i,
          key,
          empty: false,
          isSkill: Boolean(entry.isSkill),
          id: entry.ID | 0,
          name,
          level: entry.count | 0,
        });
      }
      return out;
    },
    focusNearestMob(excludeIds = [], maxDist = 18, stopRange = 0) {
      const pc = Session?.Entity;
      if (!pc || pc.action === pc.ACTION.DIE) return null;
      const blocked = new Set(Array.isArray(excludeIds) ? excludeIds : []);
      const mobs = EntityManager?.getEntitiesSortedByDistance?.(pc, pc.constructor.TYPE_MOB) || [];
      const range = stopRange > 0 ? Math.max(1, stopRange | 0) : Math.max(1, (pc.attack_range || 1) + 1);
      const path = [];
      for (const mob of mobs) {
        if (!isLivingMob(mob, pc) || blocked.has(mob.GID)) continue;
        const d = dist2d(pc.position, mob.position);
        if (d > maxDist) break;
        path.length = 0;
        const steps = PathFinding?.search?.(
          pc.position[0] | 0, pc.position[1] | 0,
          mob.position[0] | 0, mob.position[1] | 0,
          range, path
        );
        if (!steps) continue;
        EntityManager.setFocusEntity(mob);
        return { id: mob.GID, dist: d, x: mob.position[0] | 0, y: mob.position[1] | 0 };
      }
      return null;
    },
    attackMob(id) {
      const pc = Session?.Entity;
      if (!pc || !inputState?.().canMove) return false;
      const mob = EntityManager?.get?.(id);
      if (!isLivingMob(mob, pc)) return false;
      const path = [];
      const steps = PathFinding?.search?.(
        pc.position[0] | 0, pc.position[1] | 0,
        mob.position[0] | 0, mob.position[1] | 0,
        Math.max(1, (pc.attack_range || 1) + 1), path
      );
      if (!steps) return false;
      ExtensionRuntime?.movement?.clear?.('attack');
      EntityManager.setFocusEntity(mob);
      const act = PacketVerManager.value >= 20180307 ? new PACKET.CZ.REQUEST_ACT2 : new PACKET.CZ.REQUEST_ACT;
      act.action = 7;
      act.targetGID = mob.GID;
      if (steps < 2) {
        Network.sendPacket(act);
        return true;
      }
      Session.moveAction = act;
      const move = PacketVerManager.value >= 20180307 ? new PACKET.CZ.REQUEST_MOVE2 : new PACKET.CZ.REQUEST_MOVE;
      move.dest[0] = path[(steps - 1) * 2 + 0];
      move.dest[1] = path[(steps - 1) * 2 + 1];
      Network.sendPacket(move);
      return true;
    },
    castShortcut(index, mode = 'self', targetId = 0) {
      const pc = Session?.Entity;
      const sc = getShortCut();
      if (!pc || !sc || !Number.isInteger(index) || index < 0 || index >= 36) return 'invalid';
      if (pc.action === pc.ACTION.DIE) return 'dead';
      sc.onShortCut({ cmd: `EXECUTE${index}` });
      const flag = SkillTargetSelection?.getFlag?.() || 0;
      const sk = SkillTargetSelection?.getSkill?.() || null;
      if (!flag || !sk) return 'cast';
      const lv = sk.useLevel ? sk.useLevel : sk.level;
      if (mode === 'self') {
        if ((flag & 16) || (flag & 4)) {
          SkillTargetSelection.onUseSkillToId(sk.SKID, lv, pc.GID);
          SkillTargetSelection.remove();
          return 'cast-self';
        }
        if (flag & 2) {
          SkillTargetSelection.onUseSkillToPos(sk.SKID, lv, Math.round(pc.position[0]), Math.round(pc.position[1]));
          SkillTargetSelection.remove();
          return 'cast-self-pos';
        }
        SkillTargetSelection.remove();
        return 'mismatch';
      }
      if (mode === 'enemy') {
        const mob = (targetId && EntityManager?.get?.(targetId)) || EntityManager?.getFocusEntity?.();
        if (!isLivingMob(mob, pc)) {
          SkillTargetSelection.remove();
          return 'no-target';
        }
        if (flag & 2) {
          SkillTargetSelection.onUseSkillToPos(sk.SKID, lv, Math.round(mob.position[0]), Math.round(mob.position[1]));
          SkillTargetSelection.remove();
          return 'cast-ground';
        }
        if (flag & 1) {
          SkillTargetSelection.onUseSkillToId(sk.SKID, lv, mob.GID);
          SkillTargetSelection.remove();
          return 'cast-enemy';
        }
        if (flag & 16) {
          SkillTargetSelection.onUseSkillToId(sk.SKID, lv, pc.GID);
          SkillTargetSelection.remove();
          return 'cast-self';
        }
        SkillTargetSelection.remove();
        return 'mismatch';
      }
      SkillTargetSelection.remove();
      return 'cancelled';
    },
    setSit(wantSit) {
      const pc = Session?.Entity;
      if (!pc || pc.action === pc.ACTION.DIE) return false;
      const sitting = pc.action === pc.ACTION.SIT;
      if (Boolean(wantSit) === sitting) return false;
      const act = PacketVerManager.value >= 20180307 ? new PACKET.CZ.REQUEST_ACT2 : new PACKET.CZ.REQUEST_ACT;
      act.action = wantSit ? 2 : 3;
      Network.sendPacket(act);
      return true;
    },
    pickupNearestItem(excludeIds = [], maxDist = 10) {
      const pc = Session?.Entity;
      if (!pc || !inputState?.().canMove || pc.action === pc.ACTION.DIE) return null;
      const blocked = new Set(Array.isArray(excludeIds) ? excludeIds : []);
      const items = EntityManager?.getEntitiesSortedByDistance?.(pc, pc.constructor.TYPE_ITEM) || [];
      for (const it of items) {
        if (!it || it.remove_tick !== 0 || blocked.has(it.GID)) continue;
        const d = dist2d(pc.position, it.position);
        if (d > maxDist) break;
        const pkt = PacketVerManager.value >= 20180307 ? new PACKET.CZ.ITEM_PICKUP2 : new PACKET.CZ.ITEM_PICKUP;
        pkt.ITAID = it.GID;
        if (typeof pc.lookTo === 'function') pc.lookTo(it.position[0], it.position[1]);
        ExtensionRuntime?.movement?.clear?.('attack');
        if (d > 2) {
          Session.moveAction = pkt;
          const move = PacketVerManager.value >= 20180307 ? new PACKET.CZ.REQUEST_MOVE2 : new PACKET.CZ.REQUEST_MOVE;
          move.dest[0] = Math.round(it.position[0]);
          move.dest[1] = Math.round(it.position[1]);
          Network.sendPacket(move);
        } else {
          Network.sendPacket(pkt);
        }
        return { id: it.GID, dist: d };
      }
      return null;
    },
  });
}

// Safe read/navigation bridge for the optional ro-quest-helper mod. Dormant unless enabled.
function roQuestCreateBridge(deps) {
  const { Session, UIManager, MapRenderer, Camera, getQuestList } = deps;
  const normMap = (m) => String(m || '').replace(/\.(rsw|gat)$/i, '').toLowerCase();
  const safeGetComp = (name) => {
    try { return UIManager?.getComponent?.(name) || null; } catch { return null; }
  };
  let cachedAvail = null;

  return Object.freeze({
    currentMap() {
      return normMap(Camera?.currentMap || MapRenderer?.currentMap || '');
    },
    playerLevel() {
      return Number(Session?.Entity?.clevel || 1);
    },
    availableQuests() {
      if (cachedAvail) return cachedAvail;
      const list = roZH.questGuide?.av || [];
      cachedAvail = list.map(([id, npcName, map, x, y, minLv, maxLv, cat]) => {
        const zh = roZH.quests?.[String(id)];
        return {
          id,
          title: (zh && zh[0]) || `任务 #${id}`,
          summary: (zh && zh[1]) || '',
          npc: {
            name: npcName || '任务NPC',
            map,
            mapName: roZH.maps?.[map] || map,
            x,
            y,
          },
          minLv: Number(minLv || 1),
          maxLv: Number(maxLv || 0),
          cat: Number(cat || 4),
        };
      });
      return cachedAvail;
    },
    inventoryCounts() {
      const inv = safeGetComp('Inventory');
      const list = inv?.list || [];
      const counts = {};
      for (const item of list) {
        if (!item || !item.ITID || item.WearState) continue;
        const id = String(item.ITID);
        counts[id] = (counts[id] || 0) + (item.count || 1);
      }
      return counts;
    },
    activeQuests() {
      const raw = typeof getQuestList === 'function' ? getQuestList() : null;
      if (!raw || typeof raw !== 'object') return [];
      const guides = roZH.questGuide?.q || {};
      const out = [];
      for (const key of Object.keys(raw)) {
        const q = raw[key];
        if (!q || !q.questID) continue;
        const qid = Number(q.questID);
        const guide = guides[String(qid)] || null;
        const hunts = [];
        if (q.hunt_list && typeof q.hunt_list === 'object') {
          for (const hk of Object.keys(q.hunt_list)) {
            const h = q.hunt_list[hk];
            if (!h) continue;
            const mobId = Number(h.mobGID || 0);
            const mobZh = (mobId && roZH.monsters?.[String(mobId)]) || h.mobName || `魔物#${mobId || hk}`;
            hunts.push({
              mobId,
              name: mobZh,
              count: Number(h.huntCount || 0),
              max: Number(h.maxCount || 0),
            });
          }
        }
        const guideNpc = Array.isArray(guide?.n) && guide.n.length >= 4
          ? {
              name: guide.n[0] || '任务NPC',
              map: guide.n[1],
              mapName: roZH.maps?.[guide.n[1]] || guide.n[1],
              x: Number(guide.n[2] || 0),
              y: Number(guide.n[3] || 0),
            }
          : (q.npc_navi ? {
              name: '任务目标',
              map: normMap(q.npc_navi),
              mapName: roZH.maps?.[normMap(q.npc_navi)] || normMap(q.npc_navi),
              x: Number(q.npc_pos_x || 0),
              y: Number(q.npc_pos_y || 0),
            } : null);
        const guideHunts = Array.isArray(guide?.h)
          ? guide.h.map(([mobId, mobLv, count, spMap]) => ({
              mobId,
              mobLv: Number(mobLv || 0),
              name: roZH.monsters?.[String(mobId)] || `魔物#${mobId}`,
              count,
              map: spMap || '',
              mapName: spMap ? (roZH.maps?.[spMap] || spMap) : '',
            }))
          : [];
        const itemSources = roZH.questGuide?.is || {};
        const guideItems = Array.isArray(guide?.i)
          ? guide.i.map(([itemId, count]) => {
              const rawSrc = itemSources[String(itemId)] || null;
              let source = null;
              if (rawSrc) {
                source = {};
                if (rawSrc.d) {
                  const [mid, mlv, rate, mp] = rawSrc.d;
                  source.drop = {
                    mobId: mid,
                    mobName: roZH.monsters?.[String(mid)] || `魔物#${mid}`,
                    mobLv: Number(mlv || 0),
                    rate,
                    map: mp,
                    mapName: roZH.maps?.[mp] || mp,
                  };
                }
                if (rawSrc.s) {
                  const [mp, x, y] = rawSrc.s;
                  source.shop = { map: mp, mapName: roZH.maps?.[mp] || mp, x, y };
                }
                if (rawSrc.g) {
                  const [nm, mp, x, y] = rawSrc.g;
                  source.gather = { name: nm || '采集点', map: mp, mapName: roZH.maps?.[mp] || mp, x, y };
                }
              }
              return {
                id: itemId,
                name: roZH.items?.[String(itemId)] || `道具#${itemId}`,
                count,
                source,
              };
            })
          : [];
        const boundItems = Array.isArray(guide?.b) ? guide.b.slice() : [];
        const zhEntry = roZH.quests?.[String(qid)];
        out.push({
          id: qid,
          active: Number(q.active ?? 1),
          title: (zhEntry && zhEntry[0]) || q.title || `任务 #${qid}`,
          summary: (zhEntry && zhEntry[1]) || q.summary || '',
          description: (zhEntry && zhEntry[2]) || (Array.isArray(q.description) ? q.description.join('\n') : String(q.description || '')),
          hunts,
          guideHunts,
          guideItems,
          boundItems,
          npc: guideNpc,
          chain: Boolean(guide?.c),
          endTime: Number(q.end_time || 0),
        });
      }
      return out;
    },
    questOnlyItems() {
      const qi = roZH.questGuide?.qi || {};
      const out = {};
      for (const [id, qids] of Object.entries(qi)) {
        out[id] = {
          id: Number(id),
          name: roZH.items?.[id] || `道具#${id}`,
          quests: Array.isArray(qids) ? qids : [],
          questTitles: (Array.isArray(qids) ? qids : []).map((q) => roZH.quests?.[String(q)]?.[0] || `任务 #${q}`),
        };
      }
      return out;
    },
    navigateTo(map, x, y, label) {
      const pc = Session?.Entity;
      const nav = safeGetComp('Navigation');
      const startMap = MapRenderer?.currentMap || Camera?.currentMap;
      if (!pc || !nav || !startMap || !map) return false;
      if (!nav.__active && typeof nav.append === 'function') {
        nav.append();
      }
      if (typeof nav.show === 'function') {
        nav.show();
      }
      const endMap = normMap(map);
      const ex = Number(x) | 0;
      const ey = Number(y) | 0;
      const disp = label || `${roZH.maps?.[endMap] || endMap} (${ex}, ${ey})`;
      if (typeof nav.setNaviInfo === 'function') {
        nav.uid = `${endMap},${ex},${ey}`;
        nav.setNaviInfo(`${endMap},${ex},${ey}`, disp);
        return true;
      }
      nav.navigateTo({
        startMap,
        startX: pc.position?.[0] | 0,
        startY: pc.position?.[1] | 0,
        endMap,
        endX: ex,
        endY: ey,
        displayName: disp,
      });
      return true;
    },
  });
}
