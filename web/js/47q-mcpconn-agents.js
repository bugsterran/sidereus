// «Session tools» Agents view (R3): a roster grouped by scope (project · user · plugin · seen), used agents first in each
// group. 47m mcpcKindStage calls mcpcAgentRoster(k, items, ctx) when it is defined; ctx = {now, nc, plat}.
// ⚠Rule 1: name, scope, plugin name, count and time only — never the agent file text. «Task» stays in the 47m side card.
const MCPC_AGENT_SCOPES = ['project', 'user', 'plugin', 'seen'];
const MCPC_AGENT_SCOPE_ICON = {project: 'folder', user: 'user', plugin: 'puzzle', seen: 'eye'};
// mcpcIcon is 47n's; ⚠typeof guard so a missing icon module draws no icon instead of throwing on every poll.
function mcpcAgentIco(name){ return typeof mcpcIcon === 'function' ? mcpcIcon(name) : ''; }
// Used by n desc (ties by name, so a poll does not shuffle equal rows), then the rest in server order.
// counts:false = no count means anything, so the server order (scope, plugin, name) is kept as is.
function mcpcAgentOrder(items, nc){
  if(nc) return items.slice();
  const used = items.filter(x => +x.n > 0).sort((a, z) => (+z.n - +a.n) || (a.name < z.name ? -1 : a.name > z.name ? 1 : 0));
  return used.concat(items.filter(x => !(+x.n > 0)));
}
// Fixed scope order, empty groups skipped; ⚠an unknown scope (another CLI) gets its own trailing group, never dropped.
function mcpcAgentGroups(items){
  const by = new Map();
  MCPC_AGENT_SCOPES.forEach(s => by.set(s, []));
  items.forEach(it => {
    const s = String(it.scope || '');
    if(!by.has(s)) by.set(s, []);
    by.get(s).push(it);
  });
  return Array.from(by, ([scope, list]) => ({scope, list})).filter(g => g.list.length);
}
function mcpcAgentRow(it, ctx){
  const nc = !!ctx.nc, st = nc ? 'st-unknown' : mcpcKindSt(it), sel = MCPC.sel === it.name, dim = mcpcKindDim(it, nc);
  const use = nc ? T('not recorded') : mcpcKindUse('agent', it, ctx.now), plug = it.plug ? String(it.plug) : '';
  // ⚠unknown (counts:false or n missing) shows «—», never 0; a real 0 stays 0.
  // One line so a row stays <= 36px: used «N · ago», unused a bare «0» (the dimming says «not used»).
  const cnt = st === 'st-unknown' ? '—' : st === 'st-used' ? String(+it.n) + ' · ' + mcpcAgo(it.last, ctx.now) : '0';
  const title = mcpcKindName('agent', it) + ' — ' + mcpcScopeLbl(it.scope) + (plug ? ' · ' + plug : '') + ' · ' + use;
  // R2: Live mark before the count (own grid column on .live, 41f) so counts stay right-aligned and the row stays one line.
  const live = typeof mcpcKindLive === 'function' && mcpcKindLive(it, {now: ctx.now, nc});
  return '<button type="button" class="mcpcagr ' + st + (live ? ' live' : '') + (sel ? ' sel' : '') + (dim ? ' dim' : '') + '" data-mcpcn="' + esc(it.name)
    + '" aria-pressed="' + sel + '" title="' + esc(title) + '"><span class=mcpcagi>' + mcpcAgentIco('bot') + '</span>'
    + '<span class=mcpcagn><b>' + esc(mcpcKindText('agent', it)) + '</b>' + (plug ? '<span>' + esc(plug) + '</span>' : '') + '</span>'
    + (live ? mcpcKindLiveMark(T('Live — ran in the last 15 min', 'agent'), T('Live', 'agent')) : '')
    + '<span class=mcpcagc>' + esc(cnt) + '</span></button>';
}
function mcpcAgentGroup(g, ctx){
  const lbl = mcpcScopeLbl(g.scope), u = g.list.filter(x => +x.n > 0).length;
  const used = !ctx.nc && u ? '<em>' + esc(T('{n} used', 'agent').replace('{n}', String(u))) + '</em>' : '';
  return '<section class="mcpcag s-' + esc(g.scope || 'none') + '" role="group" aria-label="' + esc(lbl + ' · ' + g.list.length) + '">'
    + '<div class=mcpcagh>' + mcpcAgentIco(MCPC_AGENT_SCOPE_ICON[g.scope] || '') + '<span>' + esc(lbl) + '</span><b>' + String(g.list.length) + '</b>' + used + '</div>'
    + '<div class=mcpcagl>' + g.list.map(it => mcpcAgentRow(it, ctx)).join('') + '</div></section>';
}
function mcpcAgentRoster(k, items, ctx){
  const c = ctx && typeof ctx === 'object' ? ctx : {}, nc = !!c.nc;
  const list = (Array.isArray(items) ? items : []).filter(x => x && typeof x.name === 'string' && x.name);
  const gs = mcpcAgentGroups(mcpcAgentOrder(list, nc));
  return '<div class="mcpcv k-agent" role="group" aria-label="' + esc(mcpcKindLbl('agent')) + '">'
    + gs.map(g => mcpcAgentGroup(g, {now: +c.now || 0, nc})).join('') + '</div>';
}
