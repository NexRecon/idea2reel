"""A small bakery that bakes bread at dawn: the dough is the moon of the night, the loaf is the first sun of the morning."""
from reel import *
from mathutils import noise as nz

# ---------- the hero: one round loaf ----------
def fbm(P, s, o=4, off=0): return np.array([nz.fractal(Vector((x*s+off, y*s-off, z*s+off*.5)), 1, 2, o) for x, y, z in P])
def step(a, b, x): k = np.clip((x-a)/(b-a), 0, 1); return k*k*(3-2*k)
def mix(a, b, k): return a + (b-a)*np.asarray(k)[:, None]
lin = lambda h: np.array(rgb(h)[:3])

def crumbly(name, bake=1.):
    """Dough and crust in one material: per-point colours for both, mixed by the value `bake`; cuts appear up to the number `cuts`."""
    if name in MATS: return MATS[name]
    m = mat(name, '#C9772B', .6, sss=.10, bump=.55, bscale=26); n, l = m.node_tree.nodes, m.node_tree.links; b = next(x for x in n if x.type == 'BSDF_PRINCIPLED')
    A = {}
    for k in ('raw', 'baked', 'cut', 'ray'): A[k] = n.new('ShaderNodeAttribute'); A[k].attribute_name = k
    B, N = n.new('ShaderNodeValue'), n.new('ShaderNodeValue'); B.name, N.name = 'bake', 'cuts'; B.outputs[0].default_value = bake; N.outputs[0].default_value = 99
    lt, mu = n.new('ShaderNodeMath'), n.new('ShaderNodeMath'); lt.operation, mu.operation = 'LESS_THAN', 'MULTIPLY'
    l.new(A['ray'].outputs['Fac'], lt.inputs[0]); l.new(N.outputs[0], lt.inputs[1]); l.new(A['cut'].outputs['Fac'], mu.inputs[0]); l.new(lt.outputs[0], mu.inputs[1])
    def blend(f, a, c):
        x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; l.new(f, x.inputs[0]); l.new(a, x.inputs[6])
        if isinstance(c, tuple): x.inputs[7].default_value = c
        else: l.new(c, x.inputs[7])
        return x
    d = blend(mu.outputs[0], A['raw'].outputs['Color'], rgb('#D9B277')); c = blend(B.outputs[0], d.outputs[2], A['baked'].outputs['Color'])
    no, rp, tc = n.new('ShaderNodeTexNoise'), n.new('ShaderNodeValToRGB'), n.new('ShaderNodeTexCoord'); no.inputs['Scale'].default_value = 34; no.inputs['Detail'].default_value = 6; l.new(tc.outputs['Object'], no.inputs['Vector']); l.new(no.outputs[0], rp.inputs[0])
    e = rp.color_ramp.elements; e[0].position, e[1].position = .34, .64; e[0].color, e[1].color = (.74, .68, .62, 1), (1.08, 1.08, 1.08, 1)
    v = n.new('ShaderNodeMix'); v.data_type = 'RGBA'; v.blend_type = 'MULTIPLY'; l.new(B.outputs[0], v.inputs[0]); l.new(c.outputs[2], v.inputs[6]); l.new(rp.outputs[0], v.inputs[7]); l.new(v.outputs[2], b.inputs['Base Color'])
    return m

def loaf(m, bake_cut=(.075, .085), seed=1, H=.62, L=1., cuts='sun', n=8, res=(420, 220), coll=None, keys=None, R=1., rough=1., rings=1.):
    """keys: list of (name, (depth, width), only this ray or None): shape keys that open the cuts. bake_cut: cuts of the basic shape (None: closed)."""
    N, M = res; ph, th = np.meshgrid(np.linspace(0, pi, M), np.arange(N)*2*pi/N, indexing='ij'); ph, th = ph.ravel(), th.ravel(); sp, cp = np.sin(ph), np.cos(ph)
    rr = np.maximum(sp, 0)**.80; z = np.where(cp > 0, H*np.abs(cp), -.40*H*np.abs(cp)**.5)
    X = np.stack([rr*np.cos(th)*L, rr*np.sin(th), z], 1)*(R if L == 1 else 1)
    big = fbm(X, .9, 2, seed*7.3); mid = fbm(X, 2.6, 3, seed*3.1); fine = fbm(X, 11, 3, seed*1.7)
    nr = np.stack([X[:, 0]/L**2, X[:, 1], X[:, 2]/(H if H else 1)**2*.8], 1); nr /= np.linalg.norm(nr, axis=1)[:, None] + 1e-9
    P0 = X + nr*((.055*big + .024*mid)*rough + .0045*fine)[:, None]; P0[:, 0] *= 1 + .03*np.sin(th*2 + seed); up = step(.05, .30, cp)
    x, y = X[:, 0], X[:, 1]; S = []  # each cut: distance from its line, and 0..1 along it
    if cuts == 'sun':
        for k in range(n): a = 2*pi*k/n + .10*sin(k*5.1+seed); u = (x*cos(a) + y*sin(a) - .20)/.62; S.append((-x*sin(a) + y*cos(a) - .10*u*u, u))
    else:
        for k in range(n): q = (k - (n-1)/2)*1.45*L/max(n, 2); a = .42 if L > 1.2 else .9; dx = x - q; S.append((-dx*sin(a) + y*cos(a), (dx*cos(a) + y*sin(a))/(1.25 if L > 1.2 else .9) + .5))
    def field(d, w, only=None):
        D, C, E, I = np.zeros(len(x)), np.zeros(len(x)), np.zeros(len(x)), np.full(len(x), 50.)
        for k, (s, u) in enumerate(S):
            if only is not None and k != only: continue
            ok = (u > 0) & (u < 1); ww = w*np.where(ok, np.sin(pi*np.clip(u, .001, .999)), .001)**.6; q = s/ww
            g = np.where(ok, 1 - step(.55, 1.05, np.abs(q)), 0)*up; e = np.where(ok, np.exp(-((np.abs(q)-1.28)/.28)**2)*np.where(q > 0, 1.1, .6), 0)*up
            D += -d*g + d*.42*e; C = np.maximum(C, g); E = np.maximum(E, e); I = np.where((g > .02) | (e > .05), k, I)
        return D, C, E, I
    at = lambda D: P0 + nr*D[:, None]
    base = at(field(*bake_cut)[0]) if bake_cut else P0.copy()
    D, C, E, I = field(*(bake_cut or (keys[0][1] if keys else (.05, .04))))
    F = [(i*N+j, (i+1)*N+j, (i+1)*N+(j+1) % N, i*N+(j+1) % N) for i in range(M-1) for j in range(N)]; zmin = base[:, 2].min(); base[:, 2] -= zmin
    o = mesh('loaf', base, F, m, coll=coll); me = o.data
    # colours: floured rings from the basket, pale side near the bottom, dark blisters and dark lips of the cuts
    rho = np.hypot(x/L, y); ring = rings*step(.10, .24, rho)*step(.25, 1.15, np.sin(rho*37 + .8*np.sin(th*3) + 2.2*mid) + 1.1*mid + .5*fine)*step(.05, .4, cp)*step(-.35, .35, big + .6*fine)
    heat = np.clip(.52 + .75*big + .38*mid + .30*fine + .22*cp, 0, 1); crust = mix(mix(np.tile(lin('#E8A84E'), (len(x), 1)), np.tile(lin('#C97A2A'), (len(x), 1)), step(.15, .65, heat)), np.tile(lin('#8A4417'), (len(x), 1)), step(.66, 1.05, heat))
    crust = mix(crust, np.tile(lin('#E3B067'), (len(x), 1)), step(.05, -.8, cp)*.7); crust = mix(crust, np.tile(lin('#5E270D'), (len(x), 1)), np.clip(E*.85, 0, 1)); crust = mix(crust, np.tile(lin('#F0C67E'), (len(x), 1)), C*np.clip(.86 + .5*fine, 0, 1)); crust = mix(crust, np.tile(lin('#F6E7CB'), (len(x), 1)), ring*.55*(1-C)*(1-.7*E))
    raw = mix(np.tile(lin('#EBD3A6'), (len(x), 1)), np.tile(lin('#FBF4E6'), (len(x), 1)), np.clip(ring*.9 + .35 + .5*fine, 0, 1))
    if not bake_cut and not keys: C = C*0
    for k, v in (('raw', raw), ('baked', crust)): me.attributes.new(k, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate([v, np.ones((len(v), 1))], 1).astype(np.float32).ravel())
    for k, v in (('cut', C), ('ray', I)): me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', v.astype(np.float32))
    if keys:
        o.shape_key_add(name='Basis')
        for name, (d, w), only in keys: q = o.shape_key_add(name=name); K = at(field(d, w, only)[0]); K[:, 2] -= zmin; q.data.foreach_set('co', K.astype(np.float32).ravel()); q.value = 0
    return o

def open_cut(ctx, o, key, fn): animate(o.data.shape_keys, f'key_blocks["{key}"].value', fn, ctx.f0, ctx.f1)
def value(ctx, m, name, fn): animate(m.node_tree, f'nodes["{name}"].outputs[0].default_value', fn, ctx.f0, ctx.f1)

def assorted():
    """Loaves for the shelves: round, long and thin, none like the other."""
    out = []
    for i, (H, L, cuts, n, R) in enumerate(((.66, 1, 'sun', 8, 1), (.60, 1, 'slash', 3, 1), (.62, 1.65, 'slash', 3, 1), (.70, 1, 'sun', 6, 1), (.55, 1.9, 'slash', 4, 1), (.64, 1.05, 'slash', 1, 1))):
        C = bpy.data.collections.new(f'bread{i}'); loaf(crumbly(f'crust{i % 3}'), (.07, .085), 11+i, H, L, cuts, n, (180, 90), C, R=R); out.append(C)
    return out

# ---------- things of the bakery ----------
def field(name, xs, ys, fn, m, coll=None):
    """Surface over a grid: fn(X, Y) -> heights."""
    X, Y = np.meshgrid(xs, ys); Z = fn(X, Y); a, b = X.shape; V = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    return mesh(name, V, [(i*b+j, i*b+j+1, (i+1)*b+j+1, (i+1)*b+j) for i in range(a-1) for j in range(b-1)], m, coll=coll)

def flour(cx, cy, rx, ry, h=.05, seed=1, n=130, z=.004):
    """Loose flour on a table: thick in the middle, thinning out into single grains."""
    m = MATS.get('dusting')
    if not m:
        m = mat('dusting', '#F9F1E2', 1, sheen=.2); ns, l = m.node_tree.nodes, m.node_tree.links; b = next(x for x in ns if x.type == 'BSDF_PRINCIPLED'); at, no, g, su, mr = (ns.new('ShaderNode'+x) for x in ('Attribute', 'TexNoise', 'NewGeometry', 'Math', 'MapRange')); at.attribute_name = 'thick'
        no.inputs['Scale'].default_value = 62; no.inputs['Detail'].default_value = 5; no.inputs['Roughness'].default_value = .75; l.new(g.outputs['Position'], no.inputs['Vector']); l.new(at.outputs['Fac'], su.inputs[0]); l.new(no.outputs[0], su.inputs[1]); mr.inputs['From Min'].default_value = .92; mr.inputs['From Max'].default_value = 1.22; l.new(su.outputs[0], mr.inputs[0]); l.new(mr.outputs[0], b.inputs['Alpha'])
    xs, ys = np.linspace(cx-rx*1.6, cx+rx*1.6, n), np.linspace(cy-ry*1.6, cy+ry*1.6, n); X, Y = np.meshgrid(xs, ys); q = np.hypot((X-cx)/rx, (Y-cy)/ry)
    F = np.array([nz.fractal(Vector((a*1.6+seed, b*1.6, seed)), 1, 2, 6) for a, b in zip(X.ravel(), Y.ravel())]).reshape(X.shape); T = np.clip(1.0 - .62*q**1.4 + .42*F, 0, 1.2)*np.clip((1.6-q)*3, 0, 1)
    o = field('flour', xs, ys, lambda X, Y: z + h*np.clip(T-.45, 0, 1), m); o.data.attributes.new('thick', 'FLOAT', 'POINT').data.foreach_set('value', T.astype(np.float32).ravel()); return o

def planks(m, y0=-3.4, y1=4., w=.62, top=0, x=14):
    for i in range(int((y1-y0)/w)): o = box('plank', (x, w-.018, .16), .022, m); o.location = ((i*37 % 11)*.17-.8, y0+(i+.5)*w, top-.08); o.rotation_euler.x = .004*(i % 3-1)

def tile_wall(y, m, p=.42, half=7., z0=-.5, z1=7.):
    """Glazed square tiles with soft pillow edges, each a little different in tilt."""
    n = 9; xs = np.arange(-half, half, p/n); zs = np.arange(z0, z1, p/n)
    def fn(X, Z): u, v = (X/p) % 1*2-1, (Z/p) % 1*2-1; k = np.sin(np.floor(X/p)*12.9 + np.floor(Z/p)*78.2)*43758.5; k = k - np.floor(k); return .040*(1-np.abs(u)**9)*(1-np.abs(v)**9) + .010*(k-.5)*(u+v)
    o = field('tiles', xs, zs, fn, m); o.rotation_euler.x = pi/2; o.location.y = y; return o

def bricks(y, m, z0, z1, half=7., skip=lambda x, z: False, w=.50, h=.20):
    """Running bond of loose bricks; skip(x, z) leaves an opening (the mortar behind it is the caller's)."""
    X = bpy.data.collections.new('bricks'); D = [box('brick', (w-.022, .24, h-.022), .022, m, X, 2).data ]
    r = 0; z = z0
    while z < z1:
        x = -half + (w/2 if r % 2 else 0)
        while x < half:
            if not skip(x, z+h/2): o = add(D[0]); o.location = (x, y + .012*sin(x*9+z*31), z+h/2); o.rotation_euler = (.012*sin(x*5+z), 0, .01*sin(x*7+z*3))
            x += w
        z += h; r += 1

def window(x, y, z, w, h, top, bottom, power, frame, bars=(2, 3), coll=None, name='win'):
    """Barred window with a deep sill; the sky behind it glows."""
    g = glow_gradient(f'{name}{x:.1f}', top, bottom, z-h/2, z+h/2, power, lamp=True); mesh('sky', [(x-w/2, y, z-h/2), (x+w/2, y, z-h/2), (x+w/2, y, z+h/2), (x-w/2, y, z+h/2)], [(0, 1, 2, 3)], g, coll=coll)
    t = .09
    for sx in (-1, 1): box('jamb', (t*1.5, .26, h+t*3), .02, frame, coll).location = (x+sx*(w/2+t*.6), y-.08, z)
    for sz in (-1, 1): box('head', (w+t*4, .26 if sz > 0 else .44, t*1.5), .02, frame, coll).location = (x, y-(.08 if sz > 0 else .16), z+sz*(h/2+t*.6))
    for i in range(1, bars[0]): box('bar', (t*.62, .09, h), .014, frame, coll).location = (x-w/2+w*i/bars[0], y-.06, z)
    for i in range(1, bars[1]): box('bar', (w, .08, t*.62), .014, frame, coll).location = (x, y-.06, z-h/2+h*i/bars[1])

def peel(coll, m, L=3.4):
    """The baker's long wooden shovel, lying along +y with its blade at the origin."""
    from shapely.geometry import Polygon
    pts = [Vector((math.copysign(abs(cos(a))**.6, cos(a))*1.22, math.copysign(abs(sin(a))**.62, sin(a))*1.30)) for a in (2*pi*i/120 for i in range(120))]
    me = solid(Polygon([tuple(p) for p in pts]), .035, .03); me.materials.clear(); me.materials.append(m); me.shade_smooth(); me.set_sharp_from_angle(angle=.7); o = add(me, coll)
    if L: tubes('handle', [[(0, y, .0) for y in np.linspace(1.15, 1.15+L, 20)]], lambda u: .075 - .02*u, m, coll, 14)
    return o

def wiper():
    C = bpy.data.collections.new('peelwipe'); peel(C, wood('paleboard', '#EBCB9C', '#C79A62'), 0).data.transform(Matrix.Rotation(pi/2, 4, 'X'))  # the blade alone: it fills the lens
    b = next(x for x in MATS['paleboard'].node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Emission Color'].default_value = rgb('#E9C693'); b.inputs['Emission Strength'].default_value = .22; k = add(sun_mark(mat('burnt', '#4A2410', .9), 1.25), C); k.data.transform(Matrix.Rotation(pi/2, 4, 'X')); k.location.y = -.068
    scatter_mesh('dust', [Matrix.Translation((1.05*cos(k*2.4)*(k/90)**.5, -.068, 1.1*sin(k*2.4)*(k/90)**.5)) @ Matrix.Diagonal((.02+.02*(k % 5), .004, .015+.02*(k % 3), 1)) for k in range(90)], stuff('powder', '#F9F1E2'), C, 2); return C

def wheat(coll, h=2., lean=.25, seed=1, m='#D9A24C'):
    """One stalk of wheat with full ears and long awns."""
    r = random.Random(seed); M = stuff('paper', m); P = curve([(0, 0, 0), (lean*.15, 0, h*.4), (lean*.5, .02, h*.75), (lean, 0, h)], 10); tubes('stem', [P], .012, M, coll, 6); G, A = [], []
    d = (P[-1]-P[-4]).normalized(); side = d.cross(Vector((0, 1, 0))).normalized()
    for i in range(18):
        c = P[-1] + d*(i*.030); s = (-1, 1, 0)[i % 3]; off = side*(.034*s) + Vector((0, -.03 if s == 0 else .01, 0)); q = (d + side*.45*s).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        G.append(Matrix.Translation(c+off) @ q @ Matrix.Diagonal((.022, .020, .048, 1))); A.append([c+off, c+off+(d*.8+side*.35*s)*.18, c+off+(d*.9+side*.30*s+Vector((0, r.uniform(-.1, .1), 0)))*.40])
    scatter_mesh('ear', G, M, coll, 2); tubes('awn', A, lambda u: .0035*(1-.7*u), M, coll, 4)

def sun_mark(m, s, depth=.004):
    """Flat sun with eight leaf-shaped rays, lying in the xy plane."""
    from shapely.geometry import Point; from shapely import affinity, unary_union
    ray = affinity.translate(affinity.scale(Point(0, 0).buffer(1), .20, .062), .43, 0); me = solid(affinity.scale(unary_union([Point(0, 0).buffer(.15)] + [affinity.rotate(ray, 45*k, origin=(0, 0)) for k in range(8)]), s, s, origin=(0, 0)), depth, 0); me.materials.clear(); me.materials.append(m); return me

def burst(ctx, at, loc, data, n, spread, up, size, seed=1):
    """Things thrown up by a landing that fall back and stay where they fell."""
    r = random.Random(seed)
    for i in range(n):
        o = add(data); a, v, w = r.uniform(0, 2*pi), r.uniform(.3, 1)*spread, r.uniform(.6, 1)*up; k = r.uniform(.5, 1.2)*size; o.scale = (k, k, k*1.15); P = Vector(loc); end = (w + math.sqrt(w*w + 4*4.9*max(0, P.z-.01)))/9.8
        appear(ctx, o, at); animate(o, 'location', lambda t, a=a, v=v, w=w, end=end, P=P: (lambda q: P + Vector((cos(a)*v*q, sin(a)*v*q, w*q-4.9*q*q)))(clamp((t-at)/end)*end), ctx.f0, ctx.f1)

def sack(coll, heap=True):
    f = lambda a, r, z: (.045*sin(a*2+1) + .026*sin(a*5+z*4) + .015*sin(a*11+z*9) + .010*sin(a*23+z*3) + .030*max(0, z-.8)*sin(a*17))*min(1, z*3) if r > .05 else 0
    cl = stuff('linen', '#D8C29A'); lathe('sack', [(0, 0), (.56, 0, .16), (.68, .30, .2), (.63, .80, .2), (.54, 1.10, .1), (.56, 1.24, .06), (.66, 1.30, .05), (.67, 1.20, .05), (.60, 1.14, .03), (.50, 1.14, .04), (.48, .95)], cl, 260, f, coll, 8)
    for v in coll.objects[-1].data.vertices: a = math.atan2(v.co.y, v.co.x); v.co.z += (.055*sin(a*2+.6) + .030*sin(a*5) - .05)*smooth((v.co.z-.85)/.35) - .035*smooth((v.co.z-.3)/.6)*sin(a+.5)
    me = sun_mark(stuff('cloth', 'night'), .50)
    for v in me.vertices: x, z, d = v.co.x, .80+v.co.y, v.co.z; q = float(np.interp(z, (.15, .30, .80, 1.10), (.60, .665, .625, .55))); a = -pi/2 + x/q; q += f(a, q, z) + .012 + d; v.co = (q*cos(a), q*sin(a), z)
    add(me, coll)
    if heap: lathe('heap', [(.51, 1.05), (.38, 1.18, .1), (.16, 1.33, .1), (0, 1.35)], stuff('powder', '#F9F1E2'), 160, lambda a, r, z: .02*sin(a*3)+.012*sin(a*7+z*20), coll)
    tubes('stripe', [[((.672+f(a, 1, zz))*cos(a), (.672+f(a, 1, zz))*sin(a), zz) for a in (2*pi*i/160 for i in range(161))] for zz in (.34, .40)], .010, stuff('cloth', 'night'), coll, 6)

def jug(coll):
    g = clear(); lathe('jug', [(0, 0), (.36, 0, .06), (.42, .25, .2), (.38, .62, .2), (.27, .88, .1), (.29, 1.10, .02), (.255, 1.10, .02), (.24, .88, .1), (.345, .62, .2), (.385, .25, .2), (.33, .07, .05), (0, .07)], g, 160, None, coll, 8)
    lathe('milk', [(0, .072), (.328, .072, .05), (.383, .25, .2), (.352, .58), (0, .58)], water(), 128, coll=coll); tubes('grip', [curve([(.28, 0, .98), (.52, 0, .96), (.62, 0, .66), (.50, 0, .36), (.38, 0, .30)])], .035, g, coll, 14); card(coll, .44, .1, .58, 1., '#E4F1F2', .8)

def bowl(coll, m, r=.5, h=.34, t=.035): lathe('bowl', [(0, 0), (r*.45, 0, .02), (r*.48, .03, .02), (r*.86, h*.5, .12), (r, h, .015), (r-t, h, .015), (r*.80, h*.52, .12), (r*.40, .06, .05), (0, .055)], m, 160, coll=coll, seg=8)

def salt(coll):
    bowl(coll, wood('saltbowl', '#8A5A34', '#4E2D18'), .46, .36); lathe('heap', [(.41, .27), (.26, .36, .08), (0, .46)], stuff('stone', '#F6F4F0', rough=.5), 120, lambda a, r, z: .015*sin(a*4), coll); r = random.Random(4)
    scatter_mesh('grain', [Matrix.Translation((q*cos(a), q*sin(a), .47-.46*q+r.uniform(-.006, .012))) @ Matrix.Rotation(r.uniform(0, 3), 4, (1, r.random(), .3)) @ Matrix.Scale(r.uniform(.007, .017), 4) for q, a in ((.40*r.random()**.5, r.uniform(0, 6.28)) for _ in range(700))], mat('saltgrain', '#FFFFFF', .2, coat=.4), coll, 1)

def basket(coll, rim=.86):
    """Coiled cane basket with a linen cloth inside."""
    m = stuff('leather', '#C08A4E', rough=.5); rings = []
    for i in range(9): r = .52 + (rim-.52)*(i/8)**.6; rings.append([(r*cos(a)*(1+.004*sin(a*40+i)), r*sin(a), .05+i*.092+.006*sin(a*22+i*2)) for a in (2*pi*k/160 for k in range(161))])
    tubes('cane', rings, .050, m, coll, 10); [tubes('stripe', [[((rim+dr+.018*sin(a*9+z*3)+.010*sin(a*21))*cos(a), (rim+dr+.018*sin(a*9+z*3)+.010*sin(a*21))*sin(a), z) for a in (2*pi*k/160 for k in range(161))]], .010, stuff('cloth', '#F1E6D2'), coll, 6) for z, dr in ((.70, .131), (.75, .126))]; tubes('bind', [[((.52+(rim-.52)*(u)**.6+.052)*cos(a), (.52+(rim-.52)*(u)**.6+.052)*sin(a), .04+u*.75) for u in np.linspace(0, 1, 12)] for a in (2*pi*k/16 for k in range(16))], .016, stuff('leather', '#8C5A2C', rough=.5), coll, 6)
    lathe('linen', [(.34, .12), (rim-.26, .40, .2), (rim-.13, .80, .06), (rim-.02, .90, .05), (rim+.10, .86, .05), (rim+.13, .70, .03), (rim+.135, .60)], stuff('linen', '#8FA6C6'), 240, lambda a, r, z: .018*sin(a*9+z*3)+.010*sin(a*21) if z > .4 else 0, coll, 8)

def rolls(seed=3):
    C = bpy.data.collections.new(f'roll{seed}'); loaf(crumbly('crust1'), (.10, .12), seed, .66, 1., 'sun', 4, (180, 90), C, rings=.7); return C

# ---------- the village ----------
def house(C, w, d, h, wall, roof, cols=2, rows=2, lit=(), pane='#22304F', chimney=True, frame='#EDE3D0', shutters=None, tag='h', rise=.9, door=False, glow=2.2):
    """Plastered house facing -y, ridge along x. lit: (row, column) of glowing windows; every window has a material of its own: win-<tag>-<row>-<col>."""
    box('wall', (w, d, h), .04, stuff('plaster', wall), C).location = (0, 0, h/2); fr = stuff('enamel', frame, rough=.5); s = math.hypot(d/2+.16, rise); an = math.atan2(rise, d/2+.16)
    g = mesh('gable', [(x, y, z) for x in (-w/2+.02, w/2-.02) for y, z in ((-d/2, h), (d/2, h), (0, h+rise*.93))], [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)], stuff('plaster', wall), smooth=False, coll=C); bake(g, .015, 2)
    nx, nv = int(w/.018), 60; T = lambda X, V: .030*np.abs(np.sin(X*pi/.155))**.7 + .034*((V/.20) % 1)
    for side in (-1, 1):
        o = field('roof', np.linspace(-w/2-.12, w/2+.12, nx), np.linspace(0, s, nv), T, stuff('clay', roof, rvar=.12), C); o.rotation_euler = (an if side < 0 else pi-an, 0, 0); o.location = (0, side*(d/2+.16), h-.05)
    tubes('ridge', [[(x, 0, h+rise-.02+.012*sin(x*20)) for x in np.linspace(-w/2-.14, w/2+.14, 40)]], .062, stuff('clay', roof, rvar=.12), C, 12); box('eaves', (w+.2, .07, .07), .015, fr, C).location = (0, -d/2-.13, h-.05)
    if chimney:
        cx = w*.27; box('stack', (.30, .30, .95), .02, stuff('brick', '#8C5746'), C).location = (cx, .12, h+rise+.05); box('cap', (.40, .40, .08), .02, stuff('stone', '#6B6470'), C).location = (cx, .12, h+rise+.55); lathe('pot', [(.09, 0), (.10, .02), (.08, .22, .01), (.06, .22, .01), (.06, .0)], stuff('clay', '#A85B3C'), 32, coll=C).location = (cx, .12, h+rise+.58)
    ww, wh = min(.50, w/cols*.42), min(.66, h/rows*.50)
    for r in range(rows):
        for c in range(cols):
            x = -w/2 + w*(c+.5)/cols; z = h*(r+.56)/rows
            if door and r == 0 and c == 0: box('door', (ww*1.25, .06, wh*1.75), .02, stuff('enamel', door), C).location = (x, -d/2-.02, wh*.9); box('step', (ww*1.7, .34, .10), .02, stuff('stone', '#8E8790'), C).location = (x, -d/2-.15, .05); kb = scatter_mesh('knob', [Matrix.Scale(.026, 4)], brass(), C, 3); kb.location = (x+ww*.42, -d/2-.07, wh*.85); continue
            on = (r, c) in lit; pm = mat(f'win-{tag}-{r}-{c}', pane, .12, coat=.8, emit=glow if on else .003); next(x for x in pm.node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Emission Color'].default_value = rgb('#FFBE68')
            box('pane', (ww, .02, wh), .004, pm, C, 1).location = (x, -d/2-.008, z)
            for sx in (-1, 0, 1): box('fr', (.045 if sx else .026, .07, wh+.05), .008, fr, C, 2).location = (x+sx*ww/2, -d/2-.03, z)
            for sz in (-1, 0, 1): box('fr', (ww+.05, .07 if sz >= 0 else .15, .045 if sz else .026), .008, fr, C, 2).location = (x, -d/2-(.03 if sz >= 0 else .06), z+sz*wh/2)
            if shutters:
                for sx in (-1, 1): q = shutter(C, ww/2, wh, shutters); q.location = (x+sx*(ww*.80), -d/2-.035, z)
    return C

def shutter(C, w, h, color):
    """Painted slatted shutter, its hinge line can be moved with the mesh origin."""
    m = stuff('enamel', color); v, f = [], []; parts = [((-w/2+.02, 0), (.04, h)), ((w/2-.02, 0), (.04, h))] + [((0, z), (w-.06, h*.075)) for z in np.linspace(-h*.44, h*.44, 9)]
    for (x, z), (a, b) in parts:
        n = len(v); t = .018 if a > .05 else .026; v += [(x+i*a/2, j*t, z+k*b/2) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]; f += [tuple(n+q for q in F) for F in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    o = mesh('shutter', v, f, m, False, C); bake(o, .005, 2); return o

def weathercock(m, coll):
    """Flat iron cock on an arrow, cut from sheet metal."""
    from shapely.geometry import Polygon, LineString, Point
    from shapely import unary_union
    body = Polygon([(p.x, p.y) for p in curve([(-.34, .30), (-.20, .16), (.02, .10), (.20, .17), (.30, .34), (.33, .54), (.40, .66), (.36, .78), (.25, .78), (.19, .66), (.12, .50), (-.02, .42), (-.18, .46), (-.34, .30)], 8)]).buffer(0)
    tail = [LineString([(p.x, p.y) for p in curve([(-.18, .30), (-.40, .52), (-.50+q*.05, .80-q*.12), (-.70+q*.07, .74-q*.20), (-.76+q*.10, .56-q*.18)], 8)]).buffer(.038) for q in range(4)]
    comb = [Point(.24+.065*i, .81+.02*(i == 1)).buffer(.050) for i in range(3)]; beak = Polygon([(.37, .75), (.52, .695), (.38, .655)]); wattle = Point(.375, .615).buffer(.038); legs = [LineString([(x, .14), (x+.01, -.06)]).buffer(.018) for x in (-.02, .08)]
    arrow = [LineString([(-.72, -.08), (.68, -.08)]).buffer(.020), Polygon([(.66, .02), (.88, -.08), (.66, -.18)]), Polygon([(-.72, -.08), (-.88, .04), (-.62, .04), (-.50, -.08), (-.62, -.20), (-.88, -.20)])]
    g = unary_union([body, *tail, *comb, beak, wattle, *legs, *arrow]).simplify(.003); me = solid(g if g.geom_type == 'Polygon' else max(g.geoms, key=lambda q: q.area), .018, .010, 3)
    me.materials.clear(); me.materials.append(m); me.transform(Matrix.Rotation(pi/2, 4, 'X')); me.shade_smooth(); me.set_sharp_from_angle(angle=.7); return add(me, coll)

def backdrop(y, top, bottom, z0, z1, power, name='sky'): return mesh('sky', [(-60, y, -12), (60, y, -12), (60, y, 50), (-60, y, 50)], [(0, 1, 2, 3)], glow_gradient(name, top, bottom, z0, z1, power))

def moon(r, loc):
    m = mat('moon', '#F6ECD6', .9, emit=1.25); n, l = m.node_tree.nodes, m.node_tree.links; b = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); tc, no, rp = (n.new('ShaderNode'+x) for x in ('TexCoord', 'TexNoise', 'ValToRGB'))
    no.inputs['Scale'].default_value = 1.7/r; no.inputs['Detail'].default_value = 7; e = rp.color_ramp.elements; e[0].position, e[1].position = .36, .60; e[0].color, e[1].color = rgb('#C9BFAE'), rgb('#FBF2DE'); l.new(tc.outputs['Object'], no.inputs['Vector']); l.new(no.outputs[0], rp.inputs[0]); l.new(rp.outputs[0], b.inputs['Emission Color'])
    o = ball(r, m, loc); C = bpy.data.collections.new('glow'); soft_disc('moonglow', '#9FB6E8', .30, C); q = place(C, (loc[0], loc[1]+r+.5, loc[2]), s=r*2.1); return o

def gold_light(ctx, name, color, power, loc, s): C = bpy.data.collections.new(name); soft_disc(name, color, power, C); return place(C, loc, s=s)

# ---------- scenes ----------
def moon_over_roofs(ctx):
    world('#22366B', '#22366B', .55); backdrop(40, '#101B3C', '#3E5C9C', 0, 24, .85); at = ctx.word('starts')
    M = moon(3.45, (.25, 20, 9.0)); ctx.hero(M); r = random.Random(3)
    for x0, x1, z0, z1, n in ((-9.6, -6, 7, 12, 16), (-9.6, -4.8, 12, 17, 26), (-9, -3, 17.5, 22, 26), (6.2, 9.8, 7, 12, 16), (5.4, 9.8, 12, 17, 24), (-2.6, 3, 18.2, 22, 26), (3.4, 9, 17.5, 22, 26)):
        scatter_mesh('stars', [Matrix.Translation((r.uniform(x0, x1), 38, r.uniform(z0, z1))) @ Matrix.Scale(r.uniform(.018, .055), 4) for _ in range(n)], mat('star', '#DCE6FF', .5, emit=3), sub=1)
    W, Rf = ('#8E93B0', '#A89A9C', '#7E8CAE', '#9A8E98'), ('#6D4A50', '#5A4A5E', '#7A4C48')
    for i, (x, y, w, h) in enumerate(((-1.75, 1.2, 2.2, 2.7), (.62, 1.7, 2.1, 3.0), (2.9, 1.0, 2.2, 2.6), (-3.1, 5.0, 2.5, 3.9), (-.55, 5.6, 2.3, 4.1), (2.0, 5.2, 2.6, 3.7), (-4.4, 9, 3, 4.6), (-1.5, 9.6, 2.8, 4.7), (1.5, 9.2, 2.8, 4.9), (4.3, 9, 2.8, 4.5))):
        C = bpy.data.collections.new(f'h{i}'); house(C, w, 1.9, h, W[i % 4], Rf[i % 3], 2, 2, lit=((1, 0),) if i == 1 else (), tag=f'm{i}', chimney=i in (1, 3, 5, 8), shutters=None if i == 1 else ('#40587C', '#54688A')[i % 2]); place(C, (x, y, 0), rz=.05*sin(i*3))
    on = lambda t: ignite(t, at); animate_glow(MATS['win-m1-1-0'], lambda t: .001 + 5*on(t), ctx.f0, ctx.f1); a = area((.1, .2, 2.25), (.1, -3, 1.6), .5, 60, '#FFB45E'); animate(a.data, 'energy', lambda t: 60*on(t), ctx.f0, ctx.f1); ctx.sound(at, 'switch', 1.2, 1.3)
    steam(ctx, (1.19, 1.8, 4.75), 3.6, .55, '#C9D3EE', 12, .16, since=at-1.2)
    # near ridge with the weather cock, dark against the moon
    C = bpy.data.collections.new('near'); house(C, 5, 2.2, 1.5, '#5D6684', '#54424E', 3, 1, tag='near', chimney=False); place(C, (1.7, -3.6, .15)); I = bpy.data.collections.new('cock'); weathercock(stuff('iron', '#2B2F3C'), I); tubes('rod', [[(0, 0, -4.2), (0, 0, .1)]], .026, stuff('iron', '#2B2F3C'), I, 10); lathe('knob', [(0, -.62), (.07, -.55, .04), (0, -.48)], brass(), 32, coll=I)
    w = place(I, (.62, -3.6, 5.02), s=.72); turn = ctx.word('without'); animate(w, 'rotation_euler', lambda t: (0, 0, .30 + .16*sin(t*1.3) - 1.05*back_out(prog(t, turn, turn+.9), 1.4) + .30*math.exp(-4*max(0, t-.42))*sin(13*(t-.42))*(t > .42)), ctx.f0, ctx.f1); ctx.sound(turn+.05, 'metal', .5, 1.6); ctx.sound(.42, 'metal', .3, 2.2)
    area((-7, 8, 13), (0, 1, 2), 6, 1500, '#A9C0F5'); area((8, 2, 9), (0, 2, 2.5), 5, 500, '#7D9BE8'); area((-5, -8, 8), (0, 2, 2), 6, 420, '#8FA9E6')
    shot(ctx, lambda t: ((.5 - .10*t, -11.2, 4.0 + .10*t), (.20, 6, 5.35 + .10*t), 0, (.2, 3, 4)), fstop=1.6)

def dough_awake(ctx):
    world('#27407A', '#1B2A4E', .35); W = wood('table', '#A87343', '#5C361C'); planks(W, -4, 3.4); lit = ctx.word('awake'); hit = ctx.word('dough')
    D = loaf(crumbly('dough', 0), None, 5, .78, res=(300, 160), rough=.75, rings=.12); ctx.hero(D); flour(0, 0, 1.7, 1.35, .06, 2); flour(-2.2, -1.9, 1.3, .8, .04, 9, 90)
    sq = lambda t, a, k: k*math.exp(-6*(t-a))*cos(17*(t-a)) if t > a else 0
    animate(D, 'scale', lambda t: (lambda q: (1+.45*q, 1+.45*q, 1-q))(sq(t, hit, .34) + sq(t, lit, -.10) + .012*sin(5*t)), ctx.f0, ctx.f1); impact(ctx, hit, (0, 0, .05), 'soft', 1.2, dust='#F7ECD8')
    P = bpy.data.collections.new('pin'); lathe('pin', [(0, -1.35), (.05, -1.33, .03), (.075, -1.15, .04), (.05, -1.02, .02), (.05, -.98), (.19, -.97, .03), (.19, .97, .03), (.05, .98), (.05, 1.02, .02), (.075, 1.15, .04), (.05, 1.33, .03), (0, 1.35)], wood('pinwood', '#D2A066', '#A06C3A'), 96, coll=P); q = place(P, (.35, 1.75, .19)); q.rotation_euler = (0, pi/2, .18)
    B = bpy.data.collections.new('b'); bowl(B, stuff('enamel', 'sage'), .62, .46); lathe('fl', [(.52, .33), (.3, .42, .1), (0, .46)], stuff('powder', '#F9F1E2'), 96, lambda a, r, z: .02*sin(a*3), B); b2 = place(B, (-1.0, -2.95, 0), s=.85)
    S = bpy.data.collections.new('scr'); box('blade', (.62, .02, .42), .008, steel(), S).location.z = .20; tubes('grip', [[(-.33, 0, .44), (.33, 0, .44)]], .055, wood('peelwood', '#C99A62', '#8E5E31'), S, 14); s = place(S, (1.12, -1.75, .06), .5); s.rotation_euler = (pi/2-.05, 0, .55)
    wl = stuff('plaster', '#54688C'); box('wall', (16, .3, 9), .05, wl).location = (0, 4.2, 3.5); window(-.25, 4.0, 2.55, 2.5, 2.5, '#101C40', '#2C478C', .9, stuff('enamel', '#D9D3C4'))
    d = lathe('smallmoon', [(0, 0), (.36, 0)], mat('smallmoon', '#F6ECD6', .9, emit=1.5), 96); d.rotation_euler.x = pi/2; d.location = (.42, 3.985, 2.95)
    for i, x in enumerate((1.9, 2.5, 3.1)): J = bpy.data.collections.new(f'j{i}'); lathe('jar', [(0, 0), (.22, 0, .04), (.24, .3, .1), (.20, .5+.1*i, .08), (.20, .56+.1*i, .02), (0, .56+.1*i)], stuff('ceramic', ('crust', 'flour', 'sage')[i]), 64, coll=J); place(J, (x-.4, 3.1, 0))
    area((-3.4, 2.4, 5.2), (0, 0, .5), 2.4, 520, '#C3D2F7'); area((-2, -4, 6), (0, 0, .5), 3, 260, '#B4C5EE'); area((3, 1.6, 1.6), (0, 0, .6), .5, 50, '#C7D6FF', 2)
    L = place(pendant('lampA', 'sage', cord=9), (.55, -.1, 5.2)); a = area((.55, -.1, 5.1), (0, 0, 0), .8, 420, '#FFE0B8', spread=1.9); animate(a.data, 'energy', lambda t: 230*ignite(t, lit), ctx.f0, ctx.f1); a2 = area((3.2, -2.6, 3), (0, 0, .5), 2, 90, '#FFD2A0'); animate(a2.data, 'energy', lambda t: 90*ignite(t, lit), ctx.f0, ctx.f1); ctx.sound(lit, 'switch', 1.1); ctx.kicks.append((lit, .3))
    shot(ctx, lambda t: (lambda k: ((.25-.5*k, -5.8-1.6*k, 6.6-2.7*k), (0, .1+.35*k, .35+.45*k)))(smooth(prog(t, ctx.t0, ctx.t1))), fstop=1.2, out_of=((0, 0, .45), 1.0))

def three_things(ctx):
    world('#3B5668', '#26394E', .5); night = ctx.word('night'); dim = lambda t: 1 - .86*smooth(prog(t, night-.05, night+.35)); tile_wall(2.6, mat('sagetile', 'sage', .16, coat=.7, rvar=.06, bscale=2))
    top = stuff('stone', '#4B5A62', rough=.38, coat=.2); o = box('counter', (14, 7.6, .3), .05, top); o.location = (0, -1.2, -.15); box('front', (14, .3, 3), .05, wood('cab', '#6A4A34', '#3C2618')).location = (0, -5.0, -1.8)
    A, B, C, G = (bpy.data.collections.new(x) for x in ('sackC', 'jugC', 'saltC', 'mixC')); sack(A); jug(B); salt(C); bowl(G, stuff('ceramic', '#F1E6D2'), .95, .62, .05); tubes('band', [[(.905*cos(a), .905*sin(a), .47) for a in (2*pi*i/96 for i in range(97))]], .016, stuff('ceramic', 'night'), G, 8)
    g = place(G, (-.42, -2.35, 0), s=.74); N = bpy.data.collections.new('side'); [place(A, (x, y, 0), z, q) for x, y, z, q in ((-2.35, 1.0, .5, .95), (-3.3, .6, 1.4, 1.0), (2.75, 1.2, 2.2, .95))]; bowl(N, stuff('enamel', 'dawn'), .55, .40); [place(N, (-1.95, -.9, .13*i), s=1-.03*i) for i in range(4)]
    s = place(A, (-.70, .75, 0), .08, .98); j = place(B, (.42, .55, 0), -.35, 1.08); w = place(C, (1.02, -.45, 0), 0, .88); ctx.hero(s, j, w)
    land(ctx, s, ctx.word('flour')+.04, (-.70, .75, 0), 2, 'cloth', 1.5, [g], '#F7ECD8', squash=.12); land(ctx, j, ctx.word('water')+.04, (.42, .55, 0), 2, 'glass', 1, [g]); land(ctx, w, ctx.word('salt')+.04, (1.02, -.45, 0), 2, 'wood', .8, [g, j], spin=(.3, .2, 0)); burst(ctx, ctx.word('water')+.05, (.42, .55, 1.1), scatter_mesh('drop', [Matrix.Identity(4)], mat('dropwater', '#CFE9F2', .05, coat=1), bpy.data.collections.new('loose'), 2).data, 34, .75, 2.5, .024, 3); burst(ctx, ctx.word('salt')+.05, (1.02, -.45, .40), scatter_mesh('salts', [Matrix.Identity(4)], mat('saltgrain', '#FFFFFF', .2, coat=.4), bpy.data.collections.new('loose'), 1).data, 60, .8, 2.0, .014, 4)
    box('shelf', (14, .7, .10), .02, wood('table', '#A87343', '#5C361C')).location = (0, 2.2, 3.15); P = bpy.data.collections.new('pots')
    ir = stuff('iron', '#3B3A44'); tubes('rail', [[(-6, 1.98, 2.86), (6, 1.98, 2.86)]], .022, brass(), k=12); r = random.Random(5); TL = []
    for i, x in enumerate((-1.42, -.86, -.30, .28, .86, 1.44)):
        H = bpy.data.collections.new(f'tool{i}'); tubes('hook', [curve([(0, .0, .03), (.05, 0, -.03), (0, 0, -.10)])], .010, brass(), H, 8)
        if i % 3 == 0: o = lathe('pan', [(0, 0), (.25, 0, .04), (.29, .10, .01), (.27, .10, .01), (.24, .02, .03), (0, .015)], stuff('copper', '#C9743E'), 96, coll=H); o.rotation_euler.x = pi/2; o.location = (0, .02, -.92); tubes('ph', [[(0, 0, -.64), (0, 0, -.08)]], .018, ir, H, 10)
        elif i % 3 == 1: tubes('wires', [curve([(0, 0, -.42), (.12*cos(a), .12*sin(a), -.62), (.10*cos(a), .10*sin(a), -.86), (0, 0, -.96), (-.10*cos(a), -.10*sin(a), -.86), (-.12*cos(a), -.12*sin(a), -.62), (0, 0, -.42)]) for a in (0, pi/4, pi/2, 3*pi/4)], .007, steel(), H, 6); lathe('wh', [(0, -.44), (.030, -.44, .01), (.036, -.26, .03), (.022, -.09, .01), (0, -.08)], wood('pinwood', '#D2A066', '#A06C3A'), 32, coll=H)
        else: o = lathe('ladle', [(0, 0), (.13, .05, .05), (.15, .14, .01), (.14, .14, .01), (.11, .06, .04), (0, .015)], steel(), 64, coll=H); o.location = (0, 0, -.86); tubes('lh', [curve([(0, 0, -.09), (0, .02, -.5), (.13, .02, -.74)])], .014, steel(), H, 8)
        q = place(H, (x, 1.92, 2.84), .2*sin(i*3)); TL.append(q); swing(ctx, q, ctx.word('flour')+.10+.03*i, .10, 5+.3*i, 1.1, 1)
    for i in range(9): J = bpy.data.collections.new(f'pt{i}'); h = .45+.12*(i*7 % 4); lathe('pot', [(0, 0), (.20, 0, .04), (.25, h*.5, .12), (.17, h, .05), (.19, h+.05, .02), (0, h+.05)], stuff(('ceramic', 'clay', 'enamel')[i % 3], ('flour', 'crust', 'night')[(i*2) % 3]), 64, coll=J); place(J, (-3.1+i*.78+.1*sin(i*4), 2.15, 3.2))
    Z = bpy.data.collections.new('spoon'); lathe('sp', [(0, 0), (.10, .02, .03), (.15, .10, .02), (.135, .10, .01), (.08, .035, .02), (0, .03)], wood('pinwood', '#D2A066', '#A06C3A'), 64, coll=Z); tubes('sh', [[(.12, 0, .08), (.5, 0, .12), (.95, 0, .10)]], .028, wood('pinwood', '#D2A066', '#A06C3A'), Z, 12); place(Z, (.72, -2.15, 0), .5, 1.0)
    K = [area((-3.2, -3.4, 4.6), (0, 0, .6), 2.4, 300, '#FFF0DC'), area((2.8, 1.8, 3.4), (0, 0, .8), .5, 150, '#FFDDB4', 2.4), area((0, .2, 5.4), (0, .4, 0), 2.4, 130, '#FFE6C6')]
    for a in K: E = a.data.energy; animate(a.data, 'energy', lambda t, E=E: E*dim(t), ctx.f0, ctx.f1)
    b = area((-3.4, 1.2, 4.6), (.2, 0, .5), 1.6, 0, '#8FB0FF'); animate(b.data, 'energy', lambda t: 40 + 420*(1-dim(t)), ctx.f0, ctx.f1); ctx.sound(night, 'switch', .8, 1.4); flour(-.8, .1, 1.1, .8, .03, 4, 110)
    shot(ctx, lambda t: (lambda k: ((.50-.65*k, -9.0+.4*k, 2.7-.2*k), (.08, .1, .80)))(smooth(prog(t, ctx.t0, ctx.t1))), into=((-.70, .10, .78), .90), fstop=1.2)

def basket_rise(ctx):
    world('#5B4A4C', '#3A2C34', .5); up = ctx.word('rise'); st = ctx.word('slowly'); B = bpy.data.collections.new('bas'); basket(B); W = wood('table', '#A87343', '#5C361C')
    def grow(t, a=0): return lerp(.42, 1.12, .66*prog(t, st-.2+a, up+.15)**1.3 + .34*back_out(prog(t, up-.10+a, up+.75+a), 1.6))
    def one(x, y, z, seed, a=0, s=1, hi=False):
        b = place(B, (x, y, z), seed*.7, s); d = loaf(crumbly('dough', 0), None, seed, .80, res=(260, 140) if hi else (120, 60), rough=.8, rings=.2); d.location = (x, y, z+.30*s); q = .80*s; animate(d, 'scale', lambda t: (q*(1+.05*grow(t, a)), q*(1+.05*grow(t, a)), q*grow(t, a)*1.05), ctx.f0, ctx.f1); ctx.grows(d); return b, d
    b, d = one(0, 0, 0, 5, hi=True, s=1.1); ctx.hero(b, d); planks(W, -6.5, 2.2)
    for r, z in enumerate((.35, 1.75, 3.15, 4.55)):
        for y in (2.5, 3.6): tubes('rail', [[(-6, y, z-.05), (6, y, z-.05)]], .035, stuff('iron', '#3B3A44'), k=10)
        box('board', (12, 1.4, .06), .015, wood('peelwood', '#C99A62', '#8E5E31')).location = (0, 3.05, z)
        for i in range(5): one(-3.5+i*1.75+.12*sin(i*5+r), 3.0, z+.03, 20+r*5+i, .10+.05*i, .74)
    for x in (-1.9, 2.0): tubes('post', [[(x, 2.35, -1), (x, 2.35, 7)]], .055, stuff('iron', '#3B3A44'), k=14)
    box('wall', (16, .3, 9), .05, stuff('plaster', '#7E5B57')).location = (0, 4.8, 3.5); flour(.2, -1.1, 1.6, .7, .035, 6, 110)
    for i, (k, a) in enumerate(((up+.22, .4), (up+.42, 2.0), (up+.62, 3.4))):
        o = scatter_mesh('bub', [Matrix.Identity(4)], crumbly('dough', 0), sub=4); [o.data.attributes.new(n, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', list(rgb('#F6E7C9'))*len(o.data.vertices)) for n in ('raw',)]; p = Vector((.38*cos(a), -.42+.1*sin(a), 1.30-.02*i)); o.location = p; ctx.grows(o); animate(o, 'scale', lambda t, k=k: [max(.0005, .10*back_out(prog(t, k-.10, k+.10))*(1-prog(t, k+.34, k+.40)))]*3, ctx.f0, ctx.f1); ctx.sound(k, ('pop', 'soft', 'pop')[i], .5, 1+.3*i)
    L = bpy.data.collections.new('cl'); lathe('fold', [(0, .0), (.62, .0, .05), (.66, .06, .04), (.60, .12, .04), (.64, .18, .04), (.56, .24, .04), (0, .25)], stuff('linen', '#EBDDC0'), 160, lambda a, r, z: .02*sin(a*2)+.012*sin(a*13+z*30), L); place(L, (-.95, -3.75, 0), .3, .66)
    ctx.sound(st+.06, 'cloth', .6); ctx.sound(up, 'soft', .9, 1.3); studio((0, 0, .8), 1.1, 1.0, key='#FFF2E0', edge='#9DB7F2', rim='#FFE0C0', top='#FFE2C2'); area((0, 1.4, 6), (0, 3, 2), 3, 230, '#FFDDB6')
    shot(ctx, lambda t: (lambda k: ((-.9+.7*k, -9.0, 4.5-.6*k), (0, .1, .78+.12*k)))(smooth(prog(t, ctx.t0, ctx.t1))), fstop=.8, out_of=((0, -.1, .85), .8))

def fire_first(ctx):
    world('#3A3444', '#241C28', .4); lit = ctx.word('fire'); hz, R = .95, 1.02; Bm = mat('oldbrick', '#A5563A', .8, bump=.6, bscale=16, rvar=.1, vary=['#A5563A', '#8D4631', '#B9694A', '#7B3E30', '#A8644C']); on = lambda t: smooth(prog(t, lit-.14, lit+.08))*(1 + .5*math.exp(-3*max(0, t-lit)))
    inside = lambda x, z: z > hz-.02 and math.hypot(x, z-hz-.25) < R+.30 or (hz-.02 < z < hz+.25 and abs(x) < R+.30); bricks(0, Bm, -1.2, 5.8, 5, inside)
    for sx in (-1, 1): box('mortar2', (3.6, .1, 7), .01, stuff('plaster', '#8A6F5C')).location = (sx*(R+.12+1.8), .14, 2.3)
    box('mortar3', (3, .1, 3.2), .01, stuff('plaster', '#8A6F5C')).location = (0, .14, hz+.25+R+.05+1.6); box('mortar4', (3, .1, 2.2), .01, stuff('plaster', '#8A6F5C')).location = (0, .14, hz-1.12)
    X = bpy.data.collections.new('vs'); V = box('vous', (.24, .42, .36), .025, Bm, X, 3).data
    for i in range(15): a = pi*(i+.5)/15; o = add(V); o.location = (cos(a)*(R+.17), -.09, hz+.25+sin(a)*(R+.17)); o.rotation_euler = (0, -(a-pi/2), 0)
    for sx in (-1, 1): o = box('jamb', (.36, .42, .27), .025, Bm); o.location = (sx*(R+.17), -.09, hz+.125)
    lathe('vault', [(R, .06), (R, 3.0, .6), (R*.6, 3.7, .3), (0, 3.8)], stuff('brick', '#5B3426', bscale=9), 128).matrix_world = Matrix.Translation((0, 0, hz+.25)) @ Matrix.Rotation(-pi/2, 4, 'X'); box('hearth', (3.4, 4, .2), .04, stuff('stone', '#8E8078')).location = (0, 1.95, hz-.10); box('lip', (3.5, .62, .20), .05, stuff('stone', '#A69A90')).location = (0, -.36, hz-.10)
    box('mantel', (5, .72, .20), .05, stuff('stone', '#A69A90')).location = (0, -.30, 3.12); pots = []
    for i, (x, s) in enumerate(((-1.25, .9), (-.45, .72), (.35, 1.), (1.2, .8))): C = bpy.data.collections.new(f'cp{i}'); lathe('pot', [(0, 0), (.30, 0, .05), (.33, .12, .06), (.31, .42, .03), (.335, .44, .01), (.30, .44, .01), (.28, .1), (0, .06)], (stuff('copper', '#C9743E'), stuff('enamel', 'sage'))[i % 2], 96, coll=C); tubes('h', [curve([(.31, 0, .36), (.6, 0, .42), (.95, 0, .46)])], .022, stuff('iron', '#2B2F3C'), C, 8); pots.append(place(C, (x, -.32, 3.22), -1.2-.5*i, s))
    coals(ctx, (0, 1.0, hz), .66, 70, 2.4); coals(ctx, (0, 2.55, hz), .60, 50, 2.4, 5); r = random.Random(5); ctx.hero(*[o for o in bpy.context.scene.objects if o.name.startswith('vous')])
    for i in range(9): x = -.72+i*.18; flame(ctx, (x, 1.1+.28*sin(i*4), hz+.10), .24+.05*sin(i*3), 1.02-.62*abs(x)+.18*sin(i*7), .62, lit-.20+.02*abs(i-4), i)
    bark = stuff('brick', '#5E4636', bscale=12)
    for i, (x, y, z, rz) in enumerate(((-.42, .72, .10, .3), (.45, .7, .10, -.35), (.02, .60, .24, 1.45))): o = lathe('log', [(0, -.45), (.10, -.45, .02), (.11, 0), (.10, .45, .02), (0, .45)], bark, 40, lambda a, q, zz: .012*sin(a*5+zz*7) if q > .05 else 0); o.location = (x, y, hz+z); o.rotation_euler = (0, pi/2, rz)
    a = area((0, .55, hz+.7), (0, -4, hz+.6), 1.2, 10, '#FF9A52'); animate(a.data, 'energy', lambda t: 12 + 170*on(t)*(1+.10*sin(23*t)+.07*sin(37*t)), ctx.f0, ctx.f1); b = area((0, .3, hz+.3), (0, 1.6, hz+1.3), 1.2, 5, '#FF8A3A'); animate(b.data, 'energy', lambda t: 6+46*on(t), ctx.f0, ctx.f1); a.visible_camera = b.visible_camera = a.visible_glossy = b.visible_glossy = False; f = area((0, -4.6, 3.6), (0, 0, 2.2), 2.4, 3, '#FFB47A'); f.visible_glossy = False; animate(f.data, 'energy', lambda t: 30+130*on(t)*(1+.12*sin(29*t)), ctx.f0, ctx.f1)
    impact(ctx, lit, (0, -.3, 3.2), 'fire', .9, pots, gain=1.4); ctx.sound(lit+.22, 'metal', .5, 1.2); ctx.sound(ctx.word('next'), 'fire', .7, .7); Sp = scatter_mesh('sp', [Matrix.Identity(4)], mat('spark', '#FFB04A', .5, emit=12), X, 1).data
    for i in range(70):
        o = add(Sp); t0 = lit + r.random()**1.6*1.1; vx, vy, vz, s, x0 = r.uniform(-.7, .7), r.uniform(-2.2, -.5), r.uniform(1.0, 2.8), r.uniform(.006, .015), r.uniform(-.7, .7); animate(o, 'location', lambda t, t0=t0, vx=vx, vy=vy, vz=vz, x0=x0: (lambda k: (x0+vx*k+.06*sin(9*k+x0*9), .5+vy*k, hz+.35+vz*k-.9*k*k))(max(0, t-t0)), ctx.f0, ctx.f1); animate(o, 'scale', lambda t, t0=t0, s=s: [s*(1-prog(t, t0+.5, t0+1.1)) if t > t0 else .0001]*3, ctx.f0, ctx.f1)
    G = bpy.data.collections.new('lg')
    for i in range(7): o = lathe('lg', [(0, -.8), (.15, -.8, .02), (.16, 0), (.15, .8, .02), (0, .8)], bark, 48, lambda a, q, zz, i=i: .014*sin(a*6+zz*5+i) if q > .05 else 0, G); o.location = ((i % 4)*.33-.5+(.165 if i > 3 else 0), 0, .16+.28*(i//4)); o.rotation_euler = (pi/2, 0, .04*sin(i*3)); e = lathe('cut', [(0, .806), (.13, .806)], stuff('paper', '#D8A66C'), 40, coll=G); e.matrix_world = Matrix.Translation(o.location) @ Matrix.Rotation(pi/2, 4, 'X')
    place(G, (-1.28, -2.2, -.12), .12, .95); place(G, (1.42, -1.8, -.12), -.2, .85); box('floor', (14, 9, .2), .04, stuff('wetstone', '#5A4A48')).location = (0, -3, -.22); studio((0, 0, 1.6), 1.7, .42, key='#9FB6EE', rim='#FFB98A', edge='#8FA9E6', top='#FFC79A')
    shot(ctx, lambda t: (lambda k: ((.55-.35*k, -9.9+.8*k, 1.6+.15*k), (0, 0, 1.80)))(smooth(prog(t, ctx.t0, ctx.t1))), fstop=.8)

def cut_a_sun(ctx):
    world('#4A6076', '#243348', .55); D = loaf(crumbly('scored', 0), None, 5, .60, keys=[(f'c{k}', (.075, .055), k) for k in range(8)], rough=.9); ctx.hero(D); a, b = ctx.word('cut'), ctx.word('into')+.1; T = [a + (b-a)*k/7 for k in range(8)]; m = MATS['scored']
    # colour of a cut follows its blade
    value(ctx, m, 'cuts', lambda t: sum(t > x+.06 for x in T) - .5)
    for k, x in enumerate(T): open_cut(ctx, D, f'c{k}', lambda t, x=x: ease_out(prog(t, x-.01, x+.16))*(1 + .15*math.exp(-6*max(0, t-x-.1))*sin(20*(t-x)))); ctx.sound(x, ('tick', 'cloth', 'metal')[k % 3], .55, .8+.1*(k % 4))
    H = bpy.data.collections.new('lame'); from_s = [(-.02, 0), (.30, 0)]; me = box('razor', (.40, .008, .20), .003, steel(), H, 1); me.location = (.0, 0, .10); lathe('ferrule', [(0, .20), (.034, .20, .008), (.034, .34, .008), (0, .34)], brass(), 40, coll=H); lathe('grip', [(0, .33), (.040, .335, .01), (.055, .75, .1), (.045, 1.35, .05), (0, 1.40)], wood('pinwood', '#D2A066', '#A06C3A'), 48, coll=H); Lm = place(H, s=1.25)
    ray = lambda k, u: (lambda an, q: Vector((q*cos(an) + .10*u*u*-sin(an), q*sin(an) + .10*u*u*cos(an), .80-.42*q**2.2)))(2*pi*k/8 + .10*sin(k*5.1+5), .20+.62*u)
    def way(t):
        if t < T[0]-.02: k = smooth(prog(t, ctx.t0, T[0]-.02)); return ray(0, 0).lerp(Vector((1.9, -.9, 2.2)), 1-k)
        for i in range(8):
            if t < T[i]+.12: return ray(i, prog(t, T[i]-.02, T[i]+.12))
            if i < 7 and t < T[i+1]-.02: k = smooth(prog(t, T[i]+.12, T[i+1]-.02)); return ray(i, 1).lerp(ray(i+1, 0), k) + Vector((0, 0, .16*sin(pi*k)))
        k = smooth(prog(t, T[7]+.12, T[7]+.6)); return ray(7, 1).lerp(Vector((2.4, -1.6, 2.6)), k)
    animate(Lm, 'location', way, ctx.f0, ctx.f1); animate(Lm, 'rotation_euler', lambda t: (.45+.1*sin(6*t), .5, .8+.5*sin(2.2*t)), ctx.f0, ctx.f1)
    C = bpy.data.collections.new('pl'); peel(C, wood('peelwood', '#C99A62', '#8E5E31')); place(C, (0, 0, -.07), -.5, 1.08); box('slate', (14, 9, .3), .05, stuff('wetstone', '#5A6E88')).location = (0, 1, -.30); flour(0, 0, 1.05, 1.05, .03, 8, 120).location.z = -.005; flour(-2.1, -.2, .9, 1.1, .05, 12, 110).location.z = -.145; flour(1.3, 1.5, 1.2, .9, .05, 15, 110).location.z = -.145
    B = bpy.data.collections.new('b'); bowl(B, stuff('enamel', 'dawn'), .62, .46); lathe('fl', [(.52, .33), (.3, .42, .1), (0, .46)], stuff('powder', '#F9F1E2'), 96, lambda a, r, z: .02*sin(a*3), B); place(B, (-1.45, 2.0, -.14)); place(B, (1.15, -2.45, -.14), s=.75); Q = bpy.data.collections.new('next'); loaf(crumbly('dough', 0), None, 9, .66, res=(160, 80), coll=Q, rough=.8, rings=.2); [place(Q, (x, y, -.14), x*2, z) for x, y, z in ((-.62, 3.35, .46), (.42, 3.15, .50), (1.45, 3.4, .45), (-1.7, 3.6, .44), (-.1, 4.5, .48), (1.05, 4.6, .46), (-1.25, 4.8, .47))]
    E = bpy.data.collections.new('eg'); lathe('cloth', [(0, 0), (.7, 0, .04), (.72, .07, .04), (.66, .13, .04), (0, .14)], stuff('linen', '#D9C7A6'), 140, lambda a, r, z: .03*sin(a*4)+.012*sin(a*15), E); place(E, (1.8, 1.7, -.14))
    area((-3.6, .8, 2.6), (0, 0, .4), 1.6, 330, '#D6E4FF', 2.6); area((2.8, 1.9, 2.2), (0, 0, .5), .5, 150, '#FFC48A', 2.4); area((0, -3.5, 5), (0, 0, 0), 2.5, 110, '#FFEAD0'); motes(ctx, (0, 0, 1.3), (3, 2.5, 1.6), 120)
    shot(ctx, lambda t: (lambda k: ((1.2-1.9*k, -5.9+.25*k, 6.9-.4*k), (0, -.10, .22)))(smooth(prog(t, ctx.t0, ctx.t1))), fstop=1.0, into=((0, 0, .72), .22), out_of=((0, 0, .5), .95))

def wait_in_dark(ctx):
    world('#1A0D0C', '#120808', .5); Bm = mat('vaultbrick', '#7C4230', .8, bump=.6, bscale=16, rvar=.1, vary=['#7C4230', '#69382A', '#8D4E38', '#5C3026']); X = bpy.data.collections.new('vb'); V = box('vb', (.40, .46, .24), .03, Bm, X, 3).data; R = 2.35
    for j in range(23):
        for i in range(19): a = pi*(i+.5+.5*(j % 2)*.8)/19.4; o = add(V); o.location = (cos(a)*R, -8.0+j*.49, .05+sin(a)*R*.95); o.rotation_euler = (0, -(a-pi/2), 0)
    F = box('fl', (.72, .72, .2), .03, stuff('stone', '#6E5448'), X, 3).data
    for i in range(-4, 5):
        for j in range(-6, 6): o = add(F); o.location = (i*.74+(j % 2)*.2, j*.74, -.10+.012*sin(i*7+j*3))
    lathe('back', [(0, 0), (2.6, 0)], stuff('brick', '#4A281E'), 64).matrix_world = Matrix.Translation((0, 3.0, 0)) @ Matrix.Rotation(pi/2, 4, 'X')
    m = crumbly('baking', 0); D = loaf(m, (.055, .050), 5, .60, keys=[('open', (.095, .092), None)]); D.rotation_euler.x = .55; D.location = (0, .1, .36); ctx.hero(D); w = ctx.word('wait'); k = lambda t: smooth(prog(t, ctx.t0, ctx.t1+.4)); open_cut(ctx, D, 'open', lambda t: k(t)); value(ctx, m, 'bake', lambda t: .04 + .86*k(t)); animate(D, 'scale', lambda t: (.80+.02*k(t), .80+.02*k(t), .80+.10*k(t)), ctx.f0, ctx.f1)
    box('stone', (2.5, 1.8, .16), .04, stuff('stone', '#8A7468')).location = (0, .15, .07)
    coals(ctx, (-1.45, 1.5, 0), .75, 110, 1.5); coals(ctx, (1.55, 1.7, 0), .62, 95, 1.5); coals(ctx, (-1.25, -1.6, 0), .42, 40, 2.6, 9); G = lambda t: (1+.10*sin(3.1*t)+.05*sin(7.3*t))*(1 - .50*smooth(prog(t, ctx.word('dark')-.1, ctx.word('dark')+.5)))
    for loc, tg, E, s in (((-1.7, 1.7, .7), (0, 0, .5), 90, .8), ((1.8, 1.5, .8), (0, 0, .5), 74, .8), ((-1.7, -2.4, .8), (0, 0, .5), 58, .7), ((0, 2.2, 1.2), (0, 0, .7), 34, 1.2)): a = area(loc, tg, s, E, '#FF7430'); animate(a.data, 'energy', lambda t, E=E: .34*E*G(t), ctx.f0, ctx.f1)
    d = area((1.5, -5.2, 2.0), (0, 0, .6), .9, 40, '#FFE3C2'); d.visible_camera = d.visible_glossy = False; animate(d.data, 'energy', lambda t: 330*(1 - .62*smooth(prog(t, ctx.word('dark')-.1, ctx.word('dark')+.5))), ctx.f0, ctx.f1)
    for loc, E in (((-1.35, -1.9, 1.55), 14), ((1.25, 1.9, 1.55), 60)): c = area(loc, (0, 0, .8), .5, E, '#6E96FF', 1.6); c.visible_camera = c.visible_glossy = False  # night air from the oven door: a cold edge against the coals
    for y, E in ((-1.6, 34), (1.2, 26)): a = area((0, y, .25), (0, y+.2, 2), 2.6, E, '#FF6A2A', .6); a.visible_camera = a.visible_glossy = False; animate(a.data, 'energy', lambda t, E=E: E*G(t), ctx.f0, ctx.f1)
    ctx.sound(ctx.t0+.45, 'fire', .35, .8); ctx.sound(w, 'crust', .35, 1.2); ctx.mark(ctx.word('dark')+.5); ctx.mark(ctx.word('dark')+.95)
    r = random.Random(8); E = scatter_mesh('em', [Matrix.Identity(4)], mat('ember', '#FF7A2A', .5, emit=9), X, 1).data
    for i in range(26): o = add(E); x, y, p, s = r.uniform(-1.7, 1.7), r.uniform(-.6, 1.9), r.random(), r.uniform(.004, .010); o.scale = (s, s, s); animate(o, 'location', lambda t, x=x, y=y, p=p: (x+.12*sin(2*t+p*9), y, .2+1.6*((t*.22+p) % 1)), ctx.f0, ctx.f1); animate(o, 'scale', lambda t, s=s, p=p: [max(1e-5, s*min(1, 14*min((t*.22+p) % 1, 1-(t*.22+p) % 1) - .3))]*3, ctx.f0, ctx.f1)
    shot(ctx, lambda t: (lambda q: ((.35-.35*q, -6.5+.5*q, 1.62-.08*q), (0, 0, .92)))(prog(t, ctx.t0, ctx.t1)), fstop=.8, out_of=((0, -.1, .6), .8))

def loaf_sunrise(ctx):
    world('#5E78B8', '#F2A98C', .42); backdrop(46, '#5F7FC4', '#FFC39A', 2, 19, 1.0); up = ctx.word('rises'); s0 = ctx.t0; S = 2.75; X0 = .15; day = lambda t: lerp(.30, 1, smooth(prog(t, s0+.05, up+.35)))
    animate_glow(MATS['sky'], lambda t: 1.0*lerp(.42, 1, smooth(prog(t, s0+.05, up+.35))), ctx.f0, ctx.f1); W0 = bpy.context.scene.world; bg = next(x for x in W0.node_tree.nodes if x.type == 'BACKGROUND'); animate(W0.node_tree, f'nodes["{bg.name}"].inputs[1].default_value', lambda t: .42*day(t), ctx.f0, ctx.f1)
    D = loaf(crumbly('sunloaf'), (.095, .092), 5, .60); D.scale = (S, S, S); D.rotation_euler = (pi/2-.16, 0, .06); ctx.hero(D)
    z = lambda t: lerp(-1.1, 4.75, .60*smooth(prog(t, s0-.9, ctx.t1+.1)) + .16*ease_out(prog(t, s0-.3, s0+.6)) + .24*back_out(prog(t, up-.25, up+.85), 1.2)); animate(D, 'location', lambda t: (X0, 14, z(t)), ctx.f0, ctx.f1); animate(D, 'rotation_euler', lambda t: (pi/2-.16, .20*(1-smooth(prog(t, s0, up+.8))) - .03*(t-s0), .06), ctx.f0, ctx.f1)
    g = gold_light(ctx, 'sunglow', '#FFB45A', .75, (0, 0, 0), 5.6); animate(g, 'location', lambda t: (X0, 16, z(t)), ctx.f0, ctx.f1); g2 = gold_light(ctx, 'sunglow2', '#FFE3A8', .55, (0, 0, 0), 3.9); animate(g2, 'location', lambda t: (X0, 15.8, z(t)), ctx.f0, ctx.f1); animate(g2, 'scale', lambda t: [3.9*(1+.10*math.exp(-3*max(0, t-up-.3))*(t > up+.3)+.02*sin(3*t))]*3, ctx.f0, ctx.f1)
    def hill(h0, a, seed): return lambda X, Y: h0 + a*np.sin(X*.42+seed) + .35*a*np.sin(X*1.1+seed*2+Y*.3) + .030*np.sin(X*5+3*np.sin(X*.8+Y*1.3)+Y*9) + .015*np.sin(X*13+Y*21)
    pw = stuff('powder', '#F9F1E2')
    for y0, h0, a, sd in ((1.2, .55, .22, 1.2), (6.2, 1.35, .30, 3.4), (10.2, 1.75, .34, 5.2)):
        f = hill(h0, a, sd); field('hill', np.linspace(-9, 9, 420), np.linspace(-2.6, 2.6, 120), lambda X, Y: (lambda p: f(X, Y)*p - .30*(1-p))(np.clip(1-(Y/2.7)**2, 0, 1)**1.3), pw).location = (0, y0, 0)
    field('ground', np.linspace(-9, 9, 300), np.linspace(-7, 13, 340), lambda X, Y: .06*np.sin(X*.8+Y*.5)+.030*np.sin(X*4+2.5*np.sin(Y*.9)+Y*7), pw)
    W, Rf = ('#F1DFC2', '#E9C9A8', '#DDE0DA', '#F4E6D0'), ('#B5553A', '#9C4A3A', '#C46A44'); r = random.Random(2); W8 = [(-2.65, 5.6, 1.0), (-1.72, 6.1, .85), (1.95, 5.5, 1.05), (2.85, 6.0, .9), (-3.5, 6.3, .9), (-.85, 5.3, .72), (1.05, 5.9, .74)]; times = stagger(up+.45, 7, .12)
    for i, (x, y, s) in enumerate(W8):
        C = bpy.data.collections.new(f'v{i}'); house(C, 1.25, 1.0, .95+.2*(i % 3), W[i % 4], Rf[i % 3], 2, 1+(i % 3 == 2), tag=f'v{i}', rise=.62, lit=((0, 0), (0, 1)), chimney=i % 2 == 0); gz = 1.35 + .30*sin(x*.42+3.4) + .105*sin(x*1.1+6.8); place(C, (x, y, gz-.24), rz=.10*sin(i*2.3), s=s*.86)
        for c in (0, 1): animate_glow(MATS[f'win-v{i}-0-{c}'], lambda t, a=times[i]+.06*c: .05 + 4*ignite(t, a), ctx.f0, ctx.f1)
        if i % 3 != 1: ctx.sound(times[i], ('switch', 'glass')[i % 2], .35, .7+.1*i)
        else: ctx.mark(times[i])
    for i in range(16): C = bpy.data.collections.new(f'wh{i}'); wheat(C, 1.5+.5*r.random(), r.uniform(-.35, .35), i); sg = -1 if i % 2 else 1; q = place(C, (sg*r.uniform(.75, 1.75), -4.9+r.uniform(-.4, .6), -.25), r.uniform(-.4, .4), .86); swing(ctx, q, ctx.t0+.02*i, .07, 3.4+.05*i, .6, 1)
    ctx.sound(ctx.t0+.05, 'hit', 1.1, 1.5); ctx.sound(ctx.word('sun'), 'crust', .7, 1.5); ctx.sound(up+.25, 'chime' if 0 else 'glass', .5, 1.8); ctx.mark(up+1.15); ctx.sound(ctx.t1-.62, 'puff', .5)
    a = area((-5, 5.5, 5), (X0, 14, 4.2), 4, 1500, '#FFF1DC'); area((5.5, 7, 9), (X0, 14, 5), 3, 900, '#FFD9A8'); b = area((X0, 13.2, 4), (0, 3, .6), 5, 1300, '#FFC27A'); b.visible_camera = False; animate(b, 'location', lambda t: (X0, 11.6, z(t)+1.6), ctx.f0, ctx.f1); area((-4, -6, 6), (0, 2, .5), 5, 190, '#8FA6EE'); area((5, -5, 3), (0, 1, .8), 2.5, 90, '#FFD3A6'); low_sun((0, 4, 1), (3.2, 7, 4.2), 1.1, '#FFC98C')
    for o in [x for x in bpy.context.scene.objects if x.type == 'LIGHT']: animate(o.data, 'energy', lambda t, E=o.data.energy: E*day(t), ctx.f0, ctx.f1)
    for i, (x, y, z0, k) in enumerate(((-4.4, 36, 13.2, 1.), (4.6, 38, 16.2, 1.15), (1.0, 40, 19.6, .8))): c = scatter_mesh('cloud', [Matrix.Translation((k*(q*.21-1.9)+.1*r.uniform(-1, 1), r.uniform(-.5, .5), k*(.55*sin(pi*q/19)*r.uniform(.2, 1.)))) @ Matrix.Diagonal((k*r.uniform(.40, .62), k*.5, k*(.16+.32*sin(pi*q/19)*r.uniform(.7, 1.1)), 1)) for q in range(20)], mat('cloud', '#FFE4D2', 1, sss=.3, emit=.24), sub=4); c.location = (x, y, z0); animate(c, 'location', lambda t, x=x, y=y, z0=z0, i=i: (x+(.12+.05*i)*(t-s0), y, z0), ctx.f0, ctx.f1)
    shot(ctx, lambda t: (lambda k: ((.45-.45*k, -10.2+.7*k, 1.75+.35*k), (.10, 6, 2.55+.28*k), 0, (0, 9, 3)))(smooth(prog(t, ctx.t0, ctx.t1))), fstop=1.4)

def crust_sings(ctx):
    world('#3E5A55', '#20332F', .5); D = loaf(crumbly('sunloaf'), (.095, .092), 5, .60); D.location = (0, 0, .30); D.rotation_euler = (.20, 0, .1); ctx.hero(D); planks(wood('green', '#3F6156', '#294239'), -4, 4)
    st = steel(); R = []
    for i in range(15): x = -1.33+i*.19; R.append([(x, -1.12, .22), (x, 1.12, .22)])
    tubes('wire', R, .014, st, k=8); tubes('rack', [[(-1.4, -1.12, .22), (1.4, -1.12, .22)], [(-1.4, 1.12, .22), (1.4, 1.12, .22)], [(-1.4, 0, .205), (1.4, 0, .205)], *[[(sx*1.4, sy*1.12, .22), (sx*1.4, sy*1.12, .02)] for sx in (-1, 1) for sy in (-1, 1)], *[[(sx*1.4, -1.12, .22), (sx*1.4, 1.12, .22)] for sx in (-1, 1)]], .024, st, k=10)
    hear, sing = ctx.word('hear'), ctx.word('singing'); H = [ctx.t0+.42, hear, ctx.word('it')+.16, ctx.word('crust'), sing, sing+.26]; ks = ('crust', 'crust', 'metal', 'crust', 'crust', 'tick'); r = random.Random(6); X = bpy.data.collections.new('fk'); m = crumbly('sunloaf'); fl = []
    for k in range(5):
        n = 7; pts = [(q*cos(a), q*sin(a), .10*q*q*4) for q in (.0, .5, 1.) for a in ((2*pi*i/n) for i in range(n))]; o = mesh('flake', [(x*(1+.25*sin(i*3+k)), y*.7*(1+.2*sin(i*5+k)), z) for i, (x, y, z) in enumerate(pts)], [(q*n+i, q*n+(i+1) % n, (q+1)*n+(i+1) % n, (q+1)*n+i) for q in range(2) for i in range(n)], mat(f'flk{k % 3}', ('#C9772B', '#8E4417', '#E0A556')[k % 3], .5, bump=.3, bscale=9), coll=X); s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .10; fl.append(o.data)
    for j, (h, kd) in enumerate(zip(H, ks)):
        ctx.sound(h, kd, .55 if kd == 'crust' else .3, .6+.15*(j % 3)); ctx.kicks.append((h, .28)); a0 = r.uniform(3.4, 6.0)
        for i in range(16):
            o = add(fl[i % 5]); a = a0 + r.gauss(0, .5); q = r.uniform(.25, .80); p = Vector((q*cos(a), q*sin(a), .30+.80-.5*q*q)); v = Vector((cos(a)*r.uniform(.2, 1.1), sin(a)*r.uniform(.2, 1.1), r.uniform(1.4, 3.1))); s = r.uniform(.016, .050); o.rotation_euler = (r.uniform(0, 6), r.uniform(0, 6), 0); w = r.uniform(-14, 14); E = tuple(o.rotation_euler); o.scale = (s, s, s)
            animate(o, 'location', lambda t, p=p, v=v, h=h: (lambda k: p + v*k - Vector((0, 0, 4.6*k*k)) if p.z+v.z*k-4.6*k*k > .02 else Vector((p.x+v.x*.75, p.y+v.y*.75, .012)))(max(0, t-h)) - Vector((0, 0, .22 if t < h else 0)), ctx.f0, ctx.f1); animate(o, 'rotation_euler', lambda t, E=E, w=w, h=h: (E[0]+w*min(.7, max(0, t-h)), E[1]+.6*w*min(.7, max(0, t-h)), 0), ctx.f0, ctx.f1)
        puff(ctx, h, (.6*cos(a0), .6*sin(a0), .95), '#F0C98C', .16, 9)
    steam(ctx, (0, .45, 1.0), 1.9, .36, '#FFF3E2', 16, .085); box('wall', (16, .3, 8), .05, stuff('plaster', '#5E8074')).location = (0, 4.6, 3); window(.9, 4.4, 2.6, 2.2, 2.2, '#FFE6B8', '#FFC98C', 1.5, stuff('enamel', '#E9DCC0'))
    B = bpy.data.collections.new('bt'); lathe('dish', [(0, 0), (.62, 0, .03), (.72, .07, .02), (.70, .085, .01), (.6, .03, .03), (0, .03)], stuff('ceramic', 'flour'), 128, coll=B); box('butter', (.62, .40, .26), .035, stuff('wax', '#F7D77E'), B, 5).location = (0, 0, .165); place(B, (-.95, -3.05, 0), .4, .80)
    K = bpy.data.collections.new('kn'); box('bl', (1.32, .012, .17), .005, st, K, 2).location = (.58, 0, 0); box('bolster', (.10, .075, .13), .02, brass(), K, 3).location = (.0, 0, 0); lathe('hd', [(0, 0), (.05, .01, .02), (.062, .3, .1), (.05, .68, .03), (0, .70)], wood('saltbowl', '#8A5A34', '#4E2D18'), 40, coll=K).rotation_euler = (0, -pi/2, 0); q = place(K, (.45, -2.2, .03), -.25); q.rotation_euler = (pi/2-.08, 0, .28)
    L = bpy.data.collections.new('cl'); lathe('fold', [(0, 0), (.95, 0, .05), (.98, .07, .04), (.90, .13, .04), (0, .14)], stuff('linen', '#E9DCC0'), 160, lambda a, r, z: .05*sin(a*2)+.014*sin(a*13+z*30), L); place(L, (1.6, 2.0, 0), .3); place(rolls(4), (1.45, 1.95, .13), .4, .42); place(rolls(5), (2.1, 2.2, .13), 1.4, .40); G = bpy.data.collections.new('jg'); jug(G); place(G, (-1.75, 2.1, 0), 2.4, 1.0)
    area((-3.8, 1.4, 2.3), (0, 0, .6), 1.2, 520, '#FFE0B4', 2.4); area((2.6, 2.4, 2.6), (0, 0, .7), .7, 260, '#FFC284', 2.4); area((.5, -4, 4.6), (0, 0, .4), 2.4, 95, '#DCEBFF')
    shot(ctx, lambda t: (lambda k: ((-1.2+2.3*k, -7.0+.1*k, 5.6-.9*k), (0, .05, .66)))(prog(t, ctx.t0, ctx.t1)), fstop=.8, out_of=((0, 0, .75), 1.02))

def shelves_fill(ctx):
    world('#8A6A4C', '#5A4030', .55); B = assorted(); oak = wood('oak', '#B98149', '#7A4B26'); w = ctx.words; T = [None, w[0]['t']+.05, w[2]['t'], ctx.word('shelves'), ctx.word('fill')-.02, ctx.word('fill')+.30]; r = random.Random(9)
    def fill(row, z):
        x = -3.3 + .3*(row % 2); i = 0
        while x < 3.3:
            k = (row*4+i*5) % 6; q = B[k]; L = (1, 1, 1.65, 1, 1.9, 1.05)[k]; s = r.uniform(.45, .50); half = L*s; x += half; o = place(q, (x, 3.05, z+.005), r.uniform(-.3, .3) if L > 1.2 else r.uniform(0, 6), s, (.28, 0)); o.location.z += .045
            if T[row]: sd = -1 if row % 2 else 1; at = T[row] + .045*(i if sd < 0 else 6-i); fling(ctx, o, at, (x+sd*7.2, 3.05, z+.05), (x, 3.05, z+.05), .0, .42)
            x += half + .05 + r.uniform(0, .05); i += 1
        if T[row]: impact(ctx, T[row]+.10, (0, 3, z), ('', 'crust', 'wood', 'crust', 'soft', 'wood')[row], .35, gain=.8)
    shelves(3.2, 6, oak, fill, 8.4, .42, 1.12, 1.0, power=20, glow='#FFDDB0')
    for x in (-4.0, -1.42, 1.5, 4.0): box('post', (.12, 1.0, 8), .02, oak).location = (x, 3.24, 3.4)
    box('back', (14, .2, 9), .03, stuff('plaster', '#4F6E6C')).location = (0, 3.85, 3.6); box('counter', (14, 4.6, .16), .04, wood('table', '#A87343', '#5C361C')).location = (0, -1.45, .02); box('cfront', (14, .2, 2.4), .04, stuff('enamel', 'sage')).location = (0, -3.6, -1.3)
    D = loaf(crumbly('sunloaf'), (.095, .092), 5, .60, res=(360, 190)); S = .88; D.scale = (S, S, S); D.rotation_euler = (.95, 0, .1); D.location = (0, .05, .66); ctx.hero(D); box('stand', (1.7, .5, .10), .03, wood('saltbowl', '#8A5A34', '#4E2D18')).location = (0, .1, .13); o = box('rest', (1.3, .08, 1.1), .03, wood('saltbowl', '#8A5A34', '#4E2D18')); o.location = (0, .85, .62); o.rotation_euler.x = -.35
    K = bpy.data.collections.new('bk'); basket(K); kb = place(K, (-.95, -2.6, .10), 0, .44)
    for i in range(5): q = place(B[4], (-.95+.11*(i-2), -2.58+.05*(i % 2), .58+.04*(i % 3)), .4*i, .21, (.0, -1.1-.12*i))
    P = bpy.data.collections.new('pb'); box('bag', (.62, .34, .95), .03, stuff('paper', '#D9B98C'), P, 3).location.z = .475; place(P, (1.08, -1.75, .10), -.25, .66); place(B[2], (1.07, -1.73, .78), .5, .20, (0, 1.15))
    for i in range(2): place(pendant(f'lm{i}', 'night', cord=9), (-1.1+2.3*i, .9, 4.6)); area((-1.1+2.3*i, .8, 4.5), (-.3+.6*i, 0, .5), .6, 80, '#FFE0BC')
    studio((0, 0, .9), 1.2, .8); area((0, -1.6, 5.6), (0, 3.2, 2.8), 4, 330, '#FFEBD2')
    shot(ctx, lambda t: (lambda k: ((-.5+.75*k, -8.0+.2*k, 2.3+.35*k), (0, .3, 1.12+.25*k)))(smooth(prog(t, ctx.t0, ctx.t1))), fstop=.9)

def street_wakes(ctx):
    world('#8FA6D8', '#F3B49A', .6); backdrop(48, '#7FA0DC', '#F59A84', 1, 20, .9); O, Y = ctx.word('opens'), ctx.word('eyes'); SX, SY = 3.7, 34; sun = lambda t: lerp(2.6, 4.5, smooth(prog(t, ctx.t0, ctx.t1)))
    b = ball(2.25, mat('sun', '#FFB02E', .5, emit=2.8), (SX, SY, 4)); animate(b, 'location', lambda t: (SX, SY, sun(t)), ctx.f0, ctx.f1); g = gold_light(ctx, 'dawnglow', '#FF9E5A', .55, (SX, SY+2, 4), 7.); animate(g, 'location', lambda t: (SX, SY+2.2, sun(t)), ctx.f0, ctx.f1); b.visible_shadow = False
    # wet cobbles
    r = random.Random(7); I = [Matrix.Translation((x+(.11 if j % 2 else 0)+r.uniform(-.02, .02), y+r.uniform(-.02, .02), -.055+r.uniform(-.012, .012))) @ Matrix.Rotation(r.uniform(-.3, .3), 4, 'Z') @ Matrix.Diagonal((r.uniform(.104, .128), r.uniform(.092, .112), .075, 1)) for j, y in enumerate(np.arange(-7, 12, .215)) for x in np.arange(-3.6, 3.6, .235)]; cb = scatter_mesh('cobble', I, mat('cobble', '#7E7682', .42, coat=.18, rvar=.16, bscale=3, bump=.35), sub=2); z = np.empty(len(cb.data.vertices)*3); cb.data.vertices.foreach_get('co', z); k = z[2::3]; z[2::3] = np.where(k > -.035, -.035 + (k+.035)*.22, k); cb.data.vertices.foreach_set('co', z); cb.data.update(); mesh('ground', [(-30, -12, -.06), (30, -12, -.06), (30, 60, -.06), (-30, 60, -.06)], [(0, 1, 2, 3)], stuff('stone', '#6E6674'))
    # the bakery
    S = bpy.data.collections.new('shop'); w, d, h = 2.75, 2.2, 3.35; house(S, w, d, h, '#F0D9B4', '#B5553A', 2, 2, tag='shop', chimney=True, rise=1.1, lit=((1, 0), (1, 1)), glow=1.1); [S.objects.unlink(o) for o in list(S.objects) if o.name.startswith(('pane', 'fr')) and o.location.z < 1.55]
    f = -d/2; gr = stuff('enamel', '#3F6156'); box('front', (w-.10, .10, 1.62), .02, gr, S).location = (0, f-.03, .84); box('glass', (1.42, .03, 1.02), .006, mat('shopglow', '#E9A450', .4, emit=.75), S).location = (-.42, f-.085, 1.00)
    for z in (.50, .98): box('dsp', (1.40, .30, .04), .01, wood('oak', '#B98149', '#7A4B26'), S).location = (-.42, f-.22, z)
    for x in (-1.15, -.42, .31): box('mul', (.05, .40, 1.08), .012, gr, S).location = (x, f-.24, 1.0)
    for z in (.44, 1.54): box('mul', (1.52, .42, .07), .015, gr, S).location = (-.42, f-.24, z)
    B = assorted(); sp = place(S, (-.92, 0, 0)); ctx.hero(sp); X = -.92
    for z in (.50, .98):
        for i in range(5): place(B[(i*2+int(z*4)) % 6], (X-.99+i*.285, f-.24, z+.05), i*1.3, .135 if (i*2+int(z*4)) % 6 not in (2, 4) else .095, (.35, 0))
    box('door', (.62, .08, 1.45), .02, stuff('enamel', 'dawn'), S).location = (.86, f-.08, .80); box('dpane', (.40, .03, .72), .008, mat('shopglow', '#E9A450', .4, emit=.75), S).location = (.86, f-.125, 1.08); box('step', (.9, .5, .12), .03, stuff('stone', '#A69A90'), S).location = (.86, f-.25, .06); lathe('kn', [(0, 0), (.03, .01, .01), (.03, .05, .01), (0, .06)], brass(), 24, coll=S).matrix_world = Matrix.Translation((1.10, f-.13, .75)) @ Matrix.Rotation(pi/2, 4, 'X')
    # striped awning with a scalloped edge
    n = 14; wa = w+.02
    for i in range(n):
        x0, x1 = -wa/2+wa*i/n, -wa/2+wa*(i+1)/n; us = np.linspace(0, 1, 9); V = []; c = stuff('cloth', ('#F7ECD8', '#C4532F')[i % 2]); prof = [(f-.02, 2.02), (f-.42, 1.90), (f-.80, 1.74), (f-.815, 1.60)]
        for q, (y, z) in enumerate(prof): V += [(lerp(x0, x1, u), y, z - (.075*sin(pi*u) if q == 3 else .012*sin(pi*u))) for u in us]
        o = mesh('awn', V, [(q*9+k, q*9+k+1, (q+1)*9+k+1, (q+1)*9+k) for q in range(3) for k in range(8)], c, coll=S); s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .014
    # hanging sign: a small loaf
    tubes('arm', [[(1.42, f-.05, 2.55), (1.42, f-.70, 2.55)], curve([(1.42, f-.05, 2.25), (1.42, f-.25, 2.35), (1.42, f-.45, 2.52)])], .018, stuff('iron', '#2B2F3C'), S, 8); sg = bpy.data.collections.new('sg'); loaf(crumbly('sunloaf'), (.095, .092), 5, .5, res=(200, 100), coll=sg); q = place(sg, (X+1.42, f-.42, 2.18), 0, .25); q.rotation_euler = (pi/2, 0, 0); swing(ctx, q, O, .22, 6, .8, 1)
    # the lane: facades that open their shutters one after another
    W, Rf, Sh = ('#E7BFA0', '#DDE0DA', '#EFD9B8', '#D9B5A8', '#C9D2D6'), ('#9C4A3A', '#B5553A', '#7E4A44'), ('#40587C', '#6F8F7A', '#A5563A'); jobs = []
    for i, (x, y, rz, wd, h) in enumerate(((3.55, 1.6, -1.35, 2.6, 3.3), (3.95, 4.6, -1.40, 2.8, 3.9), (4.25, 7.9, -1.45, 2.8, 3.5), (-3.7, 2.8, .10, 2.4, 4.3), (-1.0, 4.6, .95, 2.4, 4.1), (-.35, 8.0, 1.2, 2.6, 4.0), (4.7, 11.2, -1.45, 2.8, 4.1), (.2, 11.6, 1.3, 2.6, 4.3))):
        C = bpy.data.collections.new(f's{i}'); house(C, wd, 2.0, h, W[i % 5], Rf[i % 3], 2, 2, tag=f's{i}', chimney=i % 2 == 0, door=Sh[(i+1) % 3]); o = place(C, (x, y, 0), rz); M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rz, 4, 'Z'); ww, wh = min(.50, wd/2*.42), min(.66, h/2*.50)
        for rr, c in ((0, 1), (1, 0), (1, 1)): jobs.append((y + rr*.3 + c*.1, i, rr, c, M, (-wd/2+wd*(c+.5)/2, -1.0, h*(rr+.56)/2), ww, wh, Sh[i % 3]))
    M0 = Matrix.Translation((X, 0, 0)); jobs.sort(key=lambda j: j[0]); jobs = [(0, 'hop', 1, c, M0, (-w/2+w*(c+.5)/2, -d/2, 3.35*1.56/2), .5, .66, '#3F6156') for c in (0, 1)] + jobs; N = len(jobs); sc = bpy.context.scene.collection
    for k, (_, i, rr, c, M, (x, y, z), ww, wh, col) in enumerate(jobs):
        at = (O - .06, Y - .06)[k] if k < 2 else O - .10 + (Y + .55 - O)*k/N
        for sx in (-1, 1):
            q = shutter(sc, ww/2+.03, wh+.05, col); q.data.transform(Matrix.Translation((-sx*(ww/4+.015), 0, 0))); q.matrix_world = M @ Matrix.Translation((x+sx*(ww/2+.03), y-.085, z)); rz = M.to_euler().z
            animate(q, 'rotation_euler', lambda t, sx=sx, at=at, rz=rz: (0, 0, rz + sx*2.75*back_out(prog(t, at, at+.40), 1.3)), ctx.f0, ctx.f1)
        animate_glow(MATS[f'win-s{i}-{rr}-{c}'], lambda t, at=at: .03 + 2.6*ignite(t, at+.12), ctx.f0, ctx.f1); next(x for x in MATS[f'win-s{i}-{rr}-{c}'].node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Emission Color'].default_value = rgb('#FFC98A')
        if k % 3 == 0: ctx.sound(at+.2, ('wood', 'switch', 'wood', 'glass')[k//3 % 4], .5, .8+.1*(k % 5))
    BR = bpy.data.collections.new('crate'); [setattr(box('sl', (.9, .03, .10), .01, wood('peelwood', '#C99A62', '#8E5E31'), BR), 'location', (0, sy*.25, .08+.13*q)) for q in range(3) for sy in (-1, 1)]; [setattr(box('sl', (.03, .5, .36), .01, wood('peelwood', '#C99A62', '#8E5E31'), BR), 'location', (sx*.44, 0, .2)) for sx in (-1, 1)]; place(BR, (-1.05, -4.0, 0), .25, .95)
    for i in range(5): place(B[(0, 1, 3, 5, 0)[i]], (-1.32+.14*i, -4.02+.05*(i % 2), .29+.03*(i % 3)), i, .17, (.3, 0))
    PT = bpy.data.collections.new('pt'); lathe('pot', [(0, 0), (.20, 0, .03), (.27, .40, .03), (.29, .40, .01), (.29, .46, .01), (.25, .46, .01), (.24, .38), (0, .38)], stuff('clay', '#B8643F'), 64, coll=PT); [wheat(PT, .75+.1*(i % 3), .22*sin(i*2.4), i) for i in range(9)]; place(PT, (1.42, -4.0, 0), .2, .62); place(PT, (.72, -1.5, 0), 1.2, .52)
    s = low_sun((0, 0, 1), (3.0, 7.0, 2.6), 3.6, '#FFB878'); animate(s.data, 'energy', lambda t: lerp(1.2, 4.6, smooth(prog(t, O-.3, ctx.t1))), ctx.f0, ctx.f1); area((-4, -8, 6), (-.5, 0, 1.3), 5, 420, '#FFEBDA'); area((3, -5, 4), (-.6, -1, 1), 2.5, 220, '#C8D6FF'); area((X-.3, f-1.0, 1.65), (X-.3, f-.1, .8), 1.4, 30, '#FFDDB0', .3); area((0, -5.5, 2.5), (.2, -3.4, 0), 2, 70, '#FFDDB8')
    steam(ctx, (X+.74, .12, 5.2), 2.2, .35, '#FFF0E0', 8, .12)
    shot(ctx, lambda t: (lambda k, q: (Vector((.85-.12*k, -12.3+.8*k, 1.75+.05*k)).lerp(Vector((SX, SY, sun(ctx.t1))), .42*q), Vector((.32+.05*k, 0, 1.95+.08*k)).lerp(Vector((SX, SY, sun(ctx.t1))), q)))(smooth(prog(t, ctx.t0, ctx.t1)), ease_in(prog(t, ctx.t1-.75, ctx.t1))), fstop=1.4, into=((SX, SY, sun(ctx.t1)), 2.25), out_of=((X, f, 1.5), 1.15))

def still_warm(ctx):
    world('#B9CBEA', '#F0CDB0', .6); n = ctx.word('daybread'); wm = ctx.word('warm'); W = wood('oak', '#B98149', '#7A4B26'); box('wall', (16, .3, 10), .05, stuff('plaster', '#4C6C9C')).location = (0, 2.7, 4)
    m = stuff('linen', '#F7F0E2'); nt = m.node_tree; ns, l = nt.nodes, nt.links; b = next(x for x in ns if x.type == 'BSDF_PRINCIPLED'); g, sx, *_ = ns.new('ShaderNodeNewGeometry'), ns.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Position'], sx.inputs[0]); acc = []
    for ax in 'XY': md, gt = ns.new('ShaderNodeMath'), ns.new('ShaderNodeMath'); md.operation, gt.operation = 'PINGPONG', 'GREATER_THAN'; md.inputs[1].default_value = .30; gt.inputs[1].default_value = .15; l.new(sx.outputs[ax], md.inputs[0]); l.new(md.outputs[0], gt.inputs[0]); acc.append(gt)
    ad, rp = ns.new('ShaderNodeMath'), ns.new('ShaderNodeValToRGB'); ad.inputs[1].default_value = 0; l.new(acc[0].outputs[0], ad.inputs[0]); l.new(acc[1].outputs[0], ad.inputs[1]); dv = ns.new('ShaderNodeMath'); dv.operation = 'MULTIPLY'; dv.inputs[1].default_value = .5; l.new(ad.outputs[0], dv.inputs[0]); l.new(dv.outputs[0], rp.inputs[0]); e = rp.color_ramp.elements; e[0].color, e[1].color = rgb('#F7F0E2'), rgb('#3E5E96'); e.new(.5).color = rgb('#9DB2D2'); rp.color_ramp.interpolation = 'CONSTANT'; e[0].position, e[1].position, e[2].position = 0, .25, .75; l.new(rp.outputs[0], b.inputs['Base Color'])
    field('cloth', np.linspace(-7, 7, 420), np.linspace(-5, 2.4, 240), lambda X, Y: .020*np.sin(X*1.3+Y*2)+.014*np.sin(X*2.7-Y*1.1+1)+.030*np.exp(-((Y+1.75-.25*X)/.06)**2)*np.exp(-(X-1)**2), m)
    D = loaf(crumbly('sunloaf'), (.095, .092), 5, .60); D.rotation_euler = (.92, 0, .0); D.location = (0, .30, .74); ctx.hero(D); BD = wood('saltbowl', '#8A5A34', '#4E2D18'); box('board', (2.7, 1.7, .12), .04, BD).location = (0, .3, .08); o = box('rest', (1.5, .10, 1.2), .03, W); o.location = (0, 1.18, .66); o.rotation_euler.x = -.40
    box('shelf', (4.2, .62, .13), .03, W).location = (0, 2.2, 2.95); [setattr(tubes('br', [curve([(x, 2.5, 2.37), (x, 2.35, 2.62), (x, 2.0, 2.87)])], .035, stuff('iron', '#2B2F3C')), 'name', 'br') for x in (-1.6, 1.6)]
    L = title(ctx, 'Daybread', stuff('ceramic', '#F9E7C6'), 2.95, n-.10, (0, 2.12, 3.02), material=('wood', 'ceramic', 'wood', 'soft'), depth=.09, bevel=.03, dust='#F7ECD8')
    for i, (x, y, a, rz) in enumerate(((-1.15, -1.25, ctx.word('come')+.10, .5), (1.22, -1.05, ctx.word('while')+.16, 2.), (-.30, -1.65, wm+.10, 3.1), (.55, -1.35, wm+.85, 1.2))): q = place(rolls(3+i), (x, y, .02), rz, .36); land(ctx, q, a, (x, y, .05), 2, ('crust', 'soft', 'crust', 'wood')[i], .6, [], None, (.8, .4, 0), .10)
    B = bpy.data.collections.new('bt'); lathe('dish', [(0, 0), (.62, 0, .03), (.72, .07, .02), (.70, .085, .01), (.6, .03, .03), (0, .03)], stuff('ceramic', '#F7ECD8'), 128, coll=B); box('butter', (.62, .40, .26), .035, stuff('wax', '#F7D77E'), B, 5).location = (0, 0, .165); place(B, (1.22, -2.55, .02), .4, .60); G = bpy.data.collections.new('jg'); lathe('mug', [(0, 0), (.24, 0, .04), (.27, .3, .1), (.27, .52, .012), (.245, .52, .012), (.24, .08, .04), (0, .06)], stuff('enamel', 'sage'), 96, coll=G); tubes('hd', [curve([(.26, 0, .42), (.42, 0, .40), (.42, 0, .18), (.27, 0, .12)])], .028, stuff('enamel', 'sage'), G, 10); lathe('tea', [(0, .44), (.243, .44)], mat('tea', '#5B2E17', .08, coat=.6), 64, coll=G); place(G, (-1.42, -.15, .02), 2.6, 1.0); steam(ctx, (-1.42, -.15, .55), .9, .16, n=6, power=.10)
    C = bpy.data.collections.new('vs'); lathe('vase', [(0, 0), (.13, 0, .03), (.19, .25, .1), (.09, .52, .06), (.12, .62, .01), (.095, .62, .01), (0, .2)], stuff('ceramic', 'night'), 64, coll=C); [wheat(C, 1.15+.12*(i % 4), .30*sin(i*2.1), i) for i in range(11)]; place(C, (1.55, 1.5, .0), 0, 1.0)
    steam(ctx, (0, .3, 1.35), 1.5, .55, '#FFF3E2', 10, .06); motes(ctx, (0, -.4, 1.8), (4, 2.5, 3), 170, '#FFE6B8'); low_sun((0, .4, 1.0), (-4.2, -2.6, 3.4), 4.2, '#FFD6A0'); area((-3.4, -3.2, 3.4), (0, .4, 1), 1.8, 150, '#FFF0DA', 3); area((2.8, .6, 2.6), (0, .3, .9), .5, 120, '#FFD0A0', 2.4); area((0, -1.5, 6), (0, 1.8, 2.8), 2.6, 130, '#FFE8CC')
    g = place(rolls(7), (0, 0, 0), .6, .36); e = ctx.t1-1.0; fling(ctx, g, e, (3.6, -2.35, .16), (-.62, -2.45, .05), 0, .85, (0, 0, -7), 'crust', weight=.3, gain=.6); ctx.mark(e-.5); ctx.mark(ctx.t1-.5)
    shot(ctx, lambda t: (lambda k: ((-.35+.6*k, -7.3-.8*k, 2.25+.1*k), (0, .5, 1.42)))(ease_out(prog(t, ctx.t0, ctx.t1))), fstop=.9, out_of=((0, .15, .95), 1.0))
