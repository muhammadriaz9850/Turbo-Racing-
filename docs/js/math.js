export const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
export const mod = (v, n) => ((v % n) + n) % n;
export const angleDiff = (target, current) => mod(target - current + Math.PI, Math.PI * 2) - Math.PI;
export const approach = (v, target, step) =>
  v > target ? Math.max(target, v - step) : Math.min(target, v + step);
