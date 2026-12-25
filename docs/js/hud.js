import { KMH } from './config.js';

export const $ = (id) => document.getElementById(id);
export const formatTime = (s) => {
  if (s === null) return '--:--.--';
  const h = Math.round(s * 100), two = (n) => String(n).padStart(2, '0');
  return `${two(Math.floor(h / 6000))}:${two(Math.floor(h / 100) % 60)}.${two(h % 100)}`;
};
export const ordinal = (n) => `${n}${['ST', 'ND', 'RD'][n - 1] ?? 'TH'}`;

export class HUD {
  constructor(track) {
    this.map = $('minimap').getContext('2d');
    const xs = track.points.map((p) => p[0]), zs = track.points.map((p) => p[1]);
    const cx = (Math.min(...xs) + Math.max(...xs)) / 2, cz = (Math.min(...zs) + Math.max(...zs)) / 2;
    const scale = 140 / Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...zs) - Math.min(...zs));
    this.toMap = (x, z) => [80 - (x - cx) * scale, 80 - (z - cz) * scale];
    this.path = new Path2D();
    track.points.forEach((p, i) => this.path[i ? 'lineTo' : 'moveTo'](...this.toMap(...p)));
    this.path.closePath();
  }

  update(race) {
    const p = race.player, kmh = Math.abs(p.speed) * KMH;
    $('pos').textContent = `${ordinal(race.position())} / ${race.cars.length}`;
    $('lap').textContent = `LAP ${race.currentLap} / ${race.laps}`;
    $('time').textContent = formatTime(race.time);
    $('best').textContent = `BEST ${formatTime(race.bestLap)}`;
    $('kmh').textContent = Math.floor(kmh);
    $('dial').style.setProperty('--fill', `${Math.min(1, kmh / 300) * 270}deg`);
    $('nitro').style.width = `${p.nitro.fraction * 100}%`;
    $('count').textContent = race.countdown > 0 ? Math.ceil(race.countdown) : race.time < 0.9 ? 'GO!' : '';
    $('warn').textContent = p.wrongWay && race.time > 1 ? 'WRONG WAY!' : '';
    this.map.clearRect(0, 0, 160, 160);
    this.map.strokeStyle = '#96a0b9';
    this.map.lineWidth = 4;
    this.map.stroke(this.path);
    for (const car of [...race.cars].reverse()) {
      this.map.fillStyle = `#${car.color.toString(16).padStart(6, '0')}`;
      this.map.beginPath();
      this.map.arc(...this.toMap(car.x, car.z), car === p ? 6 : 4, 0, Math.PI * 2);
      this.map.fill();
    }
  }
}
