// Car: abstract base with physics, collisions and lap progress. Subclasses supply controls.
// Heading is atan2(x, z); in three.js turning right means heading decreases.
import { CAR_RADIUS } from './config.js';
import { approach, angleDiff, clamp, mod } from './math.js';
import { NitroSystem } from './nitro.js';

const AXLE = 1.15;

export class Car {
  constructor(name, track, color, { top, accel, turn, grip }) {
    if (new.target === Car) throw new TypeError('Car is abstract');
    Object.assign(this, { name, track, color, topSpeed: top, accel, turnRate: (turn * Math.PI) / 180, grip });
    this.nitro = new NitroSystem();
  }

  // Polymorphic hook.
  readControls() { throw new Error('readControls() not implemented'); }

  reset(distance, lateral) {
    [this.x, this.z] = this.track.pointAt(distance, lateral);
    const p = this.track.project(this.x, this.z);
    this.index = p.index; this.lastS = p.s; this.lateral = p.lateral;
    this.heading = this.travel = this.track.heading(p.index);
    this.speed = 0; this.steer = 0; this.distance = distance;
    this.finishTime = null; this.impact = 0;
    this.nitro.reset();
  }

  forward(angle = this.heading) { return [Math.sin(angle), Math.cos(angle)]; }

  update(dt) {
    const c = this.readControls(dt);
    this.impact = Math.max(0, this.impact - 3 * dt);
    this.nitro.update(dt, c.nitro && c.throttle > 0);
    this.#engine(c, dt);
    this.#steering(c, dt);
    const [dx, dz] = this.forward(this.travel);
    this.x += dx * this.speed * dt;
    this.z += dz * this.speed * dt;
    this.#walls(dt);
    this.#progress();
  }

  #engine({ throttle, brake }, dt) {
    const boost = this.nitro.active;
    const limit = this.topSpeed * (boost ? NitroSystem.SPEED : 1);
    let v = this.speed;
    if (brake) v = approach(v, 0, 45 * dt);
    else if (throttle > 0) {
      if (v < 0) v = approach(v, 0, 45 * dt);
      else if (v < limit) {
        const power = this.accel * (boost ? NitroSystem.ACCEL : 1);
        v = Math.min(limit, v + power * (1 - (0.65 * v) / limit) * throttle * dt);
      }
    } else if (throttle < 0) {
      v = v > 0 ? approach(v, 0, 36 * dt) : Math.max(-15, v - this.accel * 0.6 * dt);
    } else v = approach(v, 0, 6 * dt);
    if (v > limit) v = approach(v, limit, 16 * dt);
    this.speed = v;
  }

  #steering({ steer }, dt) {
    this.steer += (steer - this.steer) * Math.min(1, 9 * dt);
    const a = Math.abs(this.speed);
    const authority = Math.min(1, a / 9) * (1 - 0.35 * Math.min(1, a / this.topSpeed));
    this.heading -= this.steer * this.turnRate * authority * (Math.sign(this.speed) || 1) * dt;
    this.travel += angleDiff(this.heading, this.travel) * Math.min(1, this.grip * dt);
  }

  #walls(dt) {
    const limit = this.track.halfWidth - CAR_RADIUS;
    for (const offset of [AXLE, -AXLE]) {
      const [fx, fz] = this.forward();
      const p = this.track.project(this.x + fx * offset, this.z + fz * offset, this.index);
      const overlap = Math.abs(p.lateral) - limit;
      if (overlap <= 0) continue;
      const side = Math.sign(p.lateral), [rx, rz] = this.track.right(p.index);
      this.x -= rx * side * overlap;
      this.z -= rz * side * overlap;
      const [dx, dz] = this.forward(this.travel);
      const into = (dx * rx + dz * rz) * side * (Math.sign(this.speed) || 1);
      const scrape = 0.55 * this.topSpeed;
      if (Math.abs(this.speed) > scrape) {
        this.speed = Math.sign(this.speed) * Math.max(scrape, Math.abs(this.speed) - 40 * dt);
      }
      if (into <= 0) continue;
      if (into > 0.25 && this.impact <= 0 && Math.abs(this.speed) > 8) {
        this.speed *= 1 - 0.6 * into;
        this.impact = 1;
      }
      this.speed *= 1 - Math.min(1, 1.2 * into * dt);
      let along = this.track.heading(p.index);
      if (Math.abs(angleDiff(along, this.heading)) > Math.PI / 2) along += Math.PI;
      this.heading += angleDiff(along, this.heading) * Math.min(1, 5 * dt);
      this.travel += angleDiff(along, this.travel) * Math.min(1, 8 * dt);
    }
  }

  collide(other) {
    if (Math.hypot(other.x - this.x, other.z - this.z) > 2 * (AXLE + CAR_RADIUS)) return;
    const [ax, az] = this.forward(), [bx, bz] = other.forward();
    let best = null;
    for (const a of [AXLE, -AXLE]) {
      for (const b of [AXLE, -AXLE]) {
        const dx = other.x + bx * b - this.x - ax * a, dz = other.z + bz * b - this.z - az * a;
        const gap = Math.hypot(dx, dz);
        if (!best || gap < best.gap) best = { gap, dx, dz };
      }
    }
    const { gap, dx, dz } = best;
    if (gap >= 2 * CAR_RADIUS) return;
    const [nx, nz] = gap > 1e-6 ? [dx / gap, dz / gap] : [1, 0];
    const push = (2 * CAR_RADIUS - gap) / 2;
    this.x -= nx * push; this.z -= nz * push;
    other.x += nx * push; other.z += nz * push;
    const u = this.forward(this.travel), w = other.forward(other.travel);
    const an = u[0] * nx + u[1] * nz, bn = w[0] * nx + w[1] * nz;
    const closing = this.speed * an - other.speed * bn;
    if (closing > 0) {
      this.speed -= 0.6 * closing * an;
      other.speed += 0.6 * closing * bn;
      if (closing > 5) this.impact = other.impact = 1;
    }
  }

  #progress() {
    const p = this.track.project(this.x, this.z, this.index), half = this.track.length / 2;
    this.index = p.index; this.lateral = p.lateral;
    this.distance += mod(p.s - this.lastS + half, this.track.length) - half;
    this.lastS = p.s;
  }

  get wrongWay() {
    return Math.abs(angleDiff(this.track.heading(this.index), this.heading)) > 1.9;
  }
}

export class PlayerCar extends Car {
  constructor(track, model, input) {
    super('You', track, model.color, model);
    this.input = input;
  }

  readControls() {
    if (this.finishTime !== null) return { throttle: 0, steer: 0, brake: true, nitro: false };
    const k = (name) => (this.input.has(name) ? 1 : 0);
    return {
      throttle: k('KeyW') - k('KeyS'),
      steer: clamp(k('KeyD') - k('KeyA'), -1, 1),
      brake: this.input.has('Space'),
      nitro: this.input.has('ShiftLeft') || this.input.has('ShiftRight'),
    };
  }
}

export class AICar extends Car {
  constructor(track, { name, color, skill, lane }) {
    super(name, track, color, { top: 54 * skill + 3, accel: 22 * skill + 2, turn: 135, grip: 8 });
    this.skill = skill;
    this.homeLane = lane;
    this.rivals = [];
  }

  reset(distance, lateral) {
    super.reset(distance, lateral);
    this.lane = lateral;
    this.stuck = this.reversing = 0;
  }

  readControls(dt) {
    if (this.reversing > 0) {
      this.reversing -= dt;
      return { throttle: -1, steer: 0, brake: false, nitro: false };
    }
    const cap = this.#chooseLane(dt);
    const [tx, tz] = this.track.pointAt(this.distance + 9 + Math.abs(this.speed) * 0.3, this.lane);
    const error = angleDiff(Math.atan2(tx - this.x, tz - this.z), this.heading);
    const target = Math.min(this.#safeSpeed(), cap);
    this.stuck = Math.abs(this.speed) < 2 ? this.stuck + dt : 0;
    if (this.stuck > 2) { this.stuck = 0; this.reversing = 1; }
    return {
      throttle: this.speed < target ? 1 : 0,
      steer: clamp(-error / 0.24, -1, 1),
      brake: this.speed > target + 3,
      nitro: target >= this.topSpeed && Math.abs(error) < 0.1 && (this.nitro.active || this.nitro.fraction > 0.7),
    };
  }

  #safeSpeed() {
    let best = this.topSpeed;
    for (let ahead = 0; ahead < 80; ahead += 8) {
      const bend = this.track.curvature(this.distance + ahead);
      if (bend > 1e-4) best = Math.min(best, Math.sqrt((34 * this.skill) / bend + 60 * ahead));
    }
    return best;
  }

  #chooseLane(dt) {
    let wanted = this.homeLane, cap = Infinity;
    const length = this.track.length;
    for (const rival of this.rivals) {
      const gap = mod(rival.distance - this.distance + length / 2, length) - length / 2;
      if (gap <= 0 || gap >= 18) continue;
      if (gap < 6 && Math.abs(rival.lateral - this.lateral) < 2.4) cap = Math.min(cap, Math.max(8, rival.speed + 3));
      if (Math.min(Math.abs(rival.lateral - this.lateral), Math.abs(rival.lateral - this.homeLane)) < 3.5) {
        wanted = rival.lateral + (rival.lateral > 0 ? -5.5 : 5.5);
        break;
      }
    }
    this.lane += clamp(wanted - this.lane, -10 * dt, 10 * dt);
    return cap;
  }
}
