// Site shell: theme, header, full-screen mobile menu, language, reveals, small affordances.
import { $, $$, reduce, mk, store } from './util.js?v=20261115202833';

const SUN = '<i class="fa-solid fa-sun ico" aria-hidden="true"></i>';
const MOON = '<i class="fa-solid fa-moon ico" aria-hidden="true"></i>';
const SUPPORTED = ['en', 'fr', 'de', 'es', 'es-MX', 'it', 'pt', 'pt-BR', 'ru', 'zh', 'zh-TW', 'ja', 'ko', 'th', 'hi', 'id', 'tl', 'vi', 'pl', 'tr', 'ar'];
const base = new URL('.', import.meta.url);

export function snack(html, ms = 7000) {
  let s = $('#snack');
  if (!s) { s = mk('div', 'snack'); s.id = 'snack'; s.setAttribute('role', 'status'); s.setAttribute('aria-live', 'polite'); document.body.append(s); }
  s.innerHTML = html;
  s.classList.add('on');
  clearTimeout(s._t);
  s._t = setTimeout(() => s.classList.remove('on'), ms);
}

function theme() {
  const root = document.documentElement, btns = $$('[data-theme-toggle]'), meta = $('meta[name="theme-color"]');
  const paint = () => {
    const light = root.getAttribute('data-theme') === 'light';
    btns.forEach(b => { const i = $('i', b); if (i) i.outerHTML = light ? MOON : SUN; b.setAttribute('aria-label', light ? 'Switch to the dark theme' : 'Switch to the light theme'); });
    if (meta) meta.content = light ? '#f5f6f8' : '#0a0b14';
  };
  paint();
  btns.forEach(b => b.addEventListener('click', () => {
    const next = root.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
    root.setAttribute('data-theme', next); store.set('gc-theme', next); paint();
  }));
}

function toTop() {
  const top = $('.totop');
  if (!top) return;
  const on = () => top.classList.toggle('on', scrollY > 900);
  addEventListener('scroll', on, { passive: true });
  top.addEventListener('click', () => scrollTo({ top: 0, behavior: reduce ? 'auto' : 'smooth' }));
  on();
}

function menu() {
  const btn = $('#burger'), m = $('#menu');
  if (!btn || !m) return;
  const set = on => { m.hidden = !on; btn.setAttribute('aria-expanded', String(on)); };
  btn.addEventListener('click', () => set(m.hidden));
  addEventListener('keydown', e => { if (e.key === 'Escape' && !m.hidden) { set(false); btn.focus(); } });
  matchMedia('(min-width: 961px)').addEventListener('change', e => { if (e.matches) set(false); });
}

function detectLang() {
  for (let c of navigator.languages || [navigator.language || 'en']) {
    if (SUPPORTED.includes(c)) return c;
    if (c === 'fil') return 'tl';
    c = c.split('-')[0];
    if (SUPPORTED.includes(c)) return c;
  }
  return 'en';
}

// Language: the translation tables load only when a non-English language is actually used.
function language() {
  const root = $('#lang'), trigger = $('#langBtn'), menuEl = $('#langMenu');
  let mod = null;
  const load = () => mod || (mod = import(new URL('../modules/i18n.js' + new URL(import.meta.url).search, base).href));
  const apply = async code => {
    const m = await load();
    window.__gc = { t: m.t, lang: code };
    m.applyLang(code);
    $$('button', menuEl).forEach(b => b.classList.toggle('on', b.dataset.value === code));
  };
  const saved = store.get('gc-lang');
  const start = saved || detectLang();
  if (start !== 'en') apply(start);
  else $$('button', menuEl).forEach(b => b.classList.toggle('on', b.dataset.value === 'en'));
  const sel = $('#langSel');
  if (sel) { sel.value = start; sel.addEventListener('change', () => apply(sel.value)); }
  if (!root) return;
  const close = () => { root.classList.remove('open'); trigger.setAttribute('aria-expanded', 'false'); };
  trigger.addEventListener('click', e => { e.stopPropagation(); const o = root.classList.toggle('open'); trigger.setAttribute('aria-expanded', String(o)); });
  menuEl.addEventListener('click', e => {
    const b = e.target.closest('button');
    if (!b) return;
    apply(b.dataset.value);
    close();
  });
  document.addEventListener('click', e => { if (root.classList.contains('open') && !root.contains(e.target)) close(); });
  addEventListener('keydown', e => { if (e.key === 'Escape') close(); });
}

function copy() {
  $$('[data-copy]').forEach(b => b.addEventListener('click', async () => {
    const v = b.dataset.copy;
    try { await navigator.clipboard.writeText(v); } catch { const t = mk('textarea'); t.value = v; document.body.append(t); t.select(); try { document.execCommand('copy'); } catch {} t.remove(); }
    snack('Copied ' + v, 1800);
  }));
}

// Warm a page as soon as someone reaches for its link so the click lands instantly.
function prefetch() {
  const seen = new Set();
  const warm = e => {
    const a = e.target.closest && e.target.closest('a[href]');
    if (!a || a.origin !== location.origin || a.pathname === location.pathname || seen.has(a.href)) return;
    if (navigator.connection && navigator.connection.saveData) return;
    seen.add(a.href);
    const l = mk('link'); l.rel = 'prefetch'; l.href = a.href; document.head.append(l);
  };
  document.addEventListener('pointerover', warm, { passive: true });
  document.addEventListener('touchstart', warm, { passive: true });
}

// A tab left open across a deploy offers a refresh.
function staleCheck() {
  const meta = $('meta[name="site-build"]');
  if (!meta) return;
  const mine = meta.content;
  const check = async () => {
    try {
      const html = await (await fetch(location.pathname, { cache: 'no-store' })).text();
      const m = /name="site-build" content="([^"]*)"/.exec(html);
      if (m && m[1] && m[1] !== mine) snack('A new version of this site is available. <a href="" onclick="location.reload();return false">Refresh</a>', 600000);
    } catch {}
  };
  setInterval(() => { if (!document.hidden) check(); }, 15 * 60 * 1000);
}

// Lets visitors reopen Google's consent message. The link only shows where Google says a choice applies.
function adChoices() {
  const links = $$('[data-ad-choices]');
  if (!links.length) return;
  window.googlefc = window.googlefc || {};
  googlefc.callbackQueue = googlefc.callbackQueue || [];
  googlefc.callbackQueue.push({ CONSENT_DATA_READY: () => {
    if (typeof googlefc.showRevocationMessage !== 'function') return;
    links.forEach(a => { a.hidden = false; a.addEventListener('click', e => { e.preventDefault(); googlefc.callbackQueue.push(googlefc.showRevocationMessage); }); });
  } });
}

// One broken part must never take the rest of the page down with it.
export function run(...parts) { for (const f of parts) { try { f(); } catch (e) { console.error(e); } } }

export function initShell() { run(theme, toTop, menu, language, copy, prefetch, staleCheck, adChoices); }
