"""Look test: python looktest/look.py <hero|name|many> [samples] [scale%] [out.png]"""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from kit import *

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

def hero():
    reset(); world('#FFB08A', '#3A0A0A', .35)
    b = bottle('aquin', wet=2600, level=1.52, power=2.2); place(b, (0, 0, .0), rz=.16)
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
    o = lathe('window', [(0,0),(1.12,0)], glow_gradient('sun', '#FFE0AE', '#F0602A', .7, 2.8, 1.0), 200); o.rotation_euler = (pi/2,0,0); o.location = (.30, 2.12, 1.75)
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
    for x, y, z, r in ((-.98,-2.1,2.72,(-.5,.2,-2.0)), (-.70,-2.2,2.98,(-.3,.1,-2.6)), (1.05,-2.3,.42,(.9,.2,.9))):  # foreground, out of focus
        o = leaf(gr, 1.0, .17, .8); o.location = (x, y, z); o.rotation_euler = r
    # studio light: big soft key left, thin rim strips, warm top, cool ring bounce
    area((-3.2,-2.6,3.6), (0,0,1.2), 1.5, 230, '#FFF4EA', 3.2); area((2.9,-.4,2.2), (0,0,1.2), .35, 170, '#FFD0A8', 3.4)
    area((-2.3,1.5,2.4), (0,0,1.3), .3, 130, '#FFE8DC', 3.0); area((.3,.3,5.2), (0,.6,0), 2.4, 160, '#FFC79A')
    camera((.35,-6.6,1.75), (.0,0,1.17), 68, focus=(0,-.42,1.2), fstop=.30, roll=-.02)

def name():
    reset(); world('#FF8A66', '#120202', .13)
    tile = mat('tile', rough=.13, coat=1, bump=.05, bscale=5, rvar=.08, vary=['#A81A0E','#8E140A','#B8210F','#7A1008','#A81A0E','#C8371A','#8E140A','#5E0B06'])
    gold = mat('goldtile', '#F0A25A', .18, 1, rvar=.08, bscale=6, bump=.03)
    P = .30; T = [box('t', (P-.030, P-.030, .34), .028, m, bpy.data.collections.new('x'), 4).data for m in (tile, gold, mat('walltile', rough=.5, bump=.05, vary=['#9C170C','#A81A0E','#90140A']))]
    rnd = random.Random(8); C = bpy.data.collections.new('floor'); bpy.context.scene.collection.children.link(C)
    y0, R = 4.2, 2.6
    for i in range(-22, 23):
        for j in range(-16, 46):
            x, s = i*P, j*P
            d = math.hypot(x*.62, s+.0)
            lift = .20*math.exp(-((d-1.75)/.26)**2) - .09*math.exp(-((d-1.25)/.3)**2) + .10*math.exp(-((d-2.9)/.3)**2) + rnd.uniform(-.022,.022)
            if d > 1.2 and rnd.random() < .05: lift += rnd.uniform(.03,.11)
            if s < y0: y, z, a = s, 0, 0
            elif s < y0 + R*pi/2: a = (s-y0)/R; y, z = y0 + R*sin(a), R*(1-cos(a))
            else: a = pi/2; y, z = y0+R, R + (s-y0-R*pi/2)
            if s >= y0: lift = .16*max(0, sin(d*3.1))*rnd.uniform(.6,1)
            o = add(T[2 if s > y0 + .6 else 1 if rnd.random() < .10 else 0], C)
            o.location = (x, y - sin(a)*(lift-.17), z + cos(a)*(lift-.17)); o.rotation_euler = (a + rnd.gauss(0,.022), rnd.gauss(0,.022), 0)
    o = box('grout', (16, 14, .1), .01, mat('grout', '#1A0504', .3)); o.location = (0, 0, -.36)
    # the name: thick bevelled glossy letters
    t = text('Aquin', mat('letters', '#F2F0EA', .14, coat=1, bump=.01, bscale=60), 1.08, .20, .045, res=24)
    w = t.dimensions.x; t.scale = (2.72/w,)*3; t.rotation_euler = (pi/2, 0, 0); t.location = (0, -.25, .03)
    b = bottle('aquin', wet=1500, level=1.52, power=2.4); place(b, (.0, 1.0, .02), rz=.12, s=1.12)
    # water thrown up by the landing, plus drops resting on the tiles
    it = []
    for k in range(330):
        a = rnd.uniform(0, 2*pi); q = rnd.uniform(1.35, 2.7); a = a if sin(a) > -.35 else a + pi; s = min(.05, .009*rnd.paretovariate(1.3)); z = abs(rnd.gauss(.35,.55))+.03
        it.append(Matrix.Translation((q*cos(a)*1.0, q*sin(a)*.95+.25, z)) @ Matrix.Diagonal((s, s, s*rnd.uniform(1,1.5), 1)))
    scatter_mesh('splash', it, water(), sub=3)
    area((-4.2,-5.0,4.0), (0,-.2,.7), 1.5, 185, '#FBFAFF', 2.6, spread=1.4); area((3.6,-.6,2.6), (0,.3,.9), .45, 230, '#FFD2B0', 3.6)
    area((-2.6,2.6,2.6), (0,.4,1.2), .45, 150, '#FFB48A', 3.0).visible_glossy = False; area((0,3.4,6.6), (0,2.6,0), 4.5, 150, '#FF9A5A', 1.0)
    area((0,3.2,1.2), (0,6.8,3.4), .8, 210, '#FFB070', .8).visible_glossy = False  # warm halo on the wall behind the bottle
    camera((.75,-9.6,2.35), (0,.2,1.12), 60, focus=(0,-.4,.8), fstop=.42, roll=-.02)

def many():
    reset(); world('#A9CBFF', '#1D3F9E', .28)
    V = [('blue','cream','red','#19B4FF'), ('cream','blue','orange','#FF8A1E'), ('red','cream','cream','#FF8A1E'), ('orange','cream','red','#19B4FF'), ('#16264F','orange','cream','#19B4FF')]
    lev = [.98, 1.14, 1.32, 1.52]
    B = [[bottle(f'b{i}{j}', *v, level=l, power=2, wet=0, seed=i*7+j) for j, l in enumerate(lev)] for i, v in enumerate(V)]
    star = bottle('star', *V[0], level=1.52, power=2.4, wet=2200, wet_sleeve=False)
    floor = mat('step', '#7FA2F2', .22, coat=.6, rvar=.08, bscale=4); trim = mat('trim', '#FFF3DA', .3, emit=1.1)
    rnd = random.Random(5); cnt = 0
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
            place(B[c][j], (x, y, z+.03), rz=rnd.uniform(-.5,.5)); cnt += 1
    print('bottles', cnt)
    lathe('podium', [(0,-.3),(.98,-.3,0),(.98,-.02,.04),(.92,.02,.03),(0,.02)], mat('podium', '#F6F1DE', .2, coat=.8, rvar=.06, bscale=5), 160).location = (0, -1.7, 0)
    lathe('podring', [(.985,-.16),(1.0,-.155,.01),(1.0,-.10,.01),(.985,-.095)], mat('podglow', '#19B4FF', .3, emit=2.5), 160).location = (0, -1.7, 0)
    place(star, (0, -1.7, .06), rz=.12, s=1.45)
    o = box('pit', (30, 30, .1), .01, floor); o.location = (0, -5, -.33)
    sky = lathe('sky', [(42, -2), (42, 40)], mat('sky', '#5E92F5', .9, emit=.6), 128)
    o = lathe('moon', [(0,0),(6.2,0)], glow_gradient('moon', '#FFF3DA', '#F09A4A', 5, 16, 1.15), 128); o.rotation_euler = (pi/2,0,0); o.location = (3.0, 34, 9.0)
    area((-7,-7,10), (0,3,1), 2.6, 1900, '#FFF4E6', 5); area((8,-2,7), (0,4,1), 1.5, 900, '#FFD9B8', 7)
    area((0,16,17), (0,8,2), 10, 4200, '#FFF0DC', 4); area((-6,6,6), (0,2,1), .8, 700, '#FFFFFF', 6)
    # foreground bottles, blurred, frame the shot
    place(B[2][2], (-1.75,-5.4,.55), rz=.3); place(B[1][1], (2.02,-5.2,.1), rz=-.2)
    camera((.7,-14.5,7.6), (0,1.6,2.35), 54, focus=(0,-1.9,1.6), fstop=.36, roll=.02)

if __name__ == '__main__':
    k = sys.argv[1]; globals()[k]()
    s = bpy.context.scene
    if len(sys.argv) > 2: s.cycles.samples = int(sys.argv[2])
    if len(sys.argv) > 3: s.render.resolution_percentage = int(sys.argv[3])
    render(sys.argv[4] if len(sys.argv) > 4 else f'out/looktest/{k}.png')
