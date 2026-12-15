// Run with node tests/format_vnd.cjs. Evaluate the actual standalone UI helpers.
const assert = require('node:assert/strict');
const html = require('node:fs').readFileSync(__dirname + '/../frontend/app.html','utf8');
const helpers = html.slice(html.indexOf('const esc='),html.indexOf('function notice(')) +
  html.slice(html.indexOf('function card('),html.indexOf('function qualityTables(')) +
  html.slice(html.indexOf('function formatVnd('),html.indexOf('function gantt('));
const {formatVnd,table} = Function('const labels={};'+helpers+';return {formatVnd,table}')();
assert.equal(formatVnd('12345678901234567890.012300'), '12.345.678.901.234.567.890,0123');
assert.equal(formatVnd('-500.25'), '-500,25');
assert.equal(formatVnd('650000.0'), '650.000');
assert.equal(formatVnd('<b>'), '&lt;b&gt;');
assert.match(table('BOQ',[{allocated:'1234.0',amount:'10000'}]), /<td>1234.0<\/td><td class="vnd">10.000/);
assert.match(table('Đợt',[{allocated:'1234.0',adjustments:'0'}]), /<td class="vnd">1.234<\/td>/);
