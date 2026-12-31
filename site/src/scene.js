// Puts the machines and the figures in the studio and moves them. The page only calls the functions at the bottom.
import * as T from 'three';
import { createStage } from './stage.js';
import { createMachine, spot, ward } from './machine.js';
import { createPeople } from './people.js';
import { setSharpness } from './paint.js';
import { views, between, at, END } from './story.js';
import { PEOPLE, BACK, CALLS, FOUND, GROUP_A, GROUP_B, GROUP_B_AFTER } from './numbers.js';

const FOV = 19, { clamp, lerp, smoothstep: ss, degToRad } = T.MathUtils;
const DAY = new T.Color('#ffffff'), GEL = ['#8140e4', '#6f3fe6', '#8140e4', '#a238cc', '#6c40e4', '#a9ded5'].map((c) => new T.Color(c));
const RED = '#ff9a92', GREEN = '#7df0b8';

export async function createScene(canvas, { level, still = false, onFrame = () => {} }) {
  await Promise.all(['760 40px "Mona Sans Variable"', '550 40px "Mona Sans Variable"'].map((f) => document.fonts.load(f, 'FairRead'))).catch(() => {});
  setSharpness(level.sharp);
  const stage = createStage(canvas, level), { camera, lights: lamps } = stage;
  const one = createMachine(['Back in hospital', 'Hispanic patients']), two = createMachine(['Race not recorded'], { sliders: false, name: '' });
  stage.scene.add(one.root, two.root);
  const people = createPeople(PEOPLE, one.root), others = createPeople(PEOPLE, two.root);
  for (let i = 0; i < PEOPLE; i++) { people.place(i, ...spot(i)); others.place(i, ...spot(i)); }

  let width = 1, height = 1, list = [], T_ = 0, goal = 0, time = 0, chapter = -1, fixed = false, falling = -1, turned = 0, shape = '', tasks = [], hover = -1;
  const lean = { x: 0, y: 0, tx: 0, ty: 0 };

  // ---- Who comes back, and who gets a call ----
  let seed = 90;
  const known = () => (seed = (seed * 16807) % 2147483647) / 2147483647; // the first round is always the same, so the pictures match
  let random = known;
  const shuffle = (a) => { a = [...a]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  const everyone = [...Array(PEOPLE).keys()];
  const game = { back: [], list: [], calls: new Set(), over: false };
  function round() {
    game.back = shuffle(everyone).slice(0, BACK);
    game.list = [...game.back.slice(0, FOUND), ...shuffle(everyone.filter((i) => !game.back.includes(i))).slice(0, CALLS - FOUND)];
    game.calls.clear(); game.over = false; random = Math.random;
  }
  round();
  const after = (wait, act) => tasks.push([time + wait, act]);
  const reached = (calls) => game.back.filter((i) => calls.has(i)).length;

  const home = (p, i, wait = 0) => p.send(i, ...spot(i), { wait });
  /** The people who came back step forward: the ones who were phoned on the left, the ones who were missed on the right. */
  function stepForward(calls, wait) {
    const row = [...game.back].sort((a, b) => calls.has(b) - calls.has(a)), n = reached(calls);
    row.forEach((i, k) => {
      const w = wait + k * 0.13;
      people.send(i, ...ward(k), { wait: w, long: 0.95, high: 2.3 });
      if (!calls.has(i)) people.paint(i, 'missed', w + 0.5);
    });
    after(wait + 1.6, () => one.say(`${n} of 11`, 'got a phone call'));
  }
  const askGame = () => { const left = CALLS - game.calls.size; one.say(`${left} ${left === 1 ? 'call' : 'calls'} left`, left ? 'Tap a figure to phone' : 'Now skip 30 days'); };

  function enter(c, quick) {
    chapter = c; tasks = []; falling = -1;
    if (c !== 3) fixed = false;
    if (c === 0) { everyone.forEach((i) => { home(people, i); people.paint(i, 'plain'); }); one.say('100 people', 'going home today'); }
    if (c === 1) {
      everyone.forEach((i) => { if (!game.over || !game.back.includes(i)) home(people, i); people.paint(i, game.calls.has(i) ? 'phoned' : 'plain'); });
      if (game.over) stepForward(game.calls, 0.2); else { askGame(); }
    }
    if (c === 2 || c === 5) {
      const calls = new Set(game.list), slow = c === 2 && !quick;
      everyone.forEach((i) => { home(people, i); if (!calls.has(i) || slow) people.paint(i, 'plain'); });
      game.list.forEach((i) => { if (slow) people.list[i].kind = people.list[i].next = 'plain'; people.paint(i, 'phoned', slow ? 0.7 + (i / 100) * 1.1 : 0); }); // the visitor's own picks go out first
      one.say('40 calls', 'FairRead’s list');
      if (slow) after(2.6, () => stepForward(calls, 0)); else { tasks = []; stepForward(calls, 0.1); }
    }
    if (c === 3) groups(0.3);
    if (c === 4) { everyone.forEach((i) => { home(people, i); people.paint(i, 'plain'); }); one.say('10 tests', 'of the fix'); for (let i = 0; i < 10; i++) one.slide(i, 0); }
  }
  /** How far from the front a place is, so that a group fills up like a column. */
  const rank = (i) => (9 - Math.floor(i / 10)) * 10 + (i % 10);
  function groups(wait = 0) {
    const n = fixed ? GROUP_B_AFTER : GROUP_B;
    everyone.forEach((i) => {
      const r = rank(i);
      home(people, i); people.paint(i, r < GROUP_A ? 'phoned' : 'missed', wait + r * 0.006);
      others.paint(i, r < GROUP_B ? 'phoned' : r < n ? 'fresh' : 'missed', r < GROUP_B ? 0 : (r - GROUP_B) * 0.05);
      if (r >= GROUP_B && r < n && !still) after((r - GROUP_B) * 0.05, () => others.nod(i, 0.6));
    });
    one.say(`${GROUP_A} of 100`, 'would get a call'); two.say(`${n} of 100`, 'would get a call', fixed ? GREEN : RED);
  }

  function resize(w, h, ratio, tops) { width = w; height = h; list = views(w, h, FOV, tops); stage.size(w, h, ratio); shape = ''; }

  // ---- Camera ----
  const eye = new T.Vector3(), aim = new T.Vector3();
  function look(t) {
    const [i, j, k] = between(t), a = list[i], b = list[j], v = {};
    for (const key of Object.keys(a)) v[key] = lerp(a[key], b[key], k);
    v.d += Math.sin(k * Math.PI) * 2.6;
    const rest = t - Math.round(t), az = degToRad(v.az + lean.x * 3 - rest * 8), el = degToRad(clamp(v.el - lean.y * 1.6 + rest * 2, 4, 80));
    aim.set(v.x, v.y, v.z);
    eye.set(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el)).multiplyScalar(v.d).add(aim);
    camera.position.copy(eye); camera.lookAt(aim);
    camera.setViewOffset(width, height, -v.sx * width, -v.sy * height, width, height);
  }

  const gel = new T.Color(), tone = new T.Color();
  let idle = 0, quiet = false;
  function draw(dt, blind = false) {
    time += dt;
    const ease = still ? 1 : 1 - Math.exp(-dt * 9);
    T_ += (goal - T_) * ease; if (Math.abs(goal - T_) < 0.0004) T_ = goal;
    lean.x += (lean.tx - lean.x) * (still ? 1 : 1 - Math.exp(-dt * 3.5)); lean.y += (lean.ty - lean.y) * (still ? 1 : 1 - Math.exp(-dt * 3.5));
    const here = clamp(Math.round(T_), 0, END);
    if (here !== chapter) enter(here, Math.abs(goal - T_) > 1.2);
    for (const task of tasks.filter(([when]) => when <= time)) { tasks.splice(tasks.indexOf(task), 1); task[1](); }

    const pair = at('pair', T_), open = at('open', T_), day = at('day', T_);
    one.root.position.x = -5.5 * pair; two.root.visible = others.shown = pair > 0.001; two.root.position.x = lerp(27, 5.5, pair);
    one.pull.position.z = 5.47 + open * 7.9;
    const side = chapter === 3 ? 1 : 0, wait = chapter === 3 || turned > 0.001;
    if (wait) turned += clamp(side - turned, -dt / 0.7, dt / 0.7); if (still) turned = side;
    one.strip.rotation.x = ss(turned, 0, 1) * Math.PI;
    if (chapter === 4 && falling < 0 && T_ > 3.93) falling = time + 0.35;
    let sliding = false;
    if (chapter === 4) for (let i = 0; i < 10; i++) { const k = still ? 1 : falling < 0 ? 0 : ss(time - falling - i * 0.16, 0, 1.1); if (k > 0 && k < 1) sliding = true; one.slide(i, k); }
    // In the visitor's turn, one figure asks for the first tap.
    if (chapter === 1 && !game.over && !game.calls.size && !still && time > idle) { idle = time + 1.5; people.nod(64, 0.45); }

    const [a, b, k] = between(T_), dip = 1 - 0.55 * Math.sin(k * Math.PI) ** 2 * (b === END ? 0.4 : 1);
    gel.copy(GEL[a]).lerp(GEL[b], ss(k, 0.3, 0.7)).multiplyScalar(dip);
    stage.roomU.uGel.value.copy(gel); stage.daylight(day); stage.roomU.uGlow.value = 1;
    lamps.rim.color.copy(tone.copy(gel).lerp(DAY, 0.18)).lerp(DAY, day); lamps.back.color.copy(lamps.rim.color);
    lamps.key.intensity = lerp(2500, 3300, day); lamps.rim.intensity = lerp(3900, 900, day); lamps.back.intensity = lerp(1300, 500, day);
    lamps.sky.intensity = day * 1.5; stage.scene.environmentIntensity = lerp(0.42, 0.9, day);
    stage.floor.material.opacity = lerp(0.36, 0.16, day); one.under.material.opacity = two.under.material.opacity = lerp(0.6, 0.2, day);
    const moved = people.draw(dt, lerp(1, 0.75, day), still) | (two.root.visible ? others.draw(dt, 1, still) : 0);
    look(T_);
    const now = [pair.toFixed(3), open.toFixed(3), turned.toFixed(2), sliding].join();
    if (now !== shape || moved || sliding) { shape = now; stage.renderer.shadowMap.needsUpdate = true; }
    busyNow = Boolean(moved || sliding || tasks.length || T_ !== goal || Math.abs(turned - side) > 0.001 || Math.abs(lean.tx - lean.x) > 0.002 || Math.abs(lean.ty - lean.y) > 0.002);
    if (!blind) stage.render(); else return;
    if (!quiet) onFrame({ t: T_, day });
  }
  let busyNow = true;

  /** Draws every part once, unseen, so that nothing has to be prepared while the page moves. */
  async function warm(pause) {
    const back = [T_, goal]; quiet = true;
    for (const t of [0, 1, 2, 2.6, 3, 3.6, 4, 4.8, 5]) { T_ = goal = t; draw(0); await pause(); }
    [T_, goal] = back; quiet = false; chapter = -1; turned = 0; game.over = false;
  }

  // ---- Pointing at people ----
  const world = new T.Vector3();
  function nearest(px, py) {
    let best = -1, far = Infinity;
    people.list.forEach((p, i) => {
      world.copy(p.at).setY(p.at.y + 0.5); one.root.localToWorld(world).project(camera);
      const d = Math.hypot(((world.x + 1) / 2) * width - px, ((1 - world.y) / 2) * height - py);
      if (d < far) { far = d; best = i; }
    });
    world.set(0.92, 0, 0).project(camera); const reach = Math.abs(world.x); world.set(0, 0, 0).project(camera);
    return far < Math.max(16, Math.abs(reach - world.x) * width * 0.5) ? best : -1;
  }

  return {
    resize, draw, warm, stage, nearest, step: (dt) => draw(dt, true),
    go(t, now = false) { goal = t; if (now) T_ = t; },
    lean(x, y) { lean.tx = x; lean.ty = y; },
    // The visitor's turn
    phone(i, on = !game.calls.has(i)) {
      if (game.over || (on && game.calls.size >= CALLS)) return false;
      on ? game.calls.add(i) : game.calls.delete(i);
      people.paint(i, on ? 'phoned' : 'plain'); if (on && !still) people.nod(i, 0.3);
      askGame(); return true;
    },
    pickRest() {
      const free = shuffle(everyone.filter((i) => !game.calls.has(i))).slice(0, CALLS - game.calls.size);
      free.forEach((i, n) => { game.calls.add(i); people.paint(i, 'phoned', n * 0.025); }); askGame();
    },
    skip30() { game.over = true; stepForward(game.calls, 0.2); return reached(game.calls); },
    again() { round(); enter(1); },
    get calls() { return game.calls.size; }, get over() { return game.over; }, has: (i) => game.calls.has(i),
    fix(on) { fixed = on; if (chapter === 3) groups(); }, get fixed() { return fixed; },
    rerun() { falling = -1; for (let i = 0; i < 10; i++) one.slide(i, 0); },
    get t() { return T_; }, get goal() { return goal; }, get busy() { return busyNow; }, wake() { busyNow = true; }, get chapter() { return chapter; },
  };
}
