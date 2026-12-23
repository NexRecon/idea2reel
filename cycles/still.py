"""Quick stills: python cycles/still.py <spec.json> <timeline.json> <scale%> <samples> <frame> [frame ...]  -> build/stills/"""
import sys, os, json, subprocess
if len(sys.argv) < 6: sys.exit(__doc__)
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); spec = json.load(open(sys.argv[1])); d = os.path.join(R, 'build/stills', spec['name']); os.makedirs(d, exist_ok=True)
job = dict(spec=spec, timeline=json.load(open(sys.argv[2])), fps=30, scale=int(sys.argv[3]), samples=int(sys.argv[4]), dir=d, idea=os.path.join(R, 'ideas', spec.get('versionOf', spec['name']) + '.py'), only=[int(x) for x in sys.argv[5:]])
json.dump(job, open(d + '/job.json', 'w')); r = subprocess.run([sys.executable, R + '/cycles/render.py', d + '/job.json'], capture_output=True, text=True)
print('\n'.join(l for l in (r.stdout + r.stderr).splitlines() if l.startswith(('frame', 'DONE', 'Traceback', '  File')) or 'Error' in l and 'HIP' not in l or 'no Blender' in l))
if r.returncode == 0: P = json.load(open(d + '/index.json'))['plates']; print('\n'.join(P[f] + '.png' for f in job['only']))
