'use strict';
// relicmix playground: loads the real relicmix modules into Pyodide and drives them through bridge.py.

const MODULES = ['relicmix.py', 'remix.py', 'loops.py', 'chain.py', 'chimera.py'];
const EXAMPLES = [
  ['observatory.rmx', 'Punched-Card Observatory (live Earth)', ''],
  ['euclid.rmx', 'Euclid GCD, 300 BC', ''],
  ['babylon.rmx', 'Babylonian square root', ''],
  ['collatz.rmx', 'Collatz 27', ''],
  ['sieve.rmx', 'Sieve of Eratosthenes', ''],
  ['sums.rmx', 'Sums and squares', ''],
  ['loops_demo.rmx', 'Loops in four eras', ''],
  ['oxo1952.rmx', 'OXO-1952 (game)', '1,2,4,9'],
  ['zelda1957.rmx', 'ZELDA-1957 (game)', 'S,D,D,D,D,W,A,A,W,W,D'],
  ['doom1962.rmx', 'DOOM-1962 (game)', 'W,W,W,W,W,W,D,W,W,W'],
  ['snake1958.rmx', 'SNAKE-1958 (game)', 'D,D,D,D,S,S,A,A,A,A,A,W,W,W'],
];
// Yggdrasil publishes one hourly snapshot of 19 public feeds; it allows cross-origin reads.
const FEEDS_URL = 'https://steve81uk.github.io/yggdrasil-observatory/data/feeds.js';
const ERAS = ['ASSEMBLY 1951', 'FLOW-MATIC 1955', 'FORTRAN 1957', 'LISP 1958', 'COBOL 1960', 'ALGOL 1960', 'APL 1962'];

const $ = (id) => document.getElementById(id);
const code = $('code'), paint = $('paint'), inputs = $('inputs'), status = $('status');
let py = null, bridge = null, lastRemix = null, paintTimer = 0, earthVars = {}, lastPlayed = [], audio = null, playing = null;
const preset = () => JSON.stringify(earthVars);

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const eraClass = (e) => 'e-' + e.split(' ')[0];
const setStatus = (t, err) => { status.textContent = t; status.classList.toggle('err', !!err); };
const inputList = () => inputs.value.split(',').map((s) => s.trim()).filter(Boolean);
const call = (fn, ...args) => JSON.parse(bridge[fn](...args));

function eraLines(src) {
  if (!bridge) return src.split('\n').map(() => 'COMMENT');
  return call('line_eras', src);
}

function colour(src) {
  const eras = eraLines(src);
  return src.split('\n').map((l, i) => `<span class="l ${eraClass(eras[i])}">${esc(l) || ' '}</span>`).join('');
}

function repaint() {
  paint.innerHTML = colour(code.value) + '<span class="l"> </span>';
  paint.scrollTop = code.scrollTop;
  paint.scrollLeft = code.scrollLeft;
}

function mixHTML(eras) {
  const total = Object.values(eras).reduce((a, b) => a + b, 0);
  if (!total) return '';
  const order = ERAS.filter((e) => eras[e]);
  const bar = order.map((e) => `<i class="${eraClass(e)}" style="flex:${eras[e]}" title="${e}: ${eras[e]}"></i>`).join('');
  const key = order.map((e) => `<span class="${eraClass(e)}"><b>${esc(e)}</b> ${eras[e]} (${Math.round(100 * eras[e] / total)}%)</span>`).join('');
  return `<div class="mixkey" style="margin-top:.6rem">Era mix, statements executed: ${total}</div><div class="mixbar">${bar}</div><div class="mixkey">${key}</div>`;
}

function run() {
  if (!bridge) return;
  const t0 = performance.now();
  const r = call('run', code.value, JSON.stringify(inputList()), $('trace').checked, preset());
  lastPlayed = r.played;
  const ms = Math.round(performance.now() - t0);
  const lines = r.out.map((l) => (l.startsWith('  [') ? `<span class="trace">${esc(l)}</span>` : esc(l)));
  if (r.error) lines.push(`<span class="err">ERROR ${esc(r.error)}</span>`);
  const out = $('out');
  const n = Object.keys(r.env).length;
  out.innerHTML = lines.join('\n') || `<span class="trace">(no DISPLAY output. The program finished with ${n} variable${n === 1 ? '' : 's'}: see the Variables tab)</span>`;
  out.scrollTop = out.scrollHeight;
  $('mix').innerHTML = mixHTML(r.eras);
  $('vars').tBodies[0].innerHTML = Object.entries(r.env).map(([k, v]) => `<tr><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join('');
  setStatus(r.error ? 'Stopped with an error' : `Ran in ${ms} ms` + (r.left ? `, ${r.left} input(s) unused` : ''), !!r.error);
}

function remix() {
  if (!bridge) return;
  const mode = $('mode').value;
  const r = call('transform', code.value, mode, $('target').value, $('seed').value, $('rate').value, JSON.stringify(inputList()), preset());
  const v = $('verdict');
  if (r.error) {
    v.innerHTML = `<span class="bad">✗ ${esc(r.error)}</span>`;
    $('remixed').innerHTML = ''; $('remixmix').innerHTML = ''; $('adopt').hidden = true; lastRemix = null;
    return;
  }
  lastRemix = r.code;
  const changed = r.code !== code.value;
  v.innerHTML = r.verified
    ? `<span class="ok">✓ Same final variables and same output${changed ? '' : ' (nothing to rewrite)'}</span>`
    : `<span class="bad">✗ Behaviour differs${r.after.error ? ': ' + esc(r.after.error) : ''}</span>`;
  $('remixed').innerHTML = colour(r.code);
  $('remixmix').innerHTML = mixHTML(r.after.eras);
  $('adopt').hidden = !changed;
}

function hop() {
  if (!bridge) return;
  const path = $('path').value.split(',').map((s) => s.trim().toLowerCase()).filter(Boolean);
  const bad = path.filter((p) => !['fortran', 'cobol', 'algol', 'assembly', 'lisp'].includes(p));
  if (bad.length) { $('hops').innerHTML = `<li class="bad">Unknown era: ${esc(bad.join(', '))}</li>`; return; }
  const hops = call('hops', code.value, JSON.stringify(path), JSON.stringify(inputList()), preset());
  $('hops').innerHTML = hops.map((h) => `<li><details><summary>${h.verified ? '<span class="ok">✓</span>' : '<span class="bad">✗</span>'} ${esc(h.target.toUpperCase())}${h.error ? ' <span class="bad">' + esc(h.error) + '</span>' : ''}</summary><pre class="code">${colour(h.code)}</pre></details></li>`).join('');
  const all = hops.length === path.length && hops.every((h) => h.verified);
  setStatus(all ? `All ${hops.length} hops behave the same` : 'A hop changed the behaviour', !all);
}

async function loadExample(file) {
  const ex = EXAMPLES.find((e) => e[0] === file);
  if (file === 'observatory.rmx' && !Object.keys(earthVars).length) await loadEarth(false);
  const res = await fetch('../' + file);
  code.value = await res.text();
  inputs.value = ex ? ex[2] : '';
  repaint();
  run();
}

// Share links carry the program and inputs in the URL fragment, so nothing is sent to any server.
const b64 = (s) => btoa(String.fromCharCode(...new TextEncoder().encode(s))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const unb64 = (s) => new TextDecoder().decode(Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), (c) => c.charCodeAt(0)));

function fromHash() {
  const h = new URLSearchParams(location.hash.slice(1));
  if (!h.get('p')) return false;
  try {
    code.value = unb64(h.get('p'));
    inputs.value = h.get('i') || '';
    $('example').value = '';
    return true;
  } catch (e) {
    return false;
  }
}

async function share() {
  const url = location.href.split('#')[0] + '#p=' + b64(code.value) + (inputs.value ? '&i=' + encodeURIComponent(inputs.value) : '');
  history.replaceState(null, '', url);
  try { await navigator.clipboard.writeText(url); setStatus('Link copied'); } catch (e) { setStatus('Link is in the address bar'); }
}

function showEarth(label) {
  const keys = Object.keys(earthVars);
  $('earth').innerHTML = keys.length
    ? `<b>${esc(label)}</b> ${keys.map((k) => `<span>${esc(k)} <i>${esc(Array.isArray(earthVars[k]) ? '[' + earthVars[k].length + ' values]' : earthVars[k])}</i></span>`).join(' ')}
       <button id="earthoff" title="Stop giving programs these variables">✕</button>
       <div class="hint">From the <a href="https://steve81uk.github.io/yggdrasil-observatory/credits.html">Yggdrasil observatory</a> feeds: NOAA SWPC, USGS, NASA JPL and FIRMS, Open-Meteo, adsb.lol (ODbL), AIS. Every program can read these variables.</div>`
    : '';
  const off = $('earthoff');
  if (off) off.addEventListener('click', () => { earthVars = {}; showEarth(''); run(); });
}

async function loadEarth(live) {
  try {
    if (!live) throw new Error('sample');
    setStatus('Fetching live Earth…');
    const res = await fetch(FEEDS_URL, { cache: 'no-store' });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    earthVars = call('earth', await res.text());
    showEarth('Live Earth, ' + earthVars.FEEDTIME);
  } catch (err) {
    earthVars = await (await fetch('earth_sample.json')).json();
    showEarth((live ? 'Live feed unreachable, using the saved snapshot of ' : 'Saved snapshot of ') + earthVars.FEEDTIME);
  }
}

// The soundtrack: every executed statement is one note, voiced by its era.
const VOICES = {
  'ASSEMBLY 1951': ['square', 110, 0.05], 'FLOW-MATIC 1955': ['triangle', 523, 0.12], 'FORTRAN 1957': ['sawtooth', 220, 0.04],
  'LISP 1958': ['sine', 880, 0.1], 'COBOL 1960': ['triangle', 165, 0.14], 'ALGOL 1960': ['square', 330, 0.035], 'APL 1962': ['sine', 659, 0.1],
};
const SCALE = [0, 2, 4, 7, 9, 12, 14, 16];

function stopListening() {
  if (playing) { clearTimeout(playing); playing = null; }
  $('listen').textContent = '♪ Listen';
}

function listen() {
  if (playing) { stopListening(); return; }
  const notes = lastPlayed.filter((e) => VOICES[e]).slice(0, 240);
  if (!notes.length) { setStatus('Run a program first'); return; }
  audio = audio || new (window.AudioContext || window.webkitAudioContext)();
  const step = notes.length > 120 ? 0.09 : 0.14, counters = {};
  let i = 0;
  $('listen').textContent = '■ Stop';
  const tick = () => {
    const t0 = audio.currentTime + 0.05;
    for (let k = 0; k < 8 && i < notes.length; k++, i++) {
      const era = notes[i], [type, base, vol] = VOICES[era];
      const n = counters[era] = (counters[era] || 0) + 1;
      const osc = audio.createOscillator(), gain = audio.createGain(), t = t0 + k * step;
      osc.type = type;
      osc.frequency.value = base * Math.pow(2, SCALE[(n * 3 + i) % SCALE.length] / 12);
      gain.gain.setValueAtTime(vol, t);
      gain.gain.exponentialRampToValueAtTime(0.0001, t + step * 1.8);
      osc.connect(gain).connect(audio.destination);
      osc.start(t); osc.stop(t + step * 2);
    }
    if (i < notes.length) playing = setTimeout(tick, step * 8 * 1000);
    else playing = setTimeout(stopListening, step * 8 * 1000);
  };
  tick();
}

function wire() {
  const sel = $('example');
  sel.innerHTML = '<option value="">(your program)</option>' + EXAMPLES.map(([f, name]) => `<option value="${f}">${esc(name)}</option>`).join('');
  sel.addEventListener('change', () => sel.value && loadExample(sel.value));
  $('legend').innerHTML = ERAS.map((e) => `<span class="${eraClass(e)}">${e}</span>`).join('');
  code.addEventListener('input', () => { clearTimeout(paintTimer); paintTimer = setTimeout(repaint, 60); });
  code.addEventListener('scroll', () => { paint.scrollTop = code.scrollTop; paint.scrollLeft = code.scrollLeft; });
  code.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); run(); }
    if (e.key === 'Tab') { e.preventDefault(); document.execCommand('insertText', false, '    '); }
  });
  $('run').addEventListener('click', run);
  $('listen').addEventListener('click', listen);
  $('earthbtn').addEventListener('click', async () => { await loadEarth(true); run(); });
  $('trace').addEventListener('change', run);
  $('share').addEventListener('click', share);
  $('doremix').addEventListener('click', remix);
  $('dochain').addEventListener('click', hop);
  $('dice').addEventListener('click', () => { $('seed').value = Math.floor(Math.random() * 10000); remix(); });
  $('adopt').addEventListener('click', () => { if (lastRemix) { code.value = lastRemix; repaint(); run(); showTab('out'); } });
  $('mode').addEventListener('change', () => {
    const chim = $('mode').value === 'chimera';
    $('target-wrap').hidden = chim; $('seed-wrap').hidden = !chim; $('rate-wrap').hidden = !chim; $('dice').hidden = !chim;
    if ($('mode').value === 'statements' && $('target').value === 'fortran') $('target').value = 'cobol';
    $('target').querySelector('[value=fortran]').disabled = $('mode').value === 'statements';
  });
  $('keys').addEventListener('click', (e) => {
    const k = e.target.dataset && e.target.dataset.k;
    if (!k) return;
    const list = inputList();
    if (k === 'undo') list.pop(); else if (k === 'clear') list.length = 0; else list.push(k);
    inputs.value = list.join(',');
    run();
  });
  document.querySelectorAll('.tabs button').forEach((b) => b.addEventListener('click', () => showTab(b.dataset.tab)));
}

function showTab(name) {
  document.querySelectorAll('.tabs button').forEach((b) => b.classList.toggle('on', b.dataset.tab === name));
  document.querySelectorAll('.tab').forEach((t) => t.classList.toggle('on', t.id === 'tab-' + name));
}

async function boot() {
  wire();
  const shared = fromHash();
  if (!shared) $('example').value = 'observatory.rmx';
  try {
    py = await loadPyodide();
    setStatus('Loading relicmix…');
    const files = MODULES.map((f) => ['../' + f, f]).concat([['bridge.py', 'bridge.py']]);
    await Promise.all(files.map(async ([url, name]) => {
      const res = await fetch(url);
      if (!res.ok) throw new Error('could not fetch ' + url);
      py.FS.writeFile(name, await res.text());
    }));
    bridge = py.pyimport('bridge');
    ['run', 'doremix', 'dochain'].forEach((id) => { $(id).disabled = false; });
    setStatus('Ready');
    if (shared) { repaint(); run(); } else await loadExample('observatory.rmx');
  } catch (err) {
    setStatus('Could not start Python: ' + err.message, true);
  }
}

boot();
