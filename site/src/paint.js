// Everything that is printed on the machine: names, labels and the small screen.
import * as T from 'three';

const FONT = '"Mona Sans Variable", "Mona Sans", system-ui, sans-serif', INK = '#15181c';
let sharpness = 1;
export const setSharpness = (k) => { sharpness = k; };

export function sheet(w, h, ppu, draw) {
  const k = ppu * sharpness, c = document.createElement('canvas');
  c.width = Math.round(w * k); c.height = Math.round(h * k);
  const g = c.getContext('2d'), t = new T.CanvasTexture(c);
  g.scale(k, k);
  t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8;
  const redraw = (...args) => { g.save(); g.clearRect(0, 0, w, h); draw(g, w, h, ...args); g.restore(); t.needsUpdate = true; };
  redraw();
  return { texture: t, redraw };
}

export function write(g, text, x, y, size, { weight = 600, stretch = 'normal', align = 'left', fill = INK, gap = 0 } = {}) {
  g.save(); g.translate(x, y); g.scale(size / 100, size / 100); // sizes on the model are tiny, so text is set at 100 times
  g.font = `${weight} 100px ${FONT}`;
  if ('fontStretch' in g) g.fontStretch = stretch;
  if ('letterSpacing' in g) g.letterSpacing = `${gap}px`;
  g.textAlign = align; g.textBaseline = 'alphabetic'; g.fillStyle = fill;
  g.fillText(text, 0, 0);
  g.restore();
}

export const front = (name) => (g, w, h) => {
  g.fillStyle = '#7444e6'; g.beginPath(); g.roundRect(0.42, h / 2 - 0.52, 0.13, 1.04, 0.05); g.fill();
  write(g, name, 0.82, h / 2 + 0.25, 0.74, { weight: 800, stretch: 'semi-expanded', gap: -2 });
};

export function screen(g, w, h, big = '', small = '', tone = '#d9ccff') {
  g.fillStyle = '#08070d'; g.fillRect(0, 0, w, h);
  write(g, big, w / 2, small ? 0.84 : 0.98, 0.66, { weight: 720, align: 'center', stretch: 'semi-expanded', fill: tone, gap: -1 });
  if (small) write(g, small, w / 2, 1.27, 0.31, { weight: 550, align: 'center', fill: 'rgba(255,255,255,.82)' });
}

export const label = (text) => (g, w, h) => write(g, text, w / 2, h / 2 + 0.2, 0.58, { weight: 760, align: 'center', stretch: 'semi-expanded', gap: -1 });

export const drawer = (g, w, h) => write(g, 'Ten tests', 0.82, h / 2 + 0.17, 0.5, { weight: 760, stretch: 'semi-expanded', gap: -1 });

/** The print around the ten sliders: how unfair a run was, from 0 to 25. */
export const scale = (LEFT, TOP, LONG, PITCH) => (g, w) => {
  for (const n of [0, 5, 10, 15, 20, 25]) {
    const y = TOP + LONG * (1 - n / 25);
    g.fillStyle = n ? 'rgba(21,24,28,.2)' : 'rgba(21,24,28,.75)'; g.fillRect(LEFT - 0.42, y - 0.012, PITCH * 9 + 0.84, n ? 0.024 : 0.04);
    write(g, String(n), LEFT - 0.62, y + 0.12, 0.36, { weight: 650, align: 'right' });
  }
  write(g, 'Unfair', 0.3, 0.62, 0.46, { weight: 760, stretch: 'semi-expanded', gap: -1 });
  write(g, 'Fair', 0.3, TOP + LONG + 0.82, 0.46, { weight: 760, stretch: 'semi-expanded', gap: -1 });
  for (let i = 0; i < 10; i++) write(g, String(i + 1), LEFT + i * PITCH, TOP + LONG + 0.8, 0.34, { weight: 600, align: 'center', fill: 'rgba(21,24,28,.7)' });
  write(g, 'Run', w - 0.3, 0.62, 0.01, { align: 'right' });
};

export function glow(g, w, h) {
  const r = g.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2);
  for (let i = 0; i <= 10; i++) { const k = i / 10; r.addColorStop(k, `rgba(255,255,255,${(Math.exp(-k * k * 5) * (1 - k)).toFixed(4)})`); }
  g.fillStyle = '#000'; g.fillRect(0, 0, w, h); g.fillStyle = r; g.fillRect(0, 0, w, h);
}
export function shade(g, w, h) {
  g.filter = 'none';
  const r = g.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2);
  r.addColorStop(0, 'rgba(0,0,0,.9)'); r.addColorStop(0.55, 'rgba(0,0,0,.6)'); r.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = r; g.fillRect(0, 0, w, h);
}
