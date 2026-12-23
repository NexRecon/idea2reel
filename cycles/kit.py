"""Shared Blender Cycles kit for final renders: fast settings, materials, modelling, 3D text and baked animation."""
import bpy, json, math, os, random, subprocess
import numpy as np
from mathutils import Vector, Matrix
from math import pi, sin, cos

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAL = {}  # palette names -> hex, set per idea

def rgb(h):
    if not isinstance(h, str): return tuple(h) + (1,) if len(h) == 3 else tuple(h)
    h = PAL.get(h, h).lstrip('#')
    c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)

# ---------- render setup ----------
def reset(samples=32, scale=100):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    p = bpy.context.preferences.addons['cycles'].preferences
    kind = None
    for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL') if not os.environ.get('REEL_SOFTWARE') else ():
        try: p.compute_device_type = t
        except TypeError: continue
        p.refresh_devices()
        if any(d.type == t for d in p.devices): kind = t; break
    for d in p.devices: d.use = d.type == kind
    s.render.engine = 'CYCLES'
    c = s.cycles
    c.device = 'GPU' if kind else 'CPU'; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .02
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_use_gpu = bool(kind); c.denoising_prefilter = 'ACCURATE'
    c.max_bounces = 9; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 9
    c.use_light_tree = False  # few lights per set: plain sampling is 30-40% faster here
    c.transparent_max_bounces = 8; c.caustics_refractive = False; c.caustics_reflective = False
    c.sample_clamp_indirect = 4; c.sample_clamp_direct = 12; c.blur_glossy = .5
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1080, 1920, scale
    s.render.use_persistent_data = True
    s.render.use_motion_blur = True; s.render.motion_blur_shutter = .5
    s.render.fps = 30; s.render.image_settings.compression = 15
    s.view_settings.view_transform = 'Khronos PBR Neutral'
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
        rvar=0, aniso=0, vary=None, sheen=0, stretch=None, lamp=False):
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
    m.cycles.emission_sampling = 'AUTO' if lamp else 'NONE'  # small glows are only seen, not sampled as lights
    MATS[name] = m
    return m

def steel(): return mat('steel', '#C9CDD4', .2, 1, aniso=.6, rvar=.07, bscale=30, stretch=(1, 1, 14))
def thin():
    """Distant glass: a tinted see-through shell with a fresnel shine, no refraction."""
    if 'thin' in MATS: return MATS['thin']
    m = bpy.data.materials.new('thin'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear()
    o, mx, t, g, w = (n.new('ShaderNode' + x) for x in ('OutputMaterial', 'MixShader', 'BsdfTransparent', 'BsdfGlossy', 'LayerWeight'))
    t.inputs[0].default_value = rgb('#CFE8FF'); g.inputs['Roughness'].default_value = .04; w.inputs[0].default_value = .35
    l.new(w.outputs['Fresnel'], mx.inputs[0]); l.new(t.outputs[0], mx.inputs[1]); l.new(g.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0])
    MATS['thin'] = m; return m

def far_water(): return mat('farwater', '#4AA6F0', .05, coat=1, emit=.28)

def wood(name, a, b, rough=.32):
    """Oiled wood: long grain with darker rings."""
    if name in MATS: return MATS[name]
    m = mat(name, a, rough, coat=.35, bump=.12, bscale=9, rvar=.08, stretch=(.35, 5, 5)); n, l = m.node_tree.nodes, m.node_tree.links
    tc, mp, no, r = (n.new('ShaderNode' + x) for x in ('TexCoord', 'Mapping', 'TexNoise', 'ValToRGB'))
    mp.inputs['Scale'].default_value = (.5, 7, 7); no.inputs['Scale'].default_value = 2.2; no.inputs['Detail'].default_value = 8; no.inputs['Distortion'].default_value = .6
    e = r.color_ramp.elements; e[0].position, e[1].position = .36, .66; e[0].color, e[1].color = rgb(b), rgb(a)
    l.new(tc.outputs['Object'], mp.inputs[0]); l.new(mp.outputs[0], no.inputs['Vector']); l.new(no.outputs[0], r.inputs[0])
    l.new(r.outputs[0], next(x for x in n if x.type == 'BSDF_PRINCIPLED').inputs['Base Color']); return m

def brass(): return mat('brass', '#E3A552', .2, 1, rvar=.08, bscale=20)

def water(): return mat('water', '#BFE9FF', 0, trans=1, ior=1.33)
def clear(): return mat('clear', '#F4FCFF', 0, trans=1, ior=1.48)

def glow_gradient(name, top, bottom, z0, z1, power, lamp=False):
    m = mat(name, top, .5, emit=power, lamp=lamp); n, l = m.node_tree.nodes, m.node_tree.links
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
    top = bpy.context.scene.collection; loose = o.name not in bpy.context.scene.objects
    if loose: top.objects.link(o)  # Blender evaluates only objects in the scene: without this the bevel is silently skipped
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
    if loose: top.objects.unlink(o)
    assert len(me.polygons) > 6, 'bevel was not applied'
    me.shade_smooth(); me.set_sharp_from_angle(angle=1.0)

def scatter_mesh(name, items, m, coll=None, sub=2):
    """Many small spheres joined in one mesh. items: (4x4 matrix)."""
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    bv = np.array([v.co for v in bm.verts]); bf = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free()
    V = np.concatenate([bv @ np.array(M.to_3x3()).T + np.array(M.translation) for M in items])
    F = np.concatenate([bf + i*len(bv) for i in range(len(items))])
    return mesh(name, V, F.tolist(), m, coll=coll)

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

def place(coll, loc=(0,0,0), rz=0, s=1, tilt=(0,0)):
    e = bpy.data.objects.new('i', None); e.instance_type = 'COLLECTION'; e.instance_collection = coll
    e.location = loc; e.rotation_euler = (tilt[0], tilt[1], rz); e.scale = (s, s, s)
    bpy.context.scene.collection.objects.link(e); return e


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

# ---------- 3D text: HarfBuzz outlines (joined Arabic, right-to-left), merged and extruded ----------
def shaped(s, font=None):
    js = "const [,s,f]=process.argv;require('./src/text').shape(s,f?{font:f}:{}).then(r=>console.log(JSON.stringify(r)))"
    return json.loads(subprocess.run(['node', '-e', js, s, font or ''], cwd=ROOT, capture_output=True, text=True, check=True).stdout)

def merge(rings):
    """Overlapping strokes and joined letters -> one clean shape, by the font's own fill rule (non-zero winding), piece by piece."""
    from shapely import unary_union, polygonize, LineString
    def winding(c):
        w = 0
        for r in rings:
            for a, b in zip(r, r[1:] + r[:1]):
                if (a.y > c.y) != (b.y > c.y) and c.x < (b.x-a.x)*(c.y-a.y)/(b.y-a.y)+a.x: w += 1 if b.y > a.y else -1
        return w
    faces = polygonize([unary_union([LineString(r + r[:1]) for r in rings])]).geoms
    g = unary_union([f for f in faces if winding(f.representative_point())])
    return g.buffer(1.5).buffer(-1.5, join_style='mitre').simplify(1)  # closes hairline gaps between joined letters

def solid(shape, depth, bevel, seg=6):
    """Watertight extrusion of a shapely shape in the xy plane. The rounded edge is a stack of true inset
    outlines, so it stays clean on sharp corners and thin strokes where Blender's own bevels spike or lose faces."""
    from mathutils.geometry import delaunay_2d_cdt
    def loops(g): return [list(c.coords)[:-1] for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > 1e-7 for c in (q.exterior, *q.interiors)]
    P, H, E = [], [], []
    for i in range(seg + 1 if bevel else 1):
        a = pi/2*i/seg; g = shape.buffer(-bevel*(1-cos(a)), join_style='mitre', mitre_limit=3).simplify(1e-5) if i else shape
        for r in loops(g): n = len(P); P += [Vector(q) for q in r]; H += [depth + bevel*sin(a)]*len(r); E += [(n+q, n+(q+1) % len(r)) for q in range(len(r))]
        if not i: rim = list(E)
    V, _, F, src, *_ = delaunay_2d_cdt(P, E, [], 0, 1e-7)
    from shapely import prepare, contains_xy
    prepare(shape); at = {o: q for q, s in enumerate(src) for o in s}
    wall = {frozenset((at[a], at[b])) for a, b in rim}; near = {}; seen = set(); keep = []
    for q, f in enumerate(F):
        for a, b in zip(f, f[1:] + f[:1]): near.setdefault(frozenset((a, b)), []).append(q)
    size = lambda q: abs((V[F[q][1]]-V[F[q][0]]).cross(V[F[q][2]]-V[F[q][0]]))
    for q0 in range(len(F)):  # regions bounded by the outline are inside or outside as a whole; ask their largest triangle
        if q0 in seen: continue
        seen.add(q0); reg = [q0]
        for q in reg:
            for a, b in zip(F[q], F[q][1:] + F[q][:1]):
                if frozenset((a, b)) not in wall:
                    for o in near[frozenset((a, b))]:
                        if o not in seen: seen.add(o); reg.append(o)
        c = sum((V[x] for x in F[max(reg, key=size)]), Vector((0, 0)))/3
        if contains_xy(shape, c.x, c.y): keep += reg
    F = [F[q] for q in keep]
    z = [H[s[0]] if s else depth for s in src]; n = len(V)
    v = [(*q, h) for q, h in zip(V, z)] + [(*q, -h) for q, h in zip(V, z)]
    f = [tuple(q) for q in F] + [tuple(n+x for x in reversed(q)) for q in F]
    ccw = {(q[i], q[(i+1) % len(q)]) for q in F for i in range(len(q))}
    for a, b in rim:
        a, b = at[a], at[b]
        if a == b: continue
        if (a, b) not in ccw: a, b = b, a
        f.append((b, a, n+a, n+b))
    count = {}
    for q in f:
        for i in range(len(q)): e = tuple(sorted((q[i], q[(i+1) % len(q)]))); count[e] = count.get(e, 0) + 1
    if any(c != 2 for c in count.values()): raise RuntimeError('3D text has open edges')  # a letter with a missing face must never render
    me = bpy.data.meshes.new('solid'); me.from_pydata(v, [], f); me.update(); return me

def text3d(s, m, width, depth=.2, bevel=.04, per='letter', font=None, res=8):
    """Bevelled solid text scaled to `width`, centred on x, baseline at 0, standing in the xz plane facing -y.
    per: 'letter' | 'word' | 'all'. Arabic is never split below a word. Returns objects in reading order."""
    from shapely import affinity
    r = shaped(s, font); k = width / r['width']
    if r['rtl'] and per == 'letter': per = 'word'
    groups = {}
    for i, g in enumerate(r['glyphs']): groups.setdefault(i if per == 'letter' else g['word'] if per == 'word' else 0, []).append(g)
    out = []
    for key in sorted(groups):
        rings = []
        for g in groups[key]:
            cur = None
            for c, *a in g['cmds']:
                a = [Vector((a[q] + g['x'], a[q+1] + g['y'])) for q in range(0, len(a), 2)]
                if c == 'M': rings.append([a[0]])
                elif c == 'L': rings[-1].append(a[0])
                elif c == 'Q': rings[-1] += [cur*(1-t)**2 + a[0]*2*t*(1-t) + a[1]*t*t for t in (q/res for q in range(1, res+1))]
                elif c == 'C': rings[-1] += [cur*(1-t)**3 + a[0]*3*t*(1-t)**2 + a[1]*3*t*t*(1-t) + a[2]*t**3 for t in (q/res for q in range(1, res+1))]
                if a: cur = a[-1]
        shape = affinity.scale(merge(rings), k, k, origin=(0, 0))
        me = solid(shape, depth, bevel); me.name = s
        me.transform(Matrix.Rotation(pi/2, 4, 'X') @ Matrix.Translation((-width/2, 0, 0)))
        me.materials.clear(); me.materials.append(m); me.shade_smooth(); me.set_sharp_from_angle(angle=.6)
        out.append(add(me))
    return out[::-1] if per == 'letter' and r['rtl'] else out

# ---------- animation: functions of time, baked to linear keys so Cycles can blur them ----------
clamp = lambda x: max(0., min(1., x))
lerp = lambda a, b, k: a + (b - a) * k
prog = lambda t, a, b: clamp((t - a) / (b - a))
ease_in = lambda x: clamp(x) ** 3
ease_out = lambda x: 1 - (1 - clamp(x)) ** 3
smooth = lambda x: clamp(x) ** 2 * (3 - 2 * clamp(x))
def back_out(x, s=1.7): x = clamp(x) - 1; return 1 + (s + 1) * x**3 + s * x**2

def animate(idb, path, fn, f0, f1, fps=30):
    """Key idb.path = fn(t) on every frame of [f0-1, f1+1]."""
    fr = np.arange(f0 - 1, f1 + 2); Y = np.array([np.atleast_1d(np.asarray(fn(f / fps), float)) for f in fr])
    ad = idb.animation_data_create()
    if not ad.action: ad.action = bpy.data.actions.new('a')
    for i in range(Y.shape[1]):
        fc = ad.action.fcurve_ensure_for_datablock(idb, path, index=i); fc.keyframe_points.clear(); fc.keyframe_points.add(len(fr))
        co = np.empty(len(fr)*2); co[::2] = fr; co[1::2] = Y[:, i]; fc.keyframe_points.foreach_set('co', co)
        fc.keyframe_points.foreach_set('interpolation', [1]*len(fr)); fc.update()

def animate_camera(cam, fn, f0, f1):
    """fn(t) -> (location, target, roll, focus point, fstop)"""
    cam.rotation_mode = 'QUATERNION'; memo = {}; last = [None]
    def at(t):
        if t not in memo:
            L, T, roll, F, fs = fn(t); L, T, F = Vector(L), Vector(T), Vector(F)
            q = (T - L).to_track_quat('-Z', 'Y') @ Matrix.Rotation(roll, 3, 'Z').to_quaternion()
            if last[0] and last[0].dot(q) < 0: q.negate()
            last[0] = q; memo[t] = (L, q, max(.05, (F - L).dot(q @ Vector((0, 0, -1)))), fs)
        return memo[t]
    animate(cam, 'location', lambda t: at(t)[0], f0, f1); animate(cam, 'rotation_quaternion', lambda t: at(t)[1], f0, f1)
    animate(cam.data, 'dof.focus_distance', lambda t: at(t)[2], f0, f1); animate(cam.data, 'dof.aperture_fstop', lambda t: at(t)[3], f0, f1)

def animate_glow(m, fn, f0, f1):
    b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    animate(m.node_tree, f'nodes["{b.name}"].inputs["Emission Strength"].default_value', fn, f0, f1)
