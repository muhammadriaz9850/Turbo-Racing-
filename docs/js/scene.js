// Rendering only: track scenery, car models and the camera.
import * as THREE from '../vendor/three.module.min.js';

const lambert = (color) => new THREE.MeshLambertMaterial({ color, side: THREE.DoubleSide });

function box(parent, size, pos, color, ry = 0) {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(...size), lambert(color));
  mesh.position.set(...pos);
  mesh.rotation.y = ry;
  parent.add(mesh);
  return mesh;
}

export function buildTrack(scene, track) {
  const verts = [], colors = [], tint = new THREE.Color();
  const quad = (pts, hex) => {
    tint.set(hex);
    for (const i of [0, 1, 2, 0, 2, 3]) { verts.push(...pts[i]); colors.push(tint.r, tint.g, tint.b); }
  };
  const edge = (i, lat, y) => {
    const [x, z] = track.points[i], [rx, rz] = track.right(i);
    return [x + rx * lat, y, z + rz * lat];
  };
  const half = track.halfWidth;
  for (let i = 0; i < track.count; i++) {
    const j = (i + 1) % track.count;
    const strip = (a, b, y, hex) => quad([edge(i, a, y), edge(j, a, y), edge(j, b, y), edge(i, b, y)], hex);
    strip(-half, half, 0.02, i % 8 < 4 ? 0x3a3c44 : 0x3f4149);
    if (i % 6 < 3) strip(-0.2, 0.2, 0.04, 0xebebeb);
    const stripe = i % 4 < 2 ? 0xdc2d2d : 0xf0f0f0;
    for (const side of [-1, 1]) {
      strip(side * (half - 1), side * half, 0.05, stripe);
      const w = side * (half + 0.3);
      quad([edge(i, w, 0), edge(j, w, 0), edge(j, w, 1.1), edge(i, w, 1.1)], stripe);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
  geo.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  scene.add(new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide })));

  const ground = new THREE.Mesh(new THREE.PlaneGeometry(1600, 1600), lambert(0x3e873e));
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = -0.05;
  scene.add(ground);

  // Start line and gantry
  const heading = track.heading(0), cell = (half * 2) / 12;
  for (let row = 0; row < 2; row++) {
    for (let col = 0; col < 12; col++) {
      const [x, z] = track.pointAt(row * 1.5, -half + cell * (col + 0.5));
      box(scene, [cell, 0.02, 1.5], [x, 0.07, z], (row + col) % 2 ? 0xf5f5f5 : 0x141414, heading);
    }
  }
  for (const side of [-1, 1]) {
    const [x, z] = track.pointAt(0, side * (half + 1.2));
    box(scene, [0.9, 8, 0.9], [x, 4, z], 0xc8c8d2, heading);
  }
  const [gx, gz] = track.pointAt(0);
  box(scene, [half * 2 + 3.3, 1.6, 0.8], [gx, 8.4, gz], 0x191e32, heading);
  box(scene, [half * 2, 0.5, 0.9], [gx, 8.4, gz], 0xffb800, heading);

  // Trees and mountains (seeded so every visit looks the same)
  let seed = 7;
  const rand = (a, b) => { seed = (seed * 16807) % 2147483647; return a + (b - a) * (seed / 2147483647); };
  const cone = (r, h, hex, x, y, z) => {
    const mesh = new THREE.Mesh(new THREE.ConeGeometry(r, h, 7),
      new THREE.MeshLambertMaterial({ color: hex, flatShading: true }));
    mesh.position.set(x, y + h / 2, z);
    scene.add(mesh);
  };
  for (let placed = 0; placed < 220;) {
    const x = rand(-330, 80), z = rand(-220, 260);
    if (track.points.some(([px, pz]) => Math.hypot(px - x, pz - z) < half + 7)) continue;
    const s = rand(0.8, 1.6);
    box(scene, [0.6, 2 * s, 0.6], [x, s, z], 0x694628);
    cone(2.2 * s, 3.5 * s, 0x1e6937, x, 1.5 * s, z);
    cone(1.6 * s, 3 * s, 0x287d3e, x, 3 * s, z);
    placed++;
  }
  for (let i = 0; i < 18; i++) {
    const a = (Math.PI * 2 * i) / 18;
    cone(rand(75, 120), rand(40, 85), 0x5f7396, -120 + 420 * Math.cos(a), -2, 20 + 420 * Math.sin(a));
  }
}

export class CarView {
  constructor(scene, car) {
    this.car = car;
    this.group = new THREE.Group();
    const g = this.group, paint = car.color;
    box(g, [2.1, 0.55, 4.2], [0, 0.65, 0], paint);
    box(g, [1.6, 0.55, 1.8], [0, 1.15, -0.35], 0x232d46);
    box(g, [1.62, 0.12, 1.2], [0, 1.47, -0.45], paint);
    box(g, [0.45, 0.14, 1.75], [0, 0.95, 1.2], 0xf5f5f5);
    box(g, [2.2, 0.12, 0.55], [0, 1.42, -1.95], 0x19191e);
    this.flames = new THREE.Group();
    for (const x of [-0.75, 0.75]) {
      box(g, [0.12, 0.5, 0.25], [x, 1.15, -1.95], 0x19191e);
      box(g, [0.45, 0.18, 0.06], [x, 0.72, 2.12], 0xfffabe);
      box(g, [0.45, 0.18, 0.06], [x, 0.72, -2.12], 0xff1e1e);
      box(this.flames, [0.3, 0.25, 1.1], [x * 0.6, 0.55, -2.7], 0x00d2ff);
      for (const z of [-1.35, 1.4]) box(g, [0.45, 0.9, 0.9], [x * 1.45, 0.45, z], 0x16161a);
    }
    g.add(this.flames);
    scene.add(g);
    this.sync();
  }

  sync() {
    this.group.position.set(this.car.x, 0, this.car.z);
    this.group.rotation.y = this.car.heading;
    this.flames.visible = this.car.nitro.active;
  }

  dispose(scene) { scene.remove(this.group); }
}

export class CameraController {
  constructor() {
    this.camera = new THREE.PerspectiveCamera(65, 1, 0.5, 1500);
    this.orbit = 3.5;
  }

  #target(car) {
    const [fx, fz] = car.forward(), back = 11.5 + Math.max(0, car.speed) * 0.04;
    return new THREE.Vector3(car.x - fx * back, 5.2, car.z - fz * back);
  }

  snap(car) { this.camera.position.copy(this.#target(car)); this.follow(car, 0); }

  follow(car, dt) {
    this.camera.position.lerp(this.#target(car), 1 - Math.exp(-8 * dt));
    const shake = car.impact * 0.25;
    this.camera.position.x += (Math.random() - 0.5) * shake;
    this.camera.position.y += (Math.random() - 0.5) * shake;
    const [fx, fz] = car.forward();
    this.camera.lookAt(car.x + fx * 7, 1.4, car.z + fz * 7);
    this.#fov(car.nitro.active ? 78 : 65, dt);
  }

  showcase(car, dt, wide) {
    this.orbit += 0.28 * dt;
    const a = this.orbit, shift = wide ? -3 : 0;
    this.camera.position.set(car.x + Math.sin(a) * 11, 4, car.z + Math.cos(a) * 11);
    this.camera.lookAt(car.x + Math.cos(a) * shift, wide ? 1 : -1.5, car.z - Math.sin(a) * shift);
    this.#fov(60, 1);
  }

  #fov(wanted, dt) {
    this.camera.fov += (wanted - this.camera.fov) * Math.min(1, 5 * dt);
    this.camera.updateProjectionMatrix();
  }
}
