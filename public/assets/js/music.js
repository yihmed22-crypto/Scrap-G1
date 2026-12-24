/* Site-wide music player: a small floating button with play/pause, volume and mute.
   Browsers block autoplay, so it starts only after the visitor taps. The choice is remembered. */
import { h } from './util.js';
import { t, onLangChange } from './i18n.js';

const KEY = 'scrap_music';
const SRC = '/assets/audio/theme.mp3?v=3'; /* bump v when the track changes (bypasses old browser caches) */
const NS = 'http://www.w3.org/2000/svg';

function svg(paths) {
  const s = document.createElementNS(NS, 'svg');
  s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('class', 'mus-ico'); s.setAttribute('aria-hidden', 'true');
  s.setAttribute('fill', 'none'); s.setAttribute('stroke', 'currentColor'); s.setAttribute('stroke-width', '2');
  s.setAttribute('stroke-linecap', 'round'); s.setAttribute('stroke-linejoin', 'round');
  for (const d of paths) { const p = document.createElementNS(NS, 'path'); p.setAttribute('d', d); s.append(p); }
  return s;
}
const ICON = {
  note: () => svg(['M9 18V5l12-2v13', 'M9 18a3 3 0 1 1-6 0 3 3 0 0 1 6 0z', 'M21 16a3 3 0 1 1-6 0 3 3 0 0 1 6 0z']),
  play: () => svg(['M6 4l14 8-14 8z']),
  pause: () => svg(['M7 4v16', 'M17 4v16']),
  vol: () => svg(['M11 5L6 9H2v6h4l5 4z', 'M15.5 8.5a5 5 0 0 1 0 7', 'M19 5a9 9 0 0 1 0 14']),
  mute: () => svg(['M11 5L6 9H2v6h4l5 4z', 'M22 9l-6 6', 'M16 9l6 6']),
};

function load() {
  try { const v = JSON.parse(localStorage.getItem(KEY) || '{}'); return { on: !!v.on, vol: typeof v.vol === 'number' ? Math.min(1, Math.max(0, v.vol)) : 0.5, muted: !!v.muted }; }
  catch (e) { return { on: false, vol: 0.5, muted: false }; }
}
function save(s) { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) { /* private mode */ } }

export function initMusic() {
  if (document.getElementById('music-player')) return;
  const state = load();
  let audio = null, playing = false;

  const ensureAudio = () => {
    if (audio) return audio;
    audio = new Audio(); audio.loop = true; audio.preload = 'none'; audio.src = SRC;
    audio.addEventListener('play', () => { playing = true; paint(); });
    audio.addEventListener('pause', () => { playing = false; paint(); });
    audio.addEventListener('error', () => { playing = false; paint(); });
    applyVol(); return audio;
  };
  const applyVol = () => { if (audio) { audio.volume = state.vol; audio.muted = state.muted; } };

  const toggleBtn = h('button', { class: 'mus-toggle', type: 'button', 'aria-expanded': 'false', 'aria-controls': 'music-panel' });
  const playBtn = h('button', { class: 'mus-btn mus-play', type: 'button' });
  const muteBtn = h('button', { class: 'mus-btn', type: 'button' });
  const slider = h('input', { class: 'mus-range', type: 'range', min: '0', max: '100', step: '1', value: String(Math.round(state.vol * 100)) });
  const title = h('span', { class: 'mus-title' });
  const panel = h('div', { class: 'mus-panel', id: 'music-panel', hidden: true }, title, h('div', { class: 'mus-row' }, playBtn, muteBtn, slider));
  const root = h('div', { class: 'music', id: 'music-player' }, panel, toggleBtn);

  function paint() {
    root.classList.toggle('is-playing', playing);
    toggleBtn.replaceChildren(ICON.note());
    toggleBtn.setAttribute('aria-label', t('music.title'));
    playBtn.replaceChildren(playing ? ICON.pause() : ICON.play());
    playBtn.setAttribute('aria-label', playing ? t('music.pause') : t('music.play'));
    muteBtn.replaceChildren(state.muted || state.vol === 0 ? ICON.mute() : ICON.vol());
    muteBtn.setAttribute('aria-label', state.muted ? t('music.unmute') : t('music.mute'));
    slider.setAttribute('aria-label', t('music.volume'));
    title.textContent = t('music.title');
  }

  async function play() {
    const a = ensureAudio();
    try { await a.play(); state.on = true; save(state); } catch (e) { playing = false; paint(); }
  }
  function pause() { if (audio) audio.pause(); state.on = false; save(state); }

  toggleBtn.addEventListener('click', () => {
    const open = panel.hidden; panel.hidden = !open; toggleBtn.setAttribute('aria-expanded', String(open));
    if (open && !playing && !state.on) { /* first open: start on the visitor's tap */ play(); }
  });
  playBtn.addEventListener('click', () => (playing ? pause() : play()));
  muteBtn.addEventListener('click', () => { state.muted = !state.muted; save(state); applyVol(); paint(); });
  slider.addEventListener('input', () => { state.vol = Number(slider.value) / 100; if (state.vol > 0) state.muted = false; save(state); applyVol(); paint(); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !panel.hidden) { panel.hidden = true; toggleBtn.setAttribute('aria-expanded', 'false'); toggleBtn.focus(); } });
  document.addEventListener('pointerdown', (e) => { if (!panel.hidden && !root.contains(e.target)) { panel.hidden = true; toggleBtn.setAttribute('aria-expanded', 'false'); } });
  onLangChange(paint);

  paint();
  document.body.append(root);

  /* if the visitor had it on last time, resume on their first tap anywhere (autoplay is blocked until then) */
  if (state.on) {
    const resume = () => { document.removeEventListener('pointerdown', resume, true); document.removeEventListener('keydown', resume, true); if (state.on && !playing) play(); };
    document.addEventListener('pointerdown', resume, true); document.addEventListener('keydown', resume, true);
  }
}
