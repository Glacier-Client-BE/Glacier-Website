// Home scenes: the screenshot tabs, the 3D bear and click-to-play YouTube players.
import { $, $$, reduce, fine, mk } from './util.js?v=20261115202833';

function tabs() {
  $$('[data-tabs]').forEach(root => {
    const btns = $$('[data-tab]', root), views = $$('[data-view]', root);
    btns.forEach(b => b.addEventListener('click', () => {
      btns.forEach(x => x.setAttribute('aria-pressed', String(x === b)));
      views.forEach(v => { v.classList.toggle('on', v.dataset.view === b.dataset.tab); const m = $('video', v); if (m) m.pause(); });
    }));
  });
}

// Every .bear-box becomes a stack of masked slices of the logo, forming a real 3D bear that turns.
function bears() {
  $$('.bear-box').forEach(box => {
    const n = 24;
    for (let i = 0; i < n; i++) { const l = mk('i', 'bear'); l.style.setProperty('--i', i); l.style.setProperty('--t', (i / (n - 1)).toFixed(3)); box.append(l); }
    // solid extrusion: depth is a fixed share of the logo size, spread over many hairline slices so no layer edges show
    box.style.setProperty('--dz', (-(box.offsetWidth * .15) / n).toFixed(3) + 'px');
    box.parentElement.classList.add('has-3d');
    const host = box.parentElement;
    let ry = 0, tilt = 0, tiltT = 0, tr = 0, raf = 0, phase = Math.random() * 6;
    const paint = () => { box.style.transform = `rotateX(${(8 + tilt).toFixed(2)}deg) rotateY(${(-22 + ry).toFixed(2)}deg)`; };
    paint();
    if (reduce) return;
    const t0 = performance.now();
    const idle = t => { ry = Math.sin((t - t0) / 3200 + phase) * 18; paint(); raf = requestAnimationFrame(idle); };
    new IntersectionObserver(([e]) => { cancelAnimationFrame(raf); if (e.isIntersecting) raf = requestAnimationFrame(idle); }).observe(host);
    if (fine) {
      host.addEventListener('pointermove', e => {
        const r = host.getBoundingClientRect();
        tiltT = (.5 - (e.clientY - r.top) / r.height) * 12; phase += ((e.clientX - r.left) / r.width - .5) * .02;
        cancelAnimationFrame(tr); tr = requestAnimationFrame(function ease() { tilt += (tiltT - tilt) * .12; paint(); if (Math.abs(tiltT - tilt) > .05) tr = requestAnimationFrame(ease); });
      });
    }
  });
}

// Click-to-play YouTube: nothing from youtube loads until the visitor presses play (privacy + speed).
function players() {
  $$('.yt').forEach(box => {
    const go = () => {
      const f = mk('iframe');
      f.src = `https://www.youtube-nocookie.com/embed/${box.dataset.yt}?autoplay=1&rel=0&modestbranding=1&playsinline=1`;
      f.title = box.dataset.title || 'Video';
      f.allow = 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; fullscreen';
      f.allowFullscreen = true;
      f.referrerPolicy = 'strict-origin-when-cross-origin';
      box.replaceChildren(f); box.classList.add('live');
    };
    box.addEventListener('click', go, { once: true });
  });
}

export function initScene() { tabs(); bears(); players(); }
