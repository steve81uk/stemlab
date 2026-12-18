import WaveSurfer from 'https://unpkg.com/wavesurfer.js@7/dist/wavesurfer.esm.js';

const form = document.getElementById('upload-form');
const fileInput = document.getElementById('file');
const submit = document.getElementById('submit');
const status = document.getElementById('status');
const dropzone = document.getElementById('dropzone');
const result = document.getElementById('result');
const playBtn = document.getElementById('play');
const seek = document.getElementById('seek');
const clock = document.getElementById('clock');
const loopToggle = document.getElementById('loop');
const loopStart = document.getElementById('loop-start');
const loopEnd = document.getElementById('loop-end');

let stems = [];
let duration = 0;
let playing = false;
let timer = null;

const colours = ['#c8ff3d', '#ff4fa3', '#64d8ff', '#ffb84f', '#b78cff', '#69ffb0'];

function fmt(seconds) {
  if (!Number.isFinite(seconds)) return '0:00';
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60).toString().padStart(2, '0');
  return `${m}:${s}`;
}

function currentTime() {
  return stems.length ? stems[0].audio.currentTime : 0;
}

function seekAll(time) {
  const safe = Math.max(0, Math.min(time, duration || time));
  stems.forEach(({ audio }) => { audio.currentTime = safe; });
  seek.value = duration ? String((safe / duration) * 1000) : '0';
  clock.textContent = fmt(safe);
}

function applyMix() {
  const anySolo = stems.some((stem) => stem.solo);
  stems.forEach((stem) => {
    const audible = anySolo ? stem.solo : !stem.muted;
    stem.audio.muted = !audible;
    stem.audio.volume = stem.volume;
  });
}

async function playAll() {
  if (!stems.length) return;
  if (playing) {
    stems.forEach(({ audio }) => audio.pause());
    playing = false;
    playBtn.textContent = '▶ Play all';
    return;
  }
  const start = Math.min(currentTime(), Math.max(0, duration - 0.05));
  stems.forEach(({ audio }) => { audio.currentTime = start; });
  await Promise.all(stems.map(({ audio }) => audio.play().catch(() => {})));
  playing = true;
  playBtn.textContent = '❚❚ Pause';
}

function tick() {
  if (!stems.length) return;
  const t = currentTime();
  const end = Number(loopEnd.value) || duration;
  const start = Number(loopStart.value) || 0;

  if (loopToggle.checked && end > start && t >= end) {
    seekAll(start);
    return;
  }

  seek.value = duration ? String((t / duration) * 1000) : '0';
  clock.textContent = fmt(t);
}

function clearDeck() {
  if (timer) clearInterval(timer);
  stems.forEach(({ ws, audio }) => {
    try { ws.destroy(); } catch (_) {}
    audio.pause();
    audio.remove();
  });
  stems = [];
  document.getElementById('stems').innerHTML = '';
}

function makeStem(stem, index) {
  const article = document.createElement('article');
  article.className = 'stem';
  article.innerHTML = `
    <div class="stem-name"><span class="swatch" style="background:${colours[index % colours.length]}"></span>${stem.name}</div>
    <div class="wave"></div>
    <div class="stem-controls">
      <button class="toggle mute" type="button">MUTE</button>
      <button class="toggle solo" type="button">SOLO</button>
      <input type="range" min="0" max="1" step="0.01" value="1" aria-label="${stem.name} level">
    </div>`;

  const audio = new Audio(stem.url);
  audio.preload = 'auto';
  audio.crossOrigin = 'anonymous';
  document.body.appendChild(audio);

  const ws = WaveSurfer.create({
    container: article.querySelector('.wave'),
    media: audio,
    height: 54,
    waveColor: '#3a404d',
    progressColor: colours[index % colours.length],
    cursorColor: '#f0f2f7',
    barWidth: 2,
    barGap: 2,
    barRadius: 2,
  });

  const state = { ...stem, audio, ws, muted: false, solo: false, volume: 1 };
  const muteBtn = article.querySelector('.mute');
  const soloBtn = article.querySelector('.solo');
  const level = article.querySelector('input[type=range]');

  muteBtn.addEventListener('click', () => {
    state.muted = !state.muted;
    muteBtn.classList.toggle('on', state.muted);
    applyMix();
  });

  soloBtn.addEventListener('click', () => {
    state.solo = !state.solo;
    soloBtn.classList.toggle('on', state.solo);
    applyMix();
  });

  level.addEventListener('input', () => {
    state.volume = Number(level.value);
    applyMix();
  });

  document.getElementById('stems').appendChild(article);
  return state;
}

function render(data) {
  clearDeck();
  duration = data.duration || 0;
  document.getElementById('track-title').textContent = data.title;
  document.getElementById('bpm').textContent = data.bpm || '—';
  document.getElementById('key').textContent = data.key || '—';
  document.getElementById('duration').textContent = fmt(duration);
  document.getElementById('stem-count').textContent = data.stems.length;
  loopEnd.value = duration ? duration.toFixed(1) : '0';
  stems = data.stems.map(makeStem);
  result.classList.remove('hidden');
  timer = setInterval(tick, 200);
  applyMix();
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (!fileInput.files.length) return;
  submit.disabled = true;
  status.textContent = 'Separating stems. On CPU this can take a few minutes…';
  const body = new FormData();
  body.append('file', fileInput.files[0]);

  try {
    const response = await fetch('/api/separate', { method: 'POST', body });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.detail || 'Separation failed');
    status.textContent = `Done — ${payload.stems.length} stems created.`;
    render(payload);
    result.scrollIntoView({ behavior: 'smooth', block: 'start' });
  } catch (error) {
    status.textContent = `Error: ${error.message}`;
  } finally {
    submit.disabled = false;
  }
});

playBtn.addEventListener('click', playAll);
seek.addEventListener('input', () => {
  const time = (Number(seek.value) / 1000) * duration;
  seekAll(time);
});

['dragenter', 'dragover'].forEach((name) => dropzone.addEventListener(name, (event) => {
  event.preventDefault();
  dropzone.classList.add('drag');
}));
['dragleave', 'drop'].forEach((name) => dropzone.addEventListener(name, (event) => {
  event.preventDefault();
  dropzone.classList.remove('drag');
}));
dropzone.addEventListener('drop', (event) => {
  if (event.dataTransfer.files.length) {
    fileInput.files = event.dataTransfer.files;
    status.textContent = `Ready: ${event.dataTransfer.files[0].name}`;
  }
});
