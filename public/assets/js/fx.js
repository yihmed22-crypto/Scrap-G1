/* Home-page motion: rising embers, hero parallax, card spotlight. All of it is off for reduced-motion users. */
const reduce = () => window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

export function initFx() {
  if (reduce() || document.getElementById('embers')) return;
  spotlight();
  parallax();
  embers();
}

/* soft red light that follows the pointer inside cards */
function spotlight() {
  let raf = 0;
  document.addEventListener('pointermove', (e) => {
    if (raf || e.pointerType === 'touch') return;
    raf = requestAnimationFrame(() => {
      raf = 0;
      const el = e.target.closest && e.target.closest('.card,.value-card,.cta-banner,.guar-card');
      if (!el) return;
      const r = el.getBoundingClientRect();
      el.style.setProperty('--mx', (e.clientX - r.left) + 'px');
      el.style.setProperty('--my', (e.clientY - r.top) + 'px');
    });
  }, { passive: true });
}

/* hero background drifts slower than the page */
function parallax() {
  let ticking = false;
  const apply = () => {
    ticking = false;
    const bg = document.querySelector('.hero-bg');
    if (!bg) return;
    const y = Math.min(window.scrollY, 900);
    bg.style.transform = `translate3d(0,${(y * 0.22).toFixed(1)}px,0) scale(1.08)`;
  };
  window.addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(apply); } }, { passive: true });
}

/* a few glowing sparks floating up behind the content */
function embers() {
  const c = document.createElement('canvas');
  c.id = 'embers'; c.setAttribute('aria-hidden', 'true');
  const vig = document.querySelector('.vignette');
  if (vig && vig.parentNode) vig.parentNode.insertBefore(c, vig); else document.body.prepend(c);
  const ctx = c.getContext('2d');
  if (!ctx) return;
  let w = 0, h = 0, dpr = 1, parts = [], run = true, last = 0;
  const count = () => (window.innerWidth < 600 ? 22 : 46);
  const spawn = (fresh) => ({
    x: Math.random() * w, y: fresh ? Math.random() * h : h + 10,
    r: 0.6 + Math.random() * 1.8, vy: 12 + Math.random() * 26, vx: (Math.random() - 0.5) * 10,
    ph: Math.random() * 6.28, a: 0.25 + Math.random() * 0.55, hot: Math.random() < 0.25,
  });
  const resize = () => {
    dpr = Math.min(window.devicePixelRatio || 1, 2); w = window.innerWidth; h = window.innerHeight;
    c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    parts = Array.from({ length: count() }, () => spawn(true));
  };
  const frame = (t) => {
    if (!run) return;
    const dt = Math.min((t - last) / 1000 || 0.016, 0.05); last = t;
    ctx.clearRect(0, 0, w, h);
    for (let i = 0; i < parts.length; i++) {
      const p = parts[i];
      p.y -= p.vy * dt; p.x += (p.vx + Math.sin(t / 1400 + p.ph) * 8) * dt;
      if (p.y < -12) { parts[i] = spawn(false); continue; }
      const fade = Math.min(1, p.y / (h * 0.35));
      ctx.globalAlpha = p.a * fade;
      ctx.fillStyle = p.hot ? '#ff8a3d' : '#ff3b4e';
      ctx.shadowColor = p.hot ? '#ff6a2b' : '#e10a22'; ctx.shadowBlur = 8;
      ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 6.2832); ctx.fill();
    }
    requestAnimationFrame(frame);
  };
  document.addEventListener('visibilitychange', () => { run = !document.hidden; if (run) { last = performance.now(); requestAnimationFrame(frame); } });
  window.addEventListener('resize', resize);
  resize(); requestAnimationFrame(frame);
}
