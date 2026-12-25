export class NitroSystem {
  static SPEED = 1.32;
  static ACCEL = 1.9;
  #amount; #active; #cooldown;

  constructor() { this.reset(); }
  reset() { this.#amount = 100; this.#active = false; this.#cooldown = 0; }
  get fraction() { return this.#amount / 100; }
  get active() { return this.#active; }

  update(dt, requested) {
    this.#active = requested && this.#amount > (this.#active ? 0 : 10);
    if (this.#active) {
      this.#amount = Math.max(0, this.#amount - 34 * dt);
      this.#cooldown = 1;
    } else if (this.#cooldown > 0) {
      this.#cooldown -= dt;
    } else {
      this.#amount = Math.min(100, this.#amount + 9 * dt);
    }
  }
}
