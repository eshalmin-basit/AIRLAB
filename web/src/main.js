// Entry point: scale the 1280 x 720 stage to the window, wire input, and run the frame loop.
import { Scene, W, H } from './scene.js';
import { buildModels } from './models.js';
import { LibraryAirLab } from './libraryui.js';
import { Catalogue } from './library.js';
import { Hands, startHands, HAND_EDGES, REACH_X, REACH_Y, handSettings, setHandSettings } from './tracking.js';

const $ = id => document.getElementById(id);
const stage = $('stage');

function toast(text, ms = 6000) {
  let t = $('toast'); if (!t) { t = document.createElement('div'); t.id = 'toast'; document.body.append(t); }
  t.textContent = text; t.hidden = false; clearTimeout(toast.timer); toast.timer = setTimeout(() => { t.hidden = true; }, ms);
}

let scene;
try { scene = new Scene($('gl'), buildModels()); }
catch (e) { document.body.innerHTML = '<p style="padding:24px;font:16px system-ui;color:#eee">AirLab needs WebGL. Update your browser or graphics driver, or try Chrome or Edge.</p>'; throw e; }

const catalogue = new Catalogue();
await catalogue.init();
const app = new LibraryAirLab(scene, {
  buttons: $('buttons'), inspector: $('inspector'), challenge: $('challenge'), message: $('message'), status: $('status'),
  mode: $('mode'), modelName: $('model-name'), subtitle: $('subtitle'), onHands: () => toggleHands(),
  legend: $('legend'), camera: $('camera'),
  wsTitle: $('ws-title'), disclaimer: $('disclaimer'), attribution: $('attribution'),
  library: $('library'), libButtons: $('lib-buttons'), libDetail: $('lib-detail'), libCount: $('lib-count'), libMessage: $('lib-message'), libSearch: $('lib-search'),
}, catalogue);
const overlay = $('overlay').getContext('2d'), cursorCtx = $('cursor').getContext('2d'), skeleton = $('skeleton').getContext('2d');

// ---- fit the stage to the window ----
let scale = 1;
function fit() {
  scale = Math.min(innerWidth / W, innerHeight / H);
  stage.style.transform = `translate(${(innerWidth - W * scale) / 2}px, ${(innerHeight - H * scale) / 2}px) scale(${scale})`;
  const ratio = Math.min(2, scale * (devicePixelRatio || 1));
  scene.setSize(ratio);
  for (const [canvas, ctx] of [[$('overlay'), overlay], [$('cursor'), cursorCtx]]) {
    canvas.width = Math.round(W * ratio); canvas.height = Math.round(H * ratio); ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  }
}
addEventListener('resize', fit); fit();

// ---- mouse and keyboard ----
const stagePoint = e => { const r = stage.getBoundingClientRect(); return [(e.clientX - r.left) / scale, (e.clientY - r.top) / scale]; };
stage.addEventListener('pointerdown', e => {
  if (/^(INPUT|SELECT|BUTTON|OPTION)$/.test(e.target.tagName) || e.target.closest?.('#tutor-log, #hand-settings')) return;
  stage.setPointerCapture(e.pointerId); app.mouse('down', ...stagePoint(e));
});
stage.addEventListener('pointermove', e => app.mouse('move', ...stagePoint(e)));
stage.addEventListener('pointerup', e => app.mouse('up', ...stagePoint(e)));
stage.addEventListener('wheel', e => { if (e.target.closest?.('#tutor, #hand-settings')) return; e.preventDefault(); app.mouse('wheel', ...stagePoint(e), e.deltaY); }, { passive: false });
addEventListener('keydown', e => {
  if (/^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)) return;
  // Alt + Left / Right: back / forward between AirLab pages (the same as swiping).
  if (e.altKey && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) { e.preventDefault(); app.key(e.key === 'ArrowLeft' ? 'back' : 'forward'); return; }
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.key === '[' || e.key === ']') { changeSensitivity(e.key === ']' ? 1 : -1); return; }
  if (e.key === '/') e.preventDefault();
  app.key(e.key.toLowerCase());
});
addEventListener('pagehide', () => app.finishStroke());

// ---- hands and the camera window ----
const video = $('video'), reader = new Hands(), camera = $('camera'), camMsg = $('camera-msg'), camStatus = $('cam-status');
let recognizer = null, stream = null, lastVideoTime = -1, nextDetection = 0, lastInference = 0, lastResult = null, lastHands = [];
camera.addEventListener('pointerdown', e => { e.stopPropagation(); if (!e.target.closest('#cam-gear')) toggleHands(); });

// ---- hand control settings ----
const settings = $('hand-settings'), gear = $('cam-gear'), sens = $('sens'), smooth = $('smooth');
function showSettings() { sens.value = $('sens-val').textContent = handSettings.sensitivity; smooth.value = $('smooth-val').textContent = handSettings.smoothing; }
function placeSettings() { settings.style.left = camera.offsetLeft + camera.offsetWidth - 229 + 'px'; settings.style.top = Math.max(8, camera.offsetTop - settings.offsetHeight - 8) + 'px'; }
gear.addEventListener('click', e => {
  e.stopPropagation(); settings.hidden = !settings.hidden; gear.setAttribute('aria-expanded', String(!settings.hidden));
  if (!settings.hidden) { showSettings(); placeSettings(); }
});
sens.addEventListener('input', () => { setHandSettings({ sensitivity: sens.value }); showSettings(); });
smooth.addEventListener('input', () => { setHandSettings({ smoothing: smooth.value }); showSettings(); });
$('hand-reset').addEventListener('click', () => { setHandSettings({ sensitivity: 5, smoothing: 5 }); showSettings(); });
addEventListener('pointerdown', e => { if (!settings.hidden && !e.target.closest('#hand-settings, #cam-gear')) { settings.hidden = true; gear.setAttribute('aria-expanded', 'false'); } }, true);
function changeSensitivity(step) {
  setHandSettings({ sensitivity: handSettings.sensitivity + step }); showSettings();
  toast(`Hand sensitivity ${handSettings.sensitivity} / 10`, 1500);
}

function cameraMessage(text) { camMsg.textContent = text; }

async function toggleHands() {
  if (app.handsLoading) return;
  if (app.handsOn) {
    stream?.getTracks().forEach(t => t.stop()); recognizer?.close(); recognizer = stream = null;
    app.handsOn = false; app.cursor = null; app.update([], performance.now() / 1000);
    app.inputStatus = 'Mouse mode / drag + scroll'; camera.classList.remove('live');
    drawSkeleton(null); cameraMessage('Camera off. Click here to use your hands again.');
    app.message = 'Camera off. Mouse control only.'; app.rebuildButtons(); app.renderLibrary(); return;
  }
  app.handsLoading = true; cameraMessage('Starting the camera and loading hand tracking (about 8 MB the first time)…');
  camera.querySelector('.cam-btn').textContent = 'Starting…';
  try {
    ({ recognizer, stream } = await startHands(video));
    app.handsOn = true; camera.classList.add('live'); app.inputStatus = 'Waiting for hands';
    app.message = 'Hands on. Point and hold to choose; pinch and move to rotate.';
    app.libraryMessage = 'Hands on. Point at a subject or model and hold to choose. Pinch and drag the list to scroll.'; app.renderLibrary();
  } catch (e) {
    stream?.getTracks().forEach(t => t.stop()); stream = null;
    cameraMessage(e.message || 'Hand tracking could not start.'); toast(e.message || 'Hand tracking could not start.');
  } finally { app.handsLoading = false; camera.querySelector('.cam-btn').textContent = 'Allow camera'; }
}

// What the camera window says it sees, in the same words as the gesture guide.
function gestureName(hands) {
  if (!hands.length) return 'No hand in view';
  const pinches = hands.filter(h => h.pinch).length;
  if (pinches >= 2) return '🤏🤏 Two pinches';
  if (hands.filter(h => h.gesture === 'Open_Palm').length >= 2) return '🖐🖐 Two open hands';
  const h = hands.find(v => v.key === app.pointer.owner) || hands[0];
  if (h.pinch) return '🤏 Pinch';
  if (h.pointing) return '☝ Pointing';
  if (h.gesture === 'Open_Palm') return '🖐 Open hand';
  return '✋ Hand seen';
}

function drawSkeleton(result, hands = []) {
  const w = skeleton.canvas.width, ht = skeleton.canvas.height;
  skeleton.clearRect(0, 0, w, ht);
  if (!result) return;
  // The reach box: this part of the picture covers the whole AirLab screen.
  skeleton.setLineDash([5, 5]); skeleton.strokeStyle = 'rgba(233,237,231,.45)'; skeleton.lineWidth = 1.5;
  skeleton.strokeRect(REACH_X[0] * w, REACH_Y[0] * ht, (REACH_X[1] - REACH_X[0]) * w, (REACH_Y[1] - REACH_Y[0]) * ht);
  skeleton.setLineDash([]);
  (result.landmarks || []).forEach((hand, i) => {
    const h = hands[i], color = h?.pinch ? '#f6ca6c' : h?.pointing ? '#6D50FC' : '#e9ede7';
    // The preview is mirrored, so mirror the points too.
    const pts = hand.map(p => [(1 - p.x) * w, p.y * ht]);
    skeleton.strokeStyle = color; skeleton.lineWidth = 2.5; skeleton.beginPath();
    for (const [a, b] of HAND_EDGES) { skeleton.moveTo(...pts[a]); skeleton.lineTo(...pts[b]); }
    skeleton.stroke(); skeleton.fillStyle = color;
    for (const p of pts) { skeleton.beginPath(); skeleton.arc(p[0], p[1], 3, 0, 7); skeleton.fill(); }
    skeleton.beginPath(); skeleton.arc(...pts[8], 7, 0, 7); skeleton.lineWidth = 2; skeleton.stroke();
  });
}

// ---- frame loop ----
let last = performance.now();
function loop(t) {
  const now = t / 1000, dt = Math.min(0.1, (t - last) / 1000); last = t;
  if (app.handsOn && recognizer && video.readyState >= 2) {
    if (video.currentTime !== lastVideoTime && now >= nextDetection) {
      lastVideoTime = video.currentTime;
      try {
        lastResult = recognizer.recognizeForVideo(video, t);
        lastHands = reader.read(lastResult, app.strokeOwner, true, now);
        app.update(lastHands, now); lastInference = now;
        drawSkeleton(lastResult, lastHands);
      } catch (e) { console.warn('Hand tracking frame skipped:', e); }
      nextDetection = now + 1 / 30;
    }
    // Stale hands can never keep a gesture active.
    if (now - lastInference > 0.35) { app.update([], now); lastHands = []; drawSkeleton({ landmarks: [] }); }
    camStatus.textContent = `${gestureName(lastHands)}  ·  ${app.inputStatus}`;
  }
  app.frame(dt, now, overlay, cursorCtx);
  requestAnimationFrame(loop);
}
requestAnimationFrame(loop);

// Like the desktop app, AirLab starts with hand control: the browser asks for the camera
// straight away. If it is refused, the mouse still works and the camera window explains how to allow it.
navigator.permissions?.query({ name: 'camera' }).then(p => {
  if (p.state === 'denied') cameraMessage('The camera is blocked for this site. Click the camera icon in the address bar, choose Allow, then click here.');
  p.onchange = () => { if (p.state === 'granted' && !app.handsOn) toggleHands(); };
}).catch(() => {});
toggleHands();

// Expose for debugging in the console.
window.__airlab = { app, scene, drawSkeleton };
