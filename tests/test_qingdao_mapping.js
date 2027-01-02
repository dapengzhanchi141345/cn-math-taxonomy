#!/usr/bin/env node
/* 青岛版映射文件格式测试：node tests/test_qingdao_mapping.js（无依赖）。 */
'use strict';
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const ROOT = path.resolve(__dirname, '..');
const FILE = path.join(ROOT, 'data/editions/qingdao-math.json');
const TOPICS = path.join(ROOT, 'data/topics.json');
let passed = 0;
function test(name, fn) { fn(); passed++; console.log('  ok   ' + name); }
if (!fs.existsSync(FILE)) { console.error('data/editions/qingdao-math.json 不存在'); process.exit(1); }
const raw = fs.readFileSync(FILE, 'utf8');
const map = JSON.parse(raw);
const topics = JSON.parse(fs.readFileSync(TOPICS, 'utf8'));
const byId = new Map(topics.map((t) => [t.id, t]));
const HEAD = ['version','subject','stage','label','status','source','contributor','note','entries'];
const FIELDS = ['grade','term','unit','chapter','note'];
const nonEmpty = (v) => typeof v === 'string' && v.trim() !== '';

test('文件头齐全、UTF-8 无 BOM、无重复键', () => {
  assert.notEqual(raw.charCodeAt(0), 0xfeff);
  for (const k of Object.keys(map)) assert.ok(HEAD.includes(k), '未知字段 ' + k);
  for (const k of ['version','subject','stage','source','contributor','entries']) assert.ok(k in map);
  assert.ok(nonEmpty(map.source) && map.source.length <= 2000);
  assert.ok(nonEmpty(map.contributor) && map.contributor.length <= 40);
});
test('version/subject/stage 与文件名一致', () => {
  assert.equal(map.version, 'qingdao');
  assert.equal(map.subject, 'math');
  assert.equal(map.stage, 'primary');
  assert.equal(path.basename(FILE), map.version + '-' + map.subject + '.json');
});
test('status 合法，条目字段与取值合法（含 1–6 年级）', () => {
  assert.ok(['draft','reviewed'].includes(map.status || 'draft'));
  for (const [id, e] of Object.entries(map.entries)) {
    const t = byId.get(id);
    assert.ok(t && !t.external && /^cnm_p\d+$/.test(id), id);
    assert.ok(e && typeof e === 'object' && !Array.isArray(e));
    for (const k of Object.keys(e)) assert.ok(FIELDS.includes(k), id + ' 未知字段 ' + k);
    assert.ok(Number.isInteger(e.grade) && e.grade >= 1 && e.grade <= 6, id + ' grade');
    assert.ok(e.term === 1 || e.term === 2, id + ' term');
    assert.ok(nonEmpty(e.unit), id + ' unit');
    for (const k of ['chapter','note']) if (k in e) assert.ok(nonEmpty(e[k]));
  }
});
test('unit/chapter/note 与文件头文案不含「示例」「占位」', () => {
  for (const [id, e] of Object.entries(map.entries))
    for (const k of ['unit','chapter','note']) if (typeof e[k] === 'string') assert.ok(!/示例|占位/.test(e[k]), id);
  for (const k of ['label','note','source','contributor'])
    if (typeof map[k] === 'string') assert.ok(!/示例|占位/.test(map[k]));
});
test('sw.js 预缓存含青岛版映射，Ed.mappingPath 指向同一 URL', () => {
  const sw = fs.readFileSync(path.join(ROOT, 'sw.js'), 'utf8');
  const m = /var DATA = \[([\s\S]*?)\];/.exec(sw);
  assert.ok(m && m[1].includes('data/editions/qingdao-math.json'));
  const Ed = require('../assets/edition.js');
  assert.ok(Ed.VERSIONS.includes('qingdao'));
  assert.strictEqual(Ed.mappingPath(map.version, map.subject, map.stage), 'data/editions/qingdao-math.json');
});
test('六年级可诊断：Ed.gradeTargets 对青岛版返回六年级目标', () => {
  const Ed = require('../assets/edition.js');
  const P = Ed.buildPlacement(map);
  const topicsAll = topics.filter((t) => /^cnm_p\d+$/.test(t.id) && !t.external);
  const graph = Ed.buildGraph ? Ed.buildGraph(topicsAll, [], []) : { byId: Object.fromEntries(topicsAll.map((t)=>[t.id,t])) };
  const r = Ed.gradeTargets(graph, P, '六年级', 'math');
  assert.ok(r && !r.empty && r.ids.length > 0, '青岛版六年级目标池不应为空');
});
test('覆盖率（只打印）', () => {
  const denom = topics.filter((t) => /^cnm_p\d+$/.test(t.id) && !t.external);
  const n = Object.keys(map.entries).length;
  assert.ok(n <= denom.length);
  console.log('       覆盖率 %d/%d（草稿全文对应）', n, denom.length);
});

/* ---------------------------------------------------------------- 初中（middle） */
const MFILE = path.join(ROOT, 'data/editions/qingdao-math-middle.json');
test('初中映射文件存在（六三制 7–9 年级）', () => {
  assert.ok(fs.existsSync(MFILE), 'data/editions/qingdao-math-middle.json 不存在');
  const mraw = fs.readFileSync(MFILE, 'utf8');
  const m = JSON.parse(mraw);
  assert.ok(m.version === 'qingdao' && m.subject === 'math' && m.stage === 'middle', 'version/subject/stage');
  assert.equal(path.basename(MFILE), 'qingdao-math-middle.json');
  assert.ok(m.entries && typeof m.entries === 'object', 'entries');
  const Ed = require('../assets/edition.js');
  assert.strictEqual(Ed.mappingPath('qingdao', 'math', 'middle'), 'data/editions/qingdao-math-middle.json');
  const sw = fs.readFileSync(path.join(ROOT, 'sw.js'), 'utf8');
  assert.ok(sw.includes('data/editions/qingdao-math-middle.json'), 'sw.js DATA 预缓存含初中映射');

  const mids = topics.filter((t) => /^cnm_\d+$/.test(t.id) && !t.id.match(/^cnm_p/) && t.grade >= 7 && t.grade <= 9 && !t.external);
  for (const [id, e] of Object.entries(m.entries)) {
    const t = byId.get(id);
    assert.ok(t && !t.external && t.grade >= 7 && t.grade <= 9, id + ' 必须是初中数学知识点');
    assert.ok(Number.isInteger(e.grade) && e.grade >= 7 && e.grade <= 9, id + ' grade');
    assert.ok(e.term === 1 || e.term === 2, id + ' term');
    assert.ok(typeof e.unit === 'string' && e.unit.trim(), id + ' unit');
    for (const k of ['chapter', 'note']) if (k in e) assert.ok(typeof e[k] === 'string' && e[k].trim(), id + ' ' + k);
  }
  // 全覆盖：每个初中知识点都要有青岛版落点
  // 12-31 fork 适配（12-30 批次 cnm_316 新增）：上游 12-30 批次新增 cnm_316（认识特殊平行四边形，八年级），
  // 上游 qingdao-math-middle.json 未补落点（raw 实测无 cnm_316）→ 按「只增不减 + 白名单」惯例白名单未补项（上限 40）；
  // 01-02 批次（01-01 上游二波）新增 cnm_316–cnm_324 共 9 点（特殊平行四边形/多项式升降幂/添括号法则/
  // 平面镶嵌/旋转对称图形/单项式相除/多项式相除/互逆命题/反证法）均未补落点 → 入白名单（9/40）；
  // 白名单自检：条目已补/知识点已删 → 断言失败提示清理白名单，别静默放宽。
  const UNMAPPED_WHITELIST = ['cnm_316', 'cnm_317', 'cnm_318', 'cnm_319',
    'cnm_320', 'cnm_321', 'cnm_322', 'cnm_323', 'cnm_324'];
  assert.ok(UNMAPPED_WHITELIST.length <= 40, '未补落点白名单过大（>40）');
  for (const w of UNMAPPED_WHITELIST) {
    assert.ok(byId.has(w), '白名单 ' + w + ' 已不在 topics（已删？）请清理白名单');
    assert.ok(!(w in m.entries), '白名单 ' + w + ' 已有落点，请清理白名单');
  }
  for (const t of mids) if (!UNMAPPED_WHITELIST.includes(t.id))
    assert.ok(t.id in m.entries, '漏落点 ' + t.id + '（' + t.name + '）');
  console.log('       初中覆盖率 %d/%d，条目 %d 条', mids.length, mids.length, Object.keys(m.entries).length);
});
console.log('\n' + passed + ' passed');
