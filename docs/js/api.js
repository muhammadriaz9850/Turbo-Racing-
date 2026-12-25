// Leaderboard client: uses the Python backend if reachable, else this browser's storage.
export class Leaderboard {
  constructor(base = window.TURBO_API ?? '') { this.url = `${base}/api/scores`; this.online = false; }

  async #request(options) {
    const res = await fetch(this.url, { ...options, signal: AbortSignal.timeout(4000) });
    if (!res.ok) throw new Error(res.status);
    const data = await res.json();
    if (!Array.isArray(data)) throw new Error('bad response');
    return data;
  }

  #local() {
    try { return JSON.parse(localStorage.getItem('turbo-scores')) ?? []; } catch { return []; }
  }

  async top() {
    try { const d = await this.#request(); this.online = true; return d; }
    catch { this.online = false; return this.#local(); }
  }

  async submit(entry) {
    try {
      const d = await this.#request({
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(entry),
      });
      this.online = true;
      return d;
    } catch {
      this.online = false;
      const d = [...this.#local(), entry].sort((a, b) => a.time - b.time).slice(0, 10);
      try { localStorage.setItem('turbo-scores', JSON.stringify(d)); } catch { /* storage blocked */ }
      return d;
    }
  }
}
