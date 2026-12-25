"""Rebuild or extend the DAILY "k.plan" list in index.html using dateSeed(n) + k.

Each entry is "k.plan" in base-36:
  k    = smallest non-negative offset from dateSeed(day) (MMDDYYYY) that passes the solvability & difficulty checks.
  plan = seed for guess(p, false, dice(plan)) proven to win and survive position perturbations.

Usage:
  python build-daily.py index.html [days=364] [start_day=1]
  (Faster, multi-core without Playwright: node build-daily.mjs index.html [days=364] [start_day=1])
"""
import sys, pathlib
from playwright.sync_api import sync_playwright

JS = r'''([d0, d1]) => {
  store.set("tut", "1");
  const tierNeed = { easy: [60, 6, 20], normal: [90, 3, 10], hard: [130, 2, 6] };
  const eps = [1e-6, -1e-6, 1e-5, -1e-5, 1e-4, -1e-4, 3e-4, -3e-4];
  const out = [];
  for (let d = d0; d < d1; d++) {
    const day = d + 1, tier = tierOf(day), base = dateSeed(day), [n, lo, hi] = tierNeed[tier];
    let found = null;
    for (let k = 0; k < 4000 && !found; k++) {
      const seed = base + k, p = rollPuzzle(tier, dice(seed));
      let bare = false;
      for (let i = 0; i < 32; i++) if (trial(p, guess(p, true, dice(9e6 + i * 7 + seed * 13))).won) { bare = true; break; }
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
        if (ok === eps.length) { found = [k, planSeed]; break; }
      }
    }
    out.push(found);
  }
  return out;
}'''

def b36(n):
    out = ""
    while n:
        n, r = divmod(n, 36)
        out = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + out
    return out or "0"

def main():
    page_url = sys.argv[1] if sys.argv[1].startswith("http") else pathlib.Path(sys.argv[1]).resolve().as_uri()
    days = int(sys.argv[2]) if len(sys.argv) > 2 else 364
    start = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path="/usr/bin/chromium-browser", headless=True)
        page = browser.new_page()
        page.goto(page_url, wait_until="load")
        page.set_default_timeout(0)
        check = page.evaluate("""() => {
          const dt = new Date(DAY0 + 864e5);
          return (dt.getUTCMonth() + 1) * 1e6 + dt.getUTCDate() * 1e4 + dt.getUTCFullYear();
        }""")
        if check != 12242026:
            sys.exit(f"date seed check failed: day 2 is {check}, expected 12242026")
        out = []
        for i in range(days):
            d = start - 1 + i
            hit = page.evaluate(JS, [d, d + 1])[0]
            if not hit:
                sys.exit(f"No puzzle found for day {d + 1}")
            k, plan = hit
            out.append(b36(k) + "." + b36(plan))
            print(f"{i + 1}/{days} (day {d + 1}) k={k} plan={plan}", file=sys.stderr)
        browser.close()
    print(" ".join(out))

if __name__ == "__main__":
    main()
