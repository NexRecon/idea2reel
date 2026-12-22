"""Look-test kit: Cycles materials, lathe modelling and the detailed Aquin bottle. Units: bottle is ~2.7 high."""
import bpy, math, os, random, time
import numpy as np
from mathutils import Vector, Matrix
from math import pi, sin, cos

FONT = 'build/looktest/Inter-XBold.ttf'
PAL = dict(red='#E8402F', orange='#F09A4A', cream='#F6F1DE', blue='#2F6FE0', dark='#0C1220')

def rgb(h):
    if not isinstance(h, str): return tuple(h) + (1,) if len(h) == 3 else tuple(h)
    h = PAL.get(h, h).lstrip('#')
    c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)

# ---------- render setup ----------
def reset(samples=256, scale=100):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'OPTIX'; p.refresh_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    s.render.engine = 'CYCLES'
    c = s.cycles
    c.device = 'GPU'; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .02
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_use_gpu = True; c.denoising_prefilter = 'ACCURATE'
    c.max_bounces = 14; c.diffuse_bounces = 3; c.glossy_bounces = 5; c.transmission_bounces = 14
    c.transparent_max_bounces = 16; c.caustics_refractive = False; c.caustics_reflective = False
    c.sample_clamp_indirect = 4; c.sample_clamp_direct = 12; c.blur_glossy = .5
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1080, 1920, scale
    s.render.use_persistent_data = True
    s.view_settings.view_transform = os.environ.get('VIEW', 'Khronos PBR Neutral')
    s.view_settings.look = os.environ.get('LOOK', 'None')
    bloom(s)
    MATS.clear()
    return s

def bloom(s):
    g = bpy.data.node_groups.new('post', 'CompositorNodeTree'); s.compositing_node_group = g
    g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    a, b, o = g.nodes.new('CompositorNodeRLayers'), g.nodes.new('CompositorNodeGlare'), g.nodes.new('NodeGroupOutput')
    b.inputs['Type'].default_value = 'Bloom'; b.inputs['Threshold'].default_value = 1.2
    b.inputs['Strength'].default_value = .35; b.inputs['Size'].default_value = .55
    g.links.new(a.outputs['Image'], b.inputs['Image']); g.links.new(b.outputs['Image'], o.inputs[0])

def world(top, bottom, strength=1):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    bg = next(x for x in n if x.type == 'BACKGROUND') if any(x.type == 'BACKGROUND' for x in n) else n.new('ShaderNodeBackground')
    tc, sep, ramp = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = .35; ramp.color_ramp.elements[1].position = .9
    ramp.color_ramp.elements[0].color = rgb(bottom); ramp.color_ramp.elements[1].color = rgb(top)
    l.new(tc.outputs['Generated'], sep.inputs[0]); l.new(sep.outputs['Z'], ramp.inputs[0]); l.new(ramp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = strength

def area(loc, target, size, power, color='#ffffff', size_y=None, spread=pi):
    d = bpy.data.lights.new('a', 'AREA'); d.energy = power; d.color = rgb(color)[:3]; d.spread = spread
    d.shape = 'RECTANGLE'; d.size = size; d.size_y = size_y or size
    o = add(d); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o

def camera(loc, target, lens=50, focus=None, fstop=.1, roll=0):
    d = bpy.data.cameras.new('c'); d.lens = lens; d.sensor_fit = 'VERTICAL'; d.sensor_height = 36
    o = add(d); o.location = loc
    q = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y'); o.rotation_euler = (q.to_matrix() @ Matrix.Rotation(roll, 3, 'Z')).to_euler()
    d.dof.use_dof = True; d.dof.aperture_fstop = fstop; d.dof.aperture_blades = 0
    d.dof.focus_distance = (Vector(focus or target) - Vector(loc)).dot(q @ Vector((0, 0, -1)))
    bpy.context.scene.camera = o
    return o

def add(data, coll=None):
    o = bpy.data.objects.new(getattr(data, 'name', 'e'), data)
    (coll or bpy.context.scene.collection).objects.link(o)
    return o

# ---------- materials ----------
MATS = {}
def mat(name, color='#ffffff', rough=.4, metal=0, coat=0, trans=0, ior=1.5, emit=0, sss=0, bump=0, bscale=40,
        rvar=0, aniso=0, vary=None, sheen=0, stretch=None):
    """Principled material. bump/rvar add fine surface noise; vary = colours picked per object."""
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); I = b.inputs
    I['Base Color'].default_value = rgb(color); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal
    I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .06
    I['Transmission Weight'].default_value = trans; I['IOR'].default_value = ior
    I['Anisotropic'].default_value = aniso; I['Sheen Weight'].default_value = sheen
    if emit: I['Emission Color'].default_value = rgb(color); I['Emission Strength'].default_value = emit
    if sss: I['Subsurface Weight'].default_value = sss; I['Subsurface Radius'].default_value = (.12, .06, .04); I['Subsurface Scale'].default_value = 1
    if vary:
        oi, r = n.new('ShaderNodeObjectInfo'), n.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'
        e = r.color_ramp.elements
        while len(e) < len(vary): e.new(.5)
        for i, c in enumerate(vary): e[i].position = i / len(vary); e[i].color = rgb(c)
        l.new(oi.outputs['Random'], r.inputs[0]); l.new(r.outputs[0], I['Base Color'])
    if bump or rvar:
        tc, no = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = bscale; no.inputs['Detail'].default_value = 5
        src = tc.outputs['Object']
        if stretch:
            mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; l.new(src, mp.inputs[0]); src = mp.outputs[0]
        l.new(src, no.inputs['Vector'])
        if bump:
            bu = n.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = bump; bu.inputs['Distance'].default_value = .02
            l.new(no.outputs[0], bu.inputs['Height']); l.new(bu.outputs[0], I['Normal'])
        if rvar:
            mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .3; mr.inputs['From Max'].default_value = .7
            mr.inputs['To Min'].default_value = max(0, rough - rvar); mr.inputs['To Max'].default_value = rough + rvar
            l.new(no.outputs[0], mr.inputs[0]); l.new(mr.outputs[0], I['Roughness'])
    if trans:  # let light through to what is inside/behind (cheap stand-in for refractive caustics)
        out = next(x for x in n if x.type == 'OUTPUT_MATERIAL')
        lp, tr, mx = n.new('ShaderNodeLightPath'), n.new('ShaderNodeBsdfTransparent'), n.new('ShaderNodeMixShader')
        tr.inputs[0].default_value = tuple(.35 + .65 * c for c in rgb(color)[:3]) + (1,)
        l.new(lp.outputs['Is Shadow Ray'], mx.inputs[0]); l.new(b.outputs[0], mx.inputs[1]); l.new(tr.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], out.inputs[0])
    MATS[name] = m
    return m

def steel(): return mat('steel', '#C9CDD4', .2, 1, aniso=.6, rvar=.07, bscale=30, stretch=(1, 1, 14))
def water(): return mat('water', '#BFE9FF', 0, trans=1, ior=1.33)
def clear(): return mat('clear', '#F4FCFF', 0, trans=1, ior=1.48)

def glow_gradient(name, top, bottom, z0, z1, power):
    m = mat(name, top, .5, emit=power); n, l = m.node_tree.nodes, m.node_tree.links
    g, s, mr, r = (n.new('ShaderNode' + x) for x in ('NewGeometry', 'SeparateXYZ', 'MapRange', 'ValToRGB'))
    mr.inputs['From Min'].default_value = z0; mr.inputs['From Max'].default_value = z1
    r.color_ramp.elements[0].color = rgb(bottom); r.color_ramp.elements[1].color = rgb(top)
    l.new(g.outputs['Position'], s.inputs[0]); l.new(s.outputs['Z'], mr.inputs[0]); l.new(mr.outputs[0], r.inputs[0])
    l.new(r.outputs[0], next(x for x in n if x.type == 'BSDF_PRINCIPLED').inputs['Emission Color']); return m

# ---------- modelling ----------
def mesh(name, v, f, m=None, smooth=True, coll=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, x)) for x in v], [], f); me.update()
    if smooth: me.shade_smooth()
    if m: me.materials.append(m)
    return add(me, coll)

def fillet(pts, seg=6):
    """pts: (r, z, radius). Rounds each corner so every edge catches a highlight."""
    out = []
    for i, p in enumerate(pts):
        P = Vector(p[:2]); R = p[2] if len(p) > 2 else 0
        if not R or i in (0, len(pts) - 1): out.append(P); continue
        a, b = Vector(pts[i-1][:2]) - P, Vector(pts[i+1][:2]) - P
        d = min(R, a.length * .49, b.length * .49)
        A, B = P + a.normalized() * d, P + b.normalized() * d
        for k in range(seg + 1):
            t = k / seg; out.append(A * (1-t)**2 + P * 2*t*(1-t) + B * t*t)
    return out

def lathe(name, pts, m, n=128, mod=None, coll=None, seg=6):
    pr = fillet(pts, seg); v, f = [], []
    for p in pr:
        for k in range(n):
            a = 2*pi*k/n; r = p.x + (mod(a, p.x, p.y) if mod else 0)
            v.append((r*cos(a), r*sin(a), p.y))
    for i in range(len(pr) - 1):
        for k in range(n):
            j = (k+1) % n; f.append((i*n+k, i*n+j, (i+1)*n+j, (i+1)*n+k))
    o = mesh(name, v, f, m, coll=coll)
    o.data.set_sharp_from_angle(angle=.7)
    return o

def box(name, size, bev, m, coll=None, seg=3):
    x, y, z = [s/2 for s in size]
    o = mesh(name, [(i*x, j*y, k*z) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)],
             [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)], m, coll=coll)
    bake(o, bev, seg); return o

def bake(o, bev, seg=3):
    b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = seg; b.limit_method = 'ANGLE'
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
    me.shade_smooth(); me.set_sharp_from_angle(angle=1.0)

def text(s, m, size=1, depth=.12, bevel=.03, coll=None, res=10):
    c = bpy.data.curves.new(s, 'FONT'); c.body = s; c.font = bpy.data.fonts.load(FONT, check_existing=True)
    c.size = size; c.extrude = depth; c.bevel_depth = bevel; c.bevel_resolution = 5; c.offset = -bevel * .6; c.resolution_u = res
    c.align_x = 'CENTER'
    t = add(c, coll); dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = bpy.data.meshes.new_from_object(t.evaluated_get(dg)); bpy.data.objects.remove(t)
    me.materials.clear(); me.materials.append(m); me.shade_smooth(); me.set_sharp_from_angle(angle=.6)
    return add(me, coll)

def scatter_mesh(name, items, m, coll=None, sub=2):
    """Many small spheres joined in one mesh. items: (4x4 matrix)."""
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    bv = np.array([v.co for v in bm.verts]); bf = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free()
    V = np.concatenate([bv @ np.array(M.to_3x3()).T + np.array(M.translation) for M in items])
    F = np.concatenate([bf + i*len(bv) for i in range(len(items))])
    return mesh(name, V, F.tolist(), m, coll=coll)

# ---------- the bottle ----------
BODY = [(.0, .80, 0), (.415, .80, .03), (.43, .84, .02), (.43, 1.46, .22), (.285, 1.76, .12), (.275, 1.94, 0)]
def body_r(z):
    p = fillet(BODY, 12)
    return float(np.interp(z, [q.y for q in p], [q.x for q in p]))

def bottle(coll_name, sleeve='blue', cap='cream', accent='red', glow='#19B4FF', level=1.5, wet=0, power=9, seed=1, label=True, wet_sleeve=True):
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
    lathe('glass', BODY + [(.245,1.94,.01),(.25,1.76,.10),(.395,1.45,.20),(.395,.86,.03),(.36,.83,.02),(0,.83)], mat('glass', '#CFE8FF', 0, trans=1, ior=1.47), 160, coll=C, seg=12)
    ri = lambda z: float(np.interp(z, [.83,.87,1.40,1.52,1.70], [.36,.397,.397,.355,.27]))
    lathe('water', [(0,.832),(.34,.832,.02),(.397,.88,.02)] + [(ri(z), z) for z in np.linspace(.95, level, 10)] + [(ri(level)-.012, level-.012, .01), (0, level-.012)], water(), 160, coll=C)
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
        t = text('Aquin', pr, .17, .0006, 0, C, 8); wrap(t, 1.10)
        me = bpy.data.meshes.new('ticks'); v, f = [], []
        for i in range(17):
            z = .92 + i*.034; w = .075 if i % 4 == 0 else .04
            for j in range(6):
                a0, a1 = (.60 + w*2.2*j/6), (.60 + w*2.2*(j+1)/6); k = len(v)
                for a, zz in ((a0,z),(a1,z),(a1,z+.0055),(a0,z+.0055)):
                    r = body_r(zz)+.0015; v.append((r*sin(a), -r*cos(a), zz))
                f.append((k,k+1,k+2,k+3))
        mesh('ticks', v, f, pr, coll=C)
    card(C, .47, .84, level, 1.05)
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

def wrap(o, z0):
    for v in o.data.vertices:
        x, y, z = v.co; zz = z0 + y; r = body_r(zz) + .0015 + z; a = x / .43
        v.co = (r*sin(a), -r*cos(a), zz)
    o.data.update()

def place(coll, loc=(0,0,0), rz=0, s=1, tilt=(0,0)):
    e = bpy.data.objects.new('i', None); e.instance_type = 'COLLECTION'; e.instance_collection = coll
    e.location = loc; e.rotation_euler = (tilt[0], tilt[1], rz); e.scale = (s, s, s)
    bpy.context.scene.collection.objects.link(e); return e

def render(path):
    s = bpy.context.scene; s.render.filepath = bpy.path.abspath(path) if path.startswith('/') else __import__('os').path.abspath(path)
    t = time.time(); bpy.ops.render.render(write_still=True); d = time.time() - t
    print(f'RENDER {path} {d:.1f}s', flush=True); return d
