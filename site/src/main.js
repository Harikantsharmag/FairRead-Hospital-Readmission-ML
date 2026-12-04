// FairRead console: tactical HUD + 3D scroll corridor.
// The camera flies down a corridor; each stage's panels sit at a fixed depth and come into focus in turn.
// One number drives everything: camZ, the camera's depth, computed from the scroll position on every frame.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import D from '../hud.json';

const html = document.documentElement;
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, k) => a + (b - a) * k;
const smooth = (a, b, x) => { const k = clamp((x - a) / (b - a)); return k * k * (3 - 2 * k); };
const smoother = (k) => k * k * k * (k * (k * 6 - 15) + 10);
const easeInOut = (k) => (k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2);
const $ = (s) => document.querySelector(s);
const esc = (t) => String(t).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const f3 = (x) => x.toFixed(3), pct = (x, d = 1) => `${(x * 100).toFixed(d)}%`, int = (x) => Math.round(x).toLocaleString('en-US');
const NS = 'http://www.w3.org/2000/svg';

// =====================================================================
// 1. Data modules (work in every mode, including the flat fallback)
// =====================================================================
function bars(el, rows, { max, min = 0, target, fmt = f3, cls = '' } = {}) {
  if (!el) return;
  el.innerHTML = rows.map((r) => {
    const w = clamp((r.v - min) / (max - min)) * 100;
    const tgt = target !== undefined ? `<span class="tgt" style="left:${clamp((target - min) / (max - min)) * 100}%"></span>` : '';
    const ci = r.ci ? `<span class="ci" style="left:${clamp((r.ci[0] - min) / (max - min)) * 100}%;width:${(clamp((r.ci[1] - min) / (max - min)) - clamp((r.ci[0] - min) / (max - min))) * 100}%"></span>` : '';
    return `<div class="bar"><span class="lab" title="${esc(r.label)}">${esc(r.label)}</span><span class="tr"><i class="${r.cls || cls}" style="width:${w.toFixed(1)}%"></i>${tgt}${ci}</span><span class="v">${r.html || esc(fmt(r.v))}</span></div>`;
  }).join('');
}
const diagShort = { Musculoskeletal: 'Musculoskel.', Genitourinary: 'Genitourin.' };
bars($('#diag-bars'), [...D.diag].sort((a, b) => b.rate - a.rate).map((d) => ({ label: `${diagShort[d.name] || d.name} · ${(d.count / 1000).toFixed(1)}k`, v: d.rate, cls: d.rate > 0.12 ? 'am' : '' })), { max: 0.14, target: D.eda.positive_rate_clean, fmt: (v) => pct(v) });
const miss = D.eda.missing_pct_raw;
bars($('#miss-bars'), Object.entries(miss).sort((a, b) => b[1] - a[1]).map(([k, v]) => ({ label: k.replace('_', ' '), v: v / 100, cls: v > 90 ? 'or' : v > 30 ? 'am' : '' })), { max: 1, fmt: (v) => pct(v) });

// pipeline chain
(() => {
  const el = $('#chain'); if (!el) return;
  const mods = [['A1', 'CLEAN'], ['A2', 'SPLIT'], ['A3', 'FEATURES'], ['A4', 'XGBOOST'], ['A5', 'CALIBRATE'], ['A6', 'FAIRNESS'], ['A7', 'SHAP']];
  const W = 600, H = 92, gap = W / (mods.length - 1 + 0.6), x0 = gap * 0.3;
  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Pipeline: ${mods.map((m) => m[1]).join(', ')}"><defs><linearGradient id="cg" x1="0" x2="1"><stop offset="0" stop-color="#3FE0FF" stop-opacity=".2"/><stop offset="1" stop-color="#3FE0FF"/></linearGradient></defs>`;
  s += `<line x1="${x0}" y1="34" x2="${x0 + gap * 6}" y2="34" stroke="url(#cg)" stroke-width="1.5"/><line class="flow" x1="${x0}" y1="34" x2="${x0 + gap * 6}" y2="34" stroke="#BFE6FF" stroke-width="2" stroke-dasharray="4 26"><animate attributeName="stroke-dashoffset" from="60" to="0" dur="1.4s" repeatCount="indefinite"/></line>`;
  mods.forEach(([id, name], i) => {
    const x = x0 + gap * i, key = id === 'A4' || id === 'A6';
    s += `<g transform="translate(${x},34)"><rect x="-17" y="-17" width="34" height="34" transform="rotate(45)" fill="#0A1426" stroke="${key ? '#FFB020' : '#3FE0FF'}" stroke-width="1.5"/><text y="4" text-anchor="middle" style="fill:${key ? '#FFB020' : '#E6F1FF'};font-size:11px;font-weight:700">${id}</text><text y="48" text-anchor="middle" style="fill:#8FA6C4;font-size:9.5px">${name}</text></g>`;
  });
  el.innerHTML = s + '</svg>';
})();

// model table
(() => {
  const tb = $('#model-table tbody'); if (!tb) return;
  const cols = [['cv_roc_auc_mean', 1], ['roc_auc', 1], ['pr_auc', 1], ['recall', 1], ['precision', 1], ['brier', -1]];
  const best = cols.map(([k, dir]) => (dir > 0 ? Math.max : Math.min)(...D.models.map((m) => m[k])));
  const names = { logistic_regression: 'LOGISTIC REG. · BASE', random_forest: 'RANDOM FOREST', xgboost: 'XGBOOST · PROPOSED' };
  tb.innerHTML = D.models.map((m) => `<tr class="${m.model === 'xgboost' ? 'key' : ''}"><td>${names[m.model]}</td>${cols.map(([k], i) => {
    const v = k === 'brier' ? m[k].toFixed(4) : k === 'cv_roc_auc_mean' ? `${f3(m[k])}<small style="color:#5B7091"> ±${m.cv_roc_auc_sd.toFixed(3)}</small>` : f3(m[k]);
    return `<td class="${m[k] === best[i] ? 'best' : ''}">${v}</td>`;
  }).join('')}</tr>`).join('');
})();

// small svg helpers
function svgEl(el, draw) { if (!el) return; const ro = new ResizeObserver(() => { const W = el.clientWidth, H = el.clientHeight; if (W && H) el.innerHTML = draw(W, H); }); ro.observe(el); }
function path(pts) { return pts.map((p, i) => `${i ? 'L' : 'M'}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(''); }

// CV folds
(() => {
  const el = $('#folds'); if (!el) return;
  const lab = { logistic_regression: 'LR', random_forest: 'RF', xgboost: 'XGB' };
  const lo = 0.645, hi = 0.695;
  el.innerHTML = Object.entries(D.folds).map(([m, v]) => {
    const mean = v.reduce((a, b) => a + b, 0) / v.length, col = m === 'xgboost' ? '#3FE0FF' : m === 'random_forest' ? '#BFE6FF' : '#8FA6C4';
    const pts = v.map((a, i) => [4 + (i * 112) / 4, 26 - ((a - lo) / (hi - lo)) * 22]);
    return `<div class="fold"><span>${lab[m]}</span><svg viewBox="0 0 120 30" preserveAspectRatio="none"><line x1="0" x2="120" y1="${26 - ((mean - lo) / (hi - lo)) * 22}" y2="${26 - ((mean - lo) / (hi - lo)) * 22}" stroke="${col}" stroke-opacity=".25" stroke-dasharray="2 3"/><path d="${path(pts)}" fill="none" stroke="${col}" stroke-width="1.5" vector-effect="non-scaling-stroke"/>${pts.map((p) => `<circle cx="${p[0]}" cy="${p[1]}" r="2" fill="${col}"/>`).join('')}</svg><b>${f3(mean)}</b></div>`;
  }).join('') + '<p class="foot">FOLDS 1–5 · SCALE 0.645–0.695 · DASHED = MEAN</p>';
})();

// tuning trials
svgEl($('#trials'), (W, H) => {
  const v = D.trials, lo = 0.6, hi = 0.68; let best = -1;
  const x = (i) => (i / (v.length - 1)) * W, y = (a) => H - ((a - lo) / (hi - lo)) * H;
  const bestPts = v.map((a, i) => { best = Math.max(best, a); return [x(i), y(best)]; });
  return `<svg><line x1="0" x2="${W}" y1="${H}" y2="${H}" stroke="rgba(127,200,255,.2)"/>${v.map((a, i) => `<circle cx="${x(i).toFixed(1)}" cy="${y(Math.max(lo, a)).toFixed(1)}" r="2" fill="#8FA6C4"/>`).join('')}<path d="${path(bestPts)}" fill="none" stroke="#3FE0FF" stroke-width="1.6"/><text x="0" y="-4">3-FOLD AUC PER TRIAL · LINE = BEST SO FAR</text></svg>`;
});
bars($('#imb-bars'), D.imbalance.map((r) => ({ label: r.method.replace(' (primary)', ' ★').replace(' (comparison)', ''), v: r.cv_roc_auc, cls: r.method.startsWith('SMOTE') ? 'or' : '' })), { min: 0.55, max: 0.7 });

// threshold sweep
svgEl($('#sweep'), (W, H) => {
  const pad = { l: 34, r: 10, t: 12, b: 26 }, iw = W - pad.l - pad.r, ih = H - pad.t - pad.b;
  const x = (t) => pad.l + ((t - 0.02) / (0.4 - 0.02)) * iw, y = (v) => pad.t + (1 - v) * ih;
  const S = D.sweep.filter((r) => r[2] !== null);
  const line = (i, col, dash = '') => `<path d="${path(S.map((r) => [x(r[0]), y(r[i])]))}" fill="none" stroke="${col}" stroke-width="2" ${dash}/>`;
  let g = '';
  for (let v = 0; v <= 1.001; v += 0.25) g += `<line x1="${pad.l}" x2="${W - pad.r}" y1="${y(v)}" y2="${y(v)}" stroke="rgba(127,200,255,.1)"/><text x="${pad.l - 6}" y="${y(v) + 3}" text-anchor="end">${v.toFixed(2)}</text>`;
  for (const t of [0.05, 0.1, 0.2, 0.3, 0.4]) g += `<text x="${x(t)}" y="${H - 8}" text-anchor="middle">${t.toFixed(2)}</text>`;
  const tx = x(0.1126);
  return `<svg>${g}<rect x="${tx}" y="${pad.t}" width="${W - pad.r - tx}" height="${ih}" fill="rgba(63,224,255,.03)"/>${line(3, '#FFB020', 'stroke-dasharray="5 4"')}${line(2, '#BFE6FF')}${line(1, '#3FE0FF')}
    <line x1="${tx}" x2="${tx}" y1="${pad.t - 4}" y2="${H - pad.b}" stroke="#fff" stroke-width="1"/><circle cx="${tx}" cy="${y(0.6209)}" r="4.5" fill="#3FE0FF"/><circle cx="${tx}" cy="${y(0.396)}" r="3.5" fill="#FFB020"/>
    <text x="${tx + 6}" y="${pad.t + 6}" style="fill:#fff">THR 0.113</text>
    <text x="${W - pad.r}" y="${y(0.12)}" text-anchor="end" style="fill:#3FE0FF">RECALL</text><text x="${W - pad.r}" y="${y(0.5)}" text-anchor="end" style="fill:#BFE6FF">PRECISION</text><text x="${x(0.2)}" y="${y(0.2)}" style="fill:#FFB020">SHARE FLAGGED</text>
    <text x="${W - pad.r}" y="${H + 6}" text-anchor="end">THRESHOLD →</text></svg>`;
});
// calibration
svgEl($('#calib'), (W, H) => {
  const m = 0.32, pad = 24, s = Math.min(W, H) - pad - 6, x = (v) => pad + (v / m) * s, y = (v) => 6 + s - (v / m) * s;
  return `<svg><rect x="${pad}" y="6" width="${s}" height="${s}" fill="none" stroke="rgba(127,200,255,.15)"/><line x1="${x(0)}" y1="${y(0)}" x2="${x(m)}" y2="${y(m)}" stroke="rgba(191,230,255,.35)" stroke-dasharray="3 3"/>
    <path d="${path(D.cal.map((r) => [x(r[0]), y(r[1])]))}" fill="none" stroke="#3FE0FF" stroke-width="1.5"/>${D.cal.map((r) => `<circle cx="${x(r[0]).toFixed(1)}" cy="${y(r[1]).toFixed(1)}" r="3" fill="#3FE0FF"/>`).join('')}
    <text x="${pad}" y="${s + 20}">PREDICTED →</text><text x="${pad - 4}" y="14" text-anchor="end">OBS</text><text x="${x(m)}" y="${s + 20}" text-anchor="end">0.32</text></svg>`;
});
// errors
bars($('#fnr-bars'), ['0 earlier stays', '1–2 earlier stays', '3+ earlier stays'].map((label, i) => ({ label: `${label} · n=${D.pos_inp[i]}`, v: D.fnr_inp[i], cls: i === 0 ? 'or' : i === 1 ? 'am' : '', html: `<b style="color:${i === 0 ? '#FF6A2B' : i === 1 ? '#FFB020' : '#3FE0FF'}">${(D.fnr_inp[i] * 100).toFixed(i === 2 ? 1 : 0)}%</b>` })), { max: 1 });
(() => {
  const tb = $('#ablation tbody'); if (!tb) return;
  const nm = { A0: 'Full system', A1: 'No imbalance handling', A2: 'No engineered features', A3: 'No demographics', A5: 'Default 0.5 threshold' };
  tb.innerHTML = D.ablation.filter((r) => nm[r.id]).map((r) => {
    const v = r.id === 'A5' ? `recall ${f3(r.recall)}` : r.id === 'A0' ? f3(r.cv_roc_auc) : `${r.delta_cv_roc_auc >= 0 ? '+' : '−'}${Math.abs(r.delta_cv_roc_auc).toFixed(4)}`;
    return `<tr class="${r.id === 'A0' ? 'key' : ''}"><td><b style="color:#3FE0FF">${r.id}</b> ${nm[r.id]}</td><td class="${r.id === 'A5' ? 'or' : ''}">${v}</td></tr>`;
  }).join('');
})();
// fairness dumbbell
svgEl($('#dumbbell'), (W, H) => {
  const nm = { Caucasian: 'CAUCASIAN', AfricanAmerican: 'AFRICAN AM.', Hispanic: 'HISPANIC', Other: 'OTHER', Unknown: 'NOT RECORDED' };
  const lo = 0.45, hi = 0.7, pad = { l: 96, r: 16, t: 10, b: 24 }, iw = W - pad.l - pad.r, rowH = (H - pad.t - pad.b) / D.race.length;
  const x = (v) => pad.l + ((v - lo) / (hi - lo)) * iw;
  let s = '';
  for (const v of [0.5, 0.55, 0.6, 0.65, 0.7]) s += `<line x1="${x(v)}" x2="${x(v)}" y1="${pad.t}" y2="${H - pad.b}" stroke="rgba(127,200,255,.1)"/><text x="${x(v)}" y="${H - 6}" text-anchor="middle">${v.toFixed(2)}</text>`;
  const g = D.race.map((r) => r.recall_group), gmin = Math.min(...g), gmax = Math.max(...g);
  s += `<rect x="${x(gmin)}" y="${pad.t}" width="${x(gmax) - x(gmin)}" height="${H - pad.t - pad.b}" fill="rgba(63,224,255,.07)" stroke="rgba(63,224,255,.3)" stroke-dasharray="2 3"/>`;
  D.race.forEach((r, i) => {
    const yy = pad.t + rowH * (i + 0.5), a = x(r.recall_single), b = x(r.recall_group);
    s += `<text x="${pad.l - 10}" y="${yy + 3}" text-anchor="end" style="fill:#BFE6FF">${nm[r.name]}</text><line x1="${a}" x2="${b}" y1="${yy}" y2="${yy}" stroke="#8FA6C4" stroke-width="1.5"/><circle cx="${a}" cy="${yy}" r="5" fill="#050A14" stroke="#FF6A2B" stroke-width="1.5"/><circle cx="${b}" cy="${yy}" r="5" fill="#3FE0FF"/>`;
  });
  return `<svg>${s}<text x="${x(gmax) + 4}" y="${pad.t + 8}" style="fill:#3FE0FF">GAP 0.044</text></svg>`;
});
(() => {
  const tb = $('#mitig tbody'); if (!tb) return;
  tb.innerHTML = D.cost.map((r) => `<tr class="${r.method === 'Group thresholds' ? 'key' : ''}"><td>${esc(r.method.replace('ThresholdOptimizer', 'Thresh.Optimizer'))}</td><td class="${r.eo_gap_race <= 0.05 ? 'best' : r.eo_gap_race > 0.12 ? 'or' : ''}">${f3(r.eo_gap_race)}</td><td>${r.rel_change_n_flagged >= 0 ? '+' : '−'}${Math.abs(r.rel_change_n_flagged * 100).toFixed(1)}%</td></tr>`).join('');
})();
bars($('#gap-bars'), D.fair.filter((r) => r.method === 'Group thresholds').map((r) => ({ label: r.attribute.replace('_group', ''), v: r.eo_gap, ci: [r.eo_gap_ci_low, r.eo_gap_ci_high], cls: r.eo_gap <= 0.05 ? '' : 'or' })), { max: 0.35, target: 0.05 });
bars($('#shap-bars'), D.shap.map((r, i) => ({ label: r.label, v: r.v, cls: i < 2 ? 'am' : '' })), { max: D.shap[0].v });
const local = [['Prior inpatient visits = 8', 1.109], ['Total prior visits = 13', 0.407], ['Specialty = Nephrology', 0.166], ['Prior emergency = 4', 0.152], ['Diagnosis = Circulatory', 0.065], ['Prior outpatient = 1', 0.037], ['Race = AfricanAmerican', -0.028]];
bars($('#local-bars'), local.map(([label, v]) => ({ label, v: Math.abs(v), cls: v < 0 ? 'neg' : 'am', html: `${v < 0 ? '−' : '+'}${Math.abs(v).toFixed(3)}` })), { max: 1.15 });
(() => {
  const el = $('#specs'); if (!el) return;
  const S = [['SPEC-1', 'AUC > BASE', 'p 0.003 / <0.001'], ['SPEC-2', 'RECALL ≥ .60', '0.621'], ['SPEC-3', 'METRICS', 'all reported'], ['SPEC-4', 'GAP ≤ .05', 'race .044 · age .181', 1], ['SPEC-5', 'COST ≤ 5%', '−2.1% / −2.3%'], ['SPEC-6', 'CALIBRATED', 'Brier 0.0959'], ['SPEC-7', 'REPRODUCIBLE', 'seed 42']];
  el.innerHTML = S.map(([id, t, v, part]) => `<div class="spec ${part ? 'part' : ''}"><em>${id} · ${part ? 'PARTLY' : 'MET'}</em><b>${t}</b><span>${esc(v)}</span></div>`).join('');
})();
// decorative node network
document.querySelectorAll('.net').forEach((el) => svgEl(el, (W, H) => {
  let sd = 9; const r = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
  const pts = Array.from({ length: 14 }, () => [10 + r() * (W - 20), 8 + r() * (H - 16)]);
  let s = '';
  pts.forEach((p, i) => pts.slice(i + 1).forEach((q) => { if (Math.hypot(p[0] - q[0], p[1] - q[1]) < W * 0.28) s += `<line x1="${p[0]}" y1="${p[1]}" x2="${q[0]}" y2="${q[1]}" stroke="rgba(63,224,255,.25)"/>`; }));
  pts.forEach((p, i) => { s += `<rect x="${p[0] - 2.5}" y="${p[1] - 2.5}" width="5" height="5" fill="${i % 5 === 0 ? '#FFB020' : '#3FE0FF'}" transform="rotate(45 ${p[0]} ${p[1]})"/>`; });
  return `<svg>${s}<text x="0" y="${H + 12}">130 SITES · NODE MAP (ILLUSTRATIVE)</text></svg>`;
}));

// =====================================================================
// 2. HUD + 3D corridor
// =====================================================================
const stages = [...document.querySelectorAll('.stage')];
const N = stages.length;
function hasWebGL() { try { return !!document.createElement('canvas').getContext('webgl2'); } catch (e) { return false; } }
if (hasWebGL()) startHud();

function startHud() {
  html.classList.add('hud');
  const want3d = () => innerWidth >= 900 && innerHeight >= 560;
  let d3 = want3d(); html.classList.toggle('d3', d3);

  let VW = innerWidth, VH = innerHeight, P = 1200, DZ = 2400, STEP = 0, maxScroll = 0;
  const spacer = $('#spacer');
  function layout() {
    VW = innerWidth; VH = innerHeight; d3 = want3d(); html.classList.toggle('d3', d3);
    P = Math.round(Math.max(900, Math.min(1400, VW * 0.85)));
    html.style.setProperty('--P', `${P}px`);
    const sideOn = VW >= 1180, avail = VW - 260, sw = clamp(VW * 0.18, 245, 300), gap = 26;
    const mw = sideOn ? Math.min(660, avail - 2 * sw - 2 * gap) : Math.min(700, VW - 140);
    const mww = sideOn ? Math.min(800, avail - 2 * sw - 2 * gap) : Math.min(820, VW - 120);
    html.style.setProperty('--sw', `${sw}px`); html.style.setProperty('--mw', `${mw}px`); html.style.setProperty('--mww', `${mww}px`);
    html.style.setProperty('--sx', `${Math.max(mw, mww) / 2 + gap + sw / 2}px`);
    STEP = Math.round(VH * 1.25);
    if (d3) {
      spacer.style.height = `${(N - 1) * STEP + VH}px`;
      // fit tall panels into the viewport (scale only when needed)
      stages.forEach((st) => st.querySelectorAll('.panel').forEach((p) => {
        p.style.scale = '';
        const h = p.offsetHeight, room = VH - 190;
        if (h > room) p.style.scale = (room / h).toFixed(3);
      }));
    } else spacer.style.height = '0px';
    maxScroll = Math.max(0, document.documentElement.scrollHeight - VH);
  }

  // ---------------- three.js corridor
  const canvas = $('#scene');
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.setClearColor(0x050a14, 1);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  const dprLevels = [2, 1.5, 1.25, 1].filter((v) => v <= Math.max(1, devicePixelRatio));
  let dprIndex = Math.min(1, dprLevels.length - 1);
  renderer.setPixelRatio(dprLevels[dprIndex]);
  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(0x050a14, 1600, 9000);
  const camera = new THREE.PerspectiveCamera(45, VW / VH, 10, 20000);
  const LEN = (N + 2) * DZ, FLOOR = -560, CEIL = 640, HALFW = 1500;

  // grid floor + faint ceiling (shader grid that fades with distance and carries a scanning pulse)
  const gridMat = (alpha) => new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { uTime: { value: 0 }, uCam: { value: 0 }, uA: { value: alpha } },
    vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position,1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `varying vec3 vW; uniform float uTime, uCam, uA;
      float line(float c, float w){ float d = abs(fract(c - 0.5) - 0.5) / fwidth(c); return 1.0 - min(d / w, 1.0); }
      void main(){
        float minor = max(line(vW.x/120.0, 1.0), line(vW.z/120.0, 1.0));
        float major = max(line(vW.x/600.0, 1.2), line(vW.z/600.0, 1.2));
        float dist = abs(vW.z - uCam);
        float fade = exp(-dist/3800.0) * smoothstep(${HALFW + 200}.0, 300.0, abs(vW.x));
        float pulse = exp(-pow((mod(uCam - vW.z - uTime*900.0, 6000.0) - 600.0)/90.0, 2.0));
        vec3 c = vec3(0.25,0.88,1.0)*(minor*0.18 + major*0.45) + vec3(0.75,0.9,1.0)*pulse*major*0.9;
        gl_FragColor = vec4(c*fade*uA, 1.0); }`,
  });
  const floorMat = gridMat(1), ceilMat = gridMat(0.35);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(HALFW * 2 + 2400, LEN + 8000), floorMat);
  floor.rotation.x = -Math.PI / 2; floor.position.set(0, FLOOR, -LEN / 2 + 2000); scene.add(floor);
  const ceil = new THREE.Mesh(new THREE.PlaneGeometry(HALFW * 2 + 2400, LEN + 8000), ceilMat);
  ceil.rotation.x = Math.PI / 2; ceil.position.set(0, CEIL, -LEN / 2 + 2000); scene.add(ceil);

  // receding light beams along the corridor edges
  const beamMat = (c, o) => new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: o, blending: THREE.AdditiveBlending, depthWrite: false });
  const beamGeo = new THREE.BoxGeometry(6, 6, LEN + 8000);
  [[-HALFW, FLOOR, 0x3fe0ff, 0.9], [HALFW, FLOOR, 0x3fe0ff, 0.9], [-HALFW, CEIL, 0x3fe0ff, 0.35], [HALFW, CEIL, 0x3fe0ff, 0.35], [-HALFW * 0.55, FLOOR, 0xffb020, 0.35], [HALFW * 0.55, FLOOR, 0xffb020, 0.35]]
    .forEach(([x, y, c, o]) => { const b = new THREE.Mesh(beamGeo, beamMat(c, o)); b.position.set(x, y, -LEN / 2 + 2000); scene.add(b); });
  // soft light shafts
  const shaftMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
    fragmentShader: 'varying vec2 vUv; void main(){ float a = smoothstep(0.0,0.5,vUv.x)*smoothstep(1.0,0.5,vUv.x) * pow(1.0 - vUv.y, 1.6); gl_FragColor = vec4(vec3(0.25,0.75,1.0)*a*0.12, 1.0); }',
  });

  // portal frames at each stage depth (bracketed gates)
  const frameMat = new THREE.LineBasicMaterial({ color: 0x3fe0ff, transparent: true, opacity: 0.55, blending: THREE.AdditiveBlending, depthWrite: false });
  const frameDim = new THREE.LineBasicMaterial({ color: 0x5b7091, transparent: true, opacity: 0.4, depthWrite: false });
  function bracketGeo(w, h, l) {
    const p = []; const c = [[-w, h, 1, -1], [w, h, -1, -1], [-w, -h, 1, 1], [w, -h, -1, 1]];
    for (const [x, y, sx, sy] of c) { p.push(x, y, 0, x + sx * l, y, 0, x, y, 0, x, y + sy * l, 0); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); return g;
  }
  const gateW = HALFW - 40, gateH = (CEIL - FLOOR) / 2 - 20, gateY = (CEIL + FLOOR) / 2;
  const gateB = bracketGeo(gateW, gateH, 220), gateR = new THREE.EdgesGeometry(new THREE.PlaneGeometry(gateW * 2, gateH * 2));
  for (let k = 0; k <= N; k++) {
    const z = -k * DZ - 700;
    const b = new THREE.LineSegments(gateB, frameMat); b.position.set(0, gateY, z); scene.add(b);
    const r = new THREE.LineSegments(gateR, frameDim); r.position.set(0, gateY, z); scene.add(r);
    const shaft = new THREE.Mesh(new THREE.PlaneGeometry(520, CEIL - FLOOR), shaftMat); shaft.position.set((k % 2 ? 1 : -1) * 1050, gateY, z - 900); shaft.rotation.y = (k % 2 ? -1 : 1) * 0.5; scene.add(shaft);
  }

  // floating geometric nodes in the side zones, linked into a network
  const nodeGeo = new THREE.EdgesGeometry(new THREE.OctahedronGeometry(1, 0));
  const nodeMatC = new THREE.LineBasicMaterial({ color: 0x3fe0ff, transparent: true, opacity: 0.75, blending: THREE.AdditiveBlending });
  const nodeMatA = new THREE.LineBasicMaterial({ color: 0xffb020, transparent: true, opacity: 0.8, blending: THREE.AdditiveBlending });
  let sd = 42; const rnd = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
  const nodes = [];
  for (let i = 0; i < 90; i++) {
    const side = i % 2 ? 1 : -1, m = new THREE.LineSegments(nodeGeo, i % 9 === 0 ? nodeMatA : nodeMatC);
    m.position.set(side * (900 + rnd() * 550), FLOOR + 140 + rnd() * (CEIL - FLOOR - 260), 600 - rnd() * (LEN - 400));
    const s = 14 + rnd() * 26; m.scale.setScalar(s); m.userData.spin = 0.2 + rnd() * 0.6; scene.add(m); nodes.push(m);
  }
  const linkPts = [];
  nodes.forEach((a, i) => nodes.forEach((b, j) => { if (j > i && Math.sign(a.position.x) === Math.sign(b.position.x) && a.position.distanceTo(b.position) < 900) linkPts.push(a.position.x, a.position.y, a.position.z, b.position.x, b.position.y, b.position.z); }));
  const linkGeo = new THREE.BufferGeometry(); linkGeo.setAttribute('position', new THREE.Float32BufferAttribute(linkPts, 3));
  scene.add(new THREE.LineSegments(linkGeo, new THREE.LineBasicMaterial({ color: 0x3fe0ff, transparent: true, opacity: 0.16, blending: THREE.AdditiveBlending, depthWrite: false })));
  // dust
  const dustN = 2200, dp = new Float32Array(dustN * 3);
  for (let i = 0; i < dustN; i++) { dp[i * 3] = (rnd() - 0.5) * HALFW * 2.4; dp[i * 3 + 1] = FLOOR + rnd() * (CEIL - FLOOR); dp[i * 3 + 2] = 1000 - rnd() * LEN; }
  const dustGeo = new THREE.BufferGeometry(); dustGeo.setAttribute('position', new THREE.BufferAttribute(dp, 3));
  const dust = new THREE.Points(dustGeo, new THREE.PointsMaterial({ color: 0x9fdcff, size: 2.2, sizeAttenuation: false, transparent: true, opacity: 0.55, blending: THREE.AdditiveBlending, depthWrite: false }));
  scene.add(dust);

  const composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(scene, camera));
  const bloom = new UnrealBloomPass(new THREE.Vector2(VW, VH), 0.85, 0.5, 0.1); composer.addPass(bloom);
  composer.addPass(new OutputPass());
  function resize() {
    layout();
    renderer.setSize(VW, VH, false); composer.setPixelRatio(renderer.getPixelRatio()); composer.setSize(VW, VH);
    camera.aspect = VW / VH; camera.fov = (2 * Math.atan(VH / 2 / P) * 180) / Math.PI; camera.updateProjectionMatrix();
  }
  resize();
  addEventListener('resize', resize);

  // ---------------- HUD widgets
  const track = $('#track');
  const trackBtns = stages.map((st, k) => {
    const b = document.createElement('button'); b.type = 'button';
    b.innerHTML = `<i><b></b></i><span>${String(k).padStart(2, '0')} ${esc(st.dataset.title)}</span>`;
    b.setAttribute('aria-label', `Stage ${k}: ${st.dataset.title}`);
    b.addEventListener('click', () => goStage(k)); track.appendChild(b); return b;
  });
  const ruler = $('#ruler'), ticks = [];
  for (let i = 0; i < 40; i++) { const t = document.createElement('i'); if (i % 5 === 0) { t.className = 'm'; t.innerHTML = '<span></span>'; } ruler.appendChild(t); ticks.push(t); }
  const hudStage = $('#hud-stage'), hudMod = $('#hud-module'), hudZ = $('#hud-z'), hudClock = $('#hud-clock');

  // ---------------- scrolling (inertial wheel smoothing, glide between stages)
  const fine = matchMedia('(pointer: fine)').matches;
  let sTarget = scrollY, sCur = scrollY, sActive = false, glide = null, lastSet = -1;
  if (!reduced && fine) addEventListener('wheel', (ev) => {
    if (ev.ctrlKey) return; ev.preventDefault(); glide = null;
    const mult = ev.deltaMode === 1 ? 40 : ev.deltaMode === 2 ? VH : 1;
    if (!sActive) { sCur = scrollY; sTarget = scrollY; sActive = true; }
    sTarget = clamp(sTarget + ev.deltaY * mult, 0, maxScroll);
  }, { passive: false });
  addEventListener('scroll', () => { if (!sActive && !glide) sTarget = scrollY; else if (!glide && Math.abs(scrollY - lastSet) > 3) { sActive = false; sTarget = scrollY; } });
  function glideTo(y) {
    y = clamp(y, 0, maxScroll); sActive = false;
    if (reduced) { scrollTo(0, y); return; }
    glide = { from: scrollY, to: y, start: performance.now(), dur: Math.min(2600, 700 + (900 * Math.abs(y - scrollY)) / VH) };
  }
  const stageY = (k) => (d3 ? k * STEP : stages[k].offsetTop - 80);
  function goStage(k) { glideTo(stageY(clamp(k, 0, N - 1))); }
  addEventListener('keydown', (ev) => {
    if (!d3) return;
    const k = ev.key, next = ['ArrowRight', 'PageDown', ' '].includes(k), prev = ['ArrowLeft', 'PageUp'].includes(k);
    if (next || prev) { ev.preventDefault(); const cur = glide ? Math.round(glide.to / STEP) : Math.round(scrollY / STEP); goStage(cur + (next ? 1 : -1)); }
  });

  // ---------------- frame loop
  const t0 = performance.now();
  let last = t0, ftAvg = 16, good = 0, lastStage = -1, lastZtxt = '', lastClock = '';
  const stageState = stages.map(() => ({ op: -1, z: Infinity, vis: true }));
  function frame(now) {
    requestAnimationFrame(frame);
    const dt = Math.min(0.1, (now - last) / 1000); last = now; const time = (now - t0) / 1000, amb = reduced ? 0 : 1;
    if (glide) { const k = clamp((now - glide.start) / glide.dur); lastSet = glide.from + (glide.to - glide.from) * easeInOut(k); scrollTo(0, lastSet); if (k >= 1) { glide = null; sTarget = scrollY; } }
    else if (sActive) { sCur += (sTarget - sCur) * (1 - Math.exp(-dt * 8)); if (Math.abs(sTarget - sCur) < 0.5) { sCur = sTarget; sActive = false; } lastSet = sCur; scrollTo(0, sCur); }

    // camera depth from scroll: holds at each stage so the panel is read in focus
    let camZ, cur;
    if (d3) {
      const f = scrollY / STEP, k = clamp(Math.floor(f), 0, N - 1), fr = k >= N - 1 ? 0 : f - k;
      camZ = DZ * (k + smoother(clamp((fr - 0.22) / 0.56)));
      cur = clamp(Math.round(camZ / DZ), 0, N - 1);
    } else {
      camZ = (scrollY / Math.max(1, maxScroll)) * (N - 1) * DZ;
      cur = 0; for (let k = 0; k < N; k++) if (stages[k].getBoundingClientRect().top < VH * 0.5) cur = k;
    }

    // panels: focus at depth 0, approach from the corridor, fade as they pass
    if (d3) for (let k = 0; k < N; k++) {
      const rel = (camZ - k * DZ) / DZ, s = stageState[k];
      const vis = rel > -2.3 && rel < 0.45;
      if (vis !== s.vis) { stages[k].style.visibility = vis ? 'visible' : 'hidden'; s.vis = vis; }
      if (!vis) continue;
      const op = rel < 0 ? clamp(1 + rel * 0.55) * (1 - smooth(1.6, 2.3, -rel)) : 1 - smooth(0.04, 0.34, rel);
      const z = -k * DZ + camZ, lift = rel > 0 ? -rel * 260 : 0;
      if (Math.abs(z - s.z) > 0.3) { stages[k].style.transform = `translate3d(0,${lift.toFixed(1)}px,${z.toFixed(1)}px)`; s.z = z; }
      if (Math.abs(op - s.op) > 0.004) { stages[k].style.opacity = op.toFixed(3); stages[k].classList.toggle('off', op < 0.6); s.op = op; }
    }

    // background camera follows the same depth
    camera.position.set(Math.sin(time * 0.21) * 14 * amb, Math.sin(time * 0.17) * 9 * amb, P - camZ);
    camera.lookAt(camera.position.x * 0.5, camera.position.y * 0.5, -camZ - 4000);
    floorMat.uniforms.uTime.value = time * amb; floorMat.uniforms.uCam.value = P - camZ;
    ceilMat.uniforms.uTime.value = time * amb; ceilMat.uniforms.uCam.value = P - camZ;
    for (const n of nodes) { n.rotation.y = time * n.userData.spin * amb + n.position.z * 0.001; n.rotation.x = time * n.userData.spin * 0.6 * amb; }
    dust.position.y = Math.sin(time * 0.2) * 20 * amb;
    composer.render(dt);

    // HUD readouts
    if (cur !== lastStage) {
      lastStage = cur; hudStage.textContent = `${String(cur).padStart(2, '0')}/${String(N - 1).padStart(2, '0')}`; hudMod.textContent = stages[cur].dataset.mod;
      trackBtns.forEach((b, i) => b.setAttribute('aria-current', i === cur));
    }
    trackBtns.forEach((b, i) => { const fill = clamp(camZ / DZ - i + 1); b.firstChild.firstChild.style.width = `${(i <= cur ? 100 : fill * 100).toFixed(0)}%`; });
    const zt = `Z −${String(Math.round(camZ)).padStart(5, '0')}`; if (zt !== lastZtxt) { hudZ.textContent = zt; lastZtxt = zt; }
    const sec = Math.floor(time), ct = `${String(Math.floor(sec / 3600)).padStart(2, '0')}:${String(Math.floor(sec / 60) % 60).padStart(2, '0')}:${String(sec % 60).padStart(2, '0')}`;
    if (ct !== lastClock) { hudClock.textContent = ct; lastClock = ct; }
    const unit = 100, px = 22, rh = ruler.clientHeight, off = ((camZ / unit) % 1) * px;
    ticks.forEach((t, i) => {
      const yy = i * px - off; t.style.transform = `translateY(${yy.toFixed(1)}px)`; t.style.opacity = yy < 0 || yy > rh ? 0 : 1;
      if (t.firstChild) { const v = (Math.floor(camZ / unit) + i) * unit; const s = String(v); if (t.firstChild.textContent !== s) t.firstChild.textContent = s; }
    });

    // hold 60 fps: lower resolution before frames drop
    ftAvg = lerp(ftAvg, dt * 1000, 0.05);
    if (ftAvg > 19 && dprIndex < dprLevels.length - 1) { dprIndex++; renderer.setPixelRatio(dprLevels[dprIndex]); composer.setPixelRatio(dprLevels[dprIndex]); composer.setSize(VW, VH); ftAvg = 16; good = 0; }
    else if (ftAvg < 11 && dprIndex > 0) { if (++good > 300) { dprIndex--; renderer.setPixelRatio(dprLevels[dprIndex]); composer.setPixelRatio(dprLevels[dprIndex]); composer.setSize(VW, VH); good = 0; } } else good = 0;
  }
  document.fonts.ready.then(() => { layout(); });
  requestAnimationFrame(frame);
  window.__hud = { get STEP() { return STEP; }, N, goStage, camera, renderer, get dpr() { return renderer.getPixelRatio(); } };
}
