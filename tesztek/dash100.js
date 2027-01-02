// 100 simulated users click through the TimeGlass Studio dashboard on different devices,
// against a fake GitHub API that is sometimes slow, conflicting or failing.
// usage: node dash100.js DOCS_DIR [n] [seed]
const { chromium, devices } = require('playwright');
const fs = require('fs'), path = require('path');
const DOCS = path.resolve(process.argv[2]); const N = +(process.argv[3] || 100); let seed = +(process.argv[4] || 7);
const rnd = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648 };
const pick = a => a[Math.floor(rnd() * a.length)];
const DEV = [devices['iPhone 13'], devices['iPhone SE'], devices['Pixel 7'], devices['Galaxy S9+'], devices['iPad Mini'],
  { viewport: { width: 1366, height: 800 } }, { viewport: { width: 1920, height: 1080 } }, { viewport: { width: 320, height: 640 }, isMobile: true, hasTouch: true }];
const ST = ['pending', 'pending', 'pending', 'ok_req', 'approved', 'posted', 'rejected', 'revise', 'rerender'];
const NASTY = ['The phone hourglass', 'Sunday at six ⏳😢', '<img src=x onerror="window.__xss=1">', 'A'.repeat(140), 'Árvíztűrő tükörfúrógép "idézet" & <b>bold</b>'];
const ALLOWED = { ok: ['pending', 'ok_req'], no: ['pending', 'rejected'], edit: ['pending', 'revise'], undo: [['approved', 'pending'], ['rejected', 'pending'], ['revise', 'pending']] };

function world() {
  const vids = []; const nv = Math.floor(rnd() * 14);
  for (let i = 0; i < nv; i++) {
    const st = pick(ST); const key = `2026-11-${String(10 + Math.floor(i / 3)).padStart(2, '0')}-${(i % 3) + 1}`;
    const v = { key, status: st, title: pick(NASTY), caption: rnd() < 0.1 ? '' : 'What if your phone showed the time it takes from you? <script>window.__xss=2</script>',
      hashtags: rnd() < 0.1 ? [] : ['whatif', '#family', 'time left'], version: 1 + Math.floor(rnd() * 3), video_url: 'http://site.test/v.mp4',
      updated: `2026-11-28T0${Math.floor(rnd() * 9)}:00:00`, duration: 34.2 };
    if (rnd() < 0.7) v.video_sha = 'abc' + i;
    if (st === 'approved' || st === 'posted') v.when = `2026-11-${20 + i}T08:00:00`;
    if (st === 'rerender' && rnd() < 0.6) { v.when = `2026-11-${20 + i}T08:00:00`; v.keep_slot = { status: 'approved', when: v.when } }   // re-made, keeps its slot
    if (st === 'posted') v.published = rnd() < 0.5 ? {} : { youtube: 'https://youtube.com/shorts/x', instagram: 'javascript:window.__xss=3' };
    if (st === 'revise') v.feedback = 'legyen <b>boldogabb</b>';
    if (rnd() < 0.15) v.errors = { youtube: { tries: 2, last: 'quota <i>exceeded</i>' } };
    if (rnd() < 0.1) v.note = 'Claude: a kért jelenetet nem tudom megrajzolni';
    if (rnd() < 0.05) { delete v.title; delete v.hashtags; delete v.version }
    vids.push(v);
  }
  const cfg = { app_name: rnd() < 0.9 ? 'TimeGlass Studio' : '<i>TimeGlass</i>', channel_name: 'Grandpa Knows', videos_per_day: 3, post_times: ['08:00', '13:00', '19:30'],
    auto_approve: false, voice: true, timezone: pick(['Europe/Budapest', 'America/New_York']), claude_runs: 'reggel 4 és délután 4 körül' };
  const files = { 'config.json': cfg };
  vids.forEach(v => files[`varolista/${v.key}.json`] = JSON.parse(JSON.stringify(v)));
  files['varolista/_index.json'] = rnd() < 0.08 ? null : { stock: Math.floor(rnd() * 25), checked: '2026-11-28T22:40:00', platforms: pick([[], ['youtube'], ['youtube', 'instagram', 'facebook'], ['youtube', 'facebook', 'tiktok']]), videos: vids };
  // the Elemzés tab with the real numbers (most users), or still without data
  if (ANALYSIS && nv % 4) Object.assign(files, ANALYSIS);
  return files;
}
const ANALYSIS = (() => { try { const rd = f => JSON.parse(fs.readFileSync(path.join(DOCS, '..', 'elemzes', f), 'utf8'));
  return { 'elemzes/adatok.json': rd('adatok.json'), 'elemzes/fejlodes.json': rd('fejlodes.json'), 'elemzes/trendek.json': rd('trendek.json') } } catch (e) { return null } })();

async function persona(browser, i) {
  const dev = pick(DEV); const files = world(); const problems = []; const puts = []; let sha = 1;
  const net = { slow: rnd() < 0.3 ? 400 + rnd() * 1500 : 0, conflict: rnd() < 0.3 ? 0.4 : 0, fail: rnd() < 0.15 ? 0.25 : 0, noActions: rnd() < 0.3, badToken: rnd() < 0.08 };
  const ctx = await browser.newContext({ ...dev, locale: 'hu-HU', colorScheme: pick(['light', 'dark']), permissions: ['clipboard-read', 'clipboard-write'] });
  const p = await ctx.newPage();
  p.on('pageerror', e => problems.push('JS error: ' + e.message));
  p.on('dialog', d => { problems.push('dialog: ' + d.message()); d.dismiss() });
  await p.route(/fonts\.(googleapis|gstatic)\.com/, r => r.abort());
  await p.route('http://site.test/**', r => { const f = new URL(r.request().url()).pathname.slice(1) || 'index.html';
    if (f.endsWith('.mp4')) return r.fulfill({ status: 200, contentType: 'video/mp4', body: Buffer.alloc(10) });
    r.fulfill({ path: path.join(DOCS, f) }) });
  await p.route('https://api.github.com/**', async r => {
    const u = new URL(r.request().url()), m = r.request().method();
    if (net.slow) await new Promise(res => setTimeout(res, net.slow));
    if (net.badToken) return r.fulfill({ status: 401, json: { message: 'Bad credentials' } });
    if (net.fail && rnd() < net.fail) return r.fulfill({ status: 502, body: 'Bad gateway' });
    if (u.pathname === '/repos/timeglass2026-ops/timesand') return r.fulfill({ json: { default_branch: 'main' } });
    if (u.pathname.startsWith('/repos/') && u.pathname.split('/').length === 4) return r.fulfill({ status: 404, json: { message: 'Not Found' } });
    const cm = u.pathname.match(/\/contents\/(.+)$/);
    if (cm && m === 'GET') { const d = files[cm[1]]; return d ? r.fulfill({ json: { sha: 'S' + sha, content: Buffer.from(JSON.stringify(d)).toString('base64').replace(/(.{60})/g, '$1\n') } }) : r.fulfill({ status: 404, json: { message: 'Not Found' } }) }
    if (cm && m === 'PUT') {
      if (net.conflict && rnd() < net.conflict) return r.fulfill({ status: 409, json: { message: 'sha mismatch' } });
      const body = JSON.parse(r.request().postData()); const prev = files[cm[1]];
      if (body.sha !== 'S' + sha) return r.fulfill({ status: 409, json: { message: 'sha wrong' } });
      let next; try { next = JSON.parse(Buffer.from(body.content, 'base64').toString('utf8')) } catch (e) { problems.push('PUT not valid JSON'); return r.fulfill({ status: 422, json: {} }) }
      puts.push({ path: cm[1], prev, next }); files[cm[1]] = next; sha++;
      return r.fulfill({ json: { content: { sha: 'S' + sha } } });
    }
    if (u.pathname.includes('/git/blobs/')) return r.fulfill({ status: 200, contentType: 'application/vnd.github.raw+json', body: Buffer.alloc(2000) });
    if (u.pathname.endsWith('/dispatches')) return net.noActions ? r.fulfill({ status: 403, json: { message: 'Resource not accessible by personal access token' } }) : r.fulfill({ status: 204, body: '' });
    r.fulfill({ status: 404, json: { message: 'Not Found' } });
  });
  await p.goto('http://site.test/index.html');
  const repoForm = pick(['timeglass2026-ops/timesand', 'https://github.com/timeglass2026-ops/timesand.git', ' https://github.com/timeglass2026-ops/timesand ', 'timeglass2026-ops.github.io/timesand/', 'https://github.com/timeglass2026-ops/timesand/tree/main']);
  await p.fill('#l-repo', repoForm); await p.fill('#l-token', 'github_pat_' + i); await p.click('#l-go');
  await p.waitForTimeout(300 + net.slow * 3);
  if (net.badToken) {
    const t = await p.textContent('#main'); if (!/nem sikerült/i.test(t)) problems.push('bad token: no clear login error');
    await ctx.close(); return { problems, puts, dev, net };
  }
  try { await p.waitForSelector('#tabs button', { timeout: 15000 }) } catch (e) { if (!net.fail) problems.push('dashboard did not load'); await ctx.close(); return { problems, puts, dev, net } }
  // a real thumb scrolls the button above the bottom tab bar first
  const clk = async (sel, o) => { try { await p.locator(sel).first().evaluate(e => e.scrollIntoView({ block: 'center' }), null, { timeout: 2000 }) } catch (e) {} return p.click(sel, o) };
  // 2026-12-10 redesign: 'edit' and 'rejected' are segments inside the Jóváhagyás / Kikerült tabs,
  // and scheduled/posted/rejected videos are compact rows that open on tap
  const PARENT = { edit: 'pending', rejected: 'posted' };
  const goTab = async (t, o) => { if (PARENT[t]) await clk(`[data-tab=${PARENT[t]}]`, o); return clk(`[data-tab=${t}]`, o) };
  const expand = async key => { const r = p.locator(`[data-open="${key}"][aria-expanded="false"]`); if (await r.count()) await clk(`[data-open="${key}"]`, { timeout: 3000 }) };
  const steps = 6 + Math.floor(rnd() * 10);
  for (let s = 0; s < steps; s++) {
    const a = pick(['tab', 'tab', 'ok', 'ok', 'no', 'edit', 'edit', 'undo', 'copy', 'settings', 'theme', 'refresh', 'make', 'emptyedit', 'play', 'save']);
    if (process.env.DEBUG) console.log('  step', i, s, a);
    try {
      if (a === 'tab') await goTab(pick(['pending', 'edit', 'approved', 'posted', 'rejected', 'settings', 'elemzes']), { timeout: 3000 });
      else if (a === 'refresh') await clk('#refresh');
      else if (a === 'theme') { await clk('[data-tab=settings]'); await clk('#theme') }
      else if (a === 'make') { await clk('#make'); if (rnd() < 0.7) await clk('#make') }
      else if (a === 'settings') {
        await clk('[data-tab=settings]'); const ins = await p.$$('#s-times input');
        for (const inp of ins) if (rnd() < 0.3) await inp.fill(rnd() < 0.2 ? '' : `${String(Math.floor(rnd() * 24)).padStart(2, '0')}:${pick(['00', '15', '30', '45'])}`);
        await p.selectOption('#s-count', String(1 + Math.floor(rnd() * 6))); if (rnd() < 0.3) await clk('#s-auto');
        await clk('#s-save');
      } else {
        const tab = { ok: 'pending', no: 'pending', edit: 'pending', emptyedit: 'pending', play: 'pending', save: pick(['approved', 'posted']), copy: pick(['approved', 'posted']), undo: pick(['approved', 'rejected', 'edit']) }[a];
        await goTab(tab);
        // a mentés alatt álló (.saving) kártyát a valódi felhasználó sem tudja megnyomni
        const act = a === 'emptyedit' || a === 'edit' ? 'showedit' : a;
        const btns = await p.$$(`[data-card]:not(.saving) [data-act=${act}], [data-row]:not(.saving) [data-act=${act}]`);
        if (!btns.length) continue;
        const b = pick(btns); const key = await b.getAttribute('data-key');
        const sel = (a === 'edit' || a === 'emptyedit') ? `[data-act=showedit][data-key="${key}"]` : `[data-act=${a}][data-key="${key}"]`;
        const open = (a === 'edit' || a === 'emptyedit') && await p.evaluate(k => { const e = document.getElementById('ed-' + k); return e && !e.hidden }, key);
        if (!open) {
          await expand(key);
          // a kiválasztás óta befejeződött egy korábbi mentés, és a videó átkerült másik fülre: ez nem hiba, a végén ellenőrizzük az állapotot
          if (!(await p.locator(sel).count())) continue;
          await clk(sel, { timeout: 5000 })  // locator click re-finds the button after a redraw
        }
        if (a === 'edit' || a === 'emptyedit') {
          await p.fill(`#fb-${key}`, a === 'edit' ? pick(['legyen boldogabb a vége', 'rövidebb 😀', 'más "zene"\nés új sor', '<script>x</script>']) : '');
          await clk(`[data-act=edit][data-key="${key}"]`);
        }
      }
      await p.waitForTimeout(200 + net.slow * 2.5);
    } catch (e) { problems.push(`step ${a}: ${e.message.split('\n')[0]}`); if (process.env.DEBUG) console.log(e.message) }
  }
  await p.waitForTimeout(1200 + net.slow * 3);
  // checks
  try { await clk('[data-tab=posted]'); await p.waitForTimeout(200); await p.$$eval('[data-open][aria-expanded="false"]', b => b.forEach(x => x.click())); await p.waitForTimeout(100) } catch (e) {}
  const xss = await p.evaluate(() => window.__xss); if (xss) problems.push('XSS ran: ' + xss);
  const jsLinks = await p.$$eval('a[href^="javascript:"]', a => a.length); if (jsLinks) problems.push('javascript: link rendered');
  const over = await p.evaluate(() => document.scrollingElement.scrollWidth - innerWidth); if (over > 1) problems.push(`horizontal scroll ${over}px`);
  try { // a re-made video that keeps its posting time stays in the schedule and out of "Módosul"
    const mine = Object.entries(files).filter(([k, v]) => /^varolista\/2/.test(k) && v.status === 'rerender' && v.keep_slot).map(([, v]) => v.key);
    if (mine.length && files['varolista/_index.json']) {
      await clk('#tabs [data-tab=approved]'); await p.waitForTimeout(200);
      const rows = await p.$$eval('[data-row]', a => a.map(x => x.dataset.row)); for (const k of mine) if (!rows.includes(k)) problems.push(`${k}: kept slot missing from the schedule`);
      await clk('#tabs [data-tab=pending]'); await clk('#seg [data-tab=edit]'); await p.waitForTimeout(200);
      const ed = await p.$$eval('[data-row]', a => a.map(x => x.dataset.row)); for (const k of mine) if (ed.includes(k)) problems.push(`${k}: kept slot listed as a change request`);
    }
  } catch (e) { problems.push('kept slot: ' + e.message.split('\n')[0]) }
  try { // Elemzés: short page at first, every row opens, nothing sticks out sideways
    await clk('[data-tab=elemzes]'); await p.waitForTimeout(400 + net.slow * 3);
    if (await p.locator('[data-open^="ana:"]').count()) {
      const h = await p.evaluate(() => document.body.scrollHeight); if (h > 9000) problems.push(`Elemzés page is ${h}px long`);
      if (await p.locator('#ana-all').count()) await clk('#ana-all');
      await p.$$eval('[data-open^="ana:"][aria-expanded="false"]', b => b.forEach(x => x.click()));
      const o = await p.evaluate(() => document.scrollingElement.scrollWidth - innerWidth); if (o > 1) problems.push(`Elemzés: horizontal scroll ${o}px`);
    }
  } catch (e) { problems.push('Elemzés: ' + e.message.split('\n')[0]) }
  for (const u of puts) {
    if (u.path === 'config.json') {
      const c = u.next; if (!Array.isArray(c.post_times) || !c.post_times.length || c.post_times.some(t => !/^\d\d:\d\d$/.test(t))) problems.push('bad post_times ' + JSON.stringify(c.post_times));
      if (!(c.videos_per_day >= 1 && c.videos_per_day <= 6)) problems.push('bad videos_per_day');
      if (!c.timezone) problems.push('timezone lost from config');
      continue;
    }
    const from = u.prev.status, to = u.next.status;
    const ok = [['pending', 'ok_req'], ['pending', 'rejected'], ['pending', 'revise'], ['approved', 'pending'], ['rejected', 'pending'], ['revise', 'pending']].some(([f, t]) => f === from && t === to);
    if (!ok) problems.push(`illegal transition ${from}->${to}`);
    if (to === 'revise' && !(u.next.feedback || '').trim()) problems.push('revise without feedback');
    if (to === 'pending' && u.next.when) problems.push('undo kept the time slot');
    for (const k of ['title', 'caption', 'script', 'video_url', 'version']) if (k in u.prev && JSON.stringify(u.prev[k]) !== JSON.stringify(u.next[k])) problems.push('PUT changed ' + k);
    if (!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d$/.test(u.next.updated || '')) problems.push('bad updated ' + u.next.updated);
  }
  // stale summary: after a reload the clicked cards must not jump back
  if (puts.some(u => u.path !== 'config.json')) {
    await clk('#refresh'); await p.waitForTimeout(500 + net.slow * 3);
    // read the saves only now: a click still retrying a conflict can land during the refresh
    const changed = puts.filter(u => u.path !== 'config.json').map(u => u.next);
    const last = {}; changed.forEach(x => last[x.key] = x.status);
    const shown = await p.evaluate(() => (typeof IDX !== 'undefined' ? IDX.videos : []).map(v => [v.key, v.status]));
    for (const [k, s] of shown) if (last[k] && last[k] !== s) problems.push(`after refresh ${k} shows ${s}, saved ${last[k]}`);
  }
  if (i < 6) await p.screenshot({ path: `shot-${i}.png`, fullPage: false });
  await ctx.close();
  return { problems, puts, dev, net };
}

(async () => {
  const browser = await chromium.launch(); let okN = 0; const all = {};
  for (let i = 0; i < N; i++) {
    const r = await persona(browser, i);
    const uniq = [...new Set(r.problems)];
    if (!uniq.length) okN++;
    uniq.forEach(u => { const k = u.replace(/\d{4}-\d\d-\d\d-\d+/g, 'KEY').slice(0, 120); all[k] = (all[k] || 0) + 1 });
    console.log(`${uniq.length ? 'BAJ' : 'OK '} #${String(i).padStart(3, '0')} ${(r.dev.viewport.width + 'x' + r.dev.viewport.height).padEnd(9)} ${JSON.stringify(r.net)} puts=${r.puts.length}` + (uniq.length ? '\n     - ' + uniq.slice(0, 5).join('\n     - ') : ''));
  }
  await browser.close();
  console.log(`\n${okN}/${N} persona OK`); console.log(JSON.stringify(all, null, 1));
})();
