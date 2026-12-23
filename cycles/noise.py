"""Flicker and noise test: python cycles/noise.py <frames/job.json> <first frame> [count=3] [reference samples=512]
Renders the same consecutive frames with many samples and compares the saved frames with them.
noise   = average error of a frame (0-255 levels). flicker = how much that error changes from one frame to the next, after a
small blur: the eye sees slow blotches, not single pixels. Below about 1 level nobody sees it; worst = the 99.9th percentile."""
import sys, os, json, subprocess
import numpy as np
from PIL import Image
job = json.load(open(sys.argv[1])); f0, n, ref = (int(x) for x in (sys.argv[2:] + ["3", "512"][len(sys.argv)-3:]))
plates = json.load(open(os.path.join(job['dir'], 'index.json')))['plates']; fr = list(range(f0, f0+n))
d = os.path.join(os.path.dirname(job['dir']), 'noise'); os.makedirs(d, exist_ok=True); j = {**job, 'samples': ref, 'dir': d, 'only': fr}
json.dump(j, open(d+'/job.json', 'w')); r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'render.py'), d+'/job.json'], capture_output=True, text=True)
if r.returncode: sys.exit(r.stderr[-800:])
R = json.load(open(d+'/index.json'))['plates']
img = lambda p: Image.open(p+'.png').convert('RGB')
def blur(e, r=3):  # box blur, 7x7
    for ax in (0, 1):
        c = np.cumsum(np.pad(e, [(r+1, r) if a == ax else (0, 0) for a in range(3)], 'edge'), ax, dtype='f8')
        e = (np.take(c, range(2*r+1, c.shape[ax]), ax) - np.take(c, range(0, c.shape[ax]-2*r-1), ax)) / (2*r+1)
    return e
E = [np.asarray(img(plates[f]), 'f4') - np.asarray(img(R[f]), 'f4') for f in fr]
for i, f in enumerate(fr):
    line = f'frame {f}: noise {np.abs(E[i]).mean():.2f}'
    if i:
        x = np.abs(blur(E[i]-E[i-1])).max(-1)
        line += f'  flicker mean {x.mean():.2f} worst {np.percentile(x, 99.9):.1f} at {np.unravel_index(x.argmax(), x.shape)[::-1]}'
        Image.fromarray(np.uint8(np.clip(x*12, 0, 255))).save(f"{d}/flicker{f:04d}.png")  # 12x amplified map
    print(line)
