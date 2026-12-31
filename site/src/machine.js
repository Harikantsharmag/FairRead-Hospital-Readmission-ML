// The FairRead machine: a board for 100 figures, a place at the front for those who came back,
// a small screen, and a drawer with ten sliders. A second, plainer one stands beside it for the comparison.
import * as T from 'three';
import { plate, slab, box, rod, merge } from './geo.js';
import { sheet, front, screen, label, drawer, scale, shade } from './paint.js';
import { RUNS } from './numbers.js';

export const WIDE = 10, DEEP = 10.7, TOP = 4.2, PITCH = { x: 0.92, z: 0.845 };
export const spot = (i) => [((i % 10) - 4.5) * PITCH.x, TOP, -4.72 + Math.floor(i / 10) * PITCH.z]; // 0 is at the back on the left
export const ward = (i) => [(i - 5) * 0.84, TOP + 0.02, 4.0];
const FACE = DEEP / 2, SLIDE = { left: 1.62, top: 1.0, long: 5.6, pitch: 0.8 };

const std = (o) => new T.MeshStandardMaterial(o), phys = (o) => new T.MeshPhysicalMaterial(o);
const mats = {
  enamel: phys({ color: '#eceff1', roughness: 0.5, clearcoat: 0.35, clearcoatRoughness: 0.35 }),
  frame: phys({ color: '#23272c', roughness: 0.42, metalness: 0.6, clearcoat: 0.3, clearcoatRoughness: 0.4 }),
  board: phys({ color: '#17151f', roughness: 0.5, metalness: 0.2, clearcoat: 0.25, clearcoatRoughness: 0.5 }),
  dark: std({ color: '#08080b', roughness: 0.7 }),
  steel: std({ color: '#b9bdc1', roughness: 0.3, metalness: 1 }),
  cap: phys({ color: '#8f6bf0', roughness: 0.35, clearcoat: 0.6 }),
};
const add = (parent, geometry, material, shadow = true) => {
  const mesh = new T.Mesh(geometry, material); mesh.castShadow = mesh.receiveShadow = shadow; parent.add(mesh); return mesh;
};
const print = (parent, s, w, h, { lit = false, flat = false } = {}) => {
  const m = lit ? new T.MeshBasicMaterial({ map: s.texture }) : std({ map: s.texture, transparent: true, roughness: 0.6, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  const mesh = new T.Mesh(new T.PlaneGeometry(w, h), m);
  if (flat) mesh.rotation.x = -Math.PI / 2;
  mesh.receiveShadow = !lit; parent.add(mesh); return mesh;
};
const screws = (list, z) => merge(list.map(([x, y]) => rod(0.13, 0.06, x, y, z, 20)));

export function createMachine(names, { sliders = true, name = 'FairRead' } = {}) {
  const root = new T.Group();
  // The case
  add(root, merge([-1, 1].map((s) => plate(DEEP - 0.1, 3.86, 0.16, { r: 0.12 }).rotateY((s * Math.PI) / 2).translate(s * (WIDE / 2 - 0.02), 2.28, 0))), mats.enamel);
  add(root, merge([box(WIDE - 0.3, 0.12, DEEP - 0.3, 0, 0.42, 0), box(WIDE - 0.3, 3.6, 0.12, 0, 2.2, -FACE + 0.12), box(WIDE - 0.3, 0.1, DEEP - 0.3, 0, 1.98, 0)]), mats.dark);
  add(root, slab(WIDE + 0.12, DEEP + 0.12, 0.16, { r: 0.22, bevel: 0.05 }).translate(0, TOP - 0.02, 0), mats.frame);
  add(root, slab(WIDE - 0.44, 8.72, 0.1, { r: 0.12, bevel: 0.02 }).translate(0, TOP + 0.005, -0.92), mats.board);
  add(root, merge([-1, 1].flatMap((x) => [-1, 1].map((z) => new T.CylinderGeometry(0.34, 0.28, 0.42, 20).translate(x * 4.3, 0.2, z * 4.6)))), mats.dark);
  // A small ring where each person stands
  const rings = new T.InstancedMesh(new T.RingGeometry(0.27, 0.315, 24).rotateX(-Math.PI / 2), std({ color: '#57506b', roughness: 0.5, metalness: 0.4 }), 100), m = new T.Matrix4();
  for (let i = 0; i < 100; i++) { const [x, y, z] = spot(i); rings.setMatrixAt(i, m.makeTranslation(x, y + 0.012, z)); }
  rings.frustumCulled = false; root.add(rings);

  // The strip at the front turns over: one name on each side
  const strip = new T.Group();
  strip.position.set(0, TOP - 0.07, 4.36);
  add(strip, box(WIDE - 0.44, 0.15, 1.66), mats.enamel);
  names.forEach((text, n) => {
    const p = print(strip, sheet(9, 0.78, 110, label(text)), 9, 0.78, { flat: true });
    p.position.set(0, n ? -0.079 : 0.079, n ? -0.4 : 0.42); if (n) p.rotation.x = Math.PI / 2;
  });
  root.add(strip);

  // The front, with its name and screen
  const upper = new T.Group();
  upper.position.set(0, 3.04, FACE + 0.12);
  add(upper, plate(WIDE, 2.04, 0.24, { r: 0.12, bevel: 0.035 }), mats.enamel);
  add(upper, screws([[-4.72, 0.76], [-4.72, -0.76], [4.72, 0.76], [4.72, -0.76]], 0.01), mats.steel);
  add(upper, plate(4.62, 1.66, 0.12, { r: 0.12, bevel: 0.03 }).translate(2.05, 0, 0.05), mats.frame);
  const show = sheet(4.34, 1.42, 150, screen), glass = print(upper, show, 4.34, 1.42, { lit: true });
  glass.position.set(2.05, 0, 0.056);
  if (name) print(upper, sheet(5, 2, 130, front(name)), 5, 2).position.set(-2.2, 0, 0.004);
  root.add(upper);

  // The drawer
  const pull = new T.Group();
  pull.position.set(0, 1.18, FACE + 0.12);
  add(pull, plate(WIDE, 1.52, 0.24, { r: 0.12, bevel: 0.035 }), mats.enamel);
  add(pull, screws([[-4.72, 0.5], [-4.72, -0.5], [4.72, 0.5], [4.72, -0.5]], 0.01), mats.steel);
  add(pull, merge([plate(3.0, 0.3, 0.16, { r: 0.14, bevel: 0.05 }).translate(2.4, 0, 0.42), rod(0.1, 0.34, 1.2, 0, 0.12), rod(0.1, 0.34, 3.6, 0, 0.12)]), mats.frame);
  const knobs = [];
  if (sliders) {
    print(pull, sheet(5, 1.4, 120, drawer), 5, 1.4).position.set(-2.2, 0, 0.004);
    const W = WIDE - 0.5, D = 8.1, tray = new T.Group(); // the top of the tray, seen from above
    tray.position.set(0, 0.44, -0.24);
    add(tray, box(W, 0.12, D, 0, -0.08, -D / 2), mats.enamel);
    add(tray, merge([box(0.12, 0.72, D, -W / 2, -0.3, -D / 2), box(0.12, 0.72, D, W / 2, -0.3, -D / 2)]), mats.frame);
    const s = sheet(W, D, 110, scale(SLIDE.left, SLIDE.top, SLIDE.long, SLIDE.pitch));
    print(tray, s, W, D, { flat: true }).position.set(0, -0.015, -D / 2);
    const slotAt = (i) => SLIDE.left + i * SLIDE.pitch - W / 2, back = -D + SLIDE.top;
    add(tray, merge(RUNS.map((_, i) => box(0.13, 0.02, SLIDE.long + 0.3, slotAt(i), -0.014, back + SLIDE.long / 2))), mats.dark, false);
    const line = std({ color: '#ff3b3b', emissive: '#ff2a2a', emissiveIntensity: 1.1 }), good = std({ color: '#20b573', emissive: '#19c578', emissiveIntensity: 0.9 });
    RUNS.forEach(([a, b], i) => {
      const g = new T.Group(); g.position.x = slotAt(i);
      add(g, merge([slab(0.56, 0.42, 0.34, { r: 0.09, bevel: 0.06 }).translate(0, 0.42, 0), box(0.09, 0.12, 0.2, 0, 0.03, 0)]), mats.cap);
      add(g, box(0.44, 0.02, 0.05, 0, 0.425, 0), mats.enamel, false);
      const was = add(tray, new T.BoxGeometry(0.13, 0.03, 1), line, false), is = add(tray, new T.BoxGeometry(0.13, 0.03, 1), good, false);
      tray.add(g);
      const z = (n) => back + SLIDE.long * (1 - n / 25);
      knobs.push((k) => { // k: 0 before the fix, 1 after it
        const now = a + (b - a) * k; g.position.z = z(now);
        const bar = (mesh, from, to) => { const l = Math.max(0.001, z(from) - z(to)); mesh.scale.z = l; mesh.position.set(slotAt(i), 0.004, z(to) + l / 2); mesh.visible = l > 0.01; };
        bar(is, 0, now); bar(was, now, a);
      });
    });
    pull.add(tray);
  }
  root.add(pull);
  // The soft shadow under the feet
  const under = new T.Mesh(new T.PlaneGeometry(17, 17).rotateX(-Math.PI / 2), new T.MeshBasicMaterial({ map: sheet(4, 4, 32, shade).texture, transparent: true, depthWrite: false, opacity: 0.6 }));
  under.position.y = 0.01; under.renderOrder = -40; root.add(under);

  return {
    root, strip, pull, under,
    say: show.redraw,
    slide(i, k) { knobs[i]?.(k); },
  };
}
