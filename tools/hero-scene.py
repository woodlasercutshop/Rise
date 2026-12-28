# 3D-сцена главного баннера Rise (Blender: pip install bpy). Кадры лежат в images/hero.
# Запуск: RISE_FONT=шрифт.ttf python hero-scene.py <праздник|base> <wide|tall> <масштаб %> <сэмплы> <файл.png>
# Кадры магазина: wide 90 48, tall 100 48. Затем переведите PNG в WebP.
import bpy, sys, math, random
from mathutils import Vector
import os
HOL, VIEW, PCT, SPP, OUT = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
FONT = os.environ.get('RISE_FONT', 'm.ttf')
TEX = os.environ.get('RISE_TEX', 'tex')  # картинки для окон, флага и ковров: tools/hero-textures.js
random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def rgb(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c] + [1]
def mat(name, col, rough=.45, metal=0, emit=0, wood=None, scale=(1, 14, 14)):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links; b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = rgb(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = rgb(col); b.inputs['Emission Strength'].default_value = emit
    if wood:
        tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale
        no = n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 2.2; no.inputs['Detail'].default_value = 6; no.inputs['Distortion'].default_value = .6
        r = n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .3; r.color_ramp.elements[1].position = .72
        r.color_ramp.elements[0].color = rgb(wood); r.color_ramp.elements[1].color = rgb(col)
        l.new(tc.outputs['Object'], mp.inputs[0]); l.new(mp.outputs[0], no.inputs['Vector']); l.new(no.outputs['Fac'], r.inputs[0]); l.new(r.outputs[0], b.inputs['Base Color'])
    return m
WALL = {'base': '#e9dcc8', 'newyear': '#17483f', 'nauryz': '#a9d3a0', 'may7': '#47654a', 'may9': '#86241f', 'republic': '#14748a', 'independence': '#164a74'}[HOL]
M = dict(
    wall=mat('wall', WALL, .9), skirt=mat('skirt', '#f6f1e8', .5),
    graph=mat('graph', '#3a4046', .5), white=mat('white', '#f7f5f1', .35), green=mat('green', '#1f5a43', .32), lime=mat('lime', '#1fc25a', .32),
    oak=mat('oak', '#c98a4e', .45, wood='#a5672f'), oakv=mat('oakv', '#c98a4e', .45, wood='#a5672f', scale=(14, 14, 1)),
    letter=mat('letter', '#fbfaf6', .3), coral=mat('coral', '#e9683f', .45), yellow=mat('yellow', '#f0b93c', .45), blue=mat('blue', '#1f49c9', .4), cream=mat('cream', '#f4eee6', .5),
    globe=mat('globe', '#ffe9bd', .4, emit=.9), brass=mat('brass', '#c99a3f', .25, 1), leaf=mat('leaf', '#2f7440', .5), leaf2=mat('leaf2', '#4b9357', .5), pot=mat('pot', '#c8643f', .7),
    mirror=mat('mirror', '#dfe9ec', .04, 1), rug=mat('rug', '#d9cdb9' if HOL == 'base' else '#eadfcd', 1), red=mat('red', '#cf352c', .35), gold=mat('gold', '#f3bb3a', .28, .45), sun=mat('sun', '#fbd24e', .4), sky=mat('sky', '#22a9c4', .5), teal=mat('teal', '#0f8fae', .5), pink=mat('pink', '#ffc4d3', .6), pink2=mat('pink2', '#fff0f3', .6), bark=mat('bark', '#6b4630', .8), dough=mat('dough', '#dd9a3f', .55), wax=mat('wax', '#fff3dc', .5), flame=mat('flame', '#ffb84a', .5, emit=6), bulb=mat('bulb', '#ffd98a', .4, emit=3), glass=mat('glass', '#2c3034', .3, .6), fir=mat('fir', '#1f6b41', .75))
def pic(name, emit=0, rough=.7):  # материал с картинкой
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.abspath(f'{TEX}/{name}.png'), check_existing=True); b = n['Principled BSDF']; b.inputs['Roughness'].default_value = rough
    if emit: b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Specular IOR Level'].default_value = .1; l.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    else: l.new(t.outputs[0], b.inputs['Base Color'])
    return m
def sheet(w, h, m, f, nx=60, ny=20):  # ткань или картинка: f(u, v) даёт точку
    vs = [f(i/nx, j/ny) for j in range(ny+1) for i in range(nx+1)]; fs = [(j*(nx+1)+i, j*(nx+1)+i+1, (j+1)*(nx+1)+i+1, (j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
    me = bpy.data.meshes.new('s'); me.from_pydata(vs, [], fs); uv = me.uv_layers.new()
    for lp in me.loops: k = lp.vertex_index; uv.data[lp.index].uv = ((k % (nx+1))/nx, (k//(nx+1))/ny)
    o = bpy.data.objects.new('s', me); sc.collection.objects.link(o); return fin(o, m)
def fin(o, m, bev=0, seg=3):
    o.data.materials.append(M[m] if isinstance(m, str) else m)
    if bev:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = seg; b.limit_method = 'ANGLE'
    for p in o.data.polygons: p.use_smooth = True
    if bev: o.modifiers.new('n', 'WEIGHTED_NORMAL')
    return o
def box(x, y, z, w, d, h, m, bev=.008, rot=0):  # x,y: центр; z: низ
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z+h/2), rotation=(0, 0, rot)); o = bpy.context.object
    o.scale = (w, d, h); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); return fin(o, m, bev)
def cyl(p, q, r1, r2, m, bev=0, v=40):
    p, q = Vector(p), Vector(q); d = q-p
    bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r1, radius2=r2, depth=d.length, location=(p+q)/2, rotation=d.to_track_quat('Z', 'Y').to_euler()); return fin(bpy.context.object, m, bev)
def ball(x, y, z, r, m, s=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=r, location=(x, y, z)); o = bpy.context.object; o.scale = s; return fin(o, m)
def lathe(x, y, z, prof, m, v=48):
    vs = [(r*math.cos(2*math.pi*i/v), r*math.sin(2*math.pi*i/v), h) for r, h in prof for i in range(v)]
    fs = [(k*v+i, k*v+(i+1) % v, (k+1)*v+(i+1) % v, (k+1)*v+i) for k in range(len(prof)-1) for i in range(v)]
    me = bpy.data.meshes.new('l'); me.from_pydata(vs, [], fs); o = bpy.data.objects.new('l', me); sc.collection.objects.link(o); o.location = (x, y, z); return fin(o, m)
def flat(pts, x, y, z, depth, m, bev=.01):  # плоская фигура на стене
    n = len(pts); vs = [(a, 0, b) for a, b in pts] + [(a, -depth, b) for a, b in pts]
    fs = [tuple(range(n)), tuple(range(2*n-1, n-1, -1))] + [(i, i+n, (i+1) % n+n, (i+1) % n) for i in range(n)]
    me = bpy.data.meshes.new('f'); me.from_pydata(vs, [], fs); me.validate(); o = bpy.data.objects.new('f', me); sc.collection.objects.link(o); o.location = (x, y, z)
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(); bpy.ops.object.mode_set(mode='OBJECT'); o.select_set(False)
    return fin(o, m, bev)
def leaf(x, y, z, yaw, pitch, L, W, m):
    vs = []; fs = []; n = 10
    for i in range(n+1):
        t = i/n; w = W*math.sin(math.pi*min(1, t**.75))*.5; a = pitch-1.1*t*t; 
        px = L*t*math.cos(pitch-.5*t); pz = L*t*math.sin(pitch-.5*t)
        vs += [(px, -w, pz+w*.25), (px, 0, pz), (px, w, pz+w*.25)]
    for i in range(n):
        k = i*3; fs += [(k, k+1, k+4, k+3), (k+1, k+2, k+5, k+4)]
    me = bpy.data.meshes.new('leaf'); me.from_pydata(vs, [], fs); o = bpy.data.objects.new('leaf', me); sc.collection.objects.link(o); o.location = (x, y, z); o.rotation_euler = (0, 0, yaw)
    s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .004; return fin(o, m)

# --- Комната
box(0, .1, 0, 40, .2, 14, 'wall', 0); box(0, -.012, 0, 40, .024, .11, 'skirt', .004)
fl = mat('floor', '#d8ab77', .42); n, l = fl.node_tree.nodes, fl.node_tree.links
tc = n.new('ShaderNodeTexCoord'); br = n.new('ShaderNodeTexBrick'); br.inputs['Color1'].default_value = rgb('#d9ac78'); br.inputs['Color2'].default_value = rgb('#c99762'); br.inputs['Mortar'].default_value = rgb('#8d6238')
for k, v in {'Scale': 1, 'Mortar Size': .003, 'Brick Width': 1.5, 'Row Height': .16}.items(): br.inputs[k].default_value = v
mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.2, 16, 1); no = n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 2; no.inputs['Detail'].default_value = 6
mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = .35
l.new(tc.outputs['Object'], br.inputs['Vector']); l.new(tc.outputs['Object'], mp.inputs[0]); l.new(mp.outputs[0], no.inputs['Vector'])
l.new(br.outputs['Color'], mx.inputs[6]); l.new(no.outputs['Fac'], mx.inputs[7]); l.new(mx.outputs[2], n['Principled BSDF'].inputs['Base Color'])
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, -20, 0)); fin(bpy.context.object, fl)
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=1, depth=.018, location=(1.95, -1.05, .009)); o = bpy.context.object; o.scale = (1.5, .62, 1); fin(o, 'rug', .006)
if HOL in ('nauryz', 'republic', 'independence'): sheet(0, 0, pic('rug-'+HOL, rough=1), lambda u, v: (1.95+(u*2-1)*1.49, -1.05+(v*2-1)*.615, .02) if math.hypot(u*2-1, v*2-1) <= 1 else (1.95+(u*2-1)/math.hypot(u*2-1, v*2-1)*1.49, -1.05+(v*2-1)/math.hypot(u*2-1, v*2-1)*.615, .02), 80, 80)

# --- Стеллаж
sx, sw, sh, sd, t = .5, .82, 1.92, .34, .03; sy = -sd/2-.03
box(sx-sw/2+t/2, sy, 0, t, sd, sh, 'graph', .004); box(sx+sw/2-t/2, sy, 0, t, sd, sh, 'graph', .004); box(sx, sy+sd/2-.008, .03, sw-.02, .012, sh-.04, 'graph', 0)
zs = [.05, .43, .80, 1.17, 1.54, sh-t]
for z in zs: box(sx, sy, z, sw-2*t, sd-.01, t, 'graph', .003)
for x, k in ((.42, 0), (.6, 1), (.4, 2), (.58, 3)): box(x, sy, zs[k]+t, t*.8, sd-.02, zs[k+1]-zs[k]-t, 'graph', .003)
def books(x, z, spec):
    for w, h, m in spec: box(x+w/2, sy-.03, z, w-.003, .2, h, m, .004); x += w
books(.13, zs[4]+t, [(.04, .27, 'cream'), (.05, .3, 'blue'), (.035, .25, 'cream'), (.045, .28, 'coral')])
books(.61, zs[2]+t, [(.05, .27, 'coral'), (.035, .25, 'cream'), (.045, .29, 'yellow')])
books(.63, zs[0]+t, [(.05, .28, 'blue'), (.045, .26, 'cream'), (.04, .29, 'green')])
books(.14, zs[2]+t, [(.04, .27, 'green'), (.045, .24, 'cream')])
lathe(.72, sy-.04, zs[4]+t, [(0, 0), (.05, 0), (.075, .05), (.078, .1), (.07, .12), (.06, .11), (0, .1)], 'cream')
for i in range(11): leaf(.72, sy-.04, zs[4]+t+.1, i*2.4, .75+.05*(i % 5), .17, .05, 'leaf' if i % 2 else 'leaf2')
lathe(.3, sy-.04, zs[3]+t, [(0, 0), (.05, 0), (.085, .07), (.08, .14), (.035, .2), (.03, .26), (.04, .28), (.03, .275), (0, .2)], 'coral')
box(.74, sy-.04, zs[3]+t, .16, .2, .12, 'oak', .01); ball(.74, sy-.04, zs[3]+t+.165, .045, 'yellow')
box(.25, sy-.03, zs[1]+t, .24, .24, .2, 'oak', .012); box(.76, sy-.03, zs[1]+t, .24, .24, .26, 'white', .012)
box(.26, sy-.03, zs[0]+t, .26, .24, .26, 'oak', .012)
for x, z, y in ((.25, zs[1]+t+.12, sy-.155), (.76, zs[1]+t+.17, sy-.155), (.26, zs[0]+t+.17, sy-.155)): ball(x, y, z, .013, 'brass')

# --- Комод RISE
cx, cw, cd, cb, ch = 1.98, 1.86, .44, .2, .62; cy = -.31; f = cy-cd/2
box(cx, cy, cb, cw, cd, ch, 'green', .03)
dw = (cw-.05)/4
for i, c in enumerate('RISE'):
    dx = cx-cw/2+.025+dw*(i+.5); box(dx, f-.008, cb+.025, dw-.014, .03, ch-.05, 'lime' if i == 1 else 'green', .012)
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = c; cu.font = bpy.data.fonts.load(os.path.abspath(FONT), check_existing=True); cu.size = .5; cu.extrude = .016; cu.bevel_depth = .003; cu.align_x = 'CENTER'
    o = bpy.data.objects.new('t', cu); sc.collection.objects.link(o); o.rotation_euler = (math.pi/2, 0, 0); o.location = (dx, f-.041, cb+ch/2-.175); cu.materials.append(M['letter'])
for a in (-1, 1):
    for b in (-1, 1): cyl((cx+a*(cw/2-.2), cy+b*.13, cb+.01), (cx+a*(cw/2-.13), cy+b*.17, 0), .03, .018, 'oakv')
top = cb+ch
x = cx-.78
for w, h, m in ((.055, .27, 'coral'), (.035, .23, 'cream'), (.05, .26, 'lime'), (.035, .22, 'yellow')): box(x, cy, top, w-.003, .19, h, m, .006); x += w
box(cx-.38, cy-.03, top, .24, .17, .045, 'coral', .014, .15)
if HOL in ('base', 'newyear', 'republic'): box(cx+.62, cy, top, .26, .2, .025, 'oak', .006); box(cx+.62, cy, top+.025, .2, .16, .03, 'cream', .006); ball(cx+.62, cy, top+.055+.115, .12, 'globe')

# --- Зеркальный шкаф и табурет
if HOL == 'base':
    mx0 = cx+.02; box(mx0, -.075, 1.2, .98, .15, .6, 'white', .01); box(mx0-.17, -.153, 1.235, .58, .008, .53, 'mirror', .002)
    box(mx0+.305, -.151, 1.235, .3, .006, .53, 'graph', 0)
    for z in (1.235, 1.41, 1.585): box(mx0+.305, -.158, z, .3, .02, .015, 'white', .002)
    for x, z, h, m in ((-.1, 1.25, .11, 'coral'), (-.05, 1.25, .13, 'cream'), (.06, 1.425, .1, 'blue'), (.0, 1.6, .09, 'yellow'), (.09, 1.6, .12, 'cream')): box(mx0+.305+x, -.16, z, .04, .03, h, m, .006)
def stool(x, y, r):
    e = bpy.data.objects.new('e', None); sc.collection.objects.link(e); k = [box(0, 0, .43, .46, .34, .032, 'oak', .006), box(-.17, 0, 0, .03, .29, .43, 'oakv', .005), box(.17, 0, 0, .03, .29, .43, 'oakv', .005), box(0, .02, .29, .31, .022, .14, 'oak', .004)]
    for o in k: o.parent = e
    e.location = (x, y, 0); e.rotation_euler = (0, 0, r)
stool(.62, -1.2, .5)

# --- Праздник на стене: окно или флаг Казахстана, гирлянда или вымпелы, золотая цифра на комоде
def window(name):
    w, h, z = 1.24, .72, 1.03
    box(cx+.05, -.03, z-.05, w+.1, .06, h+.1, 'white', .01); sheet(0, 0, pic(name, .95), lambda u, v: (cx+.05-w/2+u*w, -.064, z+v*h), 2, 2)
    for x in (-w/2, w/2): box(cx+.05+x, -.075, z-.05, .05, .07, h+.1, 'white', .008)
    box(cx+.05, -.075, z+h, w+.05, .07, .05, 'white', .008); box(cx+.05, -.07, z, .025, .04, h, 'white', .004); box(cx+.05, -.09, z-.06, w+.2, .15, .035, 'white', .008)
def flag(): 
    w, h, z = 1.3, .65, 1.08; x0 = cx+.03-w/2
    cyl((x0-.05, -.07, z+h+.02), (x0+w+.05, -.07, z+h+.02), .014, .014, 'gold'); ball(x0-.06, -.07, z+h+.02, .026, 'gold'); ball(x0+w+.06, -.07, z+h+.02, .026, 'gold')
    sheet(0, 0, pic('flag', rough=.6), lambda u, v: (x0+u*w, -.07-.016*math.sin(u*17+v*1.2)*(1.15-v), z+v*h+.006*math.sin(u*17)*(1-v)), 120, 24)
def number(t, x, m='gold', size=.4):
    cu = bpy.data.curves.new('n', 'FONT'); cu.body = t; cu.font = bpy.data.fonts.load(os.path.abspath(FONT), check_existing=True); cu.size = size; cu.extrude = .035; cu.bevel_depth = .006; cu.align_x = 'CENTER'
    o = bpy.data.objects.new('n', cu); sc.collection.objects.link(o); o.rotation_euler = (math.pi/2, 0, 0); o.location = (x, cy-.06, top+.008); cu.materials.append(M[m])
def swag(a, b, sag, n, item, m='cream'):  # верёвка с украшениями
    P = lambda t: Vector((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t, a[2]+(b[2]-a[2])*t-sag*4*t*(1-t)))
    for i in range(30): cyl(P(i/30), P((i+1)/30), .005, .005, m, 0, 6)
    for i in range(n): item(P((i+.5)/n), i)
def pennant(cols):
    def f(p, i):
        w, h = .075, .17; o = put_flat([(-w, 0), (w, 0), (0, -h)], p, cols[i % len(cols)])
    return f
def put_flat(pts, p, m):
    n = len(pts); me = bpy.data.meshes.new('p'); me.from_pydata([(a, 0, b) for a, b in pts], [], [tuple(range(n))]); o = bpy.data.objects.new('p', me); sc.collection.objects.link(o); o.location = (p.x, p.y-.006, p.z); q = o.modifiers.new('s', 'SOLIDIFY'); q.thickness = .006; return fin(o, m)
A, B, SAG = (.98, -.05, 1.93), (3.7, -.05, 1.96), .1
def balloon(x, y, z, r, m, base):
    o = ball(x, y, z, r, m, (1, 1, 1.18)); cyl((x, y, z-r*1.3), (x, y, z-r*1.16), r*.16, r*.03, m, 0, 16); cyl(base, (x, y, z-r*1.28), .003, .003, 'cream', 0, 6)
def candle(x, y, h):
    box(x, y, 0, .15, .15, .02, 'glass', .004); box(x, y, h+.13, .15, .15, .02, 'glass', .004); cyl((x, y, h+.15), (x, y, h+.2), .05, .015, 'glass', 0, 16)
    for a in (-1, 1):
        for b in (-1, 1): box(x+a*.066, y+b*.066, .02, .012, .012, h+.11, 'glass', 0)
    cyl((x, y, .02), (x, y, h), .04, .04, 'wax'); ball(x, y, h+.035, .014, 'flame', (1, 1, 2)); d = bpy.data.lights.new('c', 'POINT'); d.energy = 2.2; d.color = rgb('#ffb45a')[:3]; d.shadow_soft_size = .05; o = bpy.data.objects.new('c', d); sc.collection.objects.link(o); o.location = (x, y-.02, h+.09)


# --- Растение или праздничные предметы справа
px, py = 3.27, -.42
def plant():
    lathe(px, py, 0, [(0, 0), (.12, 0), (.17, .3), (.175, .33), (.155, .33), (.15, .28), (0, .28)], 'pot')
    for i in range(17): leaf(px, py, .28, i*2.4+.3, .95+.09*(i % 6), .47+.06*(i % 5), .14, 'leaf' if i % 3 else 'leaf2')
def star(x, z, r, m, y=-.0, d=.05): flat([((r if i % 2 == 0 else r*.42)*math.sin(i*math.pi/5), (r if i % 2 == 0 else r*.42)*math.cos(i*math.pi/5)) for i in range(10)], x, y, z, d, m, .008)
def gift(x, y, s, h, m, m2, r=0):
    box(x, y, 0, s, s, h, m, .008, r); box(x, y, 0, s+.006, .05, h+.004, m2, .002, r); box(x, y, 0, .05, s+.006, h+.004, m2, .002, r)
    for a in (-1, 1): 
        bpy.ops.mesh.primitive_torus_add(major_radius=.045, minor_radius=.012, location=(x+a*.045*math.cos(r), y+a*.045*math.sin(r), h+.03), rotation=(math.pi/2, .5*a, r)); fin(bpy.context.object, m2)
def flowers(x, y, z, kind, n, hh):
    lathe(x, y, z, [(0, 0), (.06, 0), (.085, .08), (.07, .19), (.055, .24), (.065, .26), (.052, .255), (0, .2)], 'white')
    for i in range(n):
        a = i*2.4; r = .035+.15*(i/n)**.5; q = (x+r*math.cos(a), y+r*math.sin(a)*.8, z+hh-.35*r+.05*(i % 3)); cyl((x+.02*math.cos(a), y+.02*math.sin(a), z+.15), q, .006, .006, 'leaf2', 0, 8)
        if kind == 'tulip':
            m = ['red', 'yellow', 'coral'][i % 3]; c = lathe(*q, [(0, -.01), (.03, .0), (.042, .035), (.036, .075), (.02, .1), (.012, .09), (0, .06)], m)
        else:
            for j in range(9): b = j*2.4; ball(q[0]+.022*math.cos(b)*(j % 3)*.6, q[1]+.022*math.sin(b)*(j % 3)*.6, q[2]+.02+.008*(j % 2), .02, 'red', (1, 1, .8))
        if i % 2 == 0: leaf(x, y, z+.22, a+1, 1.05, .26, .05, 'leaf')
if HOL == 'newyear':
    cyl((px, py, 0), (px, py, .25), .05, .05, 'oakv'); T = [(.24, .43, .62), (.6, .36, .58), (.95, .28, .52), (1.28, .19, .44)]
    for z, r, h in T:
        v = 44; o = lathe(px, py, z, [(0, .05), (r*.9, -.02), (r, 0), (r*.62, h*.36), (r*.28, h*.72), (0, h)], 'fir', v)
        for i, q in enumerate(o.data.vertices):
            if v <= i < 3*v and i % 4 in (0, 1): q.co.x *= .87; q.co.y *= .87; q.co.z += .035
    k = 0
    for z, r, h in T:
        for i in range(9):
            a = -math.pi/2+(i-4)*.42+(k % 2)*.2; rr = r*.83; ball(px+rr*math.cos(a), py+rr*math.sin(a), z+h*.16-.0, .033, ['gold', 'red', 'cream', 'gold'][k % 4]); k += 1
        for i in range(12):
            a = -math.pi/2+(i-6)*.3; rr = r*.6; ball(px+rr*math.cos(a), py+rr*math.sin(a), z+h*.42, .011, 'globe')
    star(px, 1.8, .13, 'gold', py+.025)
    gift(2.98, -1.0, .27, .25, 'red', 'cream', .3); gift(3.28, -1.15, .22, .17, 'cream', 'red', -.35); gift(2.76, -1.25, .17, .13, 'gold', 'red', .1)
elif HOL in ('base', 'may7', 'independence'): plant()
if HOL == 'newyear':
    window('newyear'); swag(A, B, SAG, 26, lambda p, i: (ball(p.x, p.y-.01, p.z-.03, .021, ['bulb', 'red', 'bulb', 'gold'][i % 4], (1, 1, 1.35))), 'fir')
    for x, h, m in ((cx-.12, .34, 'fir'), (cx+.1, .24, 'fir')):  # ёлочки на комоде
        for k in range(3): cyl((x, cy, top+.02+k*h*.26), (x, cy, top+h*.55+k*h*.26), h*(.3-k*.07), 0, m, 0, 24)
        ball(x, cy, top+h*1.1, .02, 'gold')
if HOL == 'nauryz':
    window('nauryz'); swag(A, B, SAG, 17, pennant(['red', 'yellow', 'white', 'leaf2'])); flowers(cx+.62, cy, top, 'tulip', 13, .44)
    # Цветущий абрикос
    lathe(px, py, 0, [(0, 0), (.13, 0), (.18, .26), (.185, .3), (.165, .3), (.16, .26), (0, .26)], 'white')
    for i in range(9):
        a = i*2.4; r0 = .07+.3*(i % 5)/4; q = [Vector((px, py, .24)), Vector((px+.05*math.cos(a), py+.05*math.sin(a), .75)), Vector((px+r0*.75*math.cos(a), py+r0*.5*math.sin(a), 1.05+.06*(i % 3))), Vector((px+r0*math.cos(a), py+r0*.7*math.sin(a), 1.35+.12*(i % 4)))]
        for k in range(3): cyl(q[k], q[k+1], .02-.005*k, .015-.005*k, 'bark', 0, 10)
        for k in range(26):
            t = random.random(); u = q[1+(k % 2)].lerp(q[2+(k % 2)], t); ball(u.x+random.uniform(-.06, .06), u.y+random.uniform(-.06, .06), u.z+random.uniform(-.05, .06), random.uniform(.02, .036), ['pink', 'pink2', 'pink'][k % 3])
    # Дастархан: низкий стол, баурсаки, пиалы, чайник
    tx, ty = 2.42, -1.36; cyl((tx, ty, .2), (tx, ty, .235), .42, .42, 'oak', .008, 64)
    for a in (.7, 2.4, 3.9, 5.5): cyl((tx+.28*math.cos(a), ty+.28*math.sin(a), 0), (tx+.24*math.cos(a), ty+.24*math.sin(a), .2), .02, .026, 'oakv')
    lathe(tx, ty, .235, [(0, 0), (.07, 0), (.17, .035), (.18, .05), (.165, .045), (0, .02)], 'white')
    for i in range(22): a = i*2.4; q = .13*(1-i/22)**.5; ball(tx+q*math.cos(a), ty+q*math.sin(a), .275+.09*(i/22), .034, 'dough', (1, 1, .85))
    for dx, dy in ((-.28, -.08), (.27, -.12), (-.12, -.27)): lathe(tx+dx, ty+dy, .235, [(0, 0), (.025, 0), (.03, .012), (.055, .05), (.05, .048), (0, .035)], 'blue')
    lathe(tx+.2, ty+.16, .235, [(0, 0), (.06, 0), (.085, .05), (.075, .1), (.04, .13), (.045, .14), (.012, .155), (.016, .175), (0, .18)], 'blue')
if HOL == 'may7':
    flag(); swag(A, B, SAG, 17, pennant(['leaf', 'gold', 'sky'])); number('7', cx+.12); star(cx+.5, top+.17, .15, 'gold', cy)
    gift(2.86, -1.02, .27, .24, 'leaf', 'gold', .3); gift(2.52, -1.2, .19, .15, 'sky', 'gold', -.2)
    for a in range(-1, 2, 2):  # лавровые ветви
        for i in range(7): t = .35+i*.33; leaf(cx+.5+a*.22*math.sin(t), cy-.03, top+.18-.18*math.cos(t), 0 if a > 0 else math.pi, .3+t*.75, .11, .05, 'gold')
if HOL == 'may9':
    window('may9'); swag(A, B, SAG, 17, lambda p, i: star(p.x, p.z-.06, .06, ['gold', 'cream', 'gold'][i % 3], p.y, .012)); number('9', cx+.12); star(cx+.5, top+.17, .16, 'gold', cy)
    lathe(px, py, 0, [(0, 0), (.1, 0), (.15, .12), (.12, .4), (.08, .52), (.1, .56), (.08, .555), (0, .45)], 'white')
    for i in range(21):
        a = i*2.4; r0 = .05+.27*(i/21)**.5; q = (px+r0*math.cos(a), py+r0*math.sin(a)*.8, 1.12-.5*r0+.07*(i % 3)); cyl((px+.04*math.cos(a), py+.04*math.sin(a), .45), q, .007, .007, 'leaf2', 0, 8)
        for j in range(16): b = j*2.4; w0 = .012*j**.5; ball(q[0]+w0*math.cos(b), q[1]+w0*math.sin(b), q[2]+.03-.006*(j % 4), .02, 'red', (1, 1, .7))
        cyl((q[0], q[1], q[2]-.035), (q[0], q[1], q[2]+.012), .012, .028, 'leaf', 0, 12)
        if i % 3 == 0: leaf(px, py, .5, a+.6, 1.15, .42, .05, 'leaf')
    candle(2.66, -1.42, .16); candle(2.9, -1.2, .24); candle(2.4, -1.36, .1)
if HOL == 'republic':
    flag(); swag(A, B, SAG, 17, pennant(['sky', 'sun', 'white'])); number('25', cx+.02)
    K = (3.2, -.5, .16); gift(3.2, -.5, .3, .16, 'white', 'sun', .2)
    for x, y, z, q, m in ((3.02, -.5, 1.42, .16, 'sky'), (3.38, -.45, 1.5, .16, 'sun'), (3.2, -.35, 1.75, .165, 'white'), (3.14, -.62, 1.14, .15, 'sun'), (3.44, -.58, 1.17, .15, 'sky')): balloon(x, y, z, q, m, K)
    gift(2.84, -1.08, .24, .22, 'sky', 'sun', .3); gift(2.52, -1.24, .18, .13, 'sun', 'white', -.2)
if HOL == 'independence':
    window('independence'); swag(A, B, SAG, 17, pennant(['sky', 'sun', 'white'])); number('16', cx+.02)
    lathe(cx+.62, cy, top, [(0, 0), (.07, 0), (.075, .015), (.015, .03), (0, .03)], 'gold'); cyl((cx+.62, cy, top+.02), (cx+.62, cy, top+.46), .007, .007, 'gold'); ball(cx+.62, cy, top+.465, .014, 'gold')
    sheet(0, 0, pic('flag', rough=.6), lambda u, v: (cx+.627+u*.4, cy-.03*math.sin(u*7)*u-.01, top+.24+v*.2-.03*u), 60, 12)
    # Войлочная юрта
    yx, yy = 2.55, -1.42; cyl((yx, yy, 0), (yx, yy, .2), .27, .27, 'white', .008, 64); lathe(yx, yy, .19, [(.29, 0), (.285, .02), (.2, .13), (.08, .19), (.075, .2), (0, .215)], 'cream', 64); cyl((yx, yy, .17), (yx, yy, .2), .278, .278, 'red', 0, 64); cyl((yx, yy, .385), (yx, yy, .4), .08, .07, 'red', 0, 32)
    box(yx, yy-.268, 0, .13, .02, .15, 'coral', .004); box(yx, yy-.28, .01, .1, .01, .13, 'gold', .002)
    for i in range(9): a = -math.pi/2+(i-4)*.36; cyl((yx+.288*math.cos(a), yy+.288*math.sin(a), .19), (yx+.085*math.cos(a), yy+.085*math.sin(a), .385), .006, .006, 'gold', 0, 8)

# --- Свет
def area(loc, aim, size, power, col='#ffffff'):
    d = bpy.data.lights.new('a', 'AREA'); d.size = size; d.energy = power; d.color = rgb(col)[:3]; o = bpy.data.objects.new('a', d); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(aim)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area((-3.2, -4.2, 4.6), (1.6, -.3, .6), 1.8, 300, '#fff4e4'); area((5.5, -5, 3), (2, 0, .8), 3, 90, '#e6f0ff'); area((-1, -7, 5), (1, 0, 1.8), 6, 420, '#fff8ee')
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = rgb('#fff6ea'); w.node_tree.nodes['Background'].inputs[1].default_value = .75

# --- Камера: вертикали без наклона
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; co.rotation_euler = (math.pi/2, 0, 0); cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 36
W, H, cxm, width, bottom, camx = (2000, 900, .28, 6.7, -.62, .1) if VIEW == 'wide' else (860, 1500, 1.8, 3.62, -.66, 1.35)
D = 7.6; cz = 1.55; yref = -.3
co.location = (camx, yref-D, cz); cam.lens = 36*D/width; cam.shift_x = (cxm-camx)/width; cam.shift_y = (bottom+width*H/W/2-cz)/width
r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, PCT
sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.cycles.adaptive_threshold = .03; sc.cycles.sample_clamp_indirect = 4
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', -.32))
r.image_settings.file_format = 'PNG'; r.filepath = os.path.abspath(OUT); bpy.ops.render.render(write_still=True)
