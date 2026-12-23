"""Rebuilds the DAILY list in index.html after a change to units, combat rules or the random puzzle maker.
Usage: python build-daily.py index.html [days]     needs: pip install playwright && playwright install chromium
Prints the list. Paste it over the text inside DAILY = "...". A full year (364 days) takes about 20 minutes.
Rebuilding changes every day's puzzle, including days already played, so release it at a day change."""
import sys, pathlib
from playwright.sync_api import sync_playwright

JS='''([d0,d1])=>{ store.set("tut","1"); const out=[];
 const tierNeed={easy:[60,6,20],normal:[90,3,10],hard:[130,2,6]};
 for(let d=d0;d<d1;d++){ const tier=tierOf(d+1); let found=null;
  for(let k=0;k<4000&&!found;k++){ const seed=1+d*4000+k, p=rollPuzzle(tier,dice(seed));
   let bare=false; for(let i=0;i<32;i++) if(trial(p,guess(p,true,dice(9e6+i*7+seed*13))).won){bare=true;break;} if(bare) continue;
   const [n,lo,hi]=tierNeed[tier], wins=[]; 
   for(let i=1;i<=n;i++){ const g=guess(p,false,dice(i)),r=trial(p,g); if(r.won) wins.push([r.lost,i,g]); if(wins.length>hi)break; if(i==40&&!wins.length)break;}
   if(wins.length<lo||wins.length>hi) continue; wins.sort((a,b)=>a[0]-b[0]);
   for(const [l,i,g] of wins){ let ok=0; for(const e of [1e-6,-1e-6,1e-5,-1e-5,1e-4,-1e-4,3e-4,-3e-4]){ const h={shells:g.shells,you:g.you.map((u,j)=>({...u,x:u.x+e*(j%2?1:-1),y:u.y+e}))}; if(trial(p,h).won) ok++; else break;} if(ok==8){found=[seed,i,l,wins.length,k];break;} }
  } out.push(found);} return out; }'''

def b36(n):
    out = ""
    while n: n, r = divmod(n, 36); out = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + out
    return out or "0"

page_url, days = pathlib.Path(sys.argv[1]).resolve().as_uri(), int(sys.argv[2]) if len(sys.argv) > 2 else 364
with sync_playwright() as pw:
    page = pw.chromium.launch().new_page(); page.goto(page_url); page.set_default_timeout(0); out = []
    for d in range(days):
        x = page.evaluate(JS, [d, d + 1])[0]
        if not x: sys.exit(f"No puzzle found for day {d + 1}")
        out.append(b36(x[0]) + "." + b36(x[1])); print(f"{d + 1}/{days}", file=sys.stderr)
print(" ".join(out))
