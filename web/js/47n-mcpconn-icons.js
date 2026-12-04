// «Session tools» icon set shared by the MCP orbit (47k), the kind chips and legend, and the per-kind views (47o hooks · 47p skills · 47q agents).
// 16x16 stroke paths drawn in currentColor, so each place tints an icon by state or kind colour (41c --nx-k-*).
// ⚠Constant markup only (it goes through innerHTML unescaped): no data, no external reference — the page must render offline.
const MCPC_ICONS = {
  plug: '<path d="M6 1.5v3M10 1.5v3M4 4.5h8v2.5a4 4 0 0 1-8 0zM8 11v3.5"/>',
  spark: '<path d="M8 1.5l1.5 5 5 1.5-5 1.5-1.5 5-1.5-5-5-1.5 5-1.5z"/>',
  slash: '<path d="M10.5 2l-5 12"/>',
  // Commands: a prompt glyph, because the name already starts with «/» (a slash glyph read as «/ /push»).
  prompt: '<path d="M2.5 4l4 4-4 4M8 12.5h5.5"/>',
  bot: '<rect x="2.5" y="5" width="11" height="8.5" rx="2"/><path d="M8 2v3M6 9.25h.01M10 9.25h.01"/>',
  bolt: '<path d="M9.5 1.5L3.5 9H8l-1.5 5.5L12.5 7H8z"/>',
  folder: '<path d="M1.5 4.5a1.5 1.5 0 0 1 1.5-1.5h3.25l1.5 1.5H13a1.5 1.5 0 0 1 1.5 1.5v6A1.5 1.5 0 0 1 13 13.5H3A1.5 1.5 0 0 1 1.5 12z"/>',
  user: '<circle cx="8" cy="5.5" r="2.75"/><path d="M2.75 14a5.25 5.25 0 0 1 10.5 0"/>',
  puzzle: '<path d="M2.5 5H6a1.5 1.5 0 1 1 3 0h3.5v3.25a1.5 1.5 0 1 1 0 3V14.5H9a1.5 1.5 0 1 0-3 0H2.5v-3.25a1.5 1.5 0 1 0 0-3z"/>',
  eye: '<path d="M1.5 8S4 3.5 8 3.5 14.5 8 14.5 8 12 12.5 8 12.5 1.5 8 1.5 8z"/><circle cx="8" cy="8" r="2"/>'
};
const MCPC_KIND_ICON = {mcp: 'plug', skill: 'spark', agent: 'bot', hook: 'bolt'};
// Unknown name = '' (never a broken <svg>); cls is a caller literal, escaped anyway.
function mcpcIcon(name, cls){
  const p = Object.prototype.hasOwnProperty.call(MCPC_ICONS, name) ? MCPC_ICONS[name] : '';
  if(!p) return '';
  return '<svg class="mcpci' + (cls ? ' ' + esc(cls) : '') + '" viewBox="0 0 16 16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.5"'
    + ' stroke-linecap="round" stroke-linejoin="round">' + p + '</svg>';
}
