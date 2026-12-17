// Hand tracking in the browser, ported from airlab_tracking.py and airlab_controls.py.
// The camera picture and hand points never leave this device.
import { W, H } from './scene.js';

// Reach box: the part of the camera picture (fractions) that maps to the whole screen,
// so the bottom toolbar is reachable with the whole hand still in view.
export const REACH_X = [0.10, 0.90];
export const REACH_Y = [0.06, 0.72];
export const screenPoint = (x, y) => [
  (x - REACH_X[0]) / (REACH_X[1] - REACH_X[0]) * W,
  (y - REACH_Y[0]) / (REACH_Y[1] - REACH_Y[0]) * H,
];

const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

/** Adaptive low-pass filter: steady when you move slowly, fast when you move fast. */
export class OneEuro {
  constructor(minCutoff = 1.6, beta = 0.015, dCutoff = 1) { this.minCutoff = minCutoff; this.beta = beta; this.dCutoff = dCutoff; this.reset(); }
  reset() { this.t = null; this.x = null; this.dx = 0; }
  static alpha(cutoff, dt) { const tau = 1 / (2 * Math.PI * cutoff); return 1 / (1 + tau / dt); }
  filter(x, t) {
    if (this.t === null) { this.t = t; this.x = x; this.dx = 0; return x; }
    const dt = Math.max(t - this.t, 1e-3);
    const d = (x - this.x) / dt;
    const ad = OneEuro.alpha(this.dCutoff, dt);
    this.dx = ad * d + (1 - ad) * this.dx;
    const a = OneEuro.alpha(this.minCutoff + this.beta * Math.abs(this.dx), dt);
    this.x = a * x + (1 - a) * this.x; this.t = t;
    return this.x;
  }
}

/** Smooth a stroke with bounded quadratic curves, keeping both ends. */
export function smoothInk(points) {
  if (points.length < 3) return points.map(p => [...p]);
  const mid = points.slice(0, -1).map((p, i) => p.map((v, k) => (v + points[i + 1][k]) / 2));
  const out = [[...points[0]]];
  for (let i = 0; i < mid.length - 1; i++) {
    for (let s = 0; s < 5; s++) {
      const t = s / 4;
      out.push(mid[i].map((v, k) => (1 - t) ** 2 * v + 2 * (1 - t) * t * points[i + 1][k] + t * t * mid[i + 1][k]));
    }
  }
  out.push([...points[points.length - 1]]);
  return out;
}

// ---- reading gestures from the 21 landmarks ----

const px = (lm, i) => [lm[i].x * W, lm[i].y * H];
const d = (lm, i, j) => dist(px(lm, i), px(lm, j));
function fingerUp(lm, tip, pip, ratio = 1.1) {
  const w = px(lm, 0);
  return dist(px(lm, tip), w) > dist(px(lm, pip), w) * ratio;
}
function isPointing(lm, penDown) {
  const others = [[12, 10], [16, 14], [20, 18]].filter(([t, p]) => fingerUp(lm, t, p, 1.1)).length;
  return penDown ? fingerUp(lm, 8, 6, 1.0) && others <= 1 : fingerUp(lm, 8, 6, 1.1) && others === 0;
}

export class Hands {
  constructor() { this.pinches = new Map(); }

  /** MediaPipe result -> simple hand records in screen pixels. `mirror` flips x like a mirror. */
  read(result, penKey = null, mirror = true) {
    const hands = [];
    const handedness = result.handedness || result.handednesses || [];
    (result.landmarks || []).forEach((raw, index) => {
      const lm = raw.map(p => ({ x: mirror ? 1 - p.x : p.x, y: p.y, z: p.z }));
      let label = handedness[index]?.[0]?.categoryName || String(index);
      if (hands.some(h => h.key === label)) label += index;
      const point = i => screenPoint(lm[i].x, lm[i].y);
      const palm = Math.max(d(lm, 5, 17), d(lm, 0, 9), 20);
      const ratio = d(lm, 4, 8) / palm;
      const pinch = ratio < (this.pinches.get(label) ? 0.47 : 0.30);
      this.pinches.set(label, pinch);
      const [index_, middle, ringUp, pinky] = [[8, 6], [12, 10], [16, 14], [20, 18]].map(([t, p]) => fingerUp(lm, t, p));
      let gesture = index_ && middle && ringUp && pinky ? 'Open_Palm' : null;
      const top = result.gestures?.[index]?.[0];
      if (top && top.score > 0.7 && top.categoryName === 'Open_Palm') gesture = 'Open_Palm';
      if (pinch) gesture = null;
      const tip = point(8), thumb = point(4);
      hands.push({
        key: label, tip, pinchPoint: [(tip[0] + thumb[0]) / 2, (tip[1] + thumb[1]) / 2], palm: point(9),
        pinch, pointing: isPointing(lm, label === penKey) && !pinch, gesture,
        fingerSpan: ratio, zoomPose: !middle && !ringUp && !pinky, landmarks: lm,
      });
    });
    const live = new Set(hands.map(h => h.key));
    for (const k of [...this.pinches.keys()]) if (!live.has(k)) this.pinches.delete(k);
    return hands;
  }
}

// ---- turning hands into a cursor and selections ----

export class GesturePointer {
  constructor() { this.filters = [new OneEuro(3.0, 0.03), new OneEuro(3.0, 0.03)]; this.owner = null; this.lastSeen = -100; this.point = null; this.pinched = false; }
  update(hand, now) {
    // Clamp to the screen: overshooting the edge still lands on edge buttons.
    const raw = [clamp(hand.tip[0], 0, W - 1), clamp(hand.tip[1], 0, H - 1)];
    const lock = hand.pinch && !this.pinched && hand.key === this.owner && now - this.lastSeen < 0.22 && this.point && dist(raw, this.point) < 80;
    this.pinched = hand.pinch;
    if (lock) { this.lastSeen = now; return [...this.point]; }
    if (hand.key !== this.owner || now - this.lastSeen > 0.25 || (this.point && dist(raw, this.point) > 250)) this.filters.forEach(f => f.reset());
    this.owner = hand.key; this.lastSeen = now;
    this.point = raw.map((v, k) => this.filters[k].filter(v, now));
    return [...this.point];
  }
}

export function stickyHit(point, buttons, previous = null, margin = 9) {
  if (!point) return null;
  const [x, y] = point;
  for (const b of buttons) {
    const [a, top, w, h] = b.box;
    if (b.id === previous && a - margin <= x && x <= a + w + margin && top - margin <= y && y <= top + h + margin) return b.id;
  }
  return buttons.find(b => b.box[0] <= x && x <= b.box[0] + b.box[2] && b.box[1] <= y && y <= b.box[1] + b.box[3])?.id ?? null;
}

export class DwellSelection {
  constructor() { this.reset(); }
  reset() { this.target = null; this.elapsed = 0; this.progress = 0; this.latched = null; this.owner = null; this.lastSeen = -100; this.lastTime = null; this.paused = false; }
  miss(now) { this.paused = true; if (now - this.lastSeen > 0.22) this.reset(); }
  update(target, pointing, pinchRise, now, owner, duration = 0.32) {
    if (owner !== this.owner || now - this.lastSeen > 0.22) this.reset();
    const dt = this.lastTime === null || this.paused ? 0 : clamp(now - this.lastTime, 0, 0.18);
    this.lastTime = now; this.paused = false; this.owner = owner;
    if (target === null) { this.miss(now); return false; }
    this.lastSeen = now;
    if (target !== this.target) { this.target = target; this.elapsed = 0; this.progress = 0; this.latched = null; }
    else if (pointing) this.elapsed += dt;
    this.progress = Math.min(1, this.elapsed / duration);
    const fire = this.latched !== target && (pinchRise || (pointing && this.progress >= 1));
    if (fire) this.latched = target;
    return fire;
  }
}

export class SmoothZoom {
  constructor() { this.reset(); }
  reset() { this.signature = null; this.last = -100; this.anchor = null; this.startZoom = 1; this.filter = new OneEuro(2.0, 0.025); }
  update(signature, distance, zoom, now) {
    if (!Number.isFinite(distance) || distance <= 0) { this.reset(); return zoom; }
    if (signature !== this.signature || now - this.last > 0.25) {
      this.reset(); this.signature = signature; this.last = now; this.anchor = distance; this.startZoom = zoom; this.filter.filter(distance, now); return zoom;
    }
    const dt = clamp(now - this.last, 0, 0.15); this.last = now;
    let ratio = this.filter.filter(distance, now) / this.anchor;
    if (Math.abs(Math.log(ratio)) < 0.025) ratio = 1;
    const target = clamp(this.startZoom * ratio, 0.55, 2.2);
    const step = clamp(Math.log(target / zoom) * (1 - Math.exp(-dt * 14)), -dt * 2.5, dt * 2.5);
    return clamp(zoom * Math.exp(step), 0.55, 2.2);
  }
}

// ---- camera + MediaPipe ----

const TASKS = 'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14';
const MODEL = 'https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task';

/** Ask for the camera and load the hand model. Throws a friendly Error on failure. */
export async function startHands(video) {
  if (!navigator.mediaDevices?.getUserMedia) throw new Error('This browser cannot use a camera here. Open the site over https in Chrome, Edge or Safari.');
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 360, facingMode: 'user' }, audio: false });
  } catch (e) {
    throw new Error(e.name === 'NotAllowedError' ? 'Camera permission was refused. Allow the camera in the address bar, then try again.' : 'No camera found, or another app is using it.');
  }
  video.srcObject = stream; await video.play();
  const { FilesetResolver, GestureRecognizer } = await import(`${TASKS}/vision_bundle.mjs`);
  const files = await FilesetResolver.forVisionTasks(`${TASKS}/wasm`);
  const options = delegate => ({
    baseOptions: { modelAssetPath: MODEL, delegate }, runningMode: 'VIDEO', numHands: 2,
    minHandDetectionConfidence: 0.5, minHandPresenceConfidence: 0.5, minTrackingConfidence: 0.5,
  });
  let recognizer;
  try { recognizer = await GestureRecognizer.createFromOptions(files, options('GPU')); }
  catch { recognizer = await GestureRecognizer.createFromOptions(files, options('CPU')); }
  return { recognizer, stream };
}

export const HAND_EDGES = [[0, 1], [1, 2], [2, 3], [3, 4], [0, 5], [5, 6], [6, 7], [7, 8], [5, 9], [9, 10], [10, 11], [11, 12], [9, 13], [13, 14], [14, 15], [15, 16], [13, 17], [0, 17], [17, 18], [18, 19], [19, 20]];

/**
 * A quick sideways sweep of one open hand: 'left' or 'right'.
 * Needs a big, fast, mostly horizontal move (not pinching or pointing), so normal hand
 * movement never triggers it. The hand swinging back is ignored for a moment.
 */
export class SwipeDetector {
  constructor({ distance = 320, window = 0.45, cooldown = 0.9, settle = 1.4 } = {}) {
    Object.assign(this, { distance, window, cooldown, settle });
    this.samples = []; this.key = null; this.until = -10; this.blocked = null; this.blockedUntil = -10;
  }

  reset() { this.samples = []; }

  update(hands, now, enabled = true) {
    if (!enabled || hands.length !== 1) { this.samples = []; return null; }
    const h = hands[0];
    if (h.pinch || h.pointing || h.key !== this.key || now < this.until) { this.samples = []; this.key = h.key; return null; }
    this.samples.push({ t: now, x: h.palm[0], y: h.palm[1], open: h.gesture === 'Open_Palm' });
    while (this.samples.length && now - this.samples[0].t > this.window) this.samples.shift();
    // Measure from the farthest point the hand reached in the last moment, in either direction.
    const x = h.palm[0], y = h.palm[1];
    const right = this.samples.reduce((a, b) => (b.x > a.x ? b : a)), left = this.samples.reduce((a, b) => (b.x < a.x ? b : a));
    const from = right.x - x >= x - left.x ? right : left, dx = x - from.x, dy = y - from.y;
    if (Math.abs(dx) < this.distance || Math.abs(dy) > Math.abs(dx) * 0.6 || !this.samples.some(s => s.open)) return null;
    const dir = dx < 0 ? 'left' : 'right';
    this.samples = [];
    if (dir === this.blocked && now < this.blockedUntil) return null; // the hand coming back after a swipe
    this.until = now + this.cooldown; this.blocked = dir === 'left' ? 'right' : 'left'; this.blockedUntil = now + this.settle;
    return dir;
  }
}
