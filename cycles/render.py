"""Final renderer: python cycles/render.py job.json
job: {spec, timeline, fps, samples, scale, dir, idea (python file), frames: [first, last] , only: [indices]?}
Every frame is saved on its own (PNG plus a small JSON with text boxes). Finished frames are never rendered again,
so an interrupted render continues where it stopped. A scene's folder name carries a hash of everything that shapes it."""
import ast, sys, os, json, time, hashlib, importlib.util
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reel, kit
from reel import bpy, Vector, PAL, Ctx, boxes_at, family
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))

def load(path):
    sp = importlib.util.spec_from_file_location('idea', path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m

def boxes(texts, t, cam, W, H):
    """Screen rectangles of 3D text while it is held, for the safe-area check."""
    s = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); out = []
    for label, objs, since, *words in texts:
        if t < since: continue
        p = [world_to_camera_view(s, cam, o.evaluated_get(dg).matrix_world @ Vector(c)) for o in objs for c in o.bound_box]
        out.append({'kind': '3d', 'label': label, 'words': words[0] if words else '', 'rect': [min(q.x for q in p)*W, (1-max(q.y for q in p))*H, max(q.x for q in p)*W, (1-min(q.y for q in p))*H]})
    return out

def scene_code(src, scene, scenes):
    """The idea file without the other scenes' functions: editing one scene keeps the finished frames of the rest."""
    drop = set()
    for n in ast.parse(src).body:
        if isinstance(n, ast.FunctionDef) and n.name in scenes and n.name != scene: drop.update(range(n.lineno, n.end_lineno + 1))
    return '\n'.join(l for i, l in enumerate(src.split('\n'), 1) if i not in drop)

def craft(c, fps, cam):
    """What can be measured of a scene's craft (QUALITY.md, section 4). Three moments, away from the joins."""
    s = bpy.context.scene; T = [c.t0 + (c.t1-c.t0)*k for k in (.35, .55, .75)]; width, mats, bare, near, far, low, grown = [], set(), set(), False, False, False, set()
    def solid_look(o): return any(n.type == 'BSDF_PRINCIPLED' and n.inputs['Emission Strength'].default_value < .5 and n.inputs['Transmission Weight'].default_value < .5 for m in o.data.materials if m for n in m.node_tree.nodes)
    for t in T:
        B = boxes_at(t); V = [(root, o, [world_to_camera_view(s, cam, p) for p in pts], pts) for root, o, pts in B]
        me = [q for root, _, v, _ in V if set(c.subject) & set(family(root)) for q in v]; dist = min((q.z for q in me), default=0)
        width.append(round(max(q.x for q in me) - min(q.x for q in me), 2) if me else 0)
        for root, o, v, pts in V:
            if not o.visible_camera or max(q.z for q in v) < 0 or max(q.x for q in v) < 0 or min(q.x for q in v) > 1 or max(q.y for q in v) < 0 or min(q.y for q in v) > 1: continue
            big = max((a-b).length for a in pts[:1] for b in pts); solid = min(o.dimensions) > .02; z = sum(q.z for q in v)/8
            for m in o.data.materials:
                b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m else None
                if b: g = lambda k: b.inputs[k].default_value; mats.add('metal' if g('Metallic') > .5 else 'glass' if g('Transmission Weight') > .5 else 'glow' if g('Emission Strength') > .5 else 'soft' if g('Sheen Weight') > .15 else ('gloss' if g('Coat Weight') > .3 or g('Roughness') < .25 else 'satin' if g('Roughness') < .5 else 'matte'))
            size = max(q.x for q in v) - min(q.x for q in v); xs, ys = [q.x for q in v], [q.y if q.z > .1 else 0 for q in v]; low |= (big < 8 or len(o.data.vertices) > 1000) and size > .1 and max(xs) > .05 and min(xs) < .95 and max(ys) > .03 and (min(ys) + (max(ys) if big < 8 else min(ys)))/2 < .28  # an object, or a floor with real relief (cobbles, tiles)
            if o.visible_camera and solid_look(o) and big > .3 and not set(family(root)) & set(c.growing) and any(a.name in reel.GROWN for a in family(root)): grown.add(next(a.name for a in family(root) if a.name in reel.GROWN))
            if solid and len(o.data.polygons) <= 6 and big < 8: bare.add(o.name)
            if big < 8 and me and not set(c.subject) & set(family(root)): near |= z < dist*.85; far |= z > dist*1.25
    empty = []  # a join must have something of the scene in the picture on its first and last frame
    for side, t in (('first', c.t0 + 1/fps), ('last', c.t1 - 1/fps)):
        if not (c.enter if side == 'first' else c.leave): continue
        seen = False
        for root, o, pts in boxes_at(t):
            v = [world_to_camera_view(s, cam, p) for p in pts]; x0, x1, y0, y1 = max(0, min(q.x for q in v)), min(1, max(q.x for q in v)), max(0, min(q.y for q in v)), min(1, max(q.y for q in v))
            seen |= max(q.z for q in v) > 0 and max((a-b).length for a in pts[:1] for b in pts) < 8 and x1-x0 > .15 and y1-y0 > .06 and o.visible_camera
        if not seen: empty.append(side)
    return {'lower': bool(low), 'grown': sorted(grown)[:6], 'emptyJoin': empty, 'width': width, 'materials': sorted(mats), 'bare': sorted(bare)[:6], 'foreground': bool(near), 'background': bool(far), 'lights': sum(o.type == 'LIGHT' for o in s.objects)}

def main():
    job = json.load(open(sys.argv[1])); spec, tl, fps = job['spec'], job['timeline'], job['fps']
    N = round(tl['duration'] * fps); PAL.update(spec['palette'])
    source = open(job['idea']).read(); shared = ''.join(open(os.path.join(HERE, f)).read() for f in ('kit.py', 'sets.py', 'motion.py')); by = hashlib.sha1(open(__file__).read().encode()).hexdigest()[:8]; events, marks, report, plan, times = [], [], [], [], []
    idea = load(job['idea'])
    want = set(job.get('only') or range(N))
    missing = [b['scene'] for b in tl['beats'] if not hasattr(idea, b['scene']) and any(b['t0'] <= f/fps < b['t1'] for f in want)]
    if missing: sys.exit(f"no Blender version yet for: {', '.join(missing)} (in {os.path.relpath(job['idea'])})")
    clash = sorted({b['scene'] for b in tl['beats']} & set(vars(reel)))
    if clash: sys.exit(f"scene names already used by a shared part, rename them: {', '.join(clash)}")
    for i, b in enumerate(tl['beats']):
        c = Ctx(wiper=getattr(idea, 'wiper', None)); c.t0, c.t1, c.beat, c.title = b['t0'], b['t1'], b, spec['title']; c.words = [w for l in b['lines'] for w in l['words']]; c.leave = b.get('out'); c.enter = tl['beats'][i-1].get('out') if i else None
        # frame f shows time f/fps; each frame belongs to exactly one scene
        c.f0 = 0 if i == 0 else plan[-1][0].f1 + 1
        c.f1 = N - 1 if i == len(tl['beats']) - 1 else int(-(-(b['t1'] * fps) // 1)) - 1
        key = hashlib.sha1(json.dumps([shared, scene_code(source, b['scene'], [x['scene'] for x in tl['beats']]), b, c.enter, spec['title'], spec['palette'], c.f0, c.f1, job['samples'], job['scale']], sort_keys=True).encode()).hexdigest()[:8]
        plan.append((c, os.path.join(job['dir'], f"{i:02d}-{b['scene']}-{key}")))
    total = done = 0; t_start = time.time()
    index = [None] * N
    for c, d in plan:
        os.makedirs(d, exist_ok=True); mine = [f for f in range(c.f0, c.f1 + 1) if f in want]
        for f in range(c.f0, c.f1 + 1): index[f] = os.path.join(d, f'f{f:04d}')
        todo = [f for f in mine if not os.path.exists(index[f] + '.png')]; total += len(mine); done += len(mine) - len(todo)
        meta = os.path.join(d, 'scene.json')
        if len(mine) > len(todo): print(f"{c.beat['scene']}: {len(mine)-len(todo)} frames already done", flush=True)
        if todo or mine and (not os.path.exists(meta) or json.load(open(meta)).get('by') != by):  # a report made by older code would hide mistakes
            s = kit.reset(job['samples'], job['scale']); info = getattr(idea, c.beat['scene'])(c) or {}; c.events += info.get('events', []); c.texts += info.get('texts', [])
            json.dump({'by': by, 'events': c.events, 'marks': c.marks, 'craft': craft(c, fps, s.camera)}, open(meta, 'w'))
            W, H = 1080*job['scale']//100, 1920*job['scale']//100
            for f in todo:
                t = time.time(); s.frame_set(f); json.dump(boxes(c.texts, f/fps, s.camera, W, H), open(index[f] + '.json', 'w'))
                tmp = index[f] + '.part.png'; s.render.filepath = os.path.abspath(tmp); bpy.ops.render.render(write_still=True)
                os.replace(tmp, index[f] + '.png')  # a frame exists only when it is complete
                done += 1; times.append(time.time() - t); print(f"frame {f} ({done}/{len(want)}) {times[-1]:.2f} s", flush=True)
        if mine: m = json.load(open(meta)); events += m['events']; marks += m['marks']; report.append({'scene': c.beat['scene'], 'marks': len(m['events']) + len(m['marks']), **m['craft']})
    n = len(times); per = sum(times)/n if n else 0
    json.dump({'events': events, 'marks': marks, 'craft': report, 'plates': index, 'rendered': n, 'perFrame': per, 'device': bpy.context.scene.cycles.device if n else 'none'}, open(os.path.join(job['dir'], 'index.json'), 'w'))
    print(f"DONE {n} new frames, {per:.2f} s/frame, {time.time()-t_start:.0f} s", flush=True)

main()
