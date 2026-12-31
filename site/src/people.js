// The small figures. Each one stands for a person, knows where it should be and hops there.
import * as T from 'three';
import { merge } from './geo.js';
import { sheet, glow } from './paint.js';

const v = (x, y) => new T.Vector2(x, y);
/** A turned wooden doll: round foot, body, shoulders, head. */
function doll() {
  const body = new T.LatheGeometry([v(0, 0), v(0.27, 0), v(0.285, 0.02), v(0.285, 0.05), v(0.265, 0.07), v(0.185, 0.075), v(0.178, 0.12), v(0.19, 0.28), v(0.215, 0.46), v(0.232, 0.56), v(0.228, 0.63), v(0.195, 0.695), v(0.13, 0.735), v(0.07, 0.75), v(0, 0.755)], 22);
  return merge([body, new T.SphereGeometry(0.19, 20, 14).translate(0, 0.925, 0)]);
}
export const COLOURS = {
  plain: [new T.Color('#e9ebee'), 0], phoned: [new T.Color('#7a34ff'), 1.15], missed: [new T.Color('#ff1220'), 0.62], fresh: [new T.Color('#35e08e'), 0.8], hint: [new T.Color('#ffffff'), 0.5],
};

export function createPeople(count, parent) {
  const geometry = doll(), glows = new T.InstancedBufferAttribute(new Float32Array(count * 3), 3);
  geometry.setAttribute('aGlow', glows);
  const material = new T.MeshPhysicalMaterial({ color: '#ffffff', roughness: 0.42, clearcoat: 0.4, clearcoatRoughness: 0.3 });
  material.onBeforeCompile = (s) => { // a figure that is lit shines by itself, brighter towards the head
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 aGlow; varying vec3 vGlow;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvGlow = aGlow * (0.5 + 0.62 * position.y);');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vGlow;').replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += vGlow;');
  };
  const mesh = new T.InstancedMesh(geometry, material, count);
  mesh.castShadow = mesh.receiveShadow = true; mesh.frustumCulled = false;
  // The light each figure throws on the board around its feet.
  const pool = new T.InstancedMesh(new T.PlaneGeometry(1.9, 1.9).rotateX(-Math.PI / 2), new T.MeshBasicMaterial({ map: sheet(1, 1, 64, glow).texture, blending: T.AdditiveBlending, transparent: true, depthWrite: false }), count);
  pool.frustumCulled = false; pool.renderOrder = 2;
  parent.add(mesh, pool);

  const zero = new T.Vector3(), m = new T.Matrix4(), s = new T.Vector3(), q = new T.Quaternion(), c = new T.Color();
  const list = Array.from({ length: count }, (_, i) => ({
    at: new T.Vector3(), from: new T.Vector3(), to: new T.Vector3(), t0: 0, long: 0, high: 0,
    tint: COLOURS.plain[0].clone(), light: 0, kind: 'plain', next: 'plain', when: 0, tall: 0.93 + ((i * 37) % 11) / 72, jump: 0,
  }));
  let time = 0, busy = true;

  return {
    list, material,
    get busy() { return busy; },
    place(i, x, y, z) { const p = list[i]; p.at.set(x, y, z); p.to.copy(p.at); p.from.copy(p.at); p.long = 0; busy = true; },
    /** Hop to a place. */
    send(i, x, y, z, { wait = 0, long = 0.75, high = 1.6 } = {}) {
      const p = list[i];
      if (p.to.distanceToSquared(zero.set(x, y, z)) < 1e-6) return;
      zero.set(0, 0, 0);
      p.from.copy(p.at); p.to.set(x, y, z); p.t0 = time + wait; p.long = long; p.high = high; busy = true;
    },
    paint(i, kind, wait = 0) { const p = list[i]; if (p.next === kind) return; p.next = kind; p.when = time + wait; busy = true; },
    nod(i, high = 0.35) { list[i].jump = time; list[i].jumpHigh = high; busy = true; },
    draw(dt, strength = 1, now = false) {
      time += now ? 60 : dt;
      let moving = false;
      list.forEach((p, i) => {
        if (p.long) {
          const k = T.MathUtils.clamp((time - p.t0) / p.long, 0, 1), e = T.MathUtils.smoothstep(k, 0, 1);
          p.at.lerpVectors(p.from, p.to, e); p.at.y += Math.sin(k * Math.PI) * p.high;
          if (k === 1) { p.at.copy(p.to); p.long = 0; } else moving = true;
        }
        if (p.next !== p.kind) { if (time >= p.when) p.kind = p.next; else moving = true; }
        const [tint, light] = COLOURS[p.kind], ease = now ? 1 : 1 - Math.exp(-dt * 12);
        if (Math.abs(p.light - light) > 0.004 || Math.abs(p.tint.g - tint.g) > 0.004) moving = true;
        p.tint.lerp(tint, ease); p.light += (light - p.light) * ease;
        const j = (time - p.jump) / 0.5, up = p.jump && j < 1 ? Math.sin(j * Math.PI) * p.jumpHigh : 0;
        if (up) moving = true;
        m.compose(s.set(p.at.x, p.at.y + up, p.at.z), q, zero.set(1, p.tall, 1)); mesh.setMatrixAt(i, m);
        mesh.setColorAt(i, p.tint);
        glows.setXYZ(i, p.tint.r * p.light * strength, p.tint.g * p.light * strength, p.tint.b * p.light * strength);
        m.compose(s.set(p.at.x, p.at.y + 0.03, p.at.z), q, zero.set(1, 1, 1)); pool.setMatrixAt(i, m);
        pool.setColorAt(i, c.copy(p.tint).multiplyScalar(p.light * 0.42 * strength));
      });
      mesh.instanceMatrix.needsUpdate = mesh.instanceColor.needsUpdate = glows.needsUpdate = pool.instanceMatrix.needsUpdate = pool.instanceColor.needsUpdate = true;
      const was = busy; busy = moving;
      return was || moving;
    },
  };
}
