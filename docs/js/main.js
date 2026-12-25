// GameManager: owns the objects and switches between screens.
import * as THREE from '../vendor/three.module.min.js';
import { Leaderboard } from './api.js';
import { AICar, PlayerCar } from './car.js';
import { AI_DRIVERS, CAR_MODELS } from './config.js';
import { $, HUD, formatTime, ordinal } from './hud.js';
import { RaceManager } from './race.js';
import { CameraController, CarView, buildTrack } from './scene.js';
import { RaceTrack } from './track.js';

class GameManager {
  constructor() {
    this.input = new Set();
    this.track = new RaceTrack();
    this.renderer = new THREE.WebGLRenderer({ canvas: $('view'), antialias: true });
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x87beeb);
    this.scene.add(new THREE.HemisphereLight(0xffffff, 0x556655, 2.2));
    const sun = new THREE.DirectionalLight(0xffffff, 1.4);
    sun.position.set(40, 90, -30);
    this.scene.add(sun);
    buildTrack(this.scene, this.track);
    this.camera = new CameraController();
    this.hud = new HUD(this.track);
    this.board = new Leaderboard();
    this.opponents = AI_DRIVERS.map((d) => new AICar(this.track, d));
    this.views = [];
    this.choice = 0;
    this.spawn();
    this.bind();
    this.show('menu');
    this.clock = new THREE.Clock();
    this.renderer.setAnimationLoop(() => this.frame());
  }

  spawn() {
    this.views.forEach((v) => v.dispose(this.scene));
    this.player = new PlayerCar(this.track, CAR_MODELS[this.choice], this.input);
    this.race = new RaceManager(this.track, this.player, this.opponents);
    this.views = this.race.cars.map((car) => new CarView(this.scene, car));
    this.describe();
  }

  describe() {
    const spec = CAR_MODELS[this.choice];
    $('carName').textContent = spec.name;
    $('selected').textContent = `Selected: ${spec.name}`;
    for (const key of ['top', 'accel', 'turn', 'grip']) {
      $(`stat-${key}`).style.width = `${(100 * spec[key]) / Math.max(...CAR_MODELS.map((m) => m[key]))}%`;
    }
  }

  show(state) {
    this.state = state;
    document.body.dataset.state = state;
    this.input.clear();
  }

  menu() { this.race.start(); this.show('menu'); }

  start() {
    this.race.start();
    this.saved = false;
    this.camera.snap(this.player);
    document.activeElement?.blur();
    this.show('race');
  }

  finish() {
    const place = this.race.position(), won = place === 1;
    $('verdict').textContent = won ? 'YOU WIN!' : 'YOU LOSE';
    $('verdict').className = won ? 'good' : 'bad';
    $('summary').textContent = `You finished ${ordinal(place)} · Time ${formatTime(this.player.finishTime)} · Best lap ${formatTime(this.race.bestLap)}`;
    $('saveRow').hidden = false;
    this.show('result');
    this.standings();
    this.scores();
  }

  standings() {
    $('standings').replaceChildren(...this.race.standings().map((car) => {
      const li = document.createElement('li');
      li.textContent = `${car.name} — ${car.finishTime === null ? 'still racing' : formatTime(car.finishTime)}`;
      li.className = car === this.player ? 'me' : '';
      return li;
    }));
  }

  async scores(entry) {
    const list = entry ? await this.board.submit(entry) : await this.board.top();
    $('boardTitle').textContent = this.board.online ? 'ONLINE LEADERBOARD' : 'BEST TIMES (this device)';
    $('board').replaceChildren(...list.slice(0, 5).map((s) => {
      const li = document.createElement('li');
      li.textContent = `${s.name} — ${formatTime(s.time)} (${s.car})`;
      return li;
    }));
  }

  bind() {
    const actions = {
      play: () => this.start(),
      select: () => this.show('select'),
      menu: () => this.menu(),
      pause: () => this.state === 'race' && this.show('paused'),
      resume: () => this.show('race'),
      prev: () => this.cycle(-1),
      next: () => this.cycle(1),
      save: () => {
        if (this.saved) return;
        this.saved = true;
        $('saveRow').hidden = true;
        this.scores({
          name: $('driver').value.trim().slice(0, 16) || 'Driver',
          time: Math.round(this.player.finishTime * 100) / 100,
          car: CAR_MODELS[this.choice].name,
        });
      },
    };
    document.querySelectorAll('[data-action]').forEach((el) =>
      el.addEventListener('click', () => actions[el.dataset.action]()));
    addEventListener('keydown', (e) => {
      if (e.code === 'Escape') {
        if (this.state === 'race') this.show('paused');
        else if (this.state === 'paused') this.show('race');
        else if (this.state === 'select') this.menu();
      }
      if (this.state !== 'race') return;
      if (e.code === 'Space') e.preventDefault();
      this.input.add(e.code);
    });
    addEventListener('keyup', (e) => this.input.delete(e.code));
    addEventListener('blur', () => { this.input.clear(); if (this.state === 'race') this.show('paused'); });
    document.querySelectorAll('[data-key]').forEach((el) => {
      const press = (e) => { e.preventDefault(); this.input.add(el.dataset.key); };
      const release = () => this.input.delete(el.dataset.key);
      el.addEventListener('pointerdown', press);
      ['pointerup', 'pointercancel', 'pointerleave'].forEach((t) => el.addEventListener(t, release));
      el.addEventListener('contextmenu', (e) => e.preventDefault());
    });
  }

  cycle(step) {
    this.choice = (this.choice + step + CAR_MODELS.length) % CAR_MODELS.length;
    this.spawn();
  }

  frame() {
    const dt = Math.min(this.clock.getDelta(), 0.1);
    const size = this.renderer.getSize(new THREE.Vector2());
    if (size.x !== innerWidth || size.y !== innerHeight) {
      this.renderer.setSize(innerWidth, innerHeight, false);
      this.camera.camera.aspect = innerWidth / innerHeight;
      this.camera.camera.updateProjectionMatrix();
    }
    if (this.state === 'menu' || this.state === 'select') {
      this.camera.showcase(this.player, dt, innerWidth > 800);
    } else if (this.state !== 'paused') {
      this.race.update(dt);
      this.camera.follow(this.player, dt);
      this.hud.update(this.race);
      if (this.state === 'race' && this.race.finished) this.finish();
      else if (this.state === 'result') this.standings();
    }
    this.views.forEach((v) => v.sync());
    this.renderer.render(this.scene, this.camera.camera);
  }
}

window.game = new GameManager();
