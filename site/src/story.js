// The story. T is the place in it: 0 start, 1 your turn, 2 FairRead's turn, 3 is it fair, 4 ten runs, 5 the end.
import { MathUtils } from 'three';
const { smootherstep: sss, lerp, degToRad } = MathUtils;
export const END = 5;

/** The camera. A box (w, h) around `at` always fits in the free part of the window. */
const VIEW = {
  wide: [
    { at: [0.15, 2.7, 0.2], az: 24, el: 31, w: 13, h: 11.2, area: [0.43, 0.05, 0.99, 0.99] },
    { at: [0, 3.2, 0.4], az: 9, el: 44, w: 11.4, h: 11.2, area: [0.45, 0.07, 0.99, 0.99] },
    { at: [0, 3.0, 1.4], az: -13, el: 36, w: 12, h: 10.6, area: [0.43, 0.06, 0.99, 0.99] },
    { at: [0, 3.2, 0.5], az: 5, el: 40, w: 21.6, h: 12, area: [0.41, 0.05, 1, 0.98] },
    { at: [0, 1.6, 8.3], az: 10, el: 50, w: 12.2, h: 9.6, area: [0.42, 0.06, 0.99, 0.99] },
    { at: [0.15, 2.7, 0.2], az: 27, el: 26, w: 13.4, h: 11.2, area: [0.44, 0.05, 0.99, 0.98] },
  ],
  tall: [
    { at: [0.1, 2.9, 0], az: 20, el: 34, w: 13.6, h: 12, area: [0, 0.08, 1, 0.52] },
    { at: [0, 3.4, 0.3], az: 6, el: 48, w: 11, h: 12, area: [0, 0.08, 1, 0.52] },
    { at: [0, 3.0, 1.2], az: -9, el: 40, w: 11.8, h: 11.6, area: [0, 0.08, 1, 0.52] },
    { at: [0, 3.2, 0.4], az: 3, el: 44, w: 22.4, h: 12, area: [0, 0.08, 1, 0.5] },
    { at: [0, 1.6, 8.3], az: 6, el: 56, w: 11.2, h: 9.6, area: [0, 0.08, 1, 0.52] },
    { at: [0.1, 2.9, 0], az: 23, el: 29, w: 14, h: 12, area: [0, 0.08, 1, 0.52] },
  ],
};
/** `tops`: on a phone, how far down the text of each chapter starts. The machine stays above it. */
export function views(width, height, fov, tops) {
  const wide = width / height > 0.95, tan = Math.tan(degToRad(fov / 2));
  return VIEW[wide ? 'wide' : 'tall'].map((v, n) => {
    const [x0, y0, x1, last] = v.area, y1 = wide || !tops ? last : Math.min(0.64, Math.max(0.28, tops[n] - 0.01));
    const perPixel = Math.max(v.w / ((x1 - x0) * width), v.h / ((y1 - y0) * height));
    return { x: v.at[0], y: v.at[1], z: v.at[2], az: v.az, el: v.el, d: (perPixel * height) / (2 * tan), sx: (x0 + x1) / 2 - 0.5, sy: (y0 + y1) / 2 - 0.5 };
  });
}
export function between(t) {
  const i = Math.min(END - 1, Math.max(0, Math.floor(t + 0.15)));
  return [i, i + 1, sss(t, i + 0.16, i + 0.86)];
}
function track(keys, t) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) if (t < keys[i][0]) return lerp(keys[i - 1][1], keys[i][1], sss(t, keys[i - 1][0], keys[i][0]));
  return keys[keys.length - 1][1];
}
const KEYS = {
  pair: [[2.3, 0], [2.85, 1], [3.2, 1], [3.7, 0]],   // the second machine slides in
  open: [[3.42, 0], [3.86, 1], [4.2, 1], [4.62, 0]], // the drawer
  day: [[4.62, 0], [5, 1]],
};
export const at = (name, t) => track(KEYS[name], t);
