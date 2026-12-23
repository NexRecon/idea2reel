"""Final renderer: python cycles/render.py job.json
job: {spec, timeline, fps, samples, scale, dir, idea (python file), frames: [first, last] , only: [indices]?}
Every frame is saved on its own (PNG plus a small JSON with text boxes). Finished frames are never rendered again,
so an interrupted render continues where it stopped. A scene's folder name carries a hash of everything that shapes it."""
import ast, sys, os, json, time, hashlib, importlib.util
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import bpy, Vector, PAL
from bpy_extras.object_utils import world_to_camera_view

class Ctx: pass

def load(path):
    sp = importlib.util.spec_from_file_location('idea', path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m

def boxes(texts, t, cam, W, H):
    """Screen rectangles of 3D text while it is held, for the safe-area check."""
    s = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); out = []
    for label, objs, since in texts:
        if t < since: continue
        p = [world_to_camera_view(s, cam, o.evaluated_get(dg).matrix_world @ Vector(c)) for o in objs for c in o.bound_box]
        out.append({'kind': '3d', 'label': label, 'rect': [min(q.x for q in p)*W, (1-max(q.y for q in p))*H, max(q.x for q in p)*W, (1-min(q.y for q in p))*H]})
    return out

def scene_code(src, scene, scenes):
    """The idea file without the other scenes' functions: editing one scene keeps the finished frames of the rest."""
    drop = set()
    for n in ast.parse(src).body:
        if isinstance(n, ast.FunctionDef) and n.name in scenes and n.name != scene: drop.update(range(n.lineno, n.end_lineno + 1))
    return '\n'.join(l for i, l in enumerate(src.split('\n'), 1) if i not in drop)

def main():
    job = json.load(open(sys.argv[1])); spec, tl, fps = job['spec'], job['timeline'], job['fps']
    N = round(tl['duration'] * fps); PAL.update(spec['palette'])
    source = open(job['idea']).read(); shared = open(kit.__file__).read(); events, plan, times = [], [], []
    idea = load(job['idea'])
    want = set(job.get('only') or range(N))
    missing = [b['scene'] for b in tl['beats'] if not hasattr(idea, b['scene']) and any(b['t0'] <= f/fps < b['t1'] for f in want)]
    if missing: sys.exit(f"no Blender version yet for: {', '.join(missing)} (in {os.path.relpath(job['idea'])})")
    for i, b in enumerate(tl['beats']):
        c = Ctx(); c.t0, c.t1, c.beat, c.title = b['t0'], b['t1'], b, spec['title']; c.words = [w for l in b['lines'] for w in l['words']]
        # frame f shows time f/fps; each frame belongs to exactly one scene
        c.f0 = 0 if i == 0 else plan[-1][0].f1 + 1
        c.f1 = N - 1 if i == len(tl['beats']) - 1 else int(-(-(b['t1'] * fps) // 1)) - 1
        key = hashlib.sha1(json.dumps([shared, scene_code(source, b['scene'], [x['scene'] for x in tl['beats']]), b, spec['title'], spec['palette'], c.f0, c.f1, job['samples'], job['scale']], sort_keys=True).encode()).hexdigest()[:8]
        plan.append((c, os.path.join(job['dir'], f"{i:02d}-{b['scene']}-{key}")))
    total = done = 0; t_start = time.time()
    index = [None] * N
    for c, d in plan:
        os.makedirs(d, exist_ok=True); mine = [f for f in range(c.f0, c.f1 + 1) if f in want]
        for f in range(c.f0, c.f1 + 1): index[f] = os.path.join(d, f'f{f:04d}')
        todo = [f for f in mine if not os.path.exists(index[f] + '.png')]; total += len(mine); done += len(mine) - len(todo)
        meta = os.path.join(d, 'scene.json')
        if len(mine) > len(todo): print(f"{c.beat['scene']}: {len(mine)-len(todo)} frames already done", flush=True)
        if todo or mine and not os.path.exists(meta):
            s = kit.reset(job['samples'], job['scale']); info = getattr(idea, c.beat['scene'])(c)
            json.dump(info['events'], open(meta, 'w'))
            W, H = 1080*job['scale']//100, 1920*job['scale']//100
            for f in todo:
                t = time.time(); s.frame_set(f); json.dump(boxes(info['texts'], f/fps, s.camera, W, H), open(index[f] + '.json', 'w'))
                tmp = index[f] + '.part.png'; s.render.filepath = os.path.abspath(tmp); bpy.ops.render.render(write_still=True)
                os.replace(tmp, index[f] + '.png')  # a frame exists only when it is complete
                done += 1; times.append(time.time() - t); print(f"frame {f} ({done}/{len(want)}) {times[-1]:.2f} s", flush=True)
        if mine: events += json.load(open(meta))
    n = len(times); per = sum(times)/n if n else 0
    json.dump({'events': events, 'plates': index, 'rendered': n, 'perFrame': per, 'device': bpy.context.scene.cycles.device if n else 'none'}, open(os.path.join(job['dir'], 'index.json'), 'w'))
    print(f"DONE {n} new frames, {per:.2f} s/frame, {time.time()-t_start:.0f} s", flush=True)

main()
