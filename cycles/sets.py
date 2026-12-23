"""Reusable parts: materials, light setups, sets, props and effects. They are tools, not templates: every idea builds its own scenes
and passes its own colours. `npm run parts` lists them all."""
from kit import *

# ---------- materials ----------
def steel():
    """Brushed steel."""
    return mat('steel', '#C9CDD4', .2, 1, aniso=.6, rvar=.07, bscale=30, stretch=(1, 1, 14))

def brass():
    """Polished brass."""
    return mat('brass', '#E3A552', .2, 1, rvar=.08, bscale=20)

def wood(name, a, b, rough=.32):
    """Oiled wood: long grain with darker rings."""
    if name in MATS: return MATS[name]
    m = mat(name, a, rough, coat=.35, bump=.12, bscale=9, rvar=.08, stretch=(.35, 5, 5)); n, l = m.node_tree.nodes, m.node_tree.links
    tc, mp, no, r = (n.new('ShaderNode' + x) for x in ('TexCoord', 'Mapping', 'TexNoise', 'ValToRGB'))
    mp.inputs['Scale'].default_value = (.5, 7, 7); no.inputs['Scale'].default_value = 2.2; no.inputs['Detail'].default_value = 8; no.inputs['Distortion'].default_value = .6
    e = r.color_ramp.elements; e[0].position, e[1].position = .36, .66; e[0].color, e[1].color = rgb(b), rgb(a)
    l.new(tc.outputs['Object'], mp.inputs[0]); l.new(mp.outputs[0], no.inputs['Vector']); l.new(no.outputs[0], r.inputs[0])
    l.new(r.outputs[0], next(x for x in n if x.type == 'BSDF_PRINCIPLED').inputs['Base Color']); return m

def water():
    """Clear water."""
    return mat('water', '#BFE9FF', 0, trans=1, ior=1.33)

def clear():
    """Clear glass."""
    return mat('clear', '#F4FCFF', 0, trans=1, ior=1.48)

def far_water():
    """Water for distant copies (cheap)."""
    return mat('farwater', '#4AA6F0', .05, coat=1, emit=.28)

def thin():
    """Distant glass: a tinted see-through shell with a fresnel shine, no refraction."""
    if 'thin' in MATS: return MATS['thin']
    m = bpy.data.materials.new('thin'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear()
    o, mx, t, g, w = (n.new('ShaderNode' + x) for x in ('OutputMaterial', 'MixShader', 'BsdfTransparent', 'BsdfGlossy', 'LayerWeight'))
    t.inputs[0].default_value = rgb('#CFE8FF'); g.inputs['Roughness'].default_value = .04; w.inputs[0].default_value = .35
    l.new(w.outputs['Fresnel'], mx.inputs[0]); l.new(t.outputs[0], mx.inputs[1]); l.new(g.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0])
    MATS['thin'] = m; return m

def glow_gradient(name, top, bottom, z0, z1, power, lamp=False):
    """Glowing surface that fades from bottom to top colour between heights z0 and z1."""
    m = mat(name, top, .5, emit=power, lamp=lamp); n, l = m.node_tree.nodes, m.node_tree.links
    g, s, mr, r = (n.new('ShaderNode' + x) for x in ('NewGeometry', 'SeparateXYZ', 'MapRange', 'ValToRGB'))
    mr.inputs['From Min'].default_value = z0; mr.inputs['From Max'].default_value = z1
    r.color_ramp.elements[0].color = rgb(bottom); r.color_ramp.elements[1].color = rgb(top)
    l.new(g.outputs['Position'], s.inputs[0]); l.new(s.outputs['Z'], mr.inputs[0]); l.new(mr.outputs[0], r.inputs[0])
    l.new(r.outputs[0], next(x for x in n if x.type == 'BSDF_PRINCIPLED').inputs['Emission Color']); return m

STUFF = {  # everyday surfaces: how they shine and how rough they feel. stuff('linen', '#EADFC8')
    'cloth': dict(rough=.85, sheen=.4, bump=.25, bscale=90), 'linen': dict(rough=.9, sheen=.25, bump=.5, bscale=150, stretch=(1, .25, 1)), 'plaster': dict(rough=.62, bump=.10, bscale=22, sheen=.1),
    'clay': dict(rough=.55, bump=.2, bscale=30), 'ceramic': dict(rough=.3, coat=.7, bump=.04, bscale=12), 'enamel': dict(rough=.3, coat=.8), 'stone': dict(rough=.3, coat=.4, rvar=.12, bscale=7, bump=.08),
    'wetstone': dict(rough=.14, coat=.7, rvar=.10, bscale=6, bump=.05), 'brick': dict(rough=.8, bump=.6, bscale=16, rvar=.1), 'rubber': dict(rough=.5, bump=.06, bscale=220, sheen=.15), 'plastic': dict(rough=.28, coat=.6, sss=.05, bump=.015, bscale=300),
    'leaf': dict(rough=.35, coat=.4, sss=.15, bump=.2, bscale=18), 'paper': dict(rough=.75, bump=.12, bscale=120), 'leather': dict(rough=.42, bump=.3, bscale=110, sheen=.1), 'iron': dict(rough=.55, metal=.9, bump=.18, bscale=40, rvar=.15),
    'aluminium': dict(rough=.3, metal=.9, rvar=.05), 'copper': dict(rough=.24, metal=1, rvar=.10, bscale=14), 'powder': dict(rough=1, bump=.5, bscale=60, sheen=.3), 'wax': dict(rough=.4, sss=.5, coat=.2)}
def stuff(kind, color, **k):
    """Ready surface by name (see STUFF) in any colour; keywords change single values."""
    return mat(kind + color + (str(sorted(k.items())) if k else ''), color, **{**STUFF[kind], **k})

# ---------- light setups ----------
def studio(target=(0, 0, 1.2), size=1., power=1., key='#FFF4EA', rim='#FFD0A8', edge='#FFE8DC', top='#FFC79A'):
    """Big soft key from the left, two thin rim strips, a warm light from above. size = height of the subject / 2."""
    s = size; q = power*s*s; T = Vector(target); P = lambda *v: T + Vector(v)*s
    return [area(P(-3.2, -2.6, 2.4), T, 1.5*s, 230*q, key, 3.2*s), area(P(2.9, -.4, 1.0), T, .35*s, 170*q, rim, 3.4*s), area(P(-2.3, 1.5, 1.2), T, .3*s, 130*q, edge, 3*s), area(P(.3, .3, 4), T + Vector((0, .6, -1.2))*s, 2.4*s, 160*q, top)]

def low_sun(target, direction=(4, -1.5, 1.6), power=5., color='#FFB46B', slats=0, gap=.34):
    """Sun low over the horizon. slats > 0: it falls through a blind or a barred window and draws stripes across the set."""
    T, D = Vector(target), Vector(direction); d = bpy.data.lights.new('sun', 'SUN'); d.energy = power; d.color = rgb(color)[:3]; d.angle = .012; o = add(d); o.rotation_euler = D.to_track_quat('Z', 'Y').to_euler()
    for i in range(slats):
        b = box('slat', (12, .03, gap*.5), .01, mat('slat', '#20140E', .6)); q = D.normalized().to_track_quat('Y', 'Z'); b.rotation_euler = q.to_euler(); b.location = T + D*2 + q @ Vector((0, 0, (i-(slats-1)/2)*gap)); b.visible_camera = b.visible_glossy = False
    return o

# ---------- light you can see ----------
def additive(name, color, power, build):
    """Light you can see in the air or on the floor: adds brightness, blocks nothing. build(nodes, links) returns the strength socket."""
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear()
    o, ad, t, e, mu = (n.new('ShaderNode' + x) for x in ('OutputMaterial', 'AddShader', 'BsdfTransparent', 'Emission', 'Math'))
    mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = power; e.inputs[0].default_value = rgb(color)
    l.new(build(n, l), mu.inputs[0]); l.new(mu.outputs[0], e.inputs[1]); l.new(t.outputs[0], ad.inputs[0]); l.new(e.outputs[0], ad.inputs[1]); l.new(ad.outputs[0], o.inputs[0])
    m.cycles.emission_sampling = 'NONE'; MATS[name] = m; return m

def beam(top, r0, r1, power=.10, name='beam', color='#FFC987'):
    """The visible cone of light under a lamp, strongest near the lamp and soft at its sides."""
    def strength(n, l):
        w, g, s, mr, p, mu = (n.new('ShaderNode' + x) for x in ('LayerWeight', 'NewGeometry', 'SeparateXYZ', 'MapRange', 'Math', 'Math'))
        w.inputs[0].default_value = .5; mr.inputs['From Min'].default_value = 0; mr.inputs['From Max'].default_value = top; mr.inputs['To Min'].default_value = .0
        inv = n.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; l.new(w.outputs['Facing'], inv.inputs[1])
        p.operation = 'POWER'; p.inputs[1].default_value = 2.2; l.new(inv.outputs[0], p.inputs[0]); mu.operation = 'MULTIPLY'
        l.new(g.outputs['Position'], s.inputs[0]); l.new(s.outputs['Z'], mr.inputs[0]); l.new(p.outputs[0], mu.inputs[0]); l.new(mr.outputs[0], mu.inputs[1]); return mu.outputs[0]
    o = lathe('beam', [(r1, .01), (r0, top)], additive(name, color, power, strength), 96); o.visible_shadow = o.visible_glossy = o.visible_diffuse = False; return o

def disc(name, r, m, coll=None):
    """Flat round patch whose `fade` attribute falls from 1 in the middle to 0 at the rim."""
    N, R = 40, 8; v = [(0, 0, 0)] + [(r*i/R*cos(2*pi*j/N), r*i/R*sin(2*pi*j/N), 0) for i in range(1, R+1) for j in range(N)]
    f = [(0, 1+j, 1+(j+1) % N) for j in range(N)] + [(1+i*N+j, 1+(i+1)*N+j, 1+(i+1)*N+(j+1) % N, 1+i*N+(j+1) % N) for i in range(R-1) for j in range(N)]
    o = mesh(name, v, f, m, coll=coll); at = o.data.attributes.new('fade', 'FLOAT', 'POINT'); at.data.foreach_set('value', [1] + [1-i/R for i in range(1, R+1) for j in range(N)]); return o

def fading(n, l, power=2):
    a, p = n.new('ShaderNodeAttribute'), n.new('ShaderNodeMath'); a.attribute_name = 'fade'; p.operation = 'POWER'; p.inputs[1].default_value = power; l.new(a.outputs['Fac'], p.inputs[0]); return p.outputs[0]

def pool(name, r, color, power, coll):
    """Soft round light on the floor under a distant lamp (cheap: no real light each)."""
    o = disc(name, r, additive(name, color, power, fading), coll); o.location.z = .012; o.visible_shadow = o.visible_glossy = False; return o

def soft_disc(name, color, power, coll):
    """Upright soft patch of light facing the camera side: for steam, dust and haze."""
    o = disc(name, 1, additive(name, color, power, lambda n, l: fading(n, l, 1.8)), coll); o.data.transform(Matrix.Rotation(pi/2, 4, 'X')); o.visible_shadow = o.visible_glossy = o.visible_diffuse = False; return o

def glow_power(ctx, name, fn):
    """Animates the strength of an additive() material (beam, pool, flash)."""
    nt = MATS[name].node_tree; mu = next(n for n in nt.nodes if n.type == 'MATH' and n.outputs[0].links and n.outputs[0].links[0].to_node.type == 'EMISSION')
    animate(nt, f'nodes["{mu.name}"].inputs[1].default_value', fn, ctx.f0, ctx.f1)

def flowing(name, power, color, rest=.08):
    """Material for tubes(flow=True): lit between two points of the path, so light runs along the line. Animate with run()."""
    if name in MATS: return MATS[name]
    m = mat(name, color, .35, emit=power); n, l = m.node_tree.nodes, m.node_tree.links
    u, hd, tl, lt, gt, mu, po, ad = (n.new('ShaderNode' + x) for x in ('Attribute', 'Value', 'Value', 'Math', 'Math', 'Math', 'Math', 'Math'))
    u.attribute_name = 'u'; hd.name, tl.name, po.name = 'head', 'tail', 'power'; hd.outputs[0].default_value = 2; tl.outputs[0].default_value = -1
    lt.operation, gt.operation, mu.operation, po.operation, ad.operation = 'LESS_THAN', 'GREATER_THAN', 'MULTIPLY', 'MULTIPLY', 'ADD'; po.inputs[1].default_value = power; ad.inputs[1].default_value = rest
    l.new(u.outputs['Fac'], lt.inputs[0]); l.new(hd.outputs[0], lt.inputs[1]); l.new(u.outputs['Fac'], gt.inputs[0]); l.new(tl.outputs[0], gt.inputs[1])
    l.new(lt.outputs[0], mu.inputs[0]); l.new(gt.outputs[0], mu.inputs[1]); l.new(mu.outputs[0], po.inputs[0]); l.new(po.outputs[0], ad.inputs[0])
    l.new(ad.outputs[0], next(x for x in n if x.type == 'BSDF_PRINCIPLED').inputs['Emission Strength']); return m

def run(ctx, m, head, tail=None):
    """Moves the lit part of a flowing() material: head(t) and tail(t) go from 0 to 1 along the path."""
    animate(m.node_tree, 'nodes["head"].outputs[0].default_value', head, ctx.f0, ctx.f1)
    if tail: animate(m.node_tree, 'nodes["tail"].outputs[0].default_value', tail, ctx.f0, ctx.f1)

def ignite(t, at, fade=5):
    """A lamp switching on: instant, a little too bright, then settled."""
    return 0. if t < at else clamp((t-at)/.07) * (1 + .7*math.exp(-(t-at)*fade))

def spot(ctx, loc, shell, at=None, E=34, H=3.9, name='lamp', haze=.10, cord=6):
    """A pendant lamp with its beam and its real light over a floor point; `at` = when it switches on (None: always on)."""
    x, y = loc; place(pendant(name, shell, cord=cord), (x, y, H)); b = beam(H, .47, 1.6, haze, 'beam-' + name); b.location = (x, y, 0)
    a = area((x, y, H-.02), (x, y, 0), .55, E, '#FFCF98', spread=1.15)
    if at is None: return
    on = lambda t: ignite(t, at); mu = next(n for n in MATS['beam-' + name].node_tree.nodes if n.type == 'MATH' and n.outputs[0].links and n.outputs[0].links[0].to_node.type == 'EMISSION')
    animate(a.data, 'energy', lambda t: E*on(t), ctx.f0, ctx.f1); animate(MATS['beam-' + name].node_tree, f'nodes["{mu.name}"].inputs[1].default_value', lambda t: haze*on(t), ctx.f0, ctx.f1)
    animate_glow(MATS['bulb-' + name], lambda t: .1 + 9*on(t), ctx.f0, ctx.f1); animate_glow(MATS['gilt-' + name], lambda t: .01 + .9*on(t), ctx.f0, ctx.f1)

def halo(R, m, size=.74):
    """Thin glowing rings on the floor round places given as lists of (radius, angle)."""
    rings_ = [[Vector((r*cos(a) + size*cos(q), r*sin(a) + size*sin(q), .03)) for q in (2*pi*i/36 for i in range(37))] for ring in R for r, a in ring]
    return tubes('halo', rings_, .016, m, k=6)
def card(C, r, z0, z1, half, color='#A9E2FF', power=1.0):
    """Studio 'back card': a soft light behind clear liquid that only refracted rays can see, so water glows instead of going dark."""
    m = MATS.get('card')
    if not m:
        m = bpy.data.materials.new('card'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear()
        o, mx, e, t, uv, w = (n.new('ShaderNode' + x) for x in ('OutputMaterial', 'MixShader', 'Emission', 'BsdfTransparent', 'Attribute', 'Math'))
        uv.attribute_name = 'fade'; w.operation = 'MULTIPLY'; w.inputs[1].default_value = .62
        e.inputs[0].default_value = rgb(color); e.inputs[1].default_value = power
        l.new(uv.outputs['Fac'], w.inputs[0]); l.new(w.outputs[0], mx.inputs[0]); l.new(t.outputs[0], mx.inputs[1]); l.new(e.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0])
        MATS['card'] = m
    v, f, fa, N = [], [], [], 24
    for i in range(N+1):
        u = i/N*2-1; a = pi/2 + u*half
        for z, g in ((z0, 1), ((z0+z1)/2, .85), (z1, .6)): v.append((r*cos(a), r*sin(a), z)); fa.append(g*(1-u**4))
    for i in range(N):
        for j in range(2): q = i*3+j; f.append((q, q+3, q+4, q+1))
    o = mesh('card', v, f, m, coll=C); at = o.data.attributes.new('fade', 'FLOAT', 'POINT'); at.data.foreach_set('value', fa)
    o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_shadow = False
    return o

# ---------- shapes ----------
def tubes(name, paths, r, m, coll=None, k=10, flow=False):
    """Round tubes along point lists, joined in one mesh. r: radius, or a function of 0..1 along the path."""
    v, f, U = [], [], []
    for P in paths:
        P = [Vector(p) for p in P]; n0 = len(v)
        for i, p in enumerate(P):
            t = (P[min(i+1, len(P)-1)] - P[max(i-1, 0)]).normalized(); a = t.cross(Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((0, 1, 0))).normalized(); b = t.cross(a)
            q = r(i/(len(P)-1)) if callable(r) else r
            v += [p + (a*cos(2*pi*j/k) + b*sin(2*pi*j/k))*q for j in range(k)]; U += [i/(len(P)-1)]*k
        for i in range(len(P)-1):
            for j in range(k): A, B = n0+i*k+j, n0+i*k+(j+1) % k; f.append((A, B, B+k, A+k))
        f += [tuple(n0+j for j in reversed(range(k))), tuple(n0+(len(P)-1)*k+j for j in range(k))]
    o = mesh(name, v, f, m, coll=coll); o.data.set_sharp_from_angle(angle=1.0)
    if flow: o.data.attributes.new('u', 'FLOAT', 'POINT').data.foreach_set('value', U)
    return o

def curve(P, n=14):
    """Smooth path through the points (Catmull-Rom)."""
    P = [Vector(p) for p in P]; Q = [2*P[0]-P[1]] + P + [2*P[-1]-P[-2]]; out = []
    for i in range(1, len(Q)-2):
        a, b, c, d = Q[i-1:i+3]
        out += [.5*(2*b + (c-a)*t + (2*a-5*b+4*c-d)*t*t + (3*b-a-3*c+d)*t**3) for t in (j/n for j in range(n))]
    return out + [P[-1]]

def rail(z, h, th, w, y, lean, m, coll):
    """A bent back rail: deepest in the middle, softly rounded at every edge."""
    U, K, v, f = 40, 24, [], []
    for i in range(U+1):
        u = sin(pi/2*(i/U*2-1)); e = max(.02, (1-abs(u)**7))**(1/7)
        for j in range(K):
            a = 2*pi*j/K; p = math.copysign(abs(cos(a))**.5, cos(a))*th/2*e; q = math.copysign(abs(sin(a))**.5, sin(a))*h/2*e
            v.append((u*w/2, y - .13*u*u + p + lean*q, z + q))
    for i in range(U):
        for j in range(K): A, B = i*K+j, i*K+(j+1) % K; f.append((A, A+K, B+K, B))
    f += [tuple(range(K)), tuple(U*K+j for j in reversed(range(K)))]
    return mesh('rail', v, f, m, coll=coll)
def ball(r, m, loc):
    """Smooth ball for props, never as a hero."""
    o = scatter_mesh('ball', [Matrix.Scale(r, 4)], m, sub=5); o.location = loc; return o

# ---------- sets ----------
def hall(back, wall, floor, skirt, pillar, accent, glow=1.):
    """Dark hall: polished floor, a tall fluted wall washed with light from below, slim pillars at the sides."""
    m = mat('floor', floor, .24, coat=.25, bump=.05, bscale=3, rvar=.08); mesh('floor', [(-60, -40, 0), (60, -40, 0), (60, 60, 0), (-60, 60, 0)], [(0, 1, 2, 3)], m)
    w = mat('flute', wall, .7); v, f, n = [], [], 900
    for i in range(n+1): x = -14 + 28*i/n; y = back - .16*abs(sin(x*pi/.62)); v += [(x, y, 0), (x, y, 14)]
    for i in range(n): f.append((2*i, 2*i+2, 2*i+3, 2*i+1))
    mesh('wall', v, f, w); box('skirt', (28, .3, .34), .05, mat('skirt', skirt, .35, coat=.5)).location = (0, back-.25, .17)
    for x in (-5.2, 5.2): box('pillar', (.9, .9, 14), .10, mat('pillar', pillar, .4, coat=.4)).location = (x, back-1.6, 7)
    area((0, back-1.3, .3), (0, back, 5), 9, 150*glow, accent, .3)

def portal(y, hw, top, th, m, n=5, bev=.09):
    """A thick wall with a tall rounded opening (superellipse). Several in a row make a deep set."""
    N, cz, hh = 160, (top - 1) / 2, (top + 1) / 2
    C = [Vector((math.copysign(abs(cos(a))**(2/n), cos(a))*hw, cz + math.copysign(abs(sin(a))**(2/n), sin(a))*hh)) for a in (2*pi*i/N for i in range(N))]
    sec = fillet([(9, 0), (0, 0, bev), (0, th, bev), (9, th)], 6); v, f, K = [], [], 0
    for i in range(N):
        t = (C[(i+1) % N] - C[i-1]).normalized(); nr = Vector((t.y, -t.x))
        for d in sec: v.append((C[i].x + nr.x*d.x, y + d.y, C[i].y + nr.y*d.x))
    K = len(sec)
    for i in range(N):
        for j in range(K-1): a, b = i*K+j, (i+1) % N*K+j; f.append((a, a+1, b+1, b))
    o = mesh('portal', v, f, m); o.data.set_sharp_from_angle(angle=.8); return o

def plinth(color, x=0, y=0, r=1.0, h=.80):
    """Round stage with a brass line under its edge; its top is at z = h."""
    lathe('plinth', [(0, 0), (r+.06, 0, .02), (r+.06, .07, .02), (r, .09, .02), (r, h-.10, .02), (r+.05, h-.07, .02), (r+.05, h, .03), (0, h)], mat('plinth' + color, color, .35, coat=.5), 160).location = (x, y, 0)
    lathe('trim', [(r+.052, h-.052), (r+.062, h-.045, .004), (r+.062, h-.028, .004), (r+.052, h-.02)], brass(), 160).location = (x, y, 0)

def fluted(y, color, pitch=.26, depth=.10, half=4.5, z0=-.2, z1=6):
    """Wall of narrow half-round ribs that catch light from the side."""
    v, f, N = [], [], 1600
    for i in range(N+1): x = -half + 2*half*i/N; d = y - depth*abs(sin(x*pi/pitch))**.6; v += [(x, d, z0), (x, d, z1)]
    for i in range(N): f.append((2*i, 2*i+1, 2*i+3, 2*i+2))
    return mesh('wall', v, f, mat('fluted' + color, color, .42, coat=.25, bump=.05, bscale=60))

def round_window(x, y, z, r, top, bottom, power=1., frame=None):
    """Back-lit round window in a deep frame: a warm practical light behind the subject."""
    o = lathe('window', [(0, 0), (r, 0)], glow_gradient('sun', bottom, top, z-.67*r, z+1.03*r, power, lamp=True), 200); o.rotation_euler = (pi/2, 0, 0); o.location = (x, y, z)
    o = lathe('frame', [(r, -.04), (r, .13, .02), (r+.07, .16, .03), (r+.14, .13, .03), (r+.14, -.04)], frame or brass(), 200, seg=8); o.rotation_euler = (pi/2, 0, 0); o.location = (x, y+.04, z)

def shelves(y, rows, case, fill, width=8, z0=.35, step=1.12, depth=1., glow='#FFC07A', power=16):
    """Lit wall shelves. fill(row, z) puts the things on each board (z = its top); case = material of the boards."""
    for r in range(rows): z = z0 + r*step; box('shelf', (width, depth, .09), .02, case).location = (0, y, z); area((0, y-.35, z+step*.89), (0, y+.1, z), width*.575, power, glow, .12); fill(r, z+.045)

# ---------- props ----------
def pendant(name, shell, power=9, cord=6, inside='#FFC777', glow='#FFD08A'):
    """Pendant lamp: enamel shell, warm metal inside, one bulb. The rim is at z = 0. A collection: use place()."""
    C = bpy.data.collections.new(name)
    lathe('shade', [(.50, 0), (.515, .012, .006), (.47, .17, .10), (.27, .34, .12), (.09, .42, .03), (.075, .56, .02), (0, .57)], mat('enamel' + shell, shell, .3, coat=.8), 96, coll=C)
    lathe('inner', [(.498, .003), (.455, .165, .10), (.26, .325, .10), (0, .37)], mat('gilt-' + name, inside, .35, .6, emit=min(.9, power/8)), 96, coll=C)
    lathe('collar', [(.079, .43), (.092, .436, .004), (.092, .462, .004), (.079, .468)], brass(), 64, coll=C)
    scatter_mesh('bulb', [Matrix.Translation((0, 0, .10)) @ Matrix.Scale(.12, 4)], mat('bulb-' + name, glow, .4, emit=power), C, 3)
    tubes('cord', [[(0, 0, .56), (0, 0, cord)]], .012, mat('cord', '#0B1420', .6), C, 8)
    return C

def globe(key='', color='#FFC873'):
    """Small opal glass lamp on a cord: it shines from every side. A collection."""
    C = bpy.data.collections.new('globe' + key); scatter_mesh('opal', [Matrix.Scale(.15, 4)], mat('opal' + key, color, .4, emit=5), C, 3)
    lathe('cap', [(.075, .125), (.08, .14, .004), (.05, .20, .01), (0, .21)], brass(), 32, coll=C); tubes('cord', [[(0, 0, .2), (0, 0, 10)]], .008, mat('cord', '#0B1420', .6), C, 6); return C

def book(size, color, loc, rz=0, up=False, coll=None):
    """Lying book (or standing when up): two boards, a rounded spine with ribs, a block of pages."""
    W, D, H = size; R = bpy.data.objects.new('book', None); (coll or bpy.context.scene.collection).objects.link(R)
    c = mat('cover'+color, color, .42, bump=.12, bscale=120, sheen=.1); pg = mat('pages', '#F3E6CC', .7, bump=.5, bscale=16, stretch=(.2, .2, 9))
    P = [box('cv', (W, D, .035), .010, c, coll), box('cv', (W, D, .035), .010, c, coll), box('pg', (W-.05, D-.07, H-.06), .006, pg, coll, 2), box('sp', (W, .05, H), .022, c, coll, 4)]
    P[0].location.z = H-.0175; P[1].location.z = .0175; P[2].location = (0, .01, H/2); P[3].location = (0, -D/2+.01, H/2)
    for x in (-.36, .36): o = box('rib', (.035, .058, H*.99), .012, brass(), coll); o.location = (x*W, -D/2+.008, H/2); P.append(o)
    for o in P: o.parent = R
    R.location = loc; R.rotation_euler = (0, pi/2 if up else 0, rz); return R

def leaf(m, L, W, bend, seed=0):
    """One bent leaf with a fold and ripples, growing along +y."""
    v, f, n, k = [], [], 24, 8
    for i in range(n+1):
        t = i/n; w = W * sin(pi*t**.8)**.9 + .002; a = bend*t
        c = Vector((0, L*sin(a)/max(bend,.01), -L*(1-cos(a))/max(bend,.01)))
        for j in range(k+1):
            u = j/k*2-1; v.append(c + Vector((u*w, 0, abs(u)**1.5*w*.35 + .012*sin(t*40)*abs(u)*w*4)))
    for i in range(n):
        for j in range(k): p = i*(k+1)+j; f.append((p, p+1, p+k+2, p+k+1))
    o = mesh('leaf', v, f, m); s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .008; return o

def tumbler(loc, r=.36, h=.95, level=.66, seed=3):
    """Cut glass with water and ice cubes."""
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
    """Water drops lying on a surface at height z; avoid = [(x, y, radius)]."""
    rnd = random.Random(seed); it = []
    while len(it) < n:
        x, y = rnd.uniform(*xr), rnd.uniform(*yr); s = min(smax, .008*rnd.paretovariate(1.1))
        if any((x-a)**2+(y-b)**2 < c*c for a, b, c in avoid): continue
        it.append(Matrix.Translation((x, y, z)) @ Matrix.Diagonal((s*rnd.uniform(.8,1.3), s*rnd.uniform(.8,1.3), s*.42, 1)))
    scatter_mesh('puddle', it, water(), None, 2)

def screen_lines(m2, w, h, rows, seed, coll):
    """Rows of glowing dashes for a small screen (yields objects to place); m2 = list of materials."""
    rnd = random.Random(seed)
    for i in range(rows):
        x = -w/2 + (.12 if i % 3 else 0)*w; z = h/2 - h*(i+.5)/rows
        for q in range(rnd.choice((1, 2, 2))):
            L = rnd.uniform(.16, .36)*w; o = box('ln', (L, .01, h/rows*.36), .004, m2[(i+q) % len(m2)], coll, 1); o.location = (x+L/2, 0, z); x += L + .05*w; yield o

# ---------- logo ----------
def logo(cam, file, width, dist, up, power=1.9):
    """A logo file the user supplied, untouched, on a plane parallel to the picture so its shape is exact.
    Without the file the name stands there as plain text; the logo is never redrawn."""
    if not os.path.exists(file): return None
    im = bpy.data.images.load(file); w, h = im.size; hh = width*h/w/2
    m = bpy.data.materials.new('logo'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear()
    o, mx, t, e, tx = (n.new('ShaderNode' + x) for x in ('OutputMaterial', 'MixShader', 'BsdfTransparent', 'Emission', 'TexImage'))
    tx.image = im; tx.interpolation = 'Cubic'; tx.extension = 'CLIP'; e.inputs[1].default_value = power
    l.new(tx.outputs['Color'], e.inputs[0]); l.new(tx.outputs['Alpha'], mx.inputs[0]); l.new(t.outputs[0], mx.inputs[1]); l.new(e.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0]); m.cycles.emission_sampling = 'NONE'
    q = mesh('logo', [(-width/2, -hh, 0), (width/2, -hh, 0), (width/2, hh, 0), (-width/2, hh, 0)], [(0, 1, 2, 3)], m)
    uv = q.data.uv_layers.new(name='uv'); uv.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])
    q.parent = cam; q.location = (0, up, -dist); q.visible_shadow = q.visible_glossy = q.visible_diffuse = False; return q

def logo_shot(ctx, cam, file, W, D, up, at):
    """The user's logo (or, without the file, the name as text), fading in with light at `at`."""
    q = logo(cam, file, W, D, up)
    if q:
        animate(q, 'scale', lambda t: [lerp(.965, 1, smooth(prog(t, at-.2, ctx.t1)))]*3, ctx.f0, ctx.f1)  # even in both directions: the shape stays exact
        n = next(x for x in q.data.materials[0].node_tree.nodes if x.type == 'EMISSION'); mx = next(x for x in q.data.materials[0].node_tree.nodes if x.type == 'MIX_SHADER')
        nt = q.data.materials[0].node_tree; tx = next(x for x in nt.nodes if x.type == 'TEX_IMAGE'); mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.name = 'fade'
        nt.links.new(tx.outputs['Alpha'], mu.inputs[0]); nt.links.new(mu.outputs[0], mx.inputs[0]); animate(nt, 'nodes["fade"].inputs[1].default_value', lambda t: smooth(prog(t, at-.2, at+.25)), ctx.f0, ctx.f1)
        animate(nt, f'nodes["{n.name}"].inputs[1].default_value', lambda t: 1.9 + 1.6*math.exp(-max(0, t-at)*3.5), ctx.f0, ctx.f1); return ('logo', [q], at+.3)
    T = text3d(ctx.title, mat('name', '#FFFFFF', .3, emit=1.2), W, .03, .008, per='all'); T[0].parent = cam; T[0].rotation_euler = (-pi/2, 0, 0)
    animate(T[0], 'location', lambda t: (0, up, -D if t > at else 5), ctx.f0, ctx.f1); return ('title', T, at+.1)

# ---------- fire ----------
def flame(ctx, loc, w=.10, h=.34, power=1., at=None, seed=1, coll=None):
    """One living flame, three layers from deep orange to a pale core. w, h: its size. at: when it is lit. A candle: w .05, h .2; an oven: several with w .3, h 1."""
    rnd = random.Random(seed); on = lambda t: 1. if at is None else smooth(prog(t, at, at+.25))
    for i, (c, k, p) in enumerate((('#FF5A12', 1, .55), ('#FFA02E', .66, .9), ('#FFF0C0', .34, 1.6))):
        name = f'flame{i}'; o = disc(name, 1, additive(name + str(power), c, p*power, lambda n, l: fading(n, l, 1.1)))
        for v in o.data.vertices: x, z = v.co.x, v.co.y; v.co = (x*(1 - .5*(z+1))**.75*1.5 if z > -1 else 0, -.02*i, z+1)  # a drop: round below, drawn out to a tip
        o.visible_shadow = o.visible_glossy = o.visible_diffuse = False; o.location = Vector(loc) + Vector((0, 0, .04*h*i)); a, b = rnd.uniform(0, 6), rnd.uniform(8, 11)
        animate(o, 'scale', lambda t, k=k, a=a, b=b: (max(1e-4, w*k*on(t)*(1 + .10*sin(b*1.7*t+a))), 1, max(1e-4, h*.5*k*on(t)*(1 + .14*sin(b*t+a) + .08*sin(b*2.3*t)))), ctx.f0, ctx.f1)
        animate(o, 'rotation_euler', lambda t, a=a, b=b: (0, .10*sin(b*.6*t+a) + .05*sin(b*1.9*t), 0), ctx.f0, ctx.f1)

def coals(ctx, loc, r=.6, n=60, power=1.5, seed=3):
    """A bed of dark coals that glow only in their cracks and breathe slowly."""
    name = f'coals{r:.2f}'; m = MATS.get(name)
    if not m:
        m = mat(name, '#17100E', .85, bump=1, bscale=5/r); n_, l = m.node_tree.nodes, m.node_tree.links; b = next(x for x in n_ if x.type == 'BSDF_PRINCIPLED')
        g, no, rp, mu = (n_.new('ShaderNode' + x) for x in ('NewGeometry', 'TexNoise', 'ValToRGB', 'Math')); no.inputs['Scale'].default_value = 5/r; no.inputs['Detail'].default_value = 4; no.inputs['Distortion'].default_value = 1.4
        e = rp.color_ramp.elements; e[0].position, e[1].position = .47, .50; e[0].color, e[1].color = (0, 0, 0, 1), (1, 1, 1, 1); e.new(.53).color = (0, 0, 0, 1); mu.operation = 'MULTIPLY'; mu.name = 'breath'; mu.inputs[1].default_value = power
        l.new(g.outputs['Position'], no.inputs['Vector']); l.new(no.outputs[0], rp.inputs[0]); l.new(rp.outputs[0], mu.inputs[0]); b.inputs['Emission Color'].default_value = rgb('#FF4A08'); l.new(mu.outputs[0], b.inputs['Emission Strength'])
        animate(m.node_tree, 'nodes["breath"].inputs[1].default_value', lambda t: power*(1 + .22*sin(2.3*t) + .10*sin(5.1*t)), ctx.f0, ctx.f1)
    rnd = random.Random(seed); I = []
    for _ in range(n):
        q, a, s = r*rnd.random()**.5, rnd.uniform(0, 2*pi), r*rnd.uniform(.07, .17); I.append(Matrix.Translation(Vector(loc) + Vector((q*cos(a), q*sin(a)*.8, r*.42*(1-q/r) + s*.5))) @ Matrix.Rotation(rnd.uniform(0, 3), 4, (rnd.random(), rnd.random(), 1)) @ Matrix.Diagonal((s, s*rnd.uniform(.6, .9), s*rnd.uniform(.5, .8), 1)))
    o = scatter_mesh('coals', I, m, sub=1)
    for v in o.data.vertices: v.co += Vector([rnd.uniform(-.018, .018)*r for _ in range(3)])  # broken pieces, not pebbles
    o.data.polygons.foreach_set('use_smooth', [False]*len(o.data.polygons)); return o
