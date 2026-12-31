// Small helpers that make the shapes.
import * as T from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

/** A rectangle with round corners, drawn into a Shape or a Path. */
export function rrect(path, w, h, r, cx = 0, cy = 0) {
  r = Math.min(r, w / 2 - 1e-4, h / 2 - 1e-4);
  const x0 = cx - w / 2, x1 = cx + w / 2, y0 = cy - h / 2, y1 = cy + h / 2, q = Math.PI / 2;
  path.moveTo(x0 + r, y0); path.lineTo(x1 - r, y0); path.absarc(x1 - r, y0 + r, r, -q, 0);
  path.lineTo(x1, y1 - r); path.absarc(x1 - r, y1 - r, r, 0, q);
  path.lineTo(x0 + r, y1); path.absarc(x0 + r, y1 - r, r, q, 2 * q);
  path.lineTo(x0, y0 + r); path.absarc(x0 + r, y0 + r, r, 2 * q, 3 * q);
  return path;
}

/** A plate that faces the viewer, with a soft edge and optional holes. Its front is at z = 0. */
export function plate(w, h, depth, { r = 0.1, bevel = 0.025, holes = [], segs = 6 } = {}) {
  const shape = rrect(new T.Shape(), w - 2 * bevel, h - 2 * bevel, Math.max(r - bevel, 0.01));
  shape.holes = holes;
  const g = new T.ExtrudeGeometry(shape, {
    depth: depth - 2 * bevel, bevelEnabled: bevel > 0, bevelThickness: bevel, bevelSize: bevel,
    bevelSegments: 3, curveSegments: segs,
  });
  g.translate(0, 0, -depth + bevel);
  return g;
}

/** The same plate lying down. Its top is at y = 0. */
export const slab = (w, d, h, o) => plate(w, d, h, o).rotateX(-Math.PI / 2);

export const box = (w, h, d, x = 0, y = 0, z = 0) => new T.BoxGeometry(w, h, d).translate(x, y, z);

export const tube = (r, h, x = 0, y = 0, z = 0, n = 24) => new T.CylinderGeometry(r, r, h, n).translate(x, y, z);

/** A cylinder that points at the viewer. */
export const rod = (r, d, x = 0, y = 0, z = 0, n = 24) => new T.CylinderGeometry(r, r, d, n).rotateX(Math.PI / 2).translate(x, y, z);

export const merge = (list) => mergeGeometries(list.map((g) => {
  const flat = g.index ? g.toNonIndexed() : g;
  for (const name of Object.keys(flat.attributes)) if (!['position', 'normal', 'uv'].includes(name)) flat.deleteAttribute(name);
  return flat;
}));
