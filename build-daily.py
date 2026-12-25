"""Rebuild the DAILY list in index.html.

The layout seed is the date, MMDDYYYY. 24 December 2026 is 12242026.
The second number is a plan that beat that date. If none is found, the plan is left off.

Usage: python build-daily.py index.html [days]
Needs playwright, and the page served or opened as a file URL. This script opens the file itself.
A full year is one layout per day, then a plan search. It does not try a different layout seed.
"""
import sys, pathlib
from playwright.sync_api import sync_playwright

JS = r'''([d0, d1, tries]) => {
  store.set("tut", "1");
  const dateSeed = n => {
    const dt = new Date(DAY0 + (n - 1) * 864e5);
    return (dt.getUTCMonth() + 1) * 1e6 + dt.getUTCDate() * 1e4 + dt.getUTCFullYear();
  };
  const out = [];
  for (let d = d0; d < d1; d++) {
    const day = d + 1, seed = dateSeed(day), p = rollPuzzle(tierOf(day), dice(seed));
    let found = 0;
    for (let i = 1; i <= tries && !found; i++) {
      const g = guess(p, false, dice(i)), r = trial(p, g);
      if (!r.won) continue;
      let ok = 0;
      for (const e of [1e-6, -1e-6, 1e-5, -1e-5, 1e-4, -1e-4, 3e-4, -3e-4]) {
        const h = { shells: g.shells, you: g.you.map((u, j) => ({ ...u, x: u.x + e * (j % 2 ? 1 : -1), y: u.y + e })) };
        if (trial(p, h).won) ok++; else break;
      }
      if (ok === 8) found = i;
    }
    out.push([seed, found]);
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
    tries = int(sys.argv[3]) if len(sys.argv) > 3 else 600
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
        for d in range(days):
            seed, plan = page.evaluate(JS, [d, d + 1, tries])[0]
            out.append(b36(seed) + ("." + b36(plan) if plan else "."))
            print(f"{d + 1}/{days} {seed} plan {plan or 'none'}", file=sys.stderr)
        browser.close()
    print(" ".join(out))

if __name__ == "__main__":
    main()
