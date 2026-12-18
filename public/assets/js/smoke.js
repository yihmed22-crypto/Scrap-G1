/* Animated smoke + red light background (single canvas, pre-rendered sprites, paused when hidden). */

const rand = (a, b) => a + Math.random() * (b - a);

function hexToRgb(hex) {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex || '');
  if (!m) return [225, 10, 34];
  const n = parseInt(m[1], 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function makeSprite(rgb, density) {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const g = c.getContext('2d');
  for (let i = 0; i < 34; i++) {
    const a = rand(0, Math.PI * 2), d = rand(0, 78);
    const x = 128 + Math.cos(a) * d, y = 128 + Math.sin(a) * d, r = rand(28, 74);
    const grad = g.createRadialGradient(x, y, 0, x, y, r);
    grad.addColorStop(0, `rgba(${rgb[0]},${rgb[1]},${rgb[2]},${rand(0.08, 0.2) * density})`);
    grad.addColorStop(1, `rgba(${rgb[0]},${rgb[1]},${rgb[2]},0)`);
    g.fillStyle = grad;
    g.fillRect(0, 0, 256, 256);
  }
  return c;
}

export function createSmoke(canvas) {
  const ctx = canvas.getContext('2d');
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  const SCALE = 0.5; // render at half resolution: smoke is soft, this saves a lot of GPU/CPU
  let W = 0, H = 0, raf = 0, last = 0, running = false;
  let intensity = 0.6, glow = 0.6, accent = [225, 10, 34];
  let particles = [], sprites = [];
  const pointer = { x: 0.5, y: 0.35, tx: 0.5, ty: 0.35 };
  const lights = [
    { x: 0.18, y: 0.92, r: 0.55, ph: 0 }, { x: 0.82, y: 0.85, r: 0.5, ph: 2 }, { x: 0.5, y: 1.05, r: 0.7, ph: 4 },
  ];

  function buildSprites() {
    sprites = [
      makeSprite([170, 172, 184], 1), makeSprite([140, 142, 154], 1), makeSprite([200, 202, 212], 0.8),
      makeSprite(accent, 1.15), makeSprite(accent, 0.9),
    ];
  }

  function spawn(initial) {
    const red = Math.random() < 0.26;
    const size = rand(320, 760);
    return {
      s: red ? sprites[3 + (Math.random() < 0.5 ? 0 : 1)] : sprites[(Math.random() * 3) | 0],
      x: rand(-0.1, 1.1) * W, y: initial ? rand(0, 1.2) * H : H + size * 0.5,
      size, vx: rand(-9, 9), vy: -rand(8, 24), rot: rand(0, 6.28), vr: rand(-0.06, 0.06),
      a: rand(0.35, 0.75) * (red ? 0.8 : 1), life: initial ? rand(0, 1) : 0, dur: rand(18, 40),
    };
  }

  function configure({ smoke, glow: g, color } = {}) {
    if (smoke != null) intensity = Math.max(0, Math.min(1, smoke / 100));
    if (g != null) glow = Math.max(0, Math.min(1, g / 100));
    if (color) { accent = hexToRgb(color); buildSprites(); }
    const base = window.innerWidth < 700 ? 9 : 20;
    const count = Math.round(base * (0.3 + intensity * 1.1));
    if (!sprites.length) buildSprites();
    particles = intensity > 0 ? Array.from({ length: count }, () => spawn(true)) : [];
    if (reduce.matches || !running) draw(0);
  }

  function resize() {
    W = window.innerWidth; H = window.innerHeight;
    canvas.width = Math.ceil(W * SCALE); canvas.height = Math.ceil(H * SCALE);
  }

  function draw(dt) {
    ctx.setTransform(SCALE, 0, 0, SCALE, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const t = performance.now() / 1000;
    const [r, g, b] = accent;

    if (glow > 0) {
      ctx.globalCompositeOperation = 'lighter';
      for (const L of lights) {
        const k = 0.6 + 0.4 * Math.sin(t * 0.7 + L.ph);
        const R = L.r * Math.max(W, H);
        const grad = ctx.createRadialGradient(L.x * W, L.y * H, 0, L.x * W, L.y * H, R);
        grad.addColorStop(0, `rgba(${r},${g},${b},${0.28 * glow * k})`);
        grad.addColorStop(1, `rgba(${r},${g},${b},0)`);
        ctx.fillStyle = grad; ctx.fillRect(0, 0, W, H);
      }
      pointer.x += (pointer.tx - pointer.x) * 0.04; pointer.y += (pointer.ty - pointer.y) * 0.04;
      const px = pointer.x * W, py = pointer.y * H, pr = Math.max(W, H) * 0.3;
      const pg = ctx.createRadialGradient(px, py, 0, px, py, pr);
      pg.addColorStop(0, `rgba(${r},${g},${b},${0.16 * glow})`); pg.addColorStop(1, `rgba(${r},${g},${b},0)`);
      ctx.fillStyle = pg; ctx.fillRect(0, 0, W, H);
      ctx.globalCompositeOperation = 'source-over';
    }

    for (const p of particles) {
      p.life += dt / p.dur;
      p.x += p.vx * dt; p.y += p.vy * dt; p.rot += p.vr * dt;
      if (p.life >= 1 || p.y < -p.size) Object.assign(p, spawn(false));
      const fade = Math.sin(Math.min(1, Math.max(0, p.life)) * Math.PI);
      ctx.globalAlpha = p.a * Math.min(1, fade * 1.6) * (0.35 + intensity * 0.65);
      ctx.save();
      ctx.translate(p.x, p.y); ctx.rotate(p.rot);
      ctx.drawImage(p.s, -p.size / 2, -p.size / 2, p.size, p.size);
      ctx.restore();
    }
    ctx.globalAlpha = 1;
  }

  function frame(now) {
    raf = requestAnimationFrame(frame);
    const dt = (now - last) / 1000;
    if (dt < 0.022) return; // ~45fps cap
    last = now;
    draw(Math.min(dt, 0.1));
  }

  function start() {
    if (running || reduce.matches || document.hidden) return;
    running = true; last = performance.now(); raf = requestAnimationFrame(frame);
  }
  function stop() { running = false; cancelAnimationFrame(raf); }

  window.addEventListener('resize', () => { resize(); configure(); }, { passive: true });
  window.addEventListener('pointermove', (e) => { pointer.tx = e.clientX / window.innerWidth; pointer.ty = e.clientY / window.innerHeight; }, { passive: true });
  document.addEventListener('visibilitychange', () => (document.hidden ? stop() : start()));
  reduce.addEventListener && reduce.addEventListener('change', () => { if (reduce.matches) { stop(); draw(0); } else start(); });

  resize();
  return { configure, start, stop };
}
