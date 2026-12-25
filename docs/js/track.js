// RaceTrack: centreline geometry only (no rendering), used by physics and AI.
import { HALF_WIDTH } from './config.js';
import { angleDiff, mod } from './math.js';

// Screen-right is -x when facing +z in three.js, so x is mirrored for a natural layout.
const CONTROL = [[0, 0], [0, 70], [20, 125], [75, 150], [140, 140], [165, 95], [130, 55],
  [145, 5], [195, -25], [190, -90], [130, -115], [50, -100], [8, -60]]
  .map(([x, z]) => [-x * 1.25, z * 1.25]);

const spline = (a, b, c, d, t) => 0.5 * (2 * b + (c - a) * t +
  (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3);

export class RaceTrack {
  constructor() {
    this.halfWidth = HALF_WIDTH;
    this.points = this.#resample(this.#dense());
    this.count = this.points.length;
    this.segment = this.length / this.count;
  }

  #dense() {
    const n = CONTROL.length, out = [];
    for (let i = 0; i < n; i++) {
      const p = [-1, 0, 1, 2].map((k) => CONTROL[mod(i + k, n)]);
      for (let s = 0; s < 40; s++) {
        out.push([0, 1].map((axis) => spline(p[0][axis], p[1][axis], p[2][axis], p[3][axis], s / 40)));
      }
    }
    out.push(out[0]);
    return out;
  }

  #resample(dense) {
    const dist = [0];
    for (let i = 1; i < dense.length; i++) {
      dist.push(dist[i - 1] + Math.hypot(dense[i][0] - dense[i - 1][0], dense[i][1] - dense[i - 1][1]));
    }
    this.length = dist.at(-1);
    const count = Math.floor(this.length / 2);
    let j = 0;
    return Array.from({ length: count }, (_, i) => {
      const target = (i * this.length) / count;
      while (dist[j + 1] < target) j++;
      const t = (target - dist[j]) / (dist[j + 1] - dist[j]);
      return [0, 1].map((a) => dense[j][a] + (dense[j + 1][a] - dense[j][a]) * t);
    });
  }

  tangent(i) {
    const a = this.points[mod(i - 1, this.count)], b = this.points[mod(i + 1, this.count)];
    const dx = b[0] - a[0], dz = b[1] - a[1], size = Math.hypot(dx, dz);
    return [dx / size, dz / size];
  }

  // Driver's right-hand side.
  right(i) {
    const [tx, tz] = this.tangent(i);
    return [-tz, tx];
  }

  heading(i) {
    const [tx, tz] = this.tangent(i);
    return Math.atan2(tx, tz);
  }

  pointAt(distance, lateral = 0) {
    const exact = mod(distance, this.length) / this.segment;
    const i = Math.floor(exact) % this.count, t = exact - Math.floor(exact);
    const a = this.points[i], b = this.points[(i + 1) % this.count], r = this.right(i);
    return [a[0] + (b[0] - a[0]) * t + r[0] * lateral, a[1] + (b[1] - a[1]) * t + r[1] * lateral];
  }

  // Nearest centreline sample; a hint keeps the search local.
  project(x, z, hint = null) {
    let best = 0, bestD = Infinity;
    const from = hint === null ? 0 : hint - 12, to = hint === null ? this.count : hint + 13;
    for (let k = from; k < to; k++) {
      const i = mod(k, this.count);
      const d = (this.points[i][0] - x) ** 2 + (this.points[i][1] - z) ** 2;
      if (d < bestD) { bestD = d; best = i; }
    }
    const [tx, tz] = this.tangent(best);
    const dx = x - this.points[best][0], dz = z - this.points[best][1];
    return {
      index: best,
      s: mod(best * this.segment + dx * tx + dz * tz, this.length),
      lateral: -dx * tz + dz * tx,
    };
  }

  curvature(distance, span = 8) {
    const i = Math.floor(mod(distance, this.length) / this.segment);
    const step = Math.max(1, Math.floor(span / this.segment));
    return Math.abs(angleDiff(this.heading((i + step) % this.count), this.heading(i))) / (step * this.segment);
  }
}
