// Entry point: scale the 1280 x 720 stage to the window, wire input, and run the frame loop.
import { Scene, W, H } from './scene.js';
import { buildModels } from './models.js';
import { LibraryAirLab } from './libraryui.js';
import { Catalogue } from './library.js';
import { Hands, startHands, HAND_EDGES } from './tracking.js';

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
  wsTitle: $('ws-title'), disclaimer: $('disclaimer'), attribution: $('attribution'),
  library: $('library'), libButtons: $('lib-buttons'), libDetail: $('lib-detail'), libCount: $('lib-count'), libMessage: $('lib-message'), libSearch: $('lib-search'),
}, catalogue);
// Make the left panel's own title sit under the header text, like the Python layout.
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
  if (e.target.tagName === 'INPUT') return;
  stage.setPointerCapture(e.pointerId); app.mouse('down', ...stagePoint(e));
});
stage.addEventListener('pointermove', e => app.mouse('move', ...stagePoint(e)));
stage.addEventListener('pointerup', e => app.mouse('up', ...stagePoint(e)));
stage.addEventListener('wheel', e => { e.preventDefault(); app.mouse('wheel', ...stagePoint(e), e.deltaY); }, { passive: false });
addEventListener('keydown', e => {
  if (e.target.tagName === 'INPUT' || e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.key === '/') e.preventDefault();
  app.key(e.key.toLowerCase());
});
addEventListener('pagehide', () => app.finishStroke());

// ---- hands ----
const video = $('video'), reader = new Hands();
let recognizer = null, stream = null, lastVideoTime = -1, nextDetection = 0, lastInference = 0, lastResult = null;

async function toggleHands() {
  if (app.handsLoading) return;
  if (app.handsOn) {
    stream?.getTracks().forEach(t => t.stop()); recognizer?.close(); recognizer = stream = null;
    app.handsOn = false; app.cursor = null; app.update([], performance.now() / 1000);
    app.inputStatus = 'Mouse: drag to rotate, scroll to zoom'; $('camera').classList.remove('live');
    skeleton.clearRect(0, 0, 221, 124); app.message = 'Camera off. Mouse control only.'; app.rebuildButtons(); app.renderLibrary(); return;
  }
  app.handsLoading = true; app.message = 'Starting the camera and loading hand tracking (about 8 MB the first time)…'; app.rebuildButtons(); app.renderLibrary();
  try {
    ({ recognizer, stream } = await startHands(video));
    app.handsOn = true; $('camera').classList.add('live');
    app.message = 'Hands on. Point and hold to choose; pinch and move to rotate.';
  } catch (e) {
    stream?.getTracks().forEach(t => t.stop()); stream = null;
    app.message = e.message || 'Hand tracking could not start.'; toast(app.message);
  } finally { app.handsLoading = false; app.rebuildButtons(); app.renderLibrary(); }
}

function drawSkeleton(result) {
  skeleton.clearRect(0, 0, 221, 124);
  for (const hand of result?.landmarks || []) {
    // The preview is mirrored, so mirror the points too.
    const pts = hand.map(p => [(1 - p.x) * 221, p.y * 124]);
    skeleton.strokeStyle = '#8febae'; skeleton.lineWidth = 1; skeleton.beginPath();
    for (const [a, b] of HAND_EDGES) { skeleton.moveTo(...pts[a]); skeleton.lineTo(...pts[b]); }
    skeleton.stroke(); skeleton.fillStyle = '#f6ca6c';
    for (const p of pts) { skeleton.beginPath(); skeleton.arc(p[0], p[1], 1.6, 0, 7); skeleton.fill(); }
  }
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
        app.update(reader.read(lastResult, app.strokeOwner), now); lastInference = now;
        drawSkeleton(lastResult);
      } catch (e) { console.warn('Hand tracking frame skipped:', e); }
      nextDetection = now + 1 / 30;
    }
    // Stale hands can never keep a gesture active.
    if (now - lastInference > 0.35) { app.update([], now); drawSkeleton(null); }
  }
  app.frame(dt, now, overlay, cursorCtx);
  requestAnimationFrame(loop);
}
requestAnimationFrame(loop);

// Like the desktop app, AirLab starts with hand control. The browser asks for the camera first;
// if it is refused, the mouse still works and "Use hands" tries again.
toggleHands();

// Expose for debugging in the console.
window.__airlab = { app, scene };
