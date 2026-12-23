"""Self-test of the shared movement parts: python cycles/selftest.py  -> build/selftest/sheet.jpg
Six tiny scenes joined by all five transitions; the frames around each cut and the weighted landings are rendered small.
Fails when a join shows an empty picture, a wiper does not cover the lens, or a scene report is wrong."""
import os, sys, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); D = os.path.join(ROOT, 'build/selftest')
if __name__ == '__main__':
    import numpy as np
    from PIL import Image
    os.makedirs(D, exist_ok=True); K = ['into', 'match', 'wipe', 'sweep', 'flash']; n = len(K) + 1
    beats = [{'scene': f's{i}', 't0': i*1.6, 't1': (i+1)*1.6, 'lines': [{'words': [{'text': 'Go', 't': i*1.6+.5, 'key': True}]}], **({'out': {'kind': K[i], 'dir': 'left'}} if i < n-1 else {})} for i in range(n)]
    cuts = [48*(i+1) for i in range(n-1)]; only = [c+k for c in cuts for k in (-3, -1, 0, 2)] + [12, 15, 16, 18, 21]
    job = dict(spec={'title': 'Test', 'palette': {'a': '#C8502C', 'b': '#F0DFC4', 'c': '#22405A', 'd': '#E8A95A'}}, timeline={'duration': n*1.6, 'beats': beats}, fps=30, samples=4, scale=25, dir=D, idea=os.path.abspath(__file__), only=sorted(only))
    json.dump(job, open(D+'/job.json', 'w')); r = subprocess.run([sys.executable, HERE+'/render.py', D+'/job.json'], capture_output=True, text=True)
    if r.returncode: sys.exit((r.stdout+r.stderr)[-1500:])
    x = json.load(open(D+'/index.json')); I = {f: Image.open(x['plates'][f]+'.png').convert('RGB') for f in only}; W, H = I[only[0]].size
    S = Image.new('RGB', (W*4, H*6))
    for i, f in enumerate(only[:len(cuts)*4] + only[-5:-1]): S.paste(I[f], (W*(i % 4), H*(i//4)))
    S.save(D+'/sheet.jpg'); low = [(f, round(float(np.asarray(I[f].convert('L'), 'f4').std()), 1)) for f in only]
    print('contrast per frame', low); print('reports', *x['craft'], sep='\n  ')
    bad = [f for f, s in low if s < 15]; assert not bad, f'empty picture at frames {bad}'; assert all(c['width'][0] > .1 for c in x['craft']); assert any(e['type'] == 'wood' for e in x['events'])
    assert any(c['foreground'] for c in x['craft']), 'foreground not seen'; mv = [float(np.abs(np.asarray(I[c-1].convert('L'), 'f4') - np.asarray(I[c-3].convert('L'), 'f4')).mean()) for c in cuts]; assert min(mv) > 1, f'a join does not move: {mv}'
    assert not any(c['grown'] or c['emptyJoin'] for c in x['craft']), 'something grows from nothing or a join is empty'
    print('movement ok: 5 joins, landings, reports')
else:
    from reel import *
    def wiper(): C = bpy.data.collections.new('w'); box('board', (1, .1, 1.9), .04, wood('w', '#A8642F', '#5A2E14'), C); return C
    def scene(i):
        def build(ctx):
            world('#8090B0', '#201018', .4); box('table', (9, 6, .2), .04, wood('t', '#8A5230', '#3F1F10')).location = (0, 0, -.1); fluted(2.2, ['#C8502C', '#22405A'][i % 2]); studio((0, 0, .8), .9)
            C = bpy.data.collections.new('pot'); lathe('pot', [(0, 0), (.5, 0, .05), (.72, .5, .2), (.5, 1.1, .1), (.55, 1.2, .02), (.45, 1.2, .02), (.4, .1, .05), (0, .1)], stuff('ceramic', ['#F0DFC4', '#E8A95A'][i % 2]), coll=C)
            pot = place(C); cup = place(C, s=.35); cup.location = (1.05, -.2, 0); near = place(C, (-.55, -2.6, 0), s=.4); ctx.hero(pot); coals(ctx, (-.95, .5, 0), .35); flame(ctx, (-.95, .5, .1), .16, .8); flame(ctx, (-.80, .55, .1), .12, .6, seed=2)
            # a join that opens on the hero needs it there already; elsewhere it falls in
            if ctx.enter and ctx.enter['kind'] in ('into', 'match'): impact(ctx, ctx.t0+.5, (0, 0, 0), 'wood', near=[cup, near], dust='#F0DFC4')
            else: land(ctx, pot, ctx.t0+.5, (0, 0, 0), material='wood', near=[cup, near], dust='#F0DFC4', spin=(.2, 0, .5))
            shot(ctx, lambda t: ((.3, -6, 1.5), (0, 0, .7)), fstop=.8)
        return build
    s0, s1, s2, s3, s4, s5 = map(scene, range(6))
