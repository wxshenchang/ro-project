// Injected in the pinned bundle. No DOM, remote services or player chat access.
function roLabel(text) {
  return Object.hasOwn(roZH.ui, text) ? roZH.ui[text] : text;
}
function roNPC(text) {
  if (typeof text !== 'string') return text;
  if (Object.hasOwn(roZH.npc, text)) return roZH.npc[text];
  const match = /^I am ([^<>\r\n]{1,24})!$/u.exec(text);
  if (match) return roZH.npc['I am {character_name}!'].replace('{character_name}', () => match[1]);
  return text;
}
