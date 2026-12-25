// Live data: downloads page, stats, Discord presence, announcement bar. Everything reads the JSON that the workflows keep fresh.
import { $, $$, esc, json, nf, slug, liveDelta, monetize, store, tt, COUNTER_API, DISCORD_GUILD } from './util.js?v=20261225084937';
import { snack } from './shell.js?v=20261225084937';

const MB = n => (n / 1048576).toFixed(1) + ' MB';
let counts = {}, baseline = {};
const liveCount = (key, base) => (Number(base) || 0) + (counts[key] != null ? liveDelta(counts, baseline, key) : 0);
const exeOf = r => (r.assets || []).find(x => /\.exe$/i.test(x.name)) || (r.assets || [])[0];

// A download gate. Always a <button> with the address in data-go, so no script or prefetcher can follow it by itself.
const gate = (label, url, key, cls) => `<button type="button" class="${cls}" data-go="${esc(url)}" data-dl="${esc(key || '')}">${label}</button>`;

// LootLabs first, Linkvertise second. "monetize" options hold a raw file URL that gets a fresh Linkvertise link.
function gates(opts, key, big) {
  const hasLoot = opts.some(o => o.name === 'LootLabs');
  return [...opts].sort((a, b) => (b.name === 'LootLabs') - (a.name === 'LootLabs')).map((o, i) => {
    const label = o.name === 'Download' ? (hasLoot ? 'Linkvertise' : tt('btn.download', 'Download')) : esc(o.name);
    const icon = big && i === 0 ? '<i class="fa-solid fa-download ico" aria-hidden="true"></i>' : '';
    return gate(icon + label, o.monetize ? monetize(o.url) : o.url, key, big ? 'gl-btn big' + (i === 0 ? ' primary' : '') : 'gl-btn sm');
  }).join('');
}
const launcherOpts = r => {
  const a = exeOf(r);
  return a ? [...(a.loot_url ? [{ name: 'LootLabs', url: a.loot_url }] : []), { name: 'Linkvertise', url: a.browser_download_url, monetize: true }] : [];
};

const table = (cols, rows) => `<div class="scroll" tabindex="0"><table class="tb gates"><thead><tr>${cols.map(([c, w]) => `<th scope="col" style="width:${w}%">${c}</th>`).join('')}</tr></thead><tbody>${rows.map(([h, ...r]) => `<tr><th scope="row">${h}</th>${r.map(c => `<td>${c}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
const btns = x => `<span class="row g8">${x}</span>`;
const fail = text => `<div class="gl-banner bad"><i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i><div><b>${text}</b></div><button type="button" class="gl-btn sm" data-retry>${tt('empty.retry', 'Try again')}</button></div>`;
const put = (id, htmlText) => { const el = $(id); if (el) el.innerHTML = htmlText; };

function render(dl, rels) {
  if (!$('#choose')) return;
  if (dl) {
    const latest = dl.clients.working[0];
    put('#packGates', gates(latest.options, slug(latest), true));
    const ext = list => table([['Extension', 26], ['What it does', 44], [tt('btn.download', 'Download'), 30]], list.map(e => [esc(e.version), esc((e.description || '').replace(/[.!]$/, '')), btns(gates(e.options || [], ''))]));
    put('#extNow', ext(dl.extensions.working));
    put('#extOld', ext(dl.extensions.legacy));
    put('#packOld', table([['Version', 14], ['Released', 18], ['Size', 14], [tt('nav.downloads', 'Downloads'), 18], [tt('btn.download', 'Download'), 36]], dl.clients.legacy.map(c => [esc(c.version.replace(/^Glacier\s*/i, '')), esc(c.release || ''), esc(c.size || ''), nf(liveCount(slug(c), c.downloads)), btns(gates(c.options, slug(c)))])));
  } else ['#packGates', '#extNow', '#extOld', '#packOld'].forEach(id => put(id, fail(tt('empty.downloads', 'Downloads are unavailable right now'))));
  if (rels && rels.length) {
    const gh = r => `https://github.com/Glacier-Client-BE/Glacier-Launcher/releases/tag/${encodeURIComponent(r.tag_name)}`;
    put('#launcherGates', gates(launcherOpts(rels[0]), 'launcher', true));
    const link = $('#launcherGh'); if (link) link.href = gh(rels[0]);
    put('#launcherOld', table([['Version', 16], ['Released', 20], ['Size', 14], [tt('btn.download', 'Download'), 50]], rels.slice(1, 11).filter(exeOf).map(r => [esc(r.tag_name), esc(r.published_at.slice(0, 10)), MB(exeOf(r).size), btns(gates(launcherOpts(r), 'launcher') + `<a class="gl-btn sm ghost" href="${gh(r)}" target="_blank" rel="noopener">GitHub</a>`)])));
  } else ['#launcherGates', '#launcherOld'].forEach(id => put(id, fail(tt('dl.failedLoadLauncher', 'Could not load the launcher versions'))));
}

function facts(dl, rels) {
  const set = (sel, v) => $$(sel).forEach(el => { el.textContent = v; });
  if (dl) {
    const latest = dl.clients.working[0];
    set('[data-total-dl]', nf([...dl.clients.working, ...dl.clients.legacy].reduce((n, c) => n + liveCount(slug(c), c.downloads), 0)));
    set('[data-pack-size]', latest.size);
    set('[data-latest]', latest.version.replace(/^Glacier\s*/i, ''));
    set('[data-latest-date]', latest.release);
    set('[data-latest-dl]', nf(liveCount(slug(latest), latest.downloads)));
  }
  const r = rels && rels[0], a = r && exeOf(r);
  if (a) { set('[data-lv]', r.tag_name); set('[data-ls]', MB(a.size)); set('[data-ld]', r.published_at.slice(0, 10)); }
}

async function liveCounts() {
  const [c, b] = await Promise.all([
    fetch(COUNTER_API + '/counts').then(r => (r.ok ? r.json() : {})).catch(() => ({})),
    json('/assets/data/download-counts-baseline.json')
  ]);
  counts = c || {}; baseline = b || {};
}

// The online count only appears once Discord has answered, so the page never claims "0 online".
function discord() {
  if (!$('[data-discord-line]')) return;
  fetch(`https://discord.com/api/guilds/${DISCORD_GUILD}/widget.json`).then(r => r.json()).then(d => {
    if (!(d.presence_count > 0)) return;
    $$('[data-discord-online]').forEach(el => { el.textContent = nf(d.presence_count); });
    $$('[data-discord-line]').forEach(el => { el.hidden = false; });
  }).catch(() => {});
}

export function detectPlatform() {
  const ua = navigator.userAgent || '';
  if (/xbox|playstation|nintendo/i.test(ua)) return 'console';
  if (/android/i.test(ua)) return 'android';
  if (/iphone|ipad|ipod/i.test(ua) || (/macintosh/i.test(ua) && navigator.maxTouchPoints > 1)) return 'ios';
  return 'windows';
}

// Downloads: one set of tabs decides which file and which steps are on screen. /downloads/#launcher and /downloads/#pack still work.
function chooser() {
  const tabs = $$('[data-plat]');
  const mine = detectPlatform();
  if (!tabs.length) {
    // Home: a phone cannot run the launcher, so there the pack is the main button.
    const cta = $('#heroCta');
    if (cta && mine !== 'windows') {
      const pack = $('[data-for="pack"]', cta);
      pack.classList.add('primary'); $('[data-for="windows"]', cta).classList.remove('primary'); cta.prepend(pack);
    }
    return;
  }
  const show = p => {
    tabs.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.plat === p)));
    $$('[data-pane]').forEach(el => { el.hidden = !el.dataset.pane.split(' ').includes(p); });
  };
  const fromHash = () => {
    const h = location.hash.slice(1);
    if (h !== 'pack' && h !== 'launcher') return false;
    show(h === 'launcher' ? 'windows' : mine === 'windows' ? 'android' : mine);
    $('#choose').scrollIntoView({ block: 'start' });
    return true;
  };
  tabs.forEach(b => b.addEventListener('click', () => show(b.dataset.plat)));
  addEventListener('hashchange', fromHash);
  if (!fromHash()) show(mine);
}

function announce(dl) {
  const bar = $('#ann');
  if (!bar || !dl) return;
  const v = dl.clients.working[0].version.replace(/^Glacier\s*/i, '');
  if (store.get('gc-ann') === v) return;
  $('#annText').textContent = tt('toast.available', 'Glacier {version} is out', { version: v });
  bar.classList.add('on');
  $('#annClose').addEventListener('click', () => { bar.classList.remove('on'); store.set('gc-ann', v); });
}

// A gate opens only on a deliberate press: the finger goes down and up on the same button, hardly moves, and the page is not
// scrolling when it lands. A finger that stops a moving page, or a swipe that starts on a button, never opens anything.
const STILL_MS = 120, SLOP_PX = 10;
function openGates() {
  let press = null, lastScroll = -1e4;
  addEventListener('scroll', () => { lastScroll = performance.now(); }, { passive: true, capture: true });
  document.addEventListener('pointerdown', e => {
    const b = e.target.closest('[data-go]');
    press = b && e.isPrimary ? { b, x: e.clientX, y: e.clientY, top: scrollY, moving: performance.now() - lastScroll < STILL_MS } : null;
  }, { passive: true, capture: true });
  document.addEventListener('pointercancel', () => { press = null; }, { passive: true, capture: true });
  document.addEventListener('click', e => {
    const b = e.target.closest('[data-go]');
    if (!b) { if (e.target.closest('[data-retry]')) location.reload(); return; }
    const p = press; press = null;
    if (!e.isTrusted) return;
    const keyboard = e.detail === 0;
    if (!keyboard && (!p || p.b !== b || p.moving || Math.abs(scrollY - p.top) > SLOP_PX || Math.hypot(e.clientX - p.x, e.clientY - p.y) > SLOP_PX)) return;
    window.open(b.dataset.go, '_blank', 'noopener');
    const key = b.dataset.dl;
    if (/^v[0-9.]{1,10}$/.test(key)) fetch(COUNTER_API + '/increment/' + key, { method: 'POST', keepalive: true }).catch(() => {});
    snack(key === 'launcher' ? 'Your download opened in a new tab' : `${tt('dl.next.lead', 'Your download opened in a new tab.')} ${tt('dl.next.body', 'Next, import the pack into Minecraft.')} <a href="/docs/#installation">${tt('dl.next.link', 'Install steps')}</a>`, 9000);
  });
}

export async function initData() {
  discord(); openGates(); chooser();
  const [dl, rels] = await Promise.all([json('/assets/data/downloads.json'), json('/assets/data/launcher.json')]);
  const draw = () => { render(dl, rels); facts(dl, rels); };
  draw(); announce(dl);
  document.addEventListener('gc:langchange', draw);
  // The live counter is a separate service: it only refines numbers that are already on screen.
  await liveCounts(); draw();
}
