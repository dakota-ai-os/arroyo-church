# python3 scripts/weekly/thumb_many.py < lines.txt   (one line of cutout_thumb.py flags per render, each with --out)
# Cuts the pastor out once and reuses it, so ten looks take seconds instead of ten slow cutouts.
import sys,shlex,subprocess,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','thumbnails'))
import cutout_thumb as c, time
orig=c.cutout; cache={}
def cut(src,model="isnet-general-use",trim=0):
    k=(src.size,model,trim)
    if k not in cache: cache[k]=orig(src,model,trim)
    r,a=cache[k]; return r.copy(),a.copy()
c.cutout=cut
for line in sys.stdin:
    if not line.strip(): continue
    t=time.time(); sys.argv=['cutout_thumb.py']+shlex.split(line); print('##',line.split('--out ')[1].split()[0]); c.main(); print(f'{time.time()-t:.0f}s')
