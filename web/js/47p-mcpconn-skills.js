// «Session tools» Skills chip (R2): a card shelf instead of the orbit, called by 47m mcpcKindStage with ctx = {now, nc, plat}.
// ⚠Rule 1: name, scope, plugin name and counts only — never the skill file text. Click = 47k [data-mcpcn] handler (side card, «Task»).
// Order: used by calls desc (ties by name), then unused, then not recorded; counts:false keeps the server order (no used/unused meaning).
function mcpcSkillOrder(items, nc){
  const list = (Array.isArray(items) ? items : []).filter(x => x && typeof x.name === 'string' && x.name);
  if(nc) return list;
  const used = list.filter(x => +x.n > 0).sort((a, z) => (+z.n - +a.n) || (a.name < z.name ? -1 : a.name > z.name ? 1 : 0));
  return used.concat(list.filter(x => x.n != null && !(+x.n > 0)), list.filter(x => x.n == null));
}
// ⚠s1 owns mcpcIcon (47n); a missing helper draws no icon instead of throwing the whole view away.
function mcpcSkillIco(name, cls){ return typeof mcpcIcon === 'function' ? mcpcIcon(name, cls) : ''; }
function mcpcSkillScopeIco(sc){ return sc === 'project' ? 'folder' : sc === 'user' ? 'user' : sc === 'plugin' ? 'puzzle' : sc === 'seen' ? 'eye' : ''; }
// One card; mx = the most calls of any card (bar = n / mx). ⚠Unknown (n missing or counts:false) has no bar and is never dimmed.
function mcpcSkillCard(k, it, mx, ctx){
  const st = mcpcKindSt(it), sel = MCPC.sel === it.name, dim = mcpcKindDim(it, ctx.nc), use = mcpcKindUse(k, it, ctx.now);
  const cmd = it.kind === 'cmd', plug = it.plug ? String(it.plug) : '';
  const scope = mcpcScopeLbl(it.scope) + (plug ? ' · ' + plug : '');
  const bar = st === 'st-unknown' ? '' : '<span class=mcpcskr aria-hidden=true><i style="width:' + (st === 'st-used' ? Math.max(4, +it.n / mx * 100) : 0).toFixed(1) + '%"></i></span>';
  // R1: Live mark at the top-right (third grid column only on .live, 41e); ⚠not in the usage row, where it would cut the count to «…».
  const live = typeof mcpcKindLive === 'function' && mcpcKindLive(it, ctx);
  return '<button type=button class="mcpcskc ' + st + (live ? ' live' : '') + (sel ? ' sel' : '') + (dim ? ' dim' : '') + '" data-mcpcn="' + esc(it.name) + '" aria-pressed="' + sel + '"'
    + ' title="' + esc(mcpcKindName(k, it) + ' — ' + (cmd ? T('Slash command') : T('Skill', 'skill')) + ' · ' + scope + ' · ' + use) + '">'
    + '<span class=mcpcski>' + mcpcSkillIco(cmd ? 'prompt' : 'spark') + '</span>'
    + '<span class=mcpcskb><b class=mcpcskn>' + esc(mcpcKindText(k, it)) + '</b>'
    + '<span class=mcpcskt>' + mcpcSkillIco(mcpcSkillScopeIco(it.scope)) + '<span>' + esc(scope) + '</span></span></span>'
    + (live ? mcpcKindLiveMark(T('Live — used in the last 15 min', 'skill'), T('Live', 'skill')) : '')
    + '<span class=mcpcsku>' + bar + '<span class=mcpcskv>' + esc(use) + '</span></span></button>';
}
function mcpcSkillSec(k, title, rows, mx, ctx, cls){
  if(!rows.length) return '';
  return '<div class="mcpcskh ' + cls + '"><span>' + esc(title) + '</span><b>' + String(rows.length) + '</b></div>'
    + '<div class=mcpcskg>' + rows.map(it => mcpcSkillCard(k, it, mx, ctx)).join('') + '</div>';
}
// Unused fold: a page-lifetime flag (survives poll repaints and session switches; not stored), folded by default because dozens of
// unused cards buried the used ones. ⚠Forced open while it would hide what the person asked for (Unused filter, a selected unused
// item) or leave the view empty (nothing used) — the toggle is disabled then, so it never looks pressed with no effect.
let MCPC_SKILL_OPEN = false;
function mcpcSkillChip(k, it, ctx){
  const sel = MCPC.sel === it.name, dim = mcpcKindDim(it, ctx.nc), cmd = it.kind === 'cmd', plug = it.plug ? String(it.plug) : '';
  return '<button type=button class="mcpcskp ' + mcpcKindSt(it) + (sel ? ' sel' : '') + (dim ? ' dim' : '') + '" data-mcpcn="' + esc(it.name) + '" aria-pressed="' + sel + '"'
    + ' title="' + esc(mcpcKindName(k, it) + ' — ' + (cmd ? T('Slash command') : T('Skill', 'skill')) + ' · ' + mcpcScopeLbl(it.scope) + (plug ? ' · ' + plug : '')
    + ' · ' + mcpcKindUse(k, it, ctx.now)) + '">' + mcpcSkillIco(cmd ? 'prompt' : 'spark') + '<span>' + esc(mcpcKindText(k, it)) + '</span></button>';
}
function mcpcSkillFold(k, rows, used, ctx){
  if(!rows.length) return '';
  const force = !used || MCPC.filt === 'unused' || rows.some(x => x.name === MCPC.sel), open = force || MCPC_SKILL_OPEN;
  return '<button type=button class="mcpcskh mcpcskf st-unused" data-skfold aria-expanded="' + open + '"' + (force ? ' disabled' : '') + '>'
    + '<i class=mcpcskx aria-hidden=true></i><span>' + esc(T('Not used by this session')) + '</span><b>' + String(rows.length) + '</b></button>'
    + (open ? '<div class=mcpcskw>' + rows.map(it => mcpcSkillChip(k, it, ctx)).join('') + '</div>' : '');
}
function mcpcSkillShelf(k, items, ctx){
  const c = ctx || {}, cx = {now: +c.now || 0, nc: !!c.nc, plat: c.plat}, list = mcpcSkillOrder(items, cx.nc);
  const head = '<div class="mcpcv k-' + esc(k) + ' mcpcsk" role=group aria-label="' + esc(mcpcKindLbl(k)) + '">';
  if(cx.nc) return head + mcpcSkillSec(k, T('Calls are not recorded by this CLI', 'skill'), list, 1, cx, 'st-unknown') + '</div>';
  const used = list.filter(x => +x.n > 0), mx = Math.max(1, ...used.map(x => +x.n));
  return head + mcpcSkillSec(k, T('Used by this session'), used, mx, cx, 'st-used')
    + mcpcSkillFold(k, list.filter(x => x.n != null && !(+x.n > 0)), used.length, cx)
    + mcpcSkillSec(k, T('not recorded'), list.filter(x => x.n == null), mx, cx, 'st-unknown') + '</div>';
}
// Own listener: 47k's handler only knows [data-mcpcn]; this button carries none, so the two never both act on one click.
// ⚠data-skfold, not data-mcpc*: the node test harness matches selectors by substring, and «data-mcpcs» is the session pick.
document.addEventListener('click', e => {
  const b = e.target && e.target.closest && e.target.closest('.mcpc [data-skfold]');
  if(!b || b.disabled) return;
  MCPC_SKILL_OPEN = !MCPC_SKILL_OPEN;
  if(typeof mcpcRepaint === 'function') mcpcRepaint();
  if(typeof kbHold === 'function') kbHold('.mcpc [data-skfold]');
});
