// The studio: camera, lamps and the coloured wall. Everything is drawn in one single step,
// straight to the screen. That keeps the page quick on computers with a small graphics card.
import * as T from 'three';

// The look of the picture: film-like contrast (AgX) with a little of the colour put back.
// The exposure setting carries "how much daylight": 1 is night, 2 is day.
T.ShaderChunk.tonemapping_pars_fragment = T.ShaderChunk.tonemapping_pars_fragment.replace('vec3 CustomToneMapping( vec3 color ) { return color; }', `
vec3 CustomToneMapping( vec3 color ) {
  vec3 x = AgXToneMapping( color / toneMappingExposure );
  x = mix( vec3( dot( x, vec3( 0.2126, 0.7152, 0.0722 ) ) ), x, 1.55 - 0.2 * toneMappingExposure );
  return max( mix( x, x * x * ( 3.0 - 2.0 * x ), 0.35 ), 0.0 );
}`);

const ROOM = /* glsl */`
#include <common>
uniform vec3 uGel, uCam; uniform float uDay, uGlow; uniform mat4 uUnproject; varying vec2 vNdc;
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void main() {
  vec4 far = uUnproject * vec4(vNdc, 1.0, 1.0); vec3 d = normalize(far.xyz / far.w - uCam);
  // The wall is a flat surface behind the machine, the floor is at zero, and a wide soft bend joins them.
  float tw = (-15.0 - uCam.z) / min(d.z, -1e-3); vec3 w = uCam + d * tw; if (d.z > -1e-3) w = uCam + d * 90.0;
  float tf = -uCam.y / min(d.y, -1e-3); vec3 f = uCam + d * tf;
  bool under = d.y < -1e-3 && tf < tw || d.y < -1e-3 && d.z > -1e-3;
  float lamp = exp(-dot((w.xy - vec2(1.0, 8.5)) * vec2(0.055, 0.075), (w.xy - vec2(1.0, 8.5)) * vec2(0.055, 0.075)));
  vec3 wall = uGel * (0.035 + uGlow * lamp * 0.62) + vec3(0.0035, 0.004, 0.005);
  float pool = exp(-dot(f.xz * vec2(0.05, 0.055), f.xz * vec2(0.05, 0.055)));
  float bend = smoothstep(4.0, -15.0, f.z);
  vec3 atWall = uGel * (0.035 + uGlow * exp(-pow((f.x - 1.0) * 0.055, 2.0) - 0.41) * 0.62) + vec3(0.0035, 0.004, 0.005);
  vec3 ground = mix(uGel * (0.02 + 0.10 * pool * uGlow) + vec3(0.012, 0.013, 0.015) * (0.3 + pool), atWall, bend * bend);
  vec3 night = under ? ground : wall;
  // Daylight: a pale room, a little warmer near the floor.
  float up = clamp(d.y * 0.5 + 0.5, 0.0, 1.0);
  vec3 day = mix(vec3(1.9, 1.98, 2.0), vec3(1.5, 2.3, 3.3), smoothstep(0.42, 0.8, up)) + 0.5 * pool * vec3(1.0, 0.98, 0.94) * float(under);
  day = mix(day, vec3(3.0, 3.1, 3.05), 0.45 * lamp * float(!under));
  gl_FragColor = vec4(mix(night, day, uDay), 1.0);
  #include <tonemapping_fragment>
  float dark = mix(0.5, 0.18, uDay);
  gl_FragColor.rgb *= smoothstep(0.8, 0.256, length(vNdc) * 0.5 * (dark + 0.32)); // darker corners
  #include <colorspace_fragment>
  gl_FragColor.rgb += (hash(gl_FragCoord.xy) - 0.5) / 255.0 * 1.6; // hides the steps between very similar colours
}`;

function softboxes(renderer) {
  const s = new T.Scene(), lamp = (w, h, x, y, z, k, tint = '#fff') => {
    const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: new T.Color(tint).multiplyScalar(k), side: T.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m);
  };
  s.add(new T.Mesh(new T.SphereGeometry(40, 24, 16), new T.MeshBasicMaterial({ color: '#0b0c0e', side: T.BackSide })));
  lamp(9, 14, -13, 7, 9, 7.5, '#fff6ec'); lamp(16, 4, 0, 16, 3, 6); lamp(2, 16, 15, 5, 5, 8, '#e8f0ff'); lamp(12, 2.4, 2, 1, 17, 1.6); lamp(7, 3, -5, 15, -9, 5);
  const gen = new T.PMREMGenerator(renderer), rt = gen.fromScene(s, 0.03);
  gen.dispose();
  return rt.texture;
}

export function createStage(canvas, level) {
  const renderer = new T.WebGLRenderer({ canvas, antialias: true, stencil: false, powerPreference: 'high-performance' });
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false; // only when something has moved: see scene.js
  const scene = new T.Scene(), camera = new T.PerspectiveCamera(24, 1, 1, 420);
  scene.environment = softboxes(renderer);
  renderer.toneMapping = T.CustomToneMapping;

  const roomU = { uGel: { value: new T.Color() }, uCam: { value: new T.Vector3() }, uDay: { value: 0 }, uGlow: { value: 1 }, uUnproject: { value: new T.Matrix4() } };
  const room = new T.Mesh(new T.PlaneGeometry(2, 2), new T.ShaderMaterial({
    uniforms: roomU, depthTest: false, depthWrite: false, fragmentShader: ROOM,
    vertexShader: 'varying vec2 vNdc; void main() { vNdc = position.xy; gl_Position = vec4(position.xy, 1.0, 1.0); }',
  }));
  room.frustumCulled = false; room.renderOrder = -100;
  const floor = new T.Mesh(new T.PlaneGeometry(48, 24).rotateX(-Math.PI / 2).translate(0, 0, 0), new T.ShadowMaterial({ opacity: 0.35 }));
  floor.material.onBeforeCompile = (sh) => { // the shadow fades out before it reaches the wall
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vFloor;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvFloor = position;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vFloor;').replace('#include <fog_fragment>', 'gl_FragColor.a *= smoothstep(-12.0, -2.0, vFloor.z) * smoothstep(24.0, 9.0, length(vFloor.xz));\n#include <fog_fragment>');
  };
  floor.receiveShadow = true; floor.renderOrder = -50;
  scene.add(room, floor);

  const key = new T.SpotLight('#fffaf4', 2600, 90, 0.46, 0.75, 2);
  key.position.set(-11, 21, 22); key.target.position.set(0, 5, 2); key.castShadow = true;
  key.shadow.mapSize.set(level.shadow, level.shadow); key.shadow.camera.near = 12; key.shadow.camera.far = 60; key.shadow.radius = 5; key.shadow.bias = -0.0004; key.shadow.normalBias = 0.03;
  const rim = new T.SpotLight('#fff', 2200, 80, 0.6, 1, 2);
  rim.position.set(14, 13, -13); rim.target.position.set(0, 5, 0);
  const back = new T.SpotLight('#fff', 700, 80, 0.7, 1, 2);
  back.position.set(-13, 9, -11); back.target.position.set(0, 6, 0);
  const near = new T.PointLight('#fff', 0, 14, 2);
  const sky = new T.HemisphereLight('#ffffff', '#77808a', 0);
  scene.add(key, key.target, rim, rim.target, back, back.target, near, sky);

  function size(w, h, ratio) {
    renderer.setPixelRatio(ratio);
    renderer.setSize(w, h, false);
    camera.aspect = w / h; camera.updateProjectionMatrix();
  }
  /** Close things are only drawn during the opening flight. The rest of the time this keeps distant surfaces clean. */
  function reach(from, to) {
    if (camera.near === from && camera.far === to) return;
    camera.near = from; camera.far = to; camera.updateProjectionMatrix();
  }
  function daylight(k) { roomU.uDay.value = k; renderer.toneMappingExposure = 1 + k; }
  function render() {
    camera.updateMatrixWorld();
    roomU.uCam.value.setFromMatrixPosition(camera.matrixWorld);
    roomU.uUnproject.value.copy(camera.matrixWorld).multiply(camera.projectionMatrixInverse);
    renderer.render(scene, camera);
  }
  return { renderer, scene, camera, lights: { key, rim, back, near, sky }, roomU, floor, size, reach, daylight, render };
}
