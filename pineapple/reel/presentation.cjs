/**
 * Presentation mock-up, step 1: one continuous take (under 30 seconds) as if someone were presenting the site live: the
 * hero through all five finishes, then Inside from the nav, where the phone comes apart into its ten layers, goes back
 * together and is turned by hand, and a real layer is pulled out of the photographed exploded view.
 * Desktop 1920×1080, faked page clock: frame-exact 30 fps.
 *
 *   node presentation.cjs <site url> <out dir>
 *
 * Writes <out>/00001.jpg… and <out>/take.json: per frame, the cursor position and whether the presenter is
 * working on something (`focus`), which the composer uses to ease the camera in.
 */
const { chromium } = require('playwright');
const fs = require('fs');
const [URL_, OUT] = process.argv.slice(2); fs.mkdirSync(OUT, { recursive: true });
const FPS = 30, DT = 1000 / FPS, W = 1920, H = 1080;
const ease = t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const steady = t => 0.8 * t + 0.2 * ease(t); // a long scroll at an even pace, eased only at its ends
const REST = [W * 0.7, H * 0.64]; // where the hand rests while scrolling

(async () => {
  const b = await chromium.launch();
  const page = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  await page.goto(URL_, { waitUntil: 'load' }); await page.waitForTimeout(3000);
  // warm the frames of the scenes in the take, then come back to the top with the loader long gone
  const total = await page.evaluate(() => { const b = document.getElementById('breakdown'); return b.getBoundingClientRect().bottom + scrollY; });
  for (let y = 0; y < total; y += 600) { await page.evaluate(y => window.scrollTo(0, y), y); await page.waitForTimeout(350); }
  await page.evaluate(() => window.scrollTo(0, 0)); await page.waitForTimeout(2500);
  await page.clock.install();
  await page.evaluate(() => { const c = document.createElement('div'), r = document.createElement('div');
    c.id = '__cur'; r.id = '__ring'; const base = 'position:fixed;left:0;top:0;pointer-events:none;z-index:2147483647;opacity:0;';
    c.style.cssText = base + 'width:46px;height:46px;filter:drop-shadow(0 3px 8px rgba(0,0,0,.55))';
    c.innerHTML = '<svg width="46" height="46" viewBox="0 0 24 24"><path d="M5 2.5l14.5 8.6-6.3 1.5-3.1 6.4z" fill="#fff" stroke="#0a0a0a" stroke-width="1.1" stroke-linejoin="round"/></svg>';
    r.style.cssText = base + 'width:72px;height:72px;border-radius:50%;border:3px solid rgba(240,181,58,.95);box-shadow:0 0 18px rgba(240,181,58,.55)';
    document.body.append(r, c); });
  // a second of pre-roll on the new clock, unrecorded, so anything still settling (a finish fading back in) is done
  for (let i = 0; i < FPS; i++) { await page.clock.runFor(DT); await page.waitForTimeout(25); }

  const cur = { x: REST[0], y: REST[1], o: 0, to: 1, ring: 1 };
  const take = []; let n = 0, focus = 0;
  const paint = () => { cur.o += (cur.to - cur.o) * 0.25; cur.ring = Math.min(1, cur.ring + 1 / 14);
    return page.evaluate(k => { const c = document.getElementById('__cur'), r = document.getElementById('__ring');
      c.style.opacity = k.o; c.style.transform = `translate(${k.x - 9.6}px, ${k.y - 4.8}px)`;
      r.style.opacity = k.ring < 1 ? (1 - k.ring) * k.o : 0; r.style.transform = `translate(${k.x - 36}px, ${k.y - 36}px) scale(${0.35 + k.ring * 0.9})`; }, cur); };
  const shot = async () => {
    await paint(); await page.waitForTimeout(10); await page.clock.runFor(DT); n++;
    await page.screenshot({ path: `${OUT}/${String(n).padStart(5, '0')}.jpg`, quality: 93 });
    take.push({ x: Math.round(cur.x), y: Math.round(cur.y), focus });
  };
  const hold = async s => { for (let i = 0; i < Math.round(s * FPS); i++) await shot(); };
  const yOf = (sel, p) => page.evaluate(([s, p]) => { const el = /[#.\[ ]/.test(s) ? document.querySelector(s) : document.getElementById(s);
    const t = el.getBoundingClientRect().top + scrollY; return t + Math.max(0, el.offsetHeight - innerHeight) * p; }, [sel, p]);
  const mv = async (x, y) => { cur.x = x; cur.y = y; await page.mouse.move(x, y); };
  /** Scroll from where the page is to `y`, the hand drifting to `to` meanwhile. */
  const glideTo = async (y1, s, to = null, curve = ease) => {
    const y0 = await page.evaluate(() => scrollY), f = Math.max(1, Math.round(s * FPS)), x0 = cur.x, yc = cur.y;
    for (let i = 1; i <= f; i++) {
      const q = curve(i / f); await page.evaluate(y => window.scrollTo(0, y), y0 + (y1 - y0) * q);
      if (to) await mv(x0 + (to[0] - x0) * q, yc + (to[1] - yc) * q);
      await shot();
    }
  };
  const reach = async (x, y, s = 0.45) => { const x0 = cur.x, y0 = cur.y, f = Math.round(s * FPS); for (let i = 1; i <= f; i++) { const q = ease(i / f); await mv(x0 + (x - x0) * q, y0 + (y - y0) * q); await shot(); } };
  const rect = sel => page.evaluate(s => { const b = document.querySelector(s).getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2, b.width, b.height]; }, sel);
  const btn = (label, within) => page.evaluate(([l, w]) => { const root = w ? document.querySelector(w) : document;
    const e = [...root.querySelectorAll('button')].find(b => b.getAttribute('aria-label') === l || b.textContent.trim() === l);
    const b = e.getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2]; }, [label, within]);
  const tap = async (label, within) => { const [x, y] = await btn(label, within); await reach(x, y, 0.35); cur.ring = 0; await page.mouse.click(x, y); };
  /** Pick a section from the nav: the hand goes up, clicks, and the page glides to the section's first scene. */
  const nav = async (id, sel, p = 0, s = 0.6) => {
    const [x, y] = await rect(`nav a[href="#${id}"]`); await reach(x, y, 0.25); cur.ring = 0;
    await glideTo(await yOf(sel, p), s, REST);
  };

  // Hero: the opening title, then the phone turns through all five finishes, one splash after another
  await hold(0.6);
  await glideTo(await yOf('drop', 0.985), 12.5, REST, steady);
  // Inside, from the nav: the phone comes apart into its ten layers, holds, and goes back together
  await nav('inside', '#inside .scrub', 0.02, 0.8);
  await glideTo(await yOf('#inside .scrub', 0.42), 3.6, null, steady);
  await hold(0.5);
  await glideTo(await yOf('#inside .scrub', 0.83), 3.2, null, steady);
  // assembled and facing you: turn it round by hand
  { const x0 = W * 0.64, y0 = H * 0.52; focus = 1; await reach(x0, y0, 0.4); cur.ring = 0; await page.mouse.down();
    for (let i = 1; i <= 60; i++) { const q = ease(i / 60); await mv(x0 - 700 * q, y0 + 18 * Math.sin(q * Math.PI)); await shot(); }
    await page.mouse.up(); await hold(0.6); focus = 0; }
  // the photographed exploded view: pull a real layer out
  await glideTo(await yOf('#breakdown [class*="h-[100svh]"]', 0), 0.9, REST);
  { const [x, y] = await rect('img[alt="Battery"]'); focus = 1; await reach(x, y, 0.35); cur.ring = 0; await page.mouse.down();
    for (let i = 1; i <= 30; i++) { const q = ease(i / 30); await mv(x + 230 * q, y + 230 * q); await shot(); }
    await page.mouse.up(); await hold(0.7); focus = 0; }
  await hold(0.3);

  fs.writeFileSync(`${OUT}/take.json`, JSON.stringify({ fps: FPS, width: W, height: H, frames: take }));
  console.log('frames', n, (n / FPS).toFixed(1), 's'); await b.close();
})();
