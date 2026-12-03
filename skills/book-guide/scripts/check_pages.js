#!/usr/bin/env node
/*
 * 浏览器验收：逐屏截图并测量，场景和命令终端走遍全部状态。
 *
 *   node scripts/check_pages.js <guide.json> <渲染输出目录> [--shots 目录] [--only 页#屏,页#屏] [--no-walk] [--book]
 *
 * 每屏量五样：内容是否高出或宽出一屏、图里可见文字是否互相压住、文字是否越出画布、HTML 元素是否越出外框、HTML 文字是否被截断。
 * 量不出的问题仍有（颜色、字被同色块盖住、排得难读），截图要逐张看。
 * 场景（scene）和命令终端（terminal）逐个状态操作后再量一遍：步进走到最后一步（含提问与揭晓），操作逐段跑剧本，输入逐个点预设与选项，
 * 切换走每个状态，滑块走每个分段，检视、涟漪点每个元素，先猜后看选一次，命令拆解点每一段。
 * --book 时再在导出的文字里搜章节说法（第 N 章、本章、本节、下一节、下一章、小节、本书、第 N 部分）和露出参考书的说法（书中、书里、书写作时、书的作者）。
 * 截图和全部屏的文字导出（text.txt）写到 --shots 目录，默认 /tmp/book-guide-check。
 *
 * 依赖 Playwright：先 `npm i playwright`（或设 PLAYWRIGHT_MODULE 指向已安装的模块目录）；
 * 浏览器可用 CHROMIUM_PATH 指定。脚本自己起一个本地静态服务，不依赖预览端口。
 * 有问题时退出码为 1。
 */
const fs = require('fs');
const path = require('path');
const http = require('http');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const args = process.argv.slice(2);
const flag = name => { const i = args.indexOf(name); return i >= 0 ? (args.splice(i, 1), true) : false; };
const option = name => { const i = args.indexOf(name); if (i < 0) return null; const v = args[i + 1]; args.splice(i, 2); return v; };
const noWalk = flag('--no-walk'), bookFlag = flag('--book');
const shots = path.resolve(option('--shots') || '/tmp/book-guide-check');
const only = (option('--only') || '').split(',').filter(Boolean);
const theme = option('--theme') || 'dark';  // warm 时在暖纸主题下检查与截图
const [guidePath, outDir] = args.map(a => path.resolve(a));
if (!guidePath || !outDir) { console.error('用法：node check_pages.js <guide.json> <渲染输出目录> [--shots 目录] [--only 页#屏] [--no-walk] [--book] [--theme dark|warm]'); process.exit(2); }
const guide = JSON.parse(fs.readFileSync(guidePath, 'utf8'));
if (!fs.existsSync(path.join(outDir, 'index.html'))) { console.error(`${outDir} 里没有 index.html：先用 render.py --out 生成网页（--check、--outline 都不生成）`); process.exit(2); }
// platform 模式页面不露出参考了书，自动查；source 模式可用 --book 手动开
const book = bookFlag || guide.evidence_mode === 'platform';
fs.mkdirSync(shots, { recursive: true });

const TYPES = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg' };
const server = http.createServer((req, res) => {
  const file = path.join(outDir, decodeURIComponent(new URL(req.url, 'http://x').pathname));
  if (!file.startsWith(outDir) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] || 'application/octet-stream', 'Cache-Control': 'no-store' });
  fs.createReadStream(file).pipe(res);
});

// 在页面里执行：量当前屏
function measure(sid) {
  const scr = document.getElementById(sid) || document.querySelector('.screen:not([inert])') || document.body;
  const content = scr.querySelector('.screen-content') || scr;
  const visible = el => {
    const r = el.getBoundingClientRect();
    if (!(r.width > 0 && r.height > 0)) return false;
    for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
      const cs = getComputedStyle(e);
      if (parseFloat(cs.opacity) < 0.05 || cs.display === 'none' || cs.visibility === 'hidden') return false;
    }
    return true;
  };
  const issues = [];
  const over = content.scrollHeight - content.clientHeight;
  if (over > 2) issues.push(`内容高出一屏 ${over}px`);
  const wide = content.scrollWidth - content.clientWidth;
  if (wide > 2) issues.push(`内容宽出一屏 ${wide}px`);
  // HTML 元素越出带边框或底色的外框（如包含图的叶子挤出容器）
  const framed = el => { const cs = getComputedStyle(el); return parseFloat(cs.borderRightWidth) > 0 || parseFloat(cs.borderLeftWidth) > 0 || !/rgba\(0, 0, 0, 0\)|transparent/.test(cs.backgroundColor); };
  scr.querySelectorAll('*').forEach(el => {
    if (el.closest('svg') || !visible(el) || getComputedStyle(el).position === 'fixed') return;
    let box = el.parentElement;
    while (box && box !== content && !framed(box)) box = box.parentElement;
    if (!box || box === content) return;
    const r = el.getBoundingClientRect(), f = box.getBoundingClientRect();
    if (r.right > f.right + 2 || r.left < f.left - 2) issues.push(`越出外框 ${el.tagName.toLowerCase()}「${(el.textContent.trim() || el.className).slice(0, 24)}」`);
  });
  scr.querySelectorAll('svg').forEach(svg => {
    const ts = [...svg.querySelectorAll('text')].filter(visible).map(t => ({ t: t.textContent.trim(), r: t.getBoundingClientRect() })).filter(x => x.t);
    for (let i = 0; i < ts.length; i++) for (let j = i + 1; j < ts.length; j++) {
      const a = ts[i].r, b = ts[j].r;
      if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 2) issues.push(`文字重叠「${ts[i].t}」/「${ts[j].t}」`);
    }
    const s = svg.getBoundingClientRect();
    if (s.width > 0) ts.forEach(x => { if (x.r.left < s.left - 1 || x.r.right > s.right + 1 || x.r.top < s.top - 1 || x.r.bottom > s.bottom + 1) issues.push(`文字越出画布「${x.t}」`); });
  });
  scr.querySelectorAll('*').forEach(el => {
    if (el.closest('svg') || !visible(el) || !el.textContent.trim()) return;
    const cs = getComputedStyle(el);
    if ((cs.overflow === 'hidden' || cs.textOverflow === 'ellipsis') && (el.scrollWidth > el.clientWidth + 1 || el.scrollHeight > el.clientHeight + 2))
      issues.push(`文字被截断 ${el.tagName.toLowerCase()}「${el.textContent.trim().slice(0, 24)}」`);
  });
  return { issues: [...new Set(issues)], text: (scr.innerText || '').replace(/\n{2,}/g, '\n') };
}

(async () => {
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const base = `http://127.0.0.1:${server.address().port}`;
  const browser = await chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {});
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  if (theme === 'warm') await page.addInitScript(() => { try { localStorage.setItem('deck_theme', 'warm'); } catch {} });
  const errors = [];
  page.on('pageerror', e => errors.push(`${page.url()} ${e.message}`));
  page.on('console', m => { if (m.type() === 'error') errors.push(`${page.url()} ${m.text()}`); });
  page.on('response', r => { if (r.status() >= 400) errors.push(`${r.url().replace(/^https?:\/\/[^/]+/, '')} 返回 ${r.status()}`); });
  const problems = [], texts = [];
  let n = 0;

  // 读者点不到的控件也是问题：被别的图形盖住时记下来，不中断
  const press = async (locator, label) => {
    try { await locator.click({ timeout: 3000 }); return true; }
    catch { problems.push(`${label}：点不到（被别的元素盖住或不可见）`); console.log(`${label}\n  点不到`); return false; }
  };
  const check = async (label, sid) => {
    await page.waitForTimeout(450);
    const r = await page.evaluate(measure, sid);
    const file = `${String(n).padStart(3, '0')}-${label.replace(/[\/:*?"<>| ]+/g, '_')}.png`;
    await page.screenshot({ path: path.join(shots, file) });
    r.issues.forEach(i => problems.push(`${label}：${i}`));
    console.log(`${label}${r.issues.length ? '\n  ' + r.issues.join('\n  ') : ' ok'}`);
    return r;
  };

  for (const pg of guide.pages) {
    const sids = pg.kind === 'home' && !(pg.storylines || []).length ? ['home'] : (pg.storylines || []).flatMap(s => s.screens.map(x => ({ id: x.id, c: x.component || {} })));
    for (const item of sids) {
      const sid = item.id || item, c = item.c || {};
      if (only.length && !only.includes(`${pg.id}#${sid}`)) continue;
      n += 1;
      await page.goto(`${base}/${pg.id === guide.pages[0].id && pg.kind === 'home' ? 'index' : pg.id}.html#${sid}`);
      await page.evaluate(() => sessionStorage.clear()); await page.reload(); await page.waitForTimeout(900);
      const end = page.getByRole('button', { name: '结束讲解' });
      if (await end.count() && await end.first().isVisible()) { await end.first().click(); await page.waitForTimeout(250); }
      const label = `${pg.id}#${sid}`;
      const first = await check(label, sid);
      texts.push(`===== ${label}\n${first.text}`);
      if (!noWalk && c.type === 'code-compare') {
        const parts = page.locator(`[id="${sid}"] .cc-part`);
        for (let i = 0; i < await parts.count(); i++) { if (await press(parts.nth(i), `${label}-部分${i}`)) await check(`${label}-部分${i}`, sid); }
        continue;
      }
      if (noWalk || !['scene', 'terminal'].includes(c.type)) continue;
      const root = page.locator(`[id="${sid}"] ${c.type === 'scene' ? '.sc' : '.tm'}`).first();
      const m = c.machine;
      if (m === 'step') {
        for (let i = 1; i < 40; i++) {
          const next = root.locator('.sc-next');
          if (await next.isDisabled()) break;
          if (!await press(next, `${label}-第${i}次`)) break; await check(`${label}-第${i}次`, sid);
        }
      } else if (m === 'select') {
        const tabs = root.getByRole('radio');
        for (let i = 0; i < await tabs.count(); i++) { if (await press(tabs.nth(i), `${label}-状态${i}`)) await check(`${label}-状态${i}`, sid); }
      } else if (m === 'dial' && c.dial.values) {
        for (let i = 0; i < c.dial.values.length; i++) {
          await root.locator('input[type=range]').evaluate((el, v) => { el.value = v; el.dispatchEvent(new Event('input')); }, i);
          await check(`${label}-取值${c.dial.values[i]}`, sid);
        }
      } else if (m === 'operate') {
        // 每段剧本跑完量一遍（有延迟的动作等它落定），再点一个可点的元素看说明
        const plays = root.locator('[data-play]');
        for (let i = 0; i < await plays.count(); i++) {
          if (await press(plays.nth(i), `${label}-剧本${i}`)) { await page.waitForTimeout(1700); await check(`${label}-剧本${i}`, sid); }
        }
        const pick = root.locator('.sc-stage [data-x]');
        if (await pick.count() && await press(pick.first(), `${label}-点元素`)) await check(`${label}-点元素`, sid);
      } else if (m === 'input') {
        const presets = root.locator('[data-preset]'), choices = root.locator('[data-choice]');
        for (let i = 0; i < await presets.count(); i++) { if (await press(presets.nth(i), `${label}-预设${i}`)) await check(`${label}-预设${i}`, sid); }
        for (let i = 0; i < await choices.count(); i++) { if (await press(choices.nth(i), `${label}-选项${i}`)) await check(`${label}-选项${i}`, sid); }
        const pick = root.locator('.sc-stage [data-x]');
        if (await pick.count() && await press(pick.first(), `${label}-点元素`)) await check(`${label}-点元素`, sid);
      } else if (m === 'dial') {
        const values = [c.dial.min, ...c.bands.map(b => Math.min(b.upto, c.dial.max)), c.dial.max];
        for (const v of [...new Set(values)]) {
          await root.locator('input[type=range]').evaluate((el, v) => { el.value = v; el.dispatchEvent(new Event('input')); }, v);
          await check(`${label}-取值${v}`, sid);
        }
      } else if (m === 'inspect' || m === 'ripple') {
        const sel = c.type === 'terminal' ? '.tm-tok' : m === 'inspect' ? '[data-x]' : '[data-id]';
        const items = root.locator(sel);
        for (let i = 0; i < await items.count(); i++) { const item = items.nth(i), box = item.locator('rect');
          if (await press(await box.count() ? box.first() : item, `${label}-点${i}`)) { await page.mouse.move(2, 2); await check(`${label}-点${i}`, sid); } }
      } else if (m === 'bet') {
        if (await press(root.locator('.sc-options button').first(), `${label}-揭晓`)) await check(`${label}-揭晓`, sid);
      }
    }
  }

  fs.writeFileSync(path.join(shots, 'text.txt'), texts.join('\n\n'));
  if (book) {
    const pattern = /第\s*[0-9一二三四五六七八九十]+\s*章|本章|本节(?!点)|下一节|下一章|小节|本书|书的第|第[一二三四五六七八九十]+部分|(?<!证)书(?:中|里|写作|的作者|附带|上说)|这本书/g;
    texts.forEach(t => { const hits = t.match(pattern); if (hits) problems.push(`${t.split('\n')[0].slice(6)}：出现章节说法 ${[...new Set(hits)].join('、')}`); });
  }
  errors.forEach(e => problems.push(`页面错误 ${e}`));
  await browser.close(); server.close();
  console.log(`\n共 ${n} 屏；截图与文字导出在 ${shots}`);
  if (problems.length) { console.log(`问题 ${problems.length} 处：\n- ${problems.join('\n- ')}`); process.exit(1); }
  console.log('没有发现问题。');
})().catch(e => { console.error(e); server.close(); process.exit(2); });
