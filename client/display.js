// Injected in the pinned bundle. No DOM, remote services or player chat access.
function roLabel(text) {
  return Object.hasOwn(roZH.ui, text) ? roZH.ui[text] : text;
}
function roNPC(text, charName) {
  if (typeof text !== 'string') return text;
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
  return text;
}

// Keep the server's quest IDs, navigation targets, rewards and counters intact.
function roQuest(id, quest) {
  const entry = roZH.quests[id];
  if (!quest || !Array.isArray(entry)) return quest;
  const [Title, Summary, description] = entry;
  return {...quest, Title, Summary, Description: [description]};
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
