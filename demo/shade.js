// How open to the room every spot in the tree is, from 0 (deep inside) to 1. Worked out once from the density of the needles.
const DIRS = []; for (let i = 0; i < 18; i++) { const y = 1 - (i + .5) / 9, r = Math.sqrt(1 - y * y), a = i * 2.39996; DIRS.push([Math.cos(a) * r, y, Math.sin(a) * r, 1 + .55 * y]); }
const THICK = 1.15, STEPS = 9;                                            // how much the needles block; cells looked through in every direction

/** Returns openness sampled on a grid of nx * ny * nz over the box min, size */
export function openness(fronds, min, size, [nx, ny, nz]) {
  const X = nx >> 1, Y = ny >> 1, Z = nz >> 1, d = new Float32Array(X * Y * Z), o = new Float32Array(X * Y * Z), at = (x, y, z) => x + X * (y + Y * z);
  for (const f of fronds) for (let t = .15; t < 1; t += .23) for (const side of [-.06, .06]) {
    const p = [0, 1, 2].map(k => f[11 + k] + f[2 + k * 3] * .3 * t + f[4 + k * 3] * side * (1 - t)), x = (p[0] - min.x) / size.x * X - .5, y = (p[1] - min.y) / size.y * Y - .5, z = (p[2] - min.z) / size.z * Z - .5, a = Math.floor(x), b = Math.floor(y), c = Math.floor(z);
    if (a < 0 || b < 0 || c < 0 || a > X - 2 || b > Y - 2 || c > Z - 2) continue;
    for (let i = 0; i < 8; i++) { const u = i & 1, v = i >> 1 & 1, w = i >> 2; d[at(a + u, b + v, c + w)] += Math.abs(1 - u - x + a) * Math.abs(1 - v - y + b) * Math.abs(1 - w - z + c) / 8; }
  }
  for (let z = 0; z < Z; z++) for (let y = 0; y < Y; y++) for (let x = 0; x < X; x++) {
    let sum = 0, all = 0;
    for (const [dx, dy, dz, w] of DIRS) {
      let q = 0; for (let s = 1; s <= STEPS; s++) { const a = Math.round(x + dx * s), b = Math.round(y + dy * s), c = Math.round(z + dz * s); if (a < 0 || b < 0 || c < 0 || a >= X || b >= Y || c >= Z) break; q += d[at(a, b, c)]; }
      sum += w * Math.exp(-q * THICK); all += w;
    }
    o[at(x, y, z)] = sum / all;
  }
  const out = new Float32Array(nx * ny * nz), cl = (v, n) => Math.max(0, Math.min(n - 1.001, v));
  for (let z = 0, i = 0; z < nz; z++) for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++, i++) {
    const p = cl((x + .5) / nx * X - .5, X), q = cl((y + .5) / ny * Y - .5, Y), r = cl((z + .5) / nz * Z - .5, Z), a = p | 0, b = q | 0, c = r | 0; let v = 0;
    for (let k = 0; k < 8; k++) { const u = k & 1, s = k >> 1 & 1, w = k >> 2; v += o[at(a + u, b + s, c + w)] * Math.abs(1 - u - p + a) * Math.abs(1 - s - q + b) * Math.abs(1 - w - r + c); }
    out[i] = v;
  }
  return out;
}
