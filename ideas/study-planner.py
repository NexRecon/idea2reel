"""Study planner (وقتي): a detailed hourglass on a study desk at dusk, for the final Cycles render. One function per scene."""
from kit import *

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

def hourglass(loc, s=1):
    C = bpy.data.collections.new('hourglass'); w = wood('walnut', '#7A3B20', '#2E120A'); br = brass()
    for z, k in ((0, 1), (2.06, -1)):  # turned end plates with a brass inlay
        lathe('plate', [(0, z), (.66, z, .03), (.70, z+.05, .03), (.70, z+.11, .03), (.62, z+.15, .02), (.60, z+.19, .02), (0, z+.19)], w, 160, coll=C, seg=8)
        lathe('inlay', [(.702, z+.065), (.712, z+.07, .004), (.712, z+.09, .004), (.702, z+.095)], br, 160, coll=C)
        o = lathe('collar', [(.18, 0), (.36, 0, .01), (.36, .045, .015), (.31, .07, .01), (.31, .08)], br, 96, coll=C); o.location = (0, 0, z+.19 if k > 0 else z); o.scale = (1, 1, k)
    for i in range(4):  # turned posts
        a = pi/4 + i*pi/2
        o = lathe('post', [(0, .17), (.055, .17, .01), (.055, .27, .02), (.03, .31, .02), (.045, .50, .05), (.026, .85, .1), (.026, 1.02, .02), (.048, 1.08, .03), (.048, 1.17, .03), (.026, 1.23, .02), (.026, 1.40, .1), (.045, 1.75, .05), (.03, 1.94, .02), (.055, 1.98, .02), (.055, 2.08, .01), (0, 2.08)], w, 48, coll=C)
        o.location = (.545*cos(a), .545*sin(a), 0)
        lathe('ring', [(.049, 1.11), (.056, 1.115, .003), (.056, 1.135, .003), (.049, 1.14)], br, 48, coll=C).location = o.location
    R = lambda z: .052 + .40*(sin(min(1, abs(z-1.125)/.86)**.72 * pi*.62)/1.0)**1.25  # two bulbs and a neck
    Z = [.24 + 1.77*i/70 for i in range(71)]
    lathe('glass', [(R(z), z) for z in Z] + [(R(z)-.022, z) for z in reversed(Z)], mat('glass', '#EAF4FF', 0, trans=1, ior=1.45), 160, coll=C)
    sand = mat('sand', '#F28A2E', .55, bump=.7, bscale=170, sss=.1, emit=.22); q = lambda z: R(z) - .03
    lathe('sandlow', [(q(.26), .26)] + [(q(z), z) for z in np.linspace(.30, .56, 8)] + [(q(.56)*.72, .64, .05), (.10, .80, .06), (0, .83)], sand, 128, coll=C)
    lathe('sandtop', [(.024, 1.13)] + [(q(z), z) for z in np.linspace(1.17, 1.56, 12)] + [(q(1.56)*.6, 1.53, .1), (0, 1.40)], sand, 128, coll=C)
    lathe('stream', [(.011, .80), (.013, 1.14)], sand, 16, coll=C)
    return place(C, loc, s=s)

def book(size, color, loc, rz=0, up=False, coll=None):
    """Lying book (or standing when up): two boards, a rounded spine with ribs, a block of pages."""
    W, D, H = size; R = bpy.data.objects.new('book', None); (coll or bpy.context.scene.collection).objects.link(R)
    c = mat('cover'+color, color, .42, bump=.12, bscale=120, sheen=.1); pg = mat('pages', '#F3E6CC', .7, bump=.5, bscale=16, stretch=(.2, .2, 9))
    P = [box('cv', (W, D, .035), .010, c, coll), box('cv', (W, D, .035), .010, c, coll), box('pg', (W-.05, D-.07, H-.06), .006, pg, coll, 2), box('sp', (W, .05, H), .022, c, coll, 4)]
    P[0].location.z = H-.0175; P[1].location.z = .0175; P[2].location = (0, .01, H/2); P[3].location = (0, -D/2+.01, H/2)
    for x in (-.36, .36): o = box('rib', (.035, .058, H*.99), .012, brass(), coll); o.location = (x*W, -D/2+.008, H/2); P.append(o)
    for o in P: o.parent = R
    R.location = loc; R.rotation_euler = (0, pi/2 if up else 0, rz); return R

def pencil(loc, rot, color, L=1.5):
    r = .045; R = bpy.data.objects.new('pencil', None); bpy.context.scene.collection.objects.link(R)
    a = lathe('body', [(0, 0), (r, 0, .004), (r, L)], mat('pencil'+color, color, .25, coat=.8), 6); a.data.shade_flat()
    P = [a, lathe('tip', [(r*.97, L), (.012, L+.17), (0, L+.17)], mat('rawwood', '#E9BE8A', .6), 24), lathe('lead', [(.013, L+.165), (0, L+.21)], mat('lead', '#20202A', .3, .4), 12),
         lathe('ferrule', [(r*1.02, -.02), (r*1.06, -.01, .004), (r*1.06, .10, .004), (r*1.02, .11)], brass(), 32), lathe('eraser', [(0, -.10), (r, -.10, .02), (r, -.01)], mat('eraser', '#E57A6E', .6), 24)]
    for o in P: o.parent = R
    R.location = loc; R.rotation_euler = rot

def reveal(ctx):
    world('#5B74D8', '#0E0A1C', .30)
    box('desk', (9, 10, .3), .05, wood('desk', '#A4592E', '#4A1F0F', .24)).location = (0, -1.4, -.15)
    # background: a lit bookcase in the evening-blue room
    room = mat('room', '#3B4FA6', .7, bump=.08, bscale=18); case = mat('case', '#26306E', .5, coat=.2)
    box('wall', (14, .3, 12), .02, room).location = (0, 6.2, 3)
    rnd = random.Random(12); cols = ['#E2452F', '#EE9B4C', '#F8F0DA', '#6E8FE8', '#2A9A8A', '#B8324A', '#F0C35A', '#43306E']
    LB = bpy.data.collections.new('shelfbooks'); bpy.context.scene.collection.children.link(LB)
    for r in range(5):
        z = .35 + r*1.12; box('shelf', (8, 1.0, .09), .02, case).location = (0, 5.3, z)
        area((0, 4.95, z+1.0), (0, 5.4, z), 4.6, 16, '#FFC07A', .12)
        x = -3
        while x < 3:
            if rnd.random() < .10: x += rnd.uniform(.15, .5); continue
            t, h = rnd.uniform(.09, .20), rnd.uniform(.62, .92); c = rnd.choice(cols)
            o = box('b', (t, .62, h), .014, mat('spine'+c, c, .45, coat=.2), LB, 2); o.location = (x+t/2, 5.2 + rnd.uniform(-.05, .05), z+.045+h/2)
            if rnd.random() < .12: o.rotation_euler = (0, .16, 0); x += .1
            band = box('bd', (t*1.01, .625, .03), .004, brass(), LB, 1); band.location = (0, 0, h*.3); band.parent = o
            x += t + .012
    # middle: books carrying the hourglass, a desk lamp, a cup of pencils
    book((1.75, 1.25, .24), '#6E8FE8', (0, 1.15, 0), .10); book((1.55, 1.12, .20), '#E2452F', (.03, 1.15, .24), -.08)
    hourglass((0, 1.12, .44), 1.0)
    br = brass(); sh = mat('shade', '#E2452F', .25, coat=.7)
    lathe('base', [(0, 0), (.36, 0, .02), (.38, .05, .03), (.30, .09, .03), (.05, .11, .02), (.04, .13)], br, 128).location = (1.38, 2.05, 0)
    lathe('stem', [(.030, .1), (.030, 2.95, .01), (0, 2.95)], br, 32).location = (1.38, 2.05, 0)
    D = bpy.data.collections.new('lamp')
    lathe('dome', [(.52, 0), (.53, .01, .006), (.50, .16, .08), (.34, .40, .14), (.09, .50, .03), (.08, .60, .02), (0, .60)], sh, 128, coll=D)
    lathe('inner', [(.51, .004), (.48, .15, .08), (.32, .38, .12), (0, .46)], mat('inner', '#FFF1D6', .5), 128, coll=D)
    scatter_mesh('bulb', [Matrix.Translation((0, 0, .20)) @ Matrix.Scale(.14, 4)], mat('bulb', '#FFD79A', .4, emit=7), D, 3)
    place(D, (1.06, 1.85, 2.62), tilt=(.10, .30))
    area((1.02, 1.80, 2.60), (.55, 1.0, 0), .5, 70, '#FFC078')
    cup = lathe('cup', [(0, 0), (.24, 0, .03), (.26, .62, .015), (.235, .62, .01), (.22, .06, .03), (0, .06)], mat('cup', '#F8F0DA', .35, coat=.6), 240, lambda a, r, z: -.012*(.5-.5*cos(a*30)) if r > .238 and .05 < z < .56 else 0); cup.location = (-1.28, 1.75, 0)
    for i, c in enumerate(('#EE9B4C', '#6E8FE8', '#E2452F', '#F0C35A', '#2A9A8A')): a = i*1.26; pencil((-1.28+.06*cos(a), 1.75+.06*sin(a), .08), (.16*sin(a+1), .16*cos(a), a), c, .95+.09*(i % 3))
    # foreground, soft: an open notebook corner and a pencil
    book((1.3, 1.0, .10), '#F0C35A', (-1.35, -3.6, 0), .45); pencil((.45, -3.1, .046), (pi/2, .3, .95), '#6E8FE8', 1.2)
    # the name, joined and right to left, with the line under it
    words = [w['text'].strip('.,،؟!') for w in ctx.words]; rest = ' '.join(w for w in words if w != ctx.title)
    T = text3d(ctx.title, mat('letters', '#FBF3E2', .15, coat=1), 2.35, .20, .045, per='all'); lo = min(v.co.z for v in T[0].data.vertices); T[0].location = (0, -.15, .02 - lo)
    objs = [('title', T, ctx.t0)]
    if rest:
        S = text3d(rest, mat('line', '#F2913C', .2, coat=1), 1.9, .08, .016, per='all'); lo = min(v.co.z for v in S[0].data.vertices); S[0].location = (0, -1.6, .02 - lo); objs.append(('line', S, ctx.t0))
    area((-3.8, -5.0, 4.4), (0, 0, .8), 1.8, 230, '#FFF3E4', 2.8, spread=1.7); area((3.6, -1.4, 3.2), (0, .3, 1), .5, 120, '#9DB4FF', 3.4)
    area((-2.6, 3.2, 3.8), (0, .8, 1.4), .6, 110, '#8FA8FF', 2.6)
    cam = camera((0, -9.8, 2.5), (0, .2, 1.38), 60)
    animate_camera(cam, lambda t: ((lerp(-.5, .3, prog(t, ctx.t0, ctx.t1)), lerp(-10.0, -9.6, prog(t, ctx.t0, ctx.t1)), 2.45), (0, .2, 1.22), 0, (0, -.75, .6), .85), ctx.f0, ctx.f1)
    return {'events': [], 'texts': objs}
