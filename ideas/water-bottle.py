"""Water bottle (Aquin): the detailed hero and its sets for the final Cycles render. One function per scene."""
from kit import *

DIVE = .34   # seconds the camera takes to rush into the bottle at the end of a shot
BIG = 1.12   # bottle scale in the name scene

# ---------- the bottle ----------
BODY = [(.0, .80, 0), (.415, .80, .03), (.43, .84, .02), (.43, 1.46, .22), (.285, 1.76, .12), (.275, 1.94, 0)]
def body_r(z):
    p = fillet(BODY, 12)
    return float(np.interp(z, [q.y for q in p], [q.x for q in p]))

def bottle(coll_name, sleeve='#2F6FE0', cap='cream', accent='red', glow='#19B4FF', level=1.5, wet=0, power=9, seed=1, label=True, name='Aquin', wet_sleeve=True, far=False):
    C = bpy.data.collections.new(coll_name); rnd = random.Random(seed); st = steel()
    rub = mat('rubber'+sleeve, sleeve, .5, bump=.06, bscale=220, sheen=.15)
    pl = mat('plastic'+cap, cap, .28, coat=.6, sss=.05, bump=.015, bscale=300)
    ac = mat('accent'+accent, accent, .35, coat=.4)
    blk = mat('black', '#0A0C12', .3, coat=.5)
    # base: steel foot, fluted silicone sleeve with a smooth lip
    lathe('foot', [(0,-.03),(.36,-.03,.015),(.40,0,.01),(.40,.03,0)], st, coll=C)
    flute = lambda a, r, z: -.011 * (.5 - .5*cos(a*44)) ** .6 * min(1, max(0, (z-.07)/.04), max(0, (.53-z)/.04)) if r > .4 else 0
    lathe('sleeve', [(.34,.01),(.42,.01,.04),(.445,.10,.03),(.445,.3),(.445,.52,.01),(.445,.585,.02),(.42,.60,.01),(.38,.60)], rub, 528, flute, C, 8)
    # glow ring between two knurled bezels
    kn = lambda a, r, z: -.005 * (.5 - .5*cos(a*120)) if r > .44 else 0
    lathe('bez1', [(.38,.60),(.438,.60,.006),(.449,.608,.008),(.449,.645,.008),(.436,.652,.004),(.40,.652)], st, 720, kn, C, 4)
    lathe('ring', [(.40,.654),(.434,.654,.012),(.442,.675,.02),(.442,.735,.02),(.434,.752,.012),(.40,.752)], mat('glow'+glow, glow, .3, emit=power), coll=C)
    lathe('bez2', [(.40,.754),(.436,.754,.004),(.449,.762,.008),(.449,.80,.008),(.438,.81,.006),(.38,.81)], st, 720, kn, C, 4)
    lathe('floorlight', [(0,.812),(.37,.812)], mat('glowin'+glow, glow, .5, emit=power*.5), coll=C)
    # double-walled glass with water
    lathe('glass', BODY, thin(), 48, coll=C) if far else lathe('glass', BODY + [(.245,1.94,.01),(.25,1.76,.10),(.395,1.45,.20),(.395,.86,.03),(.36,.83,.02),(0,.83)], mat('glass', '#CFE8FF', 0, trans=1, ior=1.47), 160, coll=C, seg=12)
    ri = lambda z: float(np.interp(z, [.83,.87,1.40,1.52,1.70], [.36,.397,.397,.355,.27]))
    w = lathe('water', [(0,.832),(.34,.832,.02),(.397,.88,.02)] + [(ri(z), z) for z in np.linspace(.95, level, 10)] + [(ri(level)-.012, level-.012, .01), (0, level-.012)], far_water() if far else water(), 48 if far else 160, coll=C)
    if far: w.visible_shadow = False
    # collar, gasket, ribbed cap
    lathe('collar', [(.27,1.86),(.30,1.86,.008),(.305,1.88,.006),(.296,1.892,.004),(.305,1.904,.006),(.305,1.945,.008),(.27,1.95)], st, coll=C)
    lathe('gasket', [(.27,1.95),(.31,1.95,.012),(.31,1.982,.012),(.27,1.982)], ac, coll=C)
    rib = lambda a, r, z: -.014 * (.5 - .5*cos(a*44)) ** .6 * min(1, max(0, (z-2.03)/.03), max(0, (2.25-z)/.03)) if r > .3 else 0
    lathe('cap', [(.27,1.985),(.322,1.985,.012),(.326,2.02,.01),(.326,2.06),(.326,2.14),(.326,2.22),(.326,2.27),(.322,2.33,.05),(.235,2.345,.012),(.228,2.325,.006),(0,2.325)], pl, 560, rib, C, 8)
    lathe('capdisc', [(.222,2.322),(.222,2.334,.006),(.12,2.340,.004),(.112,2.330,.004),(0,2.330)], st, coll=C)
    lathe('button', [(.105,2.328),(.105,2.350,.012),(0,2.356)], ac, coll=C)
    # carry strap: rounded band sweeping between two pivots
    v, f, N, K = [], [], 72, 20
    for i in range(N+1):
        t = pi*i/N; c = Vector((-cos(t)*.352, 0, 2.15 + (sin(t)**.62)*.50)); e = .012
        t2 = min(pi, t+.01) if t < pi-.02 else t; t1 = t2-.01
        P = lambda q: Vector((-cos(q)*.352, 0, 2.15 + (max(0, sin(q))**.62)*.50))
        d = (P(max(.012,t2)) - P(max(.002,t1))).normalized(); nrm = Vector((-d.z, 0, d.x))
        w = .062 + .012*abs(cos(t))
        for k in range(K):
            a = 2*pi*k/K; ca, sa = cos(a), sin(a); sq = lambda x: math.copysign(abs(x)**.45, x)
            v.append(c + nrm*sq(ca)*.018 + Vector((0, sq(sa)*w, 0)))
    for i in range(N):
        for k in range(K): j=(k+1)%K; f.append((i*K+k, i*K+j, (i+1)*K+j, (i+1)*K+k))
    f += [tuple(range(K)), tuple(range(N*K, N*K+K))]
    mesh('strap', v, f, mat('strap'+sleeve, sleeve, .42, coat=.2, bump=.03, bscale=200), coll=C)
    for s in (-1, 1):  # pivots with a slotted screw
        for nm, pr, mm in (('piv', [(0,0),(.066,0,.0),(.066,.03,.012),(.045,.036,.004),(.042,.030,.003),(0,.030)], st), ('scr', [(.034,.028),(.034,.040,.008),(0,.042)], st)):
            o = lathe(nm, pr, mm, 48, coll=C); o.rotation_euler = (0, s*pi/2, 0); o.location = (s*.355, 0, 2.165)
        o = box('slot', (.004, .05, .009), .001, blk, C, 1); o.location = (s*.3975, 0, 2.165)
    if label:  # printed name and level marks, wrapped on the glass
        pr = mat('print', '#10204A', .4, coat=.3)
        t = label_mesh(name, pr, .40); C.objects.link(t); bpy.context.scene.collection.objects.unlink(t); wrap(t, 1.10)
        me = bpy.data.meshes.new('ticks'); v, f = [], []
        for i in range(17):
            z = .92 + i*.034; w = .075 if i % 4 == 0 else .04
            for j in range(6):
                a0, a1 = (.60 + w*2.2*j/6), (.60 + w*2.2*(j+1)/6); k = len(v)
                for a, zz in ((a0,z),(a1,z),(a1,z+.0055),(a0,z+.0055)):
                    r = body_r(zz)+.0015; v.append((r*sin(a), -r*cos(a), zz))
                f.append((k,k+1,k+2,k+3))
        mesh('ticks', v, f, pr, coll=C)
    if not far: card(C, .47, .84, level, 1.05)
    if far: return C
    # tiny status lights on the sleeve lip
    dots = [Matrix.Translation((.446*sin(a), -.446*cos(a), .553)) @ Matrix.Diagonal((.009,.009,.009,1)) for a in (-.09, 0, .09)]
    scatter_mesh('dots', dots, mat('dot', '#BDF3FF', .3, emit=6), C)
    if wet:
        it = []
        for i in range(wet):
            z = rnd.uniform(.83, 1.90) if not wet_sleeve or rnd.random() < .82 else rnd.uniform(.12, .56)
            a = rnd.uniform(0, 2*pi); s = min(.024, .0032 * rnd.paretovariate(1.5))
            if 1.02 < z < 1.30 and abs(a - 1.5*pi) < .62: continue  # keep the printed name readable
            r = body_r(z) if z > .8 else .441
            sl = 0 if z < .8 else (body_r(z+.01)-body_r(z-.01))/.02
            nrm = Vector((cos(a), sin(a), -sl)).normalized()
            q = nrm.to_track_quat('Z', 'Y').to_matrix().to_4x4()
            it.append(Matrix.Translation(Vector((r*cos(a), r*sin(a), z))) @ q @ Matrix.Diagonal((s*rnd.uniform(.8,1.1), s*rnd.uniform(1,1.5), s*.55, 1)))
        for i in range(wet // 110):  # runs of water sliding down
            a, z = rnd.choice((rnd.uniform(-pi, -2.3), rnd.uniform(-.85, 0))), rnd.uniform(1.15, 1.45); L = rnd.uniform(.1, .28)
            for k in range(26):
                zz = z - L*k/25; aa = a + .02*sin(k*.5+i); r = body_r(zz); s = .0045 + .010*(k/25)**6
                it.append(Matrix.Translation((r*cos(aa), r*sin(aa), zz)) @ Vector((cos(aa), sin(aa), 0)).to_track_quat('Z','Y').to_matrix().to_4x4() @ Matrix.Diagonal((s, s*1.8, s*.6, 1)))
        scatter_mesh('drops', it, water(), C, 2)
        bub = [Matrix.Translation((rr*cos(a), rr*sin(a), rnd.uniform(.87, level-.03))) @ Matrix.Scale(rnd.uniform(.003,.011), 4)
               for a, rr in ((rnd.uniform(0, 2*pi), .37*rnd.random()**.5) for _ in range(120))]
        scatter_mesh('bubbles', bub, mat('air', '#FFFFFF', 0, trans=1, ior=.75), C)
    return C

def label_mesh(s, m, w):
    o = text3d(s, m, w, .0006, 0, 'all')[0]
    o.data.transform(Matrix.Rotation(-pi/2, 4, 'X')); return o

def wrap(o, z0):
    for v in o.data.vertices:
        x, y, z = v.co; zz = z0 + y; r = body_r(zz) + .0015 + z; a = x / .43
        v.co = (r*sin(a), -r*cos(a), zz)
    o.data.update()


def star(): return bottle('aquin', wet=2600, level=1.52, power=2.2)

def ball(r, m, loc):
    o = scatter_mesh('ball', [Matrix.Scale(r, 4)], m, sub=5); o.location = loc; return o

def glow_on_words(ctx):
    """The ring breathes, and answers every spoken word."""
    animate_glow(MATS['glow#19B4FF'], lambda t: 2.0 + .25*sin(t*3) + sum(1.6*math.exp(-7*(t - w['t'])) for w in ctx.words if t >= w['t']), ctx.f0, ctx.f1)

def dive(k, L, T, base, s, focus, fstop, raw=False):
    """Hidden transition: at k=1 the frame holds nothing but this bottle's water, so the next shot can start inside the same water."""
    e = k if raw else ease_in(k); B = Vector(base)
    return (L.lerp(B + Vector((0, -1.02, 1.36))*s, e), T.lerp(B + Vector((0, 0, 1.34))*s, clamp(e*1.8)), 0, focus.lerp(B + Vector((0, -.43, 1.34))*s, e), lerp(fstop, 1.2, e))

def leaf(m, L, W, bend, seed=0):
    v, f, n, k = [], [], 24, 8
    for i in range(n+1):
        t = i/n; w = W * sin(pi*t**.8)**.9 + .002; a = bend*t
        c = Vector((0, L*sin(a)/max(bend,.01), -L*(1-cos(a))/max(bend,.01)))
        for j in range(k+1):
            u = j/k*2-1; v.append(c + Vector((u*w, 0, abs(u)**1.5*w*.35 + .012*sin(t*40)*abs(u)*w*4)))
    for i in range(n):
        for j in range(k): p = i*(k+1)+j; f.append((p, p+1, p+k+2, p+k+1))
    o = mesh('leaf', v, f, m); s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .008; return o

def orange_half(loc, r, rot, seed=0):
    peel = mat('peel', '#FF7A10', .32, coat=.3, sss=.2, bump=.35, bscale=60)
    pith = mat('pith', '#FFE9C4', .6, sss=.4); pulp = mat('pulp', '#FF6A00', .3, coat=.25, sss=.25, bump=.5, bscale=28, stretch=(1,1,.3))
    root = bpy.data.objects.new('orange', None); bpy.context.scene.collection.objects.link(root)
    P = [lathe('peel', [(r*sin(a), -r*cos(a)) for a in np.linspace(0, pi/2, 40)] + [(r*.985, .012*r), (r*.95, .015*r)], peel),
         lathe('pith', [(r*.955, .014*r), (r*.93, .02*r, .01), (0, .012*r)], pith)]
    for i in range(10):
        a0, a1 = 2*pi*i/10+.045, 2*pi*(i+1)/10-.045; am = (a0+a1)/2; v = []
        ring = [(.10*r*cos(am), .10*r*sin(am))] + [(.86*r*cos(a), .86*r*sin(a)) for a in np.linspace(a0, a1, 9)]
        for z in (0, .05*r): v += [(x, y, z) for x, y in ring]
        n = len(ring); fs = [tuple(range(n))[::-1], tuple(range(n, 2*n))] + [(k, (k+1)%n, n+(k+1)%n, n+k) for k in range(n)]
        o = mesh('seg', v, fs, pulp); bake(o, .03*r, 4); P.append(o)
    for o in P: o.parent = root
    root.location = loc; root.rotation_euler = rot; return root

def tumbler(loc, r=.36, h=.95, level=.66, seed=3):
    fac = lambda a, rr, z: -.016*abs(sin(a*7)) * min(1, max(0, (.42-z)/.1)) if rr > r*.95 else 0
    C = bpy.data.collections.new('tumbler'); rnd = random.Random(seed)
    lathe('tg', [(0,0),(r*.98,0,.05),(r,.1),(r*1.06,h,.012),(r*1.06-.03,h,.012),(r-.035,.12,.05),(0,.09)], clear(), 252, fac, C, 8)
    lathe('tw', [(0,.092),(r-.06,.092,.03),(r-.034,.15)] + [(r-.034 + .06*(level-.15)*r, level), (0, level-.006)], water(), 128, coll=C)
    for i in range(5):
        o = box('ice', (.24,.24,.24), .035, mat('ice', '#EAF8FF', .06, trans=1, ior=1.31, bump=.5, bscale=9), C, 4)
        o.location = (rnd.uniform(-.13,.13), rnd.uniform(-.13,.13), level-.05 + (i-2)*.13 if i > 1 else level-.1+i*.05); o.rotation_euler = [rnd.uniform(0,3) for _ in range(3)]
    card(C, r+.03, .1, level, 1.0)
    return place(C, loc)

def droplets(n, xr, yr, z, smax, seed=2, avoid=()):
    rnd = random.Random(seed); it = []
    while len(it) < n:
        x, y = rnd.uniform(*xr), rnd.uniform(*yr); s = min(smax, .008*rnd.paretovariate(1.1))
        if any((x-a)**2+(y-b)**2 < c*c for a, b, c in avoid): continue
        it.append(Matrix.Translation((x, y, z)) @ Matrix.Diagonal((s*rnd.uniform(.8,1.3), s*rnd.uniform(.8,1.3), s*.42, 1)))
    scatter_mesh('puddle', it, water(), None, 2)

def hook(ctx):
    world('#FFB08A', '#3A0A0A', .35)
    b = place(star(), (0, 0, 0))
    # stage: dark polished stone disc with a brass inlay, on a wet terrazzo-like counter
    stone = mat('stone', '#1B1D2B', .16, coat=.7, rvar=.1, bscale=7, bump=.04)
    lathe('disc', [(0,-.16),(1.02,-.16,.02),(1.05,-.12,.03),(1.05,-.06,.03),(1.0,-.032,.02),(0,-.032)], stone, 200, seg=8)
    lathe('inlay', [(.80,-.0335),(.80,-.026,.003),(.825,-.026,.003),(.825,-.0335)], mat('brass', '#E8A95A', .22, 1, rvar=.08), 200)
    o = box('counter', (9, 6, .3), .03, mat('counter', '#8E1E17', .13, coat=.6, rvar=.1, bscale=5)); o.location = (0, .6, -.31)
    droplets(260, (-1.0,1.0), (-1.0,.6), -.032, .05, avoid=[(0,0,.45)])
    droplets(500, (-2.4,2.4), (-2.6,1.2), -.16, .07, 5, avoid=[(0,0,1.1)])
    # fluted wall in the chapter red, with a warm back-lit round window
    wall = mat('wall', '#D8331F', .42, coat=.25, bump=.05, bscale=60)
    v, f, N = [], [], 1600
    for i in range(N+1):
        x = -4.5 + 9*i/N; y = 2.3 - .10*abs(sin(x*pi/.26))**.6
        v += [(x, y, -.2), (x, y, 6)]
    for i in range(N): f.append((2*i, 2*i+1, 2*i+3, 2*i+2))
    mesh('wall', v, f, wall)
    o = lathe('window', [(0,0),(1.12,0)], glow_gradient('sun', '#F07A3A', '#FFE2B4', 1.0, 2.9, 1.0, lamp=True), 200); o.rotation_euler = (pi/2,0,0); o.location = (.30, 2.12, 1.75)
    o = lathe('frame', [(1.12,-.04),(1.12,.13,.02),(1.19,.16,.03),(1.26,.13,.03),(1.26,-.04)], mat('brass'), 200, seg=8); o.rotation_euler = (pi/2,0,0); o.location = (.30, 2.16, 1.75)
    # props: glass of iced water, oranges, pebbles, leaves
    tumbler((.90, .62, -.16), r=.33)
    orange_half((-.92, -.02, .13), .31, (1.05, .35, .3)); orange_half((-1.12, .62, .10), .30, (pi, 0, 0))
    peb = mat('pebble', '#2A2430', .2, coat=.8, bump=.08, bscale=14)
    for x, y, s in ((-.62,-1.02,.17),(-.95,-1.35,.24),(.78,-1.0,.15),(1.02,-1.25,.22),(.52,-1.28,.10),(1.28,-.55,.2)):
        o = scatter_mesh('peb', [Matrix.Diagonal((s*1.25, s, s*.62, 1))], peb, sub=5); o.location = (x, y, -.16+s*.6); o.rotation_euler = (0,0,x*9)
    gr = mat('leaf', '#2F7A3A', .35, coat=.4, sss=.15, bump=.2, bscale=18)
    rnd = random.Random(4)
    for i in range(13):
        s = -1 if i < 7 else 1
        o = leaf(gr, rnd.uniform(.9,1.5), rnd.uniform(.10,.16), rnd.uniform(.5,1.3)); o.location = (s*1.55, 1.25 + rnd.uniform(-.2,.3), -.1 + rnd.uniform(0,.5))
        o.rotation_euler = (rnd.uniform(.7,1.35), rnd.uniform(-.3,.3), rnd.uniform(-1.2,1.2) - s*.4)
    for x, y, z, r in ((-1.22,-2.1,2.72,(-.5,.2,-2.0)), (-.98,-2.2,3.0,(-.3,.1,-2.6)), (1.05,-2.3,.42,(.9,.2,.9))):  # foreground, out of focus
        o = leaf(gr, 1.0, .17, .8); o.location = (x, y, z); o.rotation_euler = r
    # studio light: big soft key left, thin rim strips, warm top, cool ring bounce
    area((-3.2,-2.6,3.6), (0,0,1.2), 1.5, 230, '#FFF4EA', 3.2); area((2.9,-.4,2.2), (0,0,1.2), .35, 170, '#FFD0A8', 3.4)
    area((-2.3,1.5,2.4), (0,0,1.3), .3, 130, '#FFE8DC', 3.0); area((.3,.3,5.2), (0,.6,0), 2.4, 160, '#FFC79A')
    cam = camera((0, -6.6, 1.75), (0, 0, 1.17), 66)
    t0, t1, W = ctx.t0, ctx.t1, ctx.words
    animate(b, 'rotation_euler', lambda t: (0, 0, .16 - .55*(1 - ease_out(prog(t, t0, t1 - DIVE)))), ctx.f0, ctx.f1)
    glow_on_words(ctx)
    def shot(t):
        k = prog(t, t0, t1); e = smooth(k)
        L, T = Vector((lerp(-.9, .42, e), lerp(-8.0, -7.1, e), lerp(2.0, 1.6, e))), Vector((0, 0, .93))  # caption falls on the plain sleeve
        return dive(prog(t, t1 - DIVE, t1), L, T, (0, 0, 0), 1, Vector((0, -.42, 1.2)), .30)
    animate_camera(cam, shot, ctx.f0, ctx.f1)
    return {'events': [{'t': w['t'], 'type': 'pop', 'gain': .6} for w in W[:4]], 'texts': []}

def name(ctx):
    world('#FFC2A0', '#1A0403', .2)
    # floor: glossy relief tiles that ripple when the name lands
    tile = mat('tile', rough=.13, coat=1, bump=.05, bscale=5, rvar=.08, vary=['#A81A0E','#8E140A','#B8210F','#7A1008','#A81A0E','#C8371A','#8E140A','#5E0B06'])
    gold = mat('goldtile', '#F0A25A', .18, 1, rvar=.08, bscale=6, bump=.03)
    P = .30; X = bpy.data.collections.new('x'); T = [box('t', (P-.030, P-.030, .34), .028, m, X, 4).data for m in (tile, gold)]
    rnd = random.Random(8); C = bpy.data.collections.new('floor'); bpy.context.scene.collection.children.link(C)
    word = next((w for w in ctx.words if w['key']), ctx.words[-1]); tn = word['t'] - .12  # the name lands as it is spoken
    def ripple(t, d):
        k = t - (tn - .05) - d/6.5
        return 0 if k < 0 else .20*math.exp(-3.4*k)*sin(15*k)*math.exp(-d*.28)
    for i in range(-14, 15):
        for j in range(-19, 24):
            x, y = i*P, j*P; d = math.hypot(x*.62, y)
            z = .12*math.exp(-((d-1.75)/.26)**2) - .05*math.exp(-((d-1.25)/.3)**2) + .06*math.exp(-((d-2.9)/.3)**2) + rnd.uniform(-.018, .018) - .17
            if d > 1.2 and rnd.random() < .05: z += rnd.uniform(.03, .09)
            o = add(T[1 if rnd.random() < .10 else 0], C); o.location = (x, y, z); o.rotation_euler = (rnd.gauss(0, .022), rnd.gauss(0, .022), 0)
            if d < 4.2: animate(o, 'location', lambda t, x=x, y=y, z=z, d=d: (x, y, z + ripple(t, d)), ctx.f0, ctx.f1)
    box('grout', (16, 16, .1), .01, mat('grout', '#1A0504', .3)).location = (0, 0, -.36)
    # the set: five thick plaster portals, one behind the other, with warm light hidden in the gaps
    for i, (c, hw, top) in enumerate((('#7E130B', 2.05, 4.75), ('#A61F10', 1.78, 4.30), ('#C93A1B', 1.52, 3.85), ('#E4662F', 1.27, 3.42), ('#F29350', 1.03, 3.02))):
        y = 2.9 + i*1.05
        portal(y, hw, top, .34, mat(f'plaster{i}', c, .62, bump=.10, bscale=22, sheen=.1))
        area((0, y+.62, top+.55), (0, y+1.2, .6), 2.6, 46 + 10*i, '#FFB878', .5)
    back = mesh('glowwall', [(-3, 8.6, -1), (3, 8.6, -1), (3, 8.6, 6), (-3, 8.6, 6)], [(0, 1, 2, 3)], glow_gradient('dusk', '#FFE7BF', '#F2743A', -.2, 3.0, 1.15, lamp=True))
    # things standing in the set, left and right, at different depths
    brass = mat('brass', '#E8A95A', .22, 1, rvar=.08); clay = mat('clay', '#C4502C', .55, bump=.2, bscale=30); cream = mat('creamclay', '#F0DFC4', .5, bump=.12, bscale=40)
    lathe('plinthL', [(0,0),(.46,0,.02),(.46,.58,.05),(0,.58)], cream, 128, lambda a, r, z: -.018*(.5-.5*cos(a*30)) if r > .4 and .05 < z < .5 else 0).location = (-1.42, 2.25, 0)
    ball(.30, brass, (-1.42, 2.25, .88))
    lathe('plinthR', [(0,0),(.52,0,.03),(.52,.26,.05),(0,.26)], clay, 128).location = (1.45, 2.05, 0)
    lathe('vase', [(0,0),(.17,0,.03),(.30,.26,.16),(.20,.55,.12),(.10,.72,.05),(.13,.86,.02),(.10,.86,.01),(.07,.70)], cream, 128).location = (1.45, 2.05, .26)
    gr = mat('leaf', '#4E7A3A', .4, coat=.3, sss=.15, bump=.2, bscale=18)
    for q in range(7):
        o = leaf(gr, .55 + .1*(q % 3), .055, .35 + .12*q); o.location = (1.45, 2.05, 1.06); o.rotation_euler = (1.15, 0, q*.9)
    ball(.16, mat('blueball', '#2F6FE0', .2, coat=.8), (-.98, 1.75, .16)); ball(.10, cream, (1.02, 1.55, .10))
    # the bottle and the name
    b = place(star(), (0, 1.0, .02), s=BIG); glow_on_words(ctx)
    animate(b, 'rotation_euler', lambda t: (0, 0, .16 - .30*smooth(prog(t, ctx.t0 + .2, ctx.t1))), ctx.f0, ctx.f1)
    L = text3d(ctx.title, mat('letters', '#F2F0EA', .14, coat=1), 2.5, .20, .045); step = min(.09, .6/len(L)); up = .03 - min(v.co.z for o in L for v in o.data.vertices)  # tails (q, g, y) rest on the tiles, never under them
    for i, o in enumerate(L):
        x0 = tn + i*step
        animate(o, 'location', lambda t, x0=x0: (0, -.25, lerp(-1.35, up, back_out((t-x0)/.42, 1.9))), ctx.f0, ctx.f1)
    # water thrown up by the landing
    X2 = bpy.data.collections.new('y'); drop = scatter_mesh('d', [Matrix.Identity(4)], water(), X2, 3).data
    for q in range(150):
        a = rnd.uniform(0, 2*pi); a = a if sin(a) > -.35 else a + pi; sp = rnd.uniform(.5, 1.5); vz = rnd.uniform(1.6, 3.9); s = min(.05, .010*rnd.paretovariate(1.3))
        x0, y0, ts = 1.2*cos(a), .9*sin(a) + .3, tn + rnd.uniform(-.04, .16)
        o = add(drop); o.scale = (s, s, s*1.15)
        def fly(t, a=a, sp=sp, vz=vz, x0=x0, y0=y0, ts=ts):
            k = max(0, t-ts); return (x0 + cos(a)*sp*k, y0 + sin(a)*sp*k, -.4 + vz*k - 2.6*k*k if k else -.4)
        animate(o, 'location', fly, ctx.f0, ctx.f1)
    area((-4.2,-5.0,4.0), (0,-.2,.7), 1.8, 190, '#FBFAFF', 3.0, spread=1.6); area((3.4,-1.0,2.8), (0,.3,.9), .6, 190, '#FFD2B0', 3.6)
    area((0,1.6,5.6), (0,1.0,0), 1.6, 120, '#FFC79A')
    cam = camera((0, -9.6, 2.35), (0, .2, 1.12), 60)
    def shot(t):
        e = smooth(prog(t, ctx.t0, ctx.t1))
        A, T = Vector((lerp(-.35, .75, e), lerp(-10.8, -10.0, e), lerp(2.6, 2.2, e))), Vector((0, .2, .62))  # keeps the name above the caption
        return dive(1 - ease_out(prog(t, ctx.t0, ctx.t0 + .55)), A, T, (0, 1.0, .02), BIG, Vector((0, -.4, .8)), .42, raw=True)
    animate_camera(cam, shot, ctx.f0, ctx.f1)
    ev = [{'t': tn - .05, 'type': 'hit', 'gain': 1}] + [{'t': tn + i*step + .12, 'type': 'tick', 'gain': .5} for i in range(len(L))]
    return {'events': ev, 'texts': [('title', L, tn + len(L)*step + .4)]}

def multiply(ctx):
    world('#A9CBFF', '#1D3F9E', .28)
    V = [('#2F6FE0','cream','red','#19B4FF'), ('cream','#2F6FE0','orange','#FF8A1E'), ('red','cream','cream','#FF8A1E'), ('orange','cream','red','#19B4FF'), ('#16264F','orange','cream','#19B4FF')]
    lev = [.98, 1.14, 1.32, 1.52]
    B = [[bottle(f'b{i}{j}', *v, level=l, power=2, wet=0, seed=i*7+j) for j, l in enumerate(lev)] for i, v in enumerate(V)]
    Bf = [[bottle(f'f{i}{j}', *v, level=l, power=2, label=False, far=True) for j, l in enumerate(lev)] for i, v in enumerate(V)]
    hero = bottle('star', *V[0], level=1.52, power=2.4, wet=2200, wet_sleeve=False)
    floor = mat('step', '#7FA2F2', .22, coat=.6, rvar=.08, bscale=4); trim = mat('trim', '#FFF3DA', .3, emit=1.1)
    rnd = random.Random(5)
    # curved stadium: each row sits on its own rounded step with a metal edge
    for r in range(23):
        R = 5.2 + r*1.38; z = r*.25; n = 240
        for (pr, m) in (([(R-.5, z-.8), (R-.5, z-.0, .05), (R+.98, z, .02), (R+.98, z-.8)], floor), ([(R-.512, z-.07), (R-.512, z-.045, .006), (R-.49, z-.045)], trim)):
            lathe('step', pr, m, n, seg=5).location = (0, -5.2, 0)
        k = int(2*pi*R/1.22)
        for i in range(k):
            a = 2*pi*(i + .5*(r % 2))/k
            if abs(math.atan2(sin(a-pi/2), cos(a-pi/2))) > .62: continue
            x, y = R*cos(a), R*sin(a) - 5.2
            j = min(3, max(0, int(3.99*(.5+.5*sin(i*.9+r*.7)))))
            c = 0 if rnd.random() < .34 else rnd.randrange(5)
            place((Bf if r > 5 else B)[c][j], (x, y, z+.03), rz=rnd.uniform(-.5,.5))
    lathe('podium', [(0,-.3),(.98,-.3,0),(.98,-.02,.04),(.92,.02,.03),(0,.02)], mat('podium', '#F6F1DE', .2, coat=.8, rvar=.06, bscale=5), 160).location = (0, -1.7, 0)
    lathe('podring', [(.985,-.16),(1.0,-.155,.01),(1.0,-.10,.01),(.985,-.095)], mat('podglow', '#19B4FF', .3, emit=2.5), 160).location = (0, -1.7, 0)
    place(hero, (0, -1.7, .06), rz=.12, s=1.45)
    o = box('pit', (30, 30, .1), .01, floor); o.location = (0, -5, -.33)
    sky = lathe('sky', [(42, -2), (42, 40)], mat('sky', '#5E92F5', .9, emit=.6), 128)
    o = lathe('moon', [(0,0),(6.2,0)], glow_gradient('moon', '#FFF3DA', '#F09A4A', 5, 16, 1.15), 128); o.rotation_euler = (pi/2,0,0); o.location = (3.0, 34, 9.0)
    area((-7,-7,10), (0,3,1), 2.6, 1900, '#FFF4E6', 5); area((8,-2,7), (0,4,1), 1.5, 900, '#FFD9B8', 7)
    area((0,16,17), (0,8,2), 10, 4200, '#FFF0DC', 4); area((-6,6,6), (0,2,1), .8, 700, '#FFFFFF', 6)
    # foreground bottles, blurred, frame the shot
    place(B[2][2], (-1.75,-5.4,.55), rz=.3); place(B[1][1], (2.02,-5.2,.1), rz=-.2)
    camera((.7,-14.5,7.6), (0,1.6,2.35), 54, focus=(0,-1.9,1.6), fstop=.36, roll=.02)
    return {'events': [], 'texts': []}
