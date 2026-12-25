#!/usr/bin/env node
/* Build or extend the DAILY "k.plan" list in index.html using dateSeed(n) + k.
 * Usage: node build-daily.mjs index.html [days=364] [startDay=1]
 * Runs across CPU cores in Node (no browser/Playwright required). */
import fs from "node:fs";
import os from "node:os";
import { Worker, isMainThread, parentPort, workerData } from "node:worker_threads";
import { fileURLToPath } from "node:url";

if (isMainThread) {
  const htmlPath = process.argv[2] || "index.html";
  const days = parseInt(process.argv[3] || "364", 10);
  const startDay = parseInt(process.argv[4] || "1", 10);
  const html = fs.readFileSync(htmlPath, "utf8");
  const src = html.match(/<script>([\s\S]*?)<\/script>/)[1];

  const cores = Math.max(1, Math.min(os.cpus().length, days));
  const results = new Array(days);
  let nextIdx = 0, doneCount = 0;
  const t0 = Date.now();

  const spawnWorker = () => new Promise((resolve, reject) => {
    const w = new Worker(fileURLToPath(import.meta.url), { workerData: { src } });
    const dispatch = () => {
      if (nextIdx >= days) { w.postMessage(null); return; }
      const idx = nextIdx++;
      w.postMessage({ idx, day: startDay + idx });
    };
    w.on("message", ({ idx, day, entry, k, wins, lost }) => {
      results[idx] = entry;
      doneCount++;
      if (doneCount % 20 === 0 || doneCount === days) {
        const s = ((Date.now() - t0) / 1000).toFixed(1);
        process.stderr.write(`${doneCount}/${days} (day ${day} -> ${entry}, k=${k}, wins=${wins}, lost=${lost}) [${s}s]\n`);
      }
      dispatch();
    });
    w.on("error", reject);
    w.on("exit", code => code ? reject(new Error("worker exit " + code)) : resolve());
    dispatch();
  });

  await Promise.all(Array.from({ length: cores }, spawnWorker));
  process.stdout.write(results.join(" ") + "\n");
} else {
  const els = new Map();
  const makeEl = (id = "") => {
    const o = {
      id, hidden: false, innerHTML: "", textContent: "", value: "", content: "",
      style: { setProperty() {}, visibility: "" }, dataset: {},
      classList: { toggle() {}, remove() {}, add() {} },
      firstElementChild: { style: {} }, lastElementChild: { textContent: "" },
      setAttribute() {}, addEventListener() {},
      querySelector() { return makeEl(); }, querySelectorAll() { return []; },
      getBoundingClientRect() { return { left: 0, top: 0, width: 420, height: 630 }; },
      getContext() {
        return new Proxy({}, {
          get(_, p) {
            return p.includes("Gradient") ? () => ({ addColorStop() {} })
              : p === "createImageData" ? (w, h) => ({ data: new Uint8ClampedArray(w * h * 4) })
              : () => {};
          }
        });
      }
    };
    if (id) els.set(id, o);
    return o;
  };
  const st = new Map([["linetap-tut", "1"]]);
  Object.assign(globalThis, {
    Path2D: class {}, ResizeObserver: class { observe() {} }, requestAnimationFrame() {},
    localStorage: { getItem: k => st.has(k) ? st.get(k) : null, setItem: (k, v) => st.set(k, String(v)), removeItem: k => st.delete(k) },
    location: { protocol: "https:", origin: "https://jakobwrites.github.io", pathname: "/pike-and-powder/" },
    window: { matchMedia: () => ({ matches: false }), devicePixelRatio: 1 },
    document: {
      getElementById: id => els.get(id) || makeEl(id), createElement: makeEl,
      addEventListener() {}, querySelector() { return null; }, activeElement: { dataset: {} },
      documentElement: { style: { setProperty() {} }, classList: { toggle() {} } }, hidden: false
    }
  });
  globalThis.window.top = globalThis.window;
  const { dateSeed, tierOf, rollPuzzle, dice, guess, trial } = new Function(workerData.src + "\nreturn {dateSeed,tierOf,rollPuzzle,dice,guess,trial};")();
  const tierNeed = { easy: [60, 6, 20], normal: [90, 3, 10], hard: [130, 2, 6] };
  const eps = [1e-6, -1e-6, 1e-5, -1e-5, 1e-4, -1e-4, 3e-4, -3e-4];

  function solveDay(day) {
    const tier = tierOf(day), base = dateSeed(day), [n, lo, hi] = tierNeed[tier];
    for (let k = 0; k < 4000; k++) {
      const seed = base + k, p = rollPuzzle(tier, dice(seed));
      let bare = false;
      for (let i = 0; i < 32; i++) {
        if (trial(p, guess(p, true, dice(9e6 + i * 7 + seed * 13))).won) { bare = true; break; }
      }
      if (bare) continue;
      const wins = [];
      for (let i = 1; i <= n; i++) {
        const g = guess(p, false, dice(i)), r = trial(p, g);
        if (r.won) wins.push([r.lost, i, g]);
        if (wins.length > hi) break;
        if (i === 40 && !wins.length) break;
      }
      if (wins.length < lo || wins.length > hi) continue;
      wins.sort((a, b) => a[0] - b[0]);
      for (const [lost, planSeed, g] of wins) {
        let ok = 0;
        for (const e of eps) {
          const h = { shells: g.shells, you: g.you.map((u, j) => ({ ...u, x: u.x + e * (j % 2 ? 1 : -1), y: u.y + e })) };
          if (trial(p, h).won) ok++; else break;
        }
        if (ok === eps.length) return { entry: k.toString(36) + "." + planSeed.toString(36), k, wins: wins.length, lost };
      }
    }
    throw new Error("No puzzle found for day " + day);
  }

  parentPort.on("message", msg => {
    if (!msg) process.exit(0);
    const res = solveDay(msg.day);
    parentPort.postMessage({ idx: msg.idx, day: msg.day, ...res });
  });
}
