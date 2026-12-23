"""Movement: the scene context, camera shots with joined transitions, objects with weight, and the reactions they cause."""
from sets import *

FPS = 30
TRANSITIONS = ('into', 'match', 'wipe', 'sweep', 'flash')
JOIN_SOUND = {'into': 'rush', 'match': 'chime', 'wipe': 'pass', 'sweep': 'whoosh', 'flash': 'shimmer'}
OUT, IN = .34, .42  # seconds a shot spends leaving and arriving

class Ctx:
    """What a scene receives. t0/t1: its time in the film; words: spoken words with their times; enter/leave: how it is joined to its neighbours."""
    def __init__(self, **k): self.enter = self.leave = self.wiper = None; self.events, self.texts, self.marks, self.kicks, self.falls, self.subject, self.growing, self._shake = [], [], [], [], [], [], [], {}; self.__dict__.update(k)
    def word(self, s):
        """Time of a spoken word of this scene (text without punctuation), or of the n-th word."""
        if isinstance(s, int): return self.words[s]['t']
        c = lambda x: ''.join(ch for ch in x.lower() if ch.isalnum()); hit = [w['t'] for w in self.words if c(w['text']) == c(s)]
        if not hit: raise ValueError(f'"{s}" is not spoken in scene {self.beat["scene"]}: {[w["text"] for w in self.words]}')
        return hit[0]
    def lines(self): return [l['words'][0]['t'] for l in self.beat['lines']]
    def sound(self, t, kind, gain=1., size=1.): self.events.append({'t': float(t), 'type': kind, 'gain': float(gain), 'size': float(size)})
    def mark(self, t): """A visible change without a sound of its own (light, colour, a new view)."""; self.marks.append(float(t))
    def grows(self, *objs): """Real growth out of something visible (a plant from soil, a bubble from dough). Never for things that should come from somewhere."""; self.growing += objs
    def hero(self, *objs): """The subject of the shot: measured for its size in the picture, and the default target of `into` and `match`."""; self.subject += objs
    def text(self, label, objs, since, words=''): """3D text or a logo that must stay inside the safe area from `since` on. words: what it says."""; self.texts.append((label, list(objs), since, words))

# ---------- measuring ----------
def family(o):
    while o: yield o; o = o.parent

def boxes_at(t):
    """Every visible mesh at time t: (placed object, mesh object, 8 world corners). Copies made with place() are included."""
    s = bpy.context.scene; s.frame_set(round(t*FPS)); out = []
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        if i.object.type != 'MESH': continue
        root = (i.parent if i.is_instance else i.object).original
        if any(o.hide_render for o in family(root)): continue  # not there yet: appear()
        M = i.matrix_world.copy(); out.append((root, i.object.original, [M @ Vector(c) for c in i.object.bound_box]))
    return out

def extent(objs, t):
    """(low corner, high corner) of some objects together at time t."""
    want = set(objs); P = [p for root, _, c in boxes_at(t) if want & set(family(root)) for p in c]
    if not P: raise ValueError('nothing visible to measure: pass placed objects, not collections')
    return [Vector([f(p[i] for p in P) for i in range(3)]) for f in (min, max)]

# ---------- camera ----------
def shot(ctx, fn, cam=None, lens=50, fstop=.5, into=None, out_of=None, drift=1):
    """The camera of a scene. Call it LAST. fn(t) -> (location, target[, roll[, focus point[, fstop]]]).
    The joins with the scenes before and after come from the spec (`out` of each beat) and are added here, with a slow drift that never stops
    and the kicks of every impact. into / out_of = (point, radius) of the thing the camera rushes into / comes out of; default: the hero."""
    cam = cam or camera((0, -10, 2), (0, 0, 1), lens); lens = cam.data.lens; tv = 18/lens; th = tv*9/16; t0, t1 = ctx.t0, ctx.t1; ends = {}
    K = sorted(ctx.kicks); K = [(a, w/(1 + 2*sum(a-b < .6 for b, _ in K[:i]))) for i, (a, w) in enumerate(K)]  # a run of landings must not shake the camera like a fault
    def base(t):
        r = list(fn(t)); L, T = Vector(r[0]), Vector(r[1]); d = T - L; side = d.cross(Vector((0, 0, 1))).normalized(); k = t - t0
        L = L + d*.012*drift*k + side*(.010*drift*d.length*sin(k*.9 + t0))
        z = sum(-.011*w*d.length*sin(38*(t-a))*math.exp(-9*(t-a)) for a, w in K if t >= a)
        return L, T + Vector((0, 0, z)), r[2] if len(r) > 2 else 0, Vector(r[3]) if len(r) > 3 else T, r[4] if len(r) > 4 else fstop
    def close(kind, given, t, side):  # camera place that holds `given` large (into; coming out, its outline is in the picture) or at a fixed size (match)
        L = base(t)[0]
        if given: P, r = Vector(given[0]), given[1]; reach = r
        else:
            if not ctx.subject: raise ValueError(f'scene {ctx.beat["scene"]}: a "{kind}" join needs ctx.hero(...) or into=/out_of=(point, radius)')
            try: lo, hi = extent(ctx.subject, t)
            except ValueError: raise ValueError(f'scene {ctx.beat["scene"]}: the "{kind}" join aims at ctx.hero(...), but it is not in the picture at {t:.2f} s: have it there already, or give into=/out_of=(point, radius)') from None
            P = (lo+hi)/2; h = (hi-lo)/2; r = min(max(h.x, h.y), h.z) if h.z > .25*max(h.x, h.y) else max(h.x, h.y)*.6
            n = (L-P).normalized(); reach = abs(n.x)*h.x + abs(n.y)*h.y + abs(n.z)*h.z
        n = (L-P).normalized(); d = max((1.6 if side == 'leave' else 2.6)*r*lens/50, reach*1.12 + .12) if kind == 'into' else r/(.88*th)
        return P + n*d, P
    for side, j, given, t in (('enter', ctx.enter, out_of, t0), ('leave', ctx.leave, into, t1)):
        if j and j['kind'] in ('into', 'match'): ends[side] = close(j['kind'], given, t, side)
    turn = {'left': (-1, 0), 'right': (1, 0), 'up': (0, -1), 'down': (0, 1)}
    def at(t):
        L, T, roll, F, fs = base(t)
        for side, j in (('enter', ctx.enter), ('leave', ctx.leave)):
            if not j: continue
            e = 1 - ease_out(prog(t, t0, t0+IN)) if side == 'enter' else ease_in(prog(t, t1-OUT, t1))
            if e <= 0: continue
            if j['kind'] in ('into', 'match'): C, P = ends[side]; L = L.lerp(C, e); T = T.lerp(P, clamp(e*1.8)); F = F.lerp(P, e); fs = lerp(fs, max(fs, 1.4), e)
            if j['kind'] == 'sweep':  # both shots turn the same way: the picture leaves on one side and arrives from the other
                x, z = turn[j.get('dir', 'left')]; g = e if side == 'leave' else -e; d = T - L; r = d.cross(Vector((0, 0, 1))).normalized()
                R = Matrix.Rotation(x*g*2*math.atan(th)*.62, 3, 'Z') if x else Matrix.Rotation(z*g*2*math.atan(tv)*.42, 3, r)
                T = L + R @ d; F = L + R @ (F-L)
        return L, T, roll, F, fs
    animate_camera(cam, at, ctx.f0, ctx.f1)
    for o, t, to, h, drop in ctx.falls:  # a falling thing enters from above the picture, it never appears in the middle of it
        if t < t0: continue
        L, T, *_ = at(t); f = (T-L).normalized(); r = f.cross(Vector((0, 0, 1))).normalized(); u = r.cross(f); half = .5*max((*o.dimensions, .8 if o.instance_collection else 0))*max(o.scale); H = h
        while H < 14 and (lambda d: d.dot(f) > 0 and d.dot(u)/d.dot(f) < tv*1.02)(to + Vector((0, 0, H-half)) - L): H += .3
        if H > h: drop(H)
    for side, j in (('enter', ctx.enter), ('leave', ctx.leave)):
        if j and j['kind'] == 'flash': glow_cut(ctx, cam, side, j.get('color', '#FFE2B0'), th, tv)
        if j and j['kind'] == 'wipe': pass_by(ctx, cam, side, j.get('dir', 'left'), th, tv)
    return cam

def glow_cut(ctx, cam, side, color, th, tv, D=.35):
    """Light grows from a point until it fills the frame; the next shot starts inside the same light."""
    name = 'cut-' + side
    def strength(n, l): a, p = n.new('ShaderNodeAttribute'), n.new('ShaderNodeMath'); a.attribute_name = 'fade'; p.operation = 'POWER'; p.inputs[1].default_value = 1.6; l.new(a.outputs['Fac'], p.inputs[0]); return p.outputs[0]
    o = disc(name, 1, additive(name, color, 0, strength)); o.parent = cam; o.location = (0, tv*D*.15, -D); o.visible_shadow = o.visible_glossy = o.visible_diffuse = False
    e = (lambda t: ease_in(prog(t, ctx.t1-.30, ctx.t1))) if side == 'leave' else (lambda t: 1 - ease_out(prog(t, ctx.t0, ctx.t0+.50)))
    glow_power(ctx, name, lambda t: 1.6*e(t)); animate(o, 'scale', lambda t: [tv*D*(.5 + 1.25*e(t))]*3, ctx.f0, ctx.f1)

def pass_by(ctx, cam, side, dir, th, tv, D=1., T=.26):
    """Something from the idea's world passes right in front of the lens; the cut happens while it covers the whole picture."""
    if not ctx.wiper: raise ValueError('a "wipe" join needs a function wiper() in the idea file that returns a collection (upright, facing -y)')
    c = ctx.wiper(); r = bpy.data.objects.new('wiper', None); bpy.context.scene.collection.objects.link(r); i = place(c); i.parent = r
    lo, hi = extent([i], ctx.t0); m, h = (lo+hi)/2, (hi-lo)/2; i.location = -m; r.parent = cam; r.rotation_euler = (-pi/2, 0, 0)
    s = max(th*D/h.x, tv*D/h.z)*1.1; sc = bpy.context.scene
    for _ in range(24):  # grow it until it really covers the picture, whatever its outline
        r.location = (0, 0, -D); r.scale = (s, min(s, .55*D/max(h.y, 1e-3)), s); sc.frame_set(ctx.f0); dg = bpy.context.evaluated_depsgraph_get(); M = cam.evaluated_get(dg).matrix_world; O = M.translation
        rays = [(M.to_3x3() @ Vector((x/3*th, y/5*tv, -1))).normalized() for x in range(-3, 4) for y in range(-5, 6)]
        if all(hit[0] and (hit[1]-O).length < 2.2*D for hit in (sc.ray_cast(dg, O + q*.02, q) for q in rays)): break
        s *= 1.12
    else: raise ValueError('the wiper never covers the picture: give it a fuller shape')
    w = (h.x*s + th*D)*1.06; sg = 1 if dir == 'left' else -1; edge = ctx.t1 if side == 'leave' else ctx.t0
    animate(r, 'location', lambda t: (sg*w*(edge-t)/T, 0, -D) if abs(t-edge) <= T else (0, 0, 6), ctx.f0, ctx.f1)
    a = area((0, 0, 0), (0, 0, -1), .5, 1, '#FFF1E0'); a.parent = cam; a.location = (-.5, .5, .1); a.rotation_euler = (-.45, -.45, 0); animate(a.data, 'energy', lambda t: 9.*(abs(t-edge) <= T), ctx.f0, ctx.f1)

# ---------- objects with weight ----------
def impact(ctx, at, loc, material='wood', weight=1., near=(), dust=None, gain=1.):
    """Something hits: the sound of its material, a kick of the camera, neighbours that jump and shake, dust that lifts (dust = its colour)."""
    ctx.kicks.append((at, weight)); ctx.sound(at, material, gain, weight); P = Vector(loc)
    for o in near:
        d = (o.location - P).length; q = ctx._shake.setdefault(o, []); q.append((at + d/9, weight/(1+d), sum(map(ord, o.name)) % 7)); Q = list(q)
        w = lambda t, a, f: math.exp(-7*(t-a))*sin(f*(t-a)) if t >= a else 0
        animate(o, 'delta_rotation_euler', lambda t, Q=Q: (sum(.07*k*w(t, a, 33+s) for a, k, s in Q), sum(.05*k*w(t, a, 27+s) for a, k, s in Q), 0), ctx.f0, ctx.f1)
        animate(o, 'delta_location', lambda t, Q=Q: (0, 0, sum(.07*k*abs(w(t, a, 17)) for a, k, s in Q)), ctx.f0, ctx.f1)
    if dust: puff(ctx, at, loc, dust, weight)

def appear(ctx, o, at):
    """Hides an object completely until `at`. Use it only while the object is out of the picture or covered: nothing may pop into view."""
    animate(o, 'hide_render', lambda t: t < at, ctx.f0, ctx.f1)

def land(ctx, o, at, to, height=1.6, material='wood', weight=1., near=(), dust=None, spin=(0, 0, 0), squash=0., gain=1.):
    """Falls with gravity, touches down at `at`, bounces a little and settles. squash .1-.2 for soft things. Causes an impact().
    It always starts above the picture: shot() raises the height when needed. Inside a shelf or under a roof use fling() from the side."""
    fall = .20 + .11*height**.5; S = tuple(o.scale); E = tuple(o.rotation_euler); to = Vector(to)
    def drop(h):
        def z(t): k = t-at; return h*(1 - prog(t, at-fall, at)**2) if k < 0 else .055*min(h, 2)/weight**.5*abs(sin(pi*k/.17))*math.exp(-8*k)
        animate(o, 'location', lambda t: to + Vector((0, 0, z(t))), ctx.f0, ctx.f1)
    drop(height); appear(ctx, o, at-fall); ctx.falls.append((o, at-fall, to, height, drop))
    if any(spin): animate(o, 'rotation_euler', lambda t: [e + q*(1-prog(t, at-fall, at)) + (.10*q*math.exp(-9*(t-at))*sin(26*(t-at)) if t > at else 0) for e, q in zip(E, spin)], ctx.f0, ctx.f1)
    if squash:
        def sq(t): k = t-at; return squash*math.exp(-8*k)*cos(22*k) if k >= 0 else -.35*squash*prog(t, at-fall, at)
        animate(o, 'scale', lambda t: (S[0]*(1+.5*sq(t)), S[1]*(1+.5*sq(t)), S[2]*(1-sq(t))), ctx.f0, ctx.f1)
    impact(ctx, at, to, material, weight, near, dust, gain)

def fling(ctx, o, at, a, b, arc=1., dur=.6, turn=(0, 0, 0), material=None, **k):
    """Flies in an arc from a to b and arrives at `at`; speeds up, slows down, and causes an impact when a material is given."""
    a, b = Vector(a), Vector(b); E = tuple(o.rotation_euler); f = lambda t: smooth(prog(t, at-dur, at))
    over = lambda t: (b-a)*(.035*math.exp(-10*(t-at))*sin(24*(t-at)) if t > at else 0)
    animate(o, 'location', lambda t: a.lerp(b, f(t)) + Vector((0, 0, arc*sin(pi*f(t)))) + over(t), ctx.f0, ctx.f1)
    if any(turn): animate(o, 'rotation_euler', lambda t: [e - q*(1-f(t)) for e, q in zip(E, turn)], ctx.f0, ctx.f1)
    if material: impact(ctx, at, b, material, **k)

def pop(ctx, o, at, material=None, over=1.7, dur=.40, size=.6):
    """Grows from nothing, a little too big, then settles. Only for small or glowing things (a spark, a sign, a bubble): solid objects must come from
    somewhere, with land(), fling() from outside the picture, or from behind or below something."""
    S = tuple(o.scale); animate(o, 'scale', lambda t: [max(.001, s*back_out(prog(t, at-.08, at-.08+dur), over)) for s in S], ctx.f0, ctx.f1)
    if material: ctx.sound(at, material, .7, size)

def swing(ctx, o, at, amp=.25, freq=5., decay=1.3, axis=0):
    """A hanging thing pushed at `at` swings and slowly calms down. It turns round its own origin."""
    animate(o, 'delta_rotation_euler', lambda t: [amp*math.exp(-decay*(t-at))*sin(freq*(t-at)) if t > at and i == axis else 0 for i in range(3)], ctx.f0, ctx.f1)

def stagger(at, n, gap=.06): """Arrival times of a group, 40-80 ms apart."""; return [at + i*gap for i in range(n)]

def flicker(ctx, light, at, depth=.6):
    """A lamp that dips and recovers when something shakes it."""
    E = light.data.energy; animate(light.data, 'energy', lambda t: E*(1 - depth*math.exp(-9*(t-at))*abs(sin(31*(t-at))) if t > at else 1), ctx.f0, ctx.f1); ctx.mark(at)

def title(ctx, s, m, width, at, loc=(0, 0, 0), style='drop', material='stone', depth=.2, bevel=.045, near=(), dust=None, label='title'):
    """Solid 3D words standing on z = loc.z. Letters (Arabic: whole words) arrive one after another: 'drop' from above or 'rise' from below. material: one sound, or several that take turns."""
    L = text3d(s, m, width, depth, bevel); up = loc[2] - min(v.co.z for o in L for v in o.data.vertices); T = stagger(at, len(L), min(.08, .6/len(L))); M = [material] if isinstance(material, str) else material
    for i, (o, a) in enumerate(zip(L, T)):
        to = (loc[0], loc[1], up)
        if style == 'drop': land(ctx, o, a, to, 2.2, M[i % len(M)], .5 if i else 1, near if not i else (), dust if not i else None, gain=.55 if i else 1)
        else: animate(o, 'location', lambda t, a=a: (to[0], to[1], lerp(up - width*.55, up, back_out((t-a)/.42, 1.9))), ctx.f0, ctx.f1); ctx.sound(a+.12, M[i % len(M)], .5 if i else 1, .5 if i else 1)
    ctx.text(label, L, T[-1]+.4, s); return L

# ---------- particles ----------
def puff(ctx, at, loc, color, weight=1., n=26, spread=.9):
    """A small cloud that lifts from a hit: soft light patches and grains that fly up and fall back."""
    rnd = random.Random(round(at*1000)); C = bpy.data.collections.new('puff'); soft_disc('puff' + color, color, .10, C); G = scatter_mesh('grain', [Matrix.Identity(4)], mat('grain' + color, color, .8), bpy.data.collections.new('g'), 1).data
    for i in range(n):
        a = rnd.uniform(0, 2*pi); far = spread*weight**.5*rnd.uniform(.25, 1); up = rnd.uniform(.10, .55)*weight**.5; P = Vector(loc)
        if i % 3 == 0:
            o = place(C); r = rnd.uniform(.25, .6)*weight**.5; q = lambda t, r=r: r*ease_out(prog(t, at, at+.9))*(t > at)*(1 - smooth(prog(t, at+.4, at+1.3)))
            animate(o, 'location', lambda t, a=a, far=far, up=up: P + Vector((cos(a)*far, sin(a)*far*.6, up*1.2 + .1))*ease_out(prog(t, at, at+1.)), ctx.f0, ctx.f1); animate(o, 'scale', lambda t, q=q: [max(.0001, q(t))]*3, ctx.f0, ctx.f1)
        else:
            o = add(G); s = rnd.uniform(.005, .016)*weight**.3; vz = rnd.uniform(1.2, 3.)*weight**.4
            def fly(t, a=a, far=far, vz=vz): k = max(0, t-at); return P + Vector((cos(a)*far*1.6*k, sin(a)*far*1.6*k, max(.005, vz*k - 4.2*k*k)))
            animate(o, 'location', fly, ctx.f0, ctx.f1); animate(o, 'scale', lambda t, s=s: [s if at < t < at+1.2 else .0001]*3, ctx.f0, ctx.f1)

def steam(ctx, loc, height=1.4, width=.35, color='#FFF3E2', n=9, power=.07, since=-9):
    """Warm steam: soft patches that rise, widen and fade, without end. Needs a darker background behind it."""
    rnd = random.Random(len(bpy.data.objects)); C = bpy.data.collections.new('steam'); soft_disc('steam' + color, color, power, C)
    for i in range(n):
        o = place(C); ph = i/n; life = rnd.uniform(2.2, 3.); x = rnd.uniform(-1, 1); k = lambda t, ph=ph, life=life: (t/life + ph) % 1
        animate(o, 'location', lambda t, k=k, x=x, ph=ph: (loc[0] + width*(.5*x + .35*sin(5*k(t) + 6*ph))*(.4+k(t)), loc[1], loc[2] + height*k(t)), ctx.f0, ctx.f1)
        animate(o, 'scale', lambda t, k=k: [max(.0001, width*(.45+1.1*k(t))*sin(pi*k(t))**.7*smooth(prog(t, since, since+.6)))]*3, ctx.f0, ctx.f1)

def motes(ctx, centre, size, n=170, color='#FFDCA8', power=2.2, seed=5):
    """Dust hanging in a beam of light, sinking slowly. size = (x, y, z) of the cloud."""
    rnd = random.Random(seed); I = [Matrix.Translation([c + rnd.uniform(-.5, .5)*s for c, s in zip(centre, size)]) @ Matrix.Scale(rnd.uniform(.003, .009), 4) for _ in range(n)]
    d = scatter_mesh('motes', I, mat('motes' + color, color, .5, emit=power), sub=1); animate(d, 'location', lambda t: (.03*sin(t*.7), 0, -.035*t), ctx.f0, ctx.f1); return d

def splash(ctx, rnd, at, rx, ry, m, n=150):
    """Drops of a liquid (material m) thrown up in a ring and falling back."""
    X = bpy.data.collections.new('y'); drop = scatter_mesh('d', [Matrix.Identity(4)], m, X, 3).data
    for q in range(n):
        a = rnd.uniform(0, 2*pi); a = a if sin(a) > -.35 else a + pi; sp = rnd.uniform(.5, 1.5); vz = rnd.uniform(1.6, 3.9); s = min(.05, .010*rnd.paretovariate(1.3))
        x0, y0, ts = rx*cos(a), ry*sin(a) + .3, at + rnd.uniform(-.04, .16); o = add(drop); o.scale = (s, s, s*1.15)
        def fly(t, a=a, sp=sp, vz=vz, x0=x0, y0=y0, ts=ts): k = max(0, t-ts); return (x0 + cos(a)*sp*k, y0 + sin(a)*sp*k, -.4 + vz*k - 2.6*k*k if k else -.4)
        animate(o, 'location', fly, ctx.f0, ctx.f1)

def tiles(ctx, rnd, at, materials, gold=.10, P=.30):
    """Floor of glossy relief tiles that ripples outwards from the centre at `at`. materials = (main, rare)."""
    X = bpy.data.collections.new('x'); T = [box('t', (P-.030, P-.030, .34), .028, m, X, 4).data for m in materials]
    C = bpy.data.collections.new('floor'); bpy.context.scene.collection.children.link(C)
    def ripple(t, d): k = t - at - d/6.5; return 0 if k < 0 else .20*math.exp(-3.4*k)*sin(15*k)*math.exp(-d*.28)
    for i in range(-14, 15):
        for j in range(-19, 24):
            x, y = i*P, j*P; d = math.hypot(x*.62, y)
            z = .12*math.exp(-((d-1.75)/.26)**2) - .05*math.exp(-((d-1.25)/.3)**2) + .06*math.exp(-((d-2.9)/.3)**2) + rnd.uniform(-.018, .018) - .17
            if d > 1.2 and rnd.random() < .05: z += rnd.uniform(.03, .09)
            o = add(T[1 if rnd.random() < gold else 0], C); o.location = (x, y, z); o.rotation_euler = (rnd.gauss(0, .022), rnd.gauss(0, .022), 0)
            if d < 4.2: animate(o, 'location', lambda t, x=x, y=y, z=z, d=d: (x, y, z + ripple(t, d)), ctx.f0, ctx.f1)
