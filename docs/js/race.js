import { TOTAL_LAPS } from './config.js';

export class RaceManager {
  constructor(track, player, opponents) {
    this.track = track;
    this.player = player;
    this.cars = [player, ...opponents];
    this.laps = TOTAL_LAPS;
    for (const car of opponents) car.rivals = this.cars.filter((c) => c !== car);
    this.start();
  }

  start() {
    const grid = [[-22, 4], [-6, -4], [-10, 4], [-16, -4]];
    this.cars.forEach((car, i) => car.reset(...grid[i]));
    this.countdown = 3;
    this.time = 0;
    this.lapTimes = [];
    this.lapStart = 0;
  }

  update(dt) {
    while (dt > 1e-9) {
      const step = Math.min(dt, 1 / 60);
      dt -= step;
      this.#step(step);
    }
  }

  #step(dt) {
    if (this.countdown > 0) { this.countdown -= dt; return; }
    this.time += dt;
    this.cars.forEach((car) => car.update(dt));
    this.cars.forEach((car, i) => this.cars.slice(i + 1).forEach((other) => car.collide(other)));
    for (const car of this.cars) {
      if (car.finishTime === null && car.distance >= this.laps * this.track.length) car.finishTime = this.time;
    }
    const done = Math.min(this.laps, Math.floor(Math.max(0, this.player.distance) / this.track.length));
    if (done > this.lapTimes.length) {
      this.lapTimes.push(this.time - this.lapStart);
      this.lapStart = this.time;
    }
  }

  get finished() { return this.player.finishTime !== null; }
  get currentLap() {
    return Math.min(this.laps, Math.floor(Math.max(0, this.player.distance) / this.track.length) + 1);
  }
  get bestLap() { return this.lapTimes.length ? Math.min(...this.lapTimes) : null; }

  standings() {
    return [...this.cars].sort((a, b) =>
      (a.finishTime ?? 1e9) - (b.finishTime ?? 1e9) || b.distance - a.distance);
  }

  position() { return this.standings().indexOf(this.player) + 1; }
}
