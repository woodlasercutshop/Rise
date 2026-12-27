# Фон приложения Rise: зимний вечер, лес, деревня, огни и дым (Blender: pip install bpy pillow numpy).
# Запуск: python winter-bg.py <размер> <сэмплы> <файл.webp|png>
import bpy, sys, math, random, os
import numpy as np
from mathutils import Vector, noise
from bpy_extras.object_utils import world_to_camera_view
from PIL import Image, ImageDraw, ImageFilter, ImageChops
SIZE, SPP, OUT = int(sys.argv[1]), int(sys.argv[2]), os.path.abspath(sys.argv[3])
random.seed(11); R = random.uniform
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; COL = sc.collection
def rgb(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]; return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]
def mat(col, rough=.8, emit=0, snow=None):
    m = bpy.data.materials.new('m'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = rgb(col); b.inputs['Roughness'].default_value = rough
    if emit: b.inputs['Emission Color'].default_value = rgb(col); b.inputs['Emission Strength'].default_value = emit
    if snow is not None:  # снег лежит на гранях, которые смотрят вверх
        g = n.new('ShaderNodeNewGeometry'); s = n.new('ShaderNodeSeparateXYZ'); no = n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 2.6; no.inputs['Detail'].default_value = 3
        a = n.new('ShaderNodeMath'); a.operation = 'ADD'; r = n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = snow; r.color_ramp.elements[1].position = min(1, snow+.07)
        r.color_ramp.elements[0].color = rgb(col); r.color_ramp.elements[1].color = rgb('#f2f6ff')
        h = n.new('ShaderNodeMath'); h.operation = 'MULTIPLY'; h.inputs[1].default_value = .5
        l.new(g.outputs['Normal'], s.inputs[0]); l.new(g.outputs['Position'], no.inputs['Vector']); l.new(s.outputs['Z'], a.inputs[0]); l.new(no.outputs['Fac'], a.inputs[1]); l.new(a.outputs[0], h.inputs[0]); l.new(h.outputs[0], r.inputs[0]); l.new(r.outputs[0], b.inputs['Base Color'])
    return m
SNOW, BARK = mat('#eef3fd', .75), mat('#4a3326')
FIR = [mat(c, .9, 0, .5) for c in ('#1d4a3a', '#22543f', '#183f38')]
WALLS = [mat(c) for c in ('#7a4a2c', '#8c5a35', '#6a3f2a', '#9a4b35', '#5c4634')]
WIN, TRIM, BRICK, PATH = mat('#ffb84d', .5, 5), mat('#f3e6d0'), mat('#8a4a3a'), mat('#cdd7ea')
def mesh(vs, fs, m, smooth=False, name='o'):
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.materials.append(m); me.update()
    if smooth: me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
    return me
def put(me, loc=(0, 0, 0), rot=0, s=(1, 1, 1), parent=None):
    o = bpy.data.objects.new('o', me); COL.objects.link(o); o.location = loc; o.rotation_euler = (0, 0, rot); o.scale = s; o.parent = parent; return o
def block(w, d, h, m, x=0, y=0, z=0, parent=None, bev=.03):
    a, b = w/2, d/2; o = put(mesh([(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0), (-a, -b, h), (a, -b, h), (a, b, h), (-a, b, h)], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m), (x, y, z), parent=parent)
    if bev: q = o.modifiers.new('b', 'BEVEL'); q.width = bev; q.segments = 2
    return o

# --- Рельеф
def road(y): return 2.2*math.sin(y*.085+.5)*(1-min(1, max(0, (y-34)/20)))
def height(x, y):
    h = 1.1*noise.noise((x*.055, y*.055, 3))+.35*noise.noise((x*.17, y*.17, 8))
    if y > 34: t = (y-34)/60; h += 13*t*t*(3-2*min(t, 1))*(.75+.55*noise.noise((x*.028, 1.7, 5)))
    h += 5.5*max(0, (abs(x)-15)/22)**1.5*min(1, max(0, (y+20)/30))  # склоны по бокам
    if y < -6: h += .035*(-6-y)**1.5*.6
    d = abs(x-road(y)); h -= .28*math.exp(-(d/.9)**2)
    return h
nx, ny = 260, 230; X = [-75+150*i/(nx-1) for i in range(nx)]; Y = [-29+130*j/(ny-1) for j in range(ny)]
put(mesh([(x, y, height(x, y)) for y in Y for x in X], [(j*nx+i, j*nx+i+1, (j+1)*nx+i+1, (j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)], SNOW, True))

# --- Ели
def fir(k, m):
    vs, fs, V = [], [], 22; rr = random.Random(k); n = 5+k % 2
    for t in range(n):
        f = t/n; r = (1-f)*.95+.12; z = .55+f*3.1; h = 1.25-.35*f; b = len(vs)
        for ring, (q, dz) in enumerate(((1, 0), (.55, .42), (.0, 1))):
            for i in range(V):
                a = 2*math.pi*i/V+t; j = (1+(.13 if i % 2 else -.13)*(ring == 0)+rr.uniform(-.05, .05)); vs.append((r*q*j*math.cos(a), r*q*j*math.sin(a), z+h*dz-(.1 if ring == 0 and i % 2 else 0)))
        fs += [(b+q*V+i, b+q*V+(i+1) % V, b+(q+1)*V+(i+1) % V, b+(q+1)*V+i) for q in range(2) for i in range(V)]; fs.append(tuple(b+i for i in reversed(range(V))))
    return mesh(vs, fs, m)
FIRS = [fir(k, FIR[k % 3]) for k in range(6)]
TR = mesh([(.1*math.cos(a*math.pi/4), .1*math.sin(a*math.pi/4), z) for z in (-.4, .8) for a in range(8)], [(i, (i+1) % 8, 8+(i+1) % 8, 8+i) for i in range(8)], BARK)
def tree(x, y, s):
    z = height(x, y)-.08; a = R(0, 6.3); put(random.choice(FIRS), (x, y, z), a, (s*R(.85, 1.1), s*R(.85, 1.1), s*R(.95, 1.25))); put(TR, (x, y, z), 0, (s, s, s))

# --- Деревня
HOUSES = [(-3.9, 7, .45, 1.05), (4.3, 9.5, -.5, 1.1), (-5.6, 15, .15, 1), (1.4+3, 17.5, .3, .95), (-1.9, 21, -.25, 1), (6.9, 22.5, -.2, 1), (-7.5, 23.5, .4, 1), (2.9, 27, .1, 1), (-3.4, 29.5, .35, .95),
          (-11.8, 12, .5, 1.05), (11.4, 14.5, -.55, 1.05), (-13.4, 20, .2, 1), (13.4, 22, -.3, 1), (9.4, 30, -.1, .95), (-10, 31, .2, .95), (17.5, 16, -.6, 1), (-18, 15.5, .6, 1)]
chim, glow = [], []
def light(p, e, r=.25, c='#ffb45a'):
    d = bpy.data.lights.new('p', 'POINT'); d.energy = e; d.color = rgb(c)[:3]; d.shadow_soft_size = r; o = bpy.data.objects.new('p', d); COL.objects.link(o); o.location = p
def house(x, y, rot, s, i):
    e = put(None, (x, y, height(x, y)-.12), rot, (s, s, s)); w, d, h = 2.5+.5*(i % 3 == 0), 2.3, 1.45; side = i % 2; m = WALLS[i % 5]
    block(w, d, h, m, parent=e); rh = 1.25
    def gable(ov, th, z0, mt, bev=0):  # двускатная крыша
        a, b = w/2+ov, d/2+ov; z1 = z0-ov*.8
        if side: vs = [(-a, -b, z1), (-a, b, z1), (-a, 0, z0+rh), (a, -b, z1), (a, b, z1), (a, 0, z0+rh)]
        else: vs = [(-a, -b, z1), (a, -b, z1), (0, -b, z0+rh), (-a, b, z1), (a, b, z1), (0, b, z0+rh)]
        vs = vs+[(p, q, r+th) for p, q, r in vs]; k = [(0, 1, 2), (3, 5, 4)]
        fs = [(0, 2, 5, 3), (2, 1, 4, 5), (6, 9, 11, 8), (8, 11, 10, 7), (0, 6, 8, 2), (2, 8, 7, 1), (3, 5, 11, 9), (5, 4, 10, 11), (0, 3, 9, 6), (1, 7, 10, 4)]
        me = mesh(vs, fs, mt); o = put(me, parent=e); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(); bpy.ops.object.mode_set(mode='OBJECT'); o.select_set(False)
        if bev: q = o.modifiers.new('b', 'BEVEL'); q.width = bev; q.segments = 4; me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
    tri = [(-w/2, 0, h), (w/2, 0, h), (0, 0, h+rh)] if not side else [(0, -d/2, h), (0, d/2, h), (0, 0, h+rh)]
    for q in (-1, 1):
        put(mesh(tri, [(0, 1, 2)], m), (0, q*(d/2-.02), 0) if not side else (q*(w/2-.02), 0, 0), parent=e)
    gable(.28, .07, h, BRICK); gable(.33, .24, h+.06, SNOW, .09)
    def window(px, pz, ww=.46, hh=.56, face='f'):
        k = put(None, parent=e)
        if face == 'f': k.location = (px, -d/2, pz)
        else: k.location = (w/2 if face == 'r' else -w/2, px, pz); k.rotation_euler = (0, 0, math.pi/2 if face == 'r' else -math.pi/2)
        block(ww+.16, .07, hh+.16, TRIM, 0, -.02, -.08, k, 0); block(ww, .04, hh, WIN, 0, -.05, 0, k, 0); block(.045, .05, hh, TRIM, 0, -.065, 0, k, 0); block(ww, .05, .045, TRIM, 0, -.065, hh*.52, k, 0); block(ww+.26, .16, .07, SNOW, 0, -.08, -.13, k, .02)
    window(-w*.28, .55); window(w*.28, .55)
    if not side: window(0, h+.22, .34, .38)
    block(.5, .06, 1.02, BARK, 0, -d/2-.02, .05, e, 0); block(.62, .4, .1, SNOW, 0, -d/2-.18, 1.12, e, .03)
    for f in 'lr': window(-.1, .55, face=f)
    c = (w*.24, .35) if side else (w*.27, .3); block(.36, .36, 1.5, BRICK, *c, h+.35, e); block(.46, .46, .14, SNOW, *c, h+1.82, e, .05)
    bpy.context.view_layer.update(); M = e.matrix_world; chim.append((M@Vector((*c, h+1.98)), i)); light(M@Vector((0, -d/2-1.0, .7)), 34); abs(x) < 13 and glow.append((M@Vector((0, -d/2, .8)), 1.5*s))
for i, q in enumerate(HOUSES): house(*q, i)
# Фонари вдоль дороги
for y, sd in ((-9, 1), (-2, -1), (4, 1), (11.5, -1), (19, 1)):
    x = road(y)+sd*1.35; z = height(x, y); block(.09, .09, 1.9, BARK, x, y, z-.1, bev=0); block(.26, .26, .32, WIN, x, y, z+1.8, bev=.04); block(.38, .38, .1, SNOW, x, y, z+2.12, bev=.04); light((x, y-.35, z+1.75), 26); glow.append((Vector((x, y, z+1.95)), .95))

n = 0
while n < 1900:  # лес на склонах
    y = R(-4, 92); x = R(-60, 60)
    if abs(x) > 8+.95*max(0, y+27): continue
    if y < 37 and abs(x) < 15+2.5*noise.noise((y*.2, 4, 1)): continue
    if 37 <= y < 41 and random.random() < .6: continue
    tree(x, y, R(.8, 1.35)); n += 1
for x, y, s in ((-7.6, 3, .8), (8.1, 5.5, .85), (-8.6, 9.5, .95), (7.7, 13.4, .9), (-2.4, 14.4, .7), (1.5, 23.8, .8), (-5.7, 26.5, .9), (6.3, 27, .9), (0, 33, .95), (-7, 34.5, 1), (4.7, 34.5, 1.05), (-9.3, 19, .85), (10, 19.4, .9), (-13.6, 8, 1), (13, 9, 1.05)): tree(x, y, s)
for x, y, s in ((-5.6, -14.5, 1.25), (-7.6, -11, 1.5), (-4.6, -9.5, .8), (-9.6, -7, 1.6), (5.9, -13.5, 1.35), (7.9, -10, 1.55), (5, -8, .75), (10, -6, 1.6), (-3.9, -17, .7), (4.4, -17.3, .8), (-12, -4, 1.5), (12.6, -3, 1.5)): tree(x, y, s)

# --- Небо и свет
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links
tc = n.new('ShaderNodeTexCoord'); sp = n.new('ShaderNodeSeparateXYZ'); cr = n.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
for i, (p, c) in enumerate(((0, '#f3a56f'), (.075, '#e48f7c'), (.16, '#a36f98'), (.29, '#4f5590'), (.48, '#263767'), (1, '#111f45'))):
    q = e[i] if i < 1 else (e.new(p) if i < 5 else e[-1]); q.position = p; q.color = rgb(c)
l.new(tc.outputs['Generated'], sp.inputs[0]); l.new(sp.outputs['Z'], cr.inputs[0]); l.new(cr.outputs[0], n['Background'].inputs[0]); n['Background'].inputs[1].default_value = 1
def sun(rot, en, c, ang):
    d = bpy.data.lights.new('s', 'SUN'); d.energy = en; d.color = rgb(c)[:3]; d.angle = ang; o = bpy.data.objects.new('s', d); COL.objects.link(o); o.rotation_euler = rot
sun((math.radians(50), 0, math.radians(-38)), .5, '#9fb8ff', .1)
sun((math.radians(-76), 0, math.radians(35)), .55, '#ff9a6a', .15)

cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); COL.objects.link(co); sc.camera = co; co.location = (0, -27.5, 8.2); co.rotation_euler = (math.radians(87), 0, 0); cam.lens = 38; cam.sensor_width = 36; cam.clip_end = 400
r = sc.render; r.engine = 'CYCLES'; r.resolution_x = r.resolution_y = SIZE; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.cycles.adaptive_threshold = .03; sc.cycles.sample_clamp_indirect = 3
sc.view_settings.view_transform = 'Standard'; r.image_settings.file_format = 'PNG'; tmp = OUT+'.3d.png'; r.filepath = tmp
bpy.ops.render.render(write_still=True)

# --- Дым, звёзды и сияние огней
im = Image.open(tmp).convert('RGB'); S = SIZE
def px(p): v = world_to_camera_view(sc, co, p); return v.x*S, (1-v.y)*S, v.z
rr = random.Random(5); st = Image.new('L', (S, S)); d = ImageDraw.Draw(st)
for _ in range(230):
    x, y, k = rr.random()*S, rr.random()**1.5*S*.27, rr.choice((.5, .6, .8, 1.15))*S/1800; d.ellipse((x-k, y-k, x+k, y+k), fill=int(rr.uniform(90, 235)*(1-y/(S*.32))))
im = ImageChops.screen(im, Image.merge('RGB', [st, st, st]))
q = S//4; g = Image.new('L', (q, q)); d = ImageDraw.Draw(g)
for p, k in glow:
    x, y, z = px(p); k = k*S*.62/z/4
    if z > 0: d.ellipse((x/4-k, y/4-k, x/4+k, y/4+k), fill=105)
g = g.filter(ImageFilter.GaussianBlur(S*.0045)).resize((S, S), Image.BICUBIC)
im = ImageChops.screen(im, Image.merge('RGB', [g.point(lambda v: v), g.point(lambda v: int(v*.62)), g.point(lambda v: int(v*.25))]))
sm = Image.new('L', (S//2, S//2))
for p, i in sorted(chim, key=lambda c: -c[0].y):
    x, y, z = px(p); u = S/z/2; x /= 2; y /= 2; one = Image.new('L', sm.size); d = ImageDraw.Draw(one); ph = i*1.7
    for t in range(150):  # клубы дыма: внизу плотные, вверху широкие
        f = t/149; a = x+u*(1.9*f**1.35+.32*math.sin(f*8+ph)*f+rr.uniform(-.13, .13)*(f+.15)); b = y-u*4.6*f; k = u*(.13+.72*f**.85)*rr.uniform(.6, 1.05)
        lay = int(205*(1-f)**1.1+5); d.ellipse((a-k, b-k, a+k, b+k), fill=lay)
    sm = ImageChops.lighter(sm, one.filter(ImageFilter.GaussianBlur(max(1, u*.13))))
im = Image.composite(Image.new('RGB', (S, S), '#d9d3e2'), im, sm.resize((S, S), Image.BICUBIC))
im.save(OUT, **({'quality': 82, 'method': 6} if OUT.endswith('webp') else {})); os.remove(tmp)
