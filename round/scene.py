# Blender scene: "Why are manhole covers round?"  usage: blender -b -P scene.py -- FRAME OUT.png [SAMPLES] [gpu]
import bpy, sys, math
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FRAME = int(A[0]) if A else 1; OUT = A[1] if len(A) > 1 else r'C:\Users\PC\reel-renders\test.png'; SAMPLES = int(A[2]) if len(A) > 2 else 48; USE_GPU = len(A) > 3 and A[3] == 'gpu'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = 720, 1280; sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, 1010; sc.frame_set(FRAME)
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.samples = SAMPLES; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 8; cy.caustics_reflective = True; cy.caustics_refractive = True
if USE_GPU:
    try:
        p = bpy.context.preferences.addons['cycles'].preferences
        for t in ('OPTIX', 'CUDA'):
            try: p.compute_device_type = t; p.get_devices(); break
            except Exception: pass
        for d in p.devices: d.use = d.type != 'CPU'
        cy.device = 'GPU'; print('DEVS',[(d.name,d.type,d.use) for d in p.devices], p.compute_device_type)
    except Exception as e: print('gpu fail', e)
# colour pipeline: ACES filmic if available
vt = sc.view_settings; items = [i.identifier for i in bpy.types.ColorManagedViewSettings.bl_rna.properties['view_transform'].enum_items]; print('view transforms:', items)
for c in ('ACES 1.3', 'ACES', 'Filmic', 'AgX'):
    if c in items: vt.view_transform = c; break
print('using', vt.view_transform)
try: vt.look = 'None'
except Exception: pass
vt.exposure = -2.6
# ---------- helpers ----------
def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt
def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n
def L(nt, a, b): nt.links.new(a, b)
def ramp(nt, stops):
    r = N(nt, 'ShaderNodeValToRGB'); r.color_ramp.elements[0].position = stops[0][0]; r.color_ramp.elements[0].color = stops[0][1]; r.color_ramp.elements[1].position = stops[-1][0]; r.color_ramp.elements[1].color = stops[-1][1]
    for pos, col in stops[1:-1]: e = r.color_ramp.elements.new(pos); e.color = col
    return r
def noise(nt, scale, detail=6, rough=0.55, mapping=None):
    n = N(nt, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; return n
# ---------- materials ----------
def asphalt():
    m, nt = new_mat('Asphalt'); out = N(nt, 'ShaderNodeOutputMaterial'); bs = N(nt, 'ShaderNodeBsdfPrincipled'); tc = N(nt, 'ShaderNodeTexCoord')
    big = noise(nt, 6, 8); fine = noise(nt, 700, 3, 0.7); vor = N(nt, 'ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 260
    for n in (big, fine, vor): L(nt, tc.outputs['Object'], n.inputs['Vector'])
    s1 = N(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(nt, big.outputs['Fac'], s1.inputs[0]); s1.inputs[1].default_value = 0.55; L(nt, fine.outputs['Fac'], s1.inputs[2])
    v2 = N(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(nt, vor.outputs['Distance'], v2.inputs[0]); v2.inputs[1].default_value = -0.5; L(nt, s1.outputs[0], v2.inputs[2])
    r = ramp(nt, [(0.1, (0.012, 0.012, 0.015, 1)), (0.5, (0.05, 0.05, 0.055, 1)), (0.85, (0.12, 0.115, 0.11, 1)), (0.95, (0.2, 0.19, 0.18, 1))]); L(nt, v2.outputs[0], r.inputs['Fac']); L(nt, r.outputs['Color'], bs.inputs['Base Color'])
    rr = ramp(nt, [(0, (0.55, 0.55, 0.55, 1)), (1, (0.95, 0.95, 0.95, 1))]); L(nt, fine.outputs['Fac'], rr.inputs['Fac']); L(nt, rr.outputs['Color'], bs.inputs['Roughness'])
    bm = N(nt, 'ShaderNodeBump'); bm.inputs['Strength'].default_value = 1.0; bm.inputs['Distance'].default_value = 0.012; L(nt, v2.outputs[0], bm.inputs['Height']); L(nt, bm.outputs['Normal'], bs.inputs['Normal']); L(nt, bs.outputs['BSDF'], out.inputs['Surface']); return m
def concrete():
    m, nt = new_mat('Concrete'); out = N(nt, 'ShaderNodeOutputMaterial'); bs = N(nt, 'ShaderNodeBsdfPrincipled'); tc = N(nt, 'ShaderNodeTexCoord'); a = noise(nt, 14, 8); b = noise(nt, 220, 4, 0.7)
    L(nt, tc.outputs['Object'], a.inputs['Vector']); L(nt, tc.outputs['Object'], b.inputs['Vector']); s = N(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(nt, a.outputs['Fac'], s.inputs[0]); s.inputs[1].default_value = 0.6; L(nt, b.outputs['Fac'], s.inputs[2])
    r = ramp(nt, [(0.2, (0.22, 0.21, 0.2, 1)), (0.8, (0.42, 0.4, 0.37, 1))]); L(nt, s.outputs[0], r.inputs['Fac']); L(nt, r.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.9
    bm = N(nt, 'ShaderNodeBump'); bm.inputs['Strength'].default_value = 1.0; bm.inputs['Distance'].default_value = 0.004; L(nt, s.outputs[0], bm.inputs['Height']); L(nt, bm.outputs['Normal'], bs.inputs['Normal']); L(nt, bs.outputs['BSDF'], out.inputs['Surface']); return m
def cast_iron():
    m, nt = new_mat('CastIron'); out = N(nt, 'ShaderNodeOutputMaterial'); bs = N(nt, 'ShaderNodeBsdfPrincipled'); tc = N(nt, 'ShaderNodeTexCoord')
    mp = N(nt, 'ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(45)); L(nt, tc.outputs['Object'], mp.inputs['Vector'])
    br = N(nt, 'ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 7; br.inputs['Mortar Size'].default_value = 0.09; br.inputs['Mortar Smooth'].default_value = 0.25; br.inputs['Bias'].default_value = 0; br.inputs['Brick Width'].default_value = 0.5; br.inputs['Row Height'].default_value = 0.5; br.offset = 0.0; L(nt, mp.outputs['Vector'], br.inputs['Vector'])
    inv = N(nt, 'ShaderNodeMath', operation='SUBTRACT'); inv.inputs[0].default_value = 1.0; L(nt, br.outputs['Fac'], inv.inputs[1])
    wear = noise(nt, 18, 10, 0.6); fine = noise(nt, 300, 4, 0.7); L(nt, tc.outputs['Object'], wear.inputs['Vector']); L(nt, tc.outputs['Object'], fine.inputs['Vector'])
    ao = N(nt, 'ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.03; bev = N(nt, 'ShaderNodeBevel'); bev.inputs['Radius'].default_value = 0.004; bev.samples = 8
    col = ramp(nt, [(0, (0.05, 0.05, 0.055, 1)), (0.55, (0.16, 0.15, 0.15, 1)), (1, (0.28, 0.12, 0.06, 1))]); L(nt, wear.outputs['Fac'], col.inputs['Fac']); L(nt, col.outputs['Color'], bs.inputs['Base Color'])
    mix_ao = N(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(nt, ao.outputs['AO'], mix_ao.inputs[0]); L(nt, fine.outputs['Fac'], mix_ao.inputs[1])
    rr = ramp(nt, [(0, (0.55, 0.55, 0.55, 1)), (1, (0.16, 0.16, 0.16, 1))]); L(nt, mix_ao.outputs[0], rr.inputs['Fac']); L(nt, rr.outputs['Color'], bs.inputs['Roughness']); bs.inputs['Metallic'].default_value = 0.92
    bm = N(nt, 'ShaderNodeBump'); bm.inputs['Strength'].default_value = 1.0; bm.inputs['Distance'].default_value = 0.0045; L(nt, inv.outputs[0], bm.inputs['Height']); L(nt, bev.outputs['Normal'], bm.inputs['Normal']); L(nt, bm.outputs['Normal'], bs.inputs['Normal']); L(nt, bs.outputs['BSDF'], out.inputs['Surface']); return m
def puddle():
    m, nt = new_mat('Puddle'); out = N(nt, 'ShaderNodeOutputMaterial'); tc = N(nt, 'ShaderNodeTexCoord'); g = N(nt, 'ShaderNodeTexGradient', gradient_type='QUADRATIC_SPHERE'); L(nt, tc.outputs['Generated'], g.inputs['Vector'])
    mp = N(nt, 'ShaderNodeMapping'); mp.inputs['Location'].default_value = (-0.5, -0.5, 0); L(nt, tc.outputs['Generated'], mp.inputs['Vector']); L(nt, mp.outputs['Vector'], g.inputs['Vector'])
    nz = noise(nt, 4, 5); L(nt, tc.outputs['Generated'], nz.inputs['Vector']); add = N(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(nt, nz.outputs['Fac'], add.inputs[0]); add.inputs[1].default_value = 0.5; L(nt, g.outputs['Fac'], add.inputs[2])
    r = ramp(nt, [(0.28, (0, 0, 0, 1)), (0.34, (1, 1, 1, 1))]); L(nt, add.outputs[0], r.inputs['Fac'])
    bs = N(nt, 'ShaderNodeBsdfPrincipled'); bs.inputs['Base Color'].default_value = (0.004, 0.004, 0.005, 1); bs.inputs['Roughness'].default_value = 0.02; bs.inputs['IOR'].default_value = 1.333
    tr = N(nt, 'ShaderNodeBsdfTransparent'); mx = N(nt, 'ShaderNodeMixShader'); L(nt, r.outputs['Color'], mx.inputs['Fac']); L(nt, tr.outputs['BSDF'], mx.inputs[1]); L(nt, bs.outputs['BSDF'], mx.inputs[2]); L(nt, mx.outputs['Shader'], out.inputs['Surface']); return m
def black():
    m, nt = new_mat('Black'); out = N(nt, 'ShaderNodeOutputMaterial'); bs = N(nt, 'ShaderNodeBsdfDiffuse'); bs.inputs['Color'].default_value = (0.002, 0.002, 0.002, 1); L(nt, bs.outputs['BSDF'], out.inputs['Surface']); return m

def cyl(name, r, h, z, mat, verts=160, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=(0, 0, z)); o = bpy.context.active_object; o.name = name; o.data.materials.append(mat); bpy.ops.object.shade_smooth()
    if bevel: b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 3; b.limit_method = 'ANGLE'
    return o
# ---------- generic helpers ----------
T = FRAME / 30.0
def sstep(a, b, t): 
    x = max(0.0, min(1.0, (t - a) / (b - a))); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * k
def box(name, sx, sy, sz, loc, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.active_object; o.name = name; o.scale = (sx, sy, sz); bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat)
    if bevel: b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 3
    return o
def emit(color, strength):
    m, nt = new_mat('E'); out = N(nt, 'ShaderNodeOutputMaterial'); e = N(nt, 'ShaderNodeEmission'); e.inputs['Color'].default_value = color; e.inputs['Strength'].default_value = strength; L(nt, e.outputs['Emission'], out.inputs['Surface']); return m
def boolean(obj, cutter, apply=True):
    m = obj.modifiers.new('b', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = cutter; bpy.context.view_layer.objects.active = obj; bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(cutter)
SQ = 2.93 <= T < 15.39            # square-hole shots
SIDE = 0.60; R = 0.372; GAPW = 0.004
# ground slab with pit
ground = box('Ground', 24, 24, 1.5, (0, 0, -0.75), asphalt())
if SQ:
    cut = box('cut', SIDE, SIDE, 3, (0, 0, 0), black())
else:
    bpy.ops.mesh.primitive_cylinder_add(vertices=160, radius=R, depth=3, location=(0, 0, 0)); cut = bpy.context.active_object
boolean(ground, cut)
# dark shaft liner (hide asphalt walls) 
if SQ: box('shaft', SIDE + 0.004, SIDE + 0.004, 1.5, (0, 0, -0.76), black())
else:
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=R + 0.002, depth=1.5, location=(0, 0, -0.76)); s_ = bpy.context.active_object; s_.data.materials.append(black())
# concrete ring
if SQ:
    ring = box('Ring', 1.25, 1.25, 0.03, (0, 0, 0.0125), concrete(), bevel=0.004); boolean(ring, box('h', SIDE, SIDE, 0.2, (0, 0, 0.0125), concrete()))
else:
    ring = cyl('Ring', 0.52, 0.03, 0.0125, concrete(), bevel=0.004); hole = cyl('Hole', R, 0.2, 0.0125, concrete()); bpy.context.view_layer.objects.active = ring; bpy.ops.object.modifier_apply(modifier='bev'); boolean(ring, hole)
# lid(s)
IRON = cast_iron()
hinge = bpy.data.objects.new('Hinge', None); sc.collection.objects.link(hinge)
lid_pos = (0, 0, 0)
if SQ:
    lid = box('Lid', SIDE - 0.008, SIDE - 0.008, 0.03, (0, 0, 0), IRON, bevel=0.0035)
    hinge.location = (-SIDE / 2, 0, 0.0125 + 0.0) ; lid.parent = hinge; lid.location = ((SIDE - 0.008) / 2 + 0.004, 0, 0.0)
    th = 0.0; dz = 0.0
    if 11.3 < T: th = math.radians(88) * sstep(11.4, 12.6, T)
    if T > 12.6: dz = -1.9 * sstep(12.6, 13.6, T) ** 1.6
    hinge.rotation_euler = (0, th, 0); hinge.location.z += dz
    hinge.location.x += 0.0
else:
    lid = cyl('Lid', R - 0.004, 0.03, 0.0, IRON, bevel=0.0035); lid.parent = hinge
    if T < 26.0 or T > 30.4:
        hinge.location = (-R, 0, 0.0125); lid.location = (R, 0, 0)
        th = 0.0
        if 20.5 < T < 24.5: th = math.radians(24) * (sstep(20.6, 22.0, T) - sstep(23.0, 24.4, T))
        hinge.rotation_euler = (0, th, 0)
    else:
        u = (T - 26.0) / 4.4; x = lerp(-0.0, 2.6, sstep(0, 1, u)); ang = x / (R - 0.004)
        hinge.location = (x - 0.0, 0.0, 0.0); lid.location = (0, 0, 0)
        lid.rotation_euler = (math.radians(90), 0, 0)  # stand on edge, axis along y
        hinge.rotation_euler = (0, 0, 0); lid.rotation_euler = (math.radians(90), 0, 0)
        # roll about the y axis: rotate around hinge's Y axis
        hinge.rotation_euler = (0, ang, 0); hinge.location = (x, 0, R - 0.004)
        # lift lid out of the hole first
        hinge.location.z = (R - 0.004) * min(1.0, 0.4 + 0.6 * sstep(0, 0.12, u)) if u > 0 else 0.0125
# emissive guides
GREEN = emit((0.1, 1.0, 0.45, 1), 9); RED = emit((1.0, 0.12, 0.1, 1), 9); BLUE = emit((0.2, 0.55, 1.0, 1), 9)
if 7.1 <= T < 11.1 and SQ:
    k1 = sstep(7.5, 8.4, T); k2 = sstep(9.0, 10.0, T)
    if k1 > 0.01: box('side', SIDE * k1, 0.012, 0.006, (-SIDE / 2 + SIDE * k1 / 2, -SIDE / 2 + 0.02, 0.036), GREEN)
    if k2 > 0.01:
        d = SIDE * math.sqrt(2) * k2; b = box('diag', d, 0.012, 0.006, (0, 0, 0.037), RED); b.rotation_euler = (0, 0, math.radians(45)); b.location = (-SIDE / 2 + (d / 2) * math.cos(math.radians(45)), -SIDE / 2 + (d / 2) * math.sin(math.radians(45)), 0.037)
if 15.39 <= T < 19.7:
    k = sstep(15.8, 16.6, T); a = math.radians(180) * sstep(16.6, 19.4, T)
    for ang0 in (0.0, math.radians(60), math.radians(120)):
        if k > 0.01:
            b = box('dia', 2 * R * k, 0.012, 0.006, (0, 0, 0.036), BLUE); b.rotation_euler = (0, 0, ang0 + a)
# world / camera
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); sky = N(nt, 'ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'; sky.sun_elevation = math.radians(24); sky.sun_rotation = math.radians(150); sky.sun_size = math.radians(2.2); sky.sun_intensity = 0.6
bg = N(nt, 'ShaderNodeBackground'); wo = N(nt, 'ShaderNodeOutputWorld'); L(nt, sky.outputs['Color'], bg.inputs['Color']); L(nt, bg.outputs['Background'], wo.inputs['Surface'])
cam = bpy.data.cameras.new('Cam'); cam.lens = 35; cam.dof.use_dof = True; cam.dof.aperture_fstop = 3.2; co = bpy.data.objects.new('Cam', cam); sc.collection.objects.link(co); sc.camera = co
tgt = bpy.data.objects.new('T', None); sc.collection.objects.link(tgt); cam.dof.focus_object = tgt
def V(a, b, k): return tuple(lerp(a[i], b[i], k) for i in range(3))
# (start, end, cam_from, cam_to, target_from, target_to)
SHOTS = [
 (0.0, 2.93, (0.55, -1.15, 0.5), (0.30, -0.80, 0.38), (0, 0, 0), (0, 0, 0)),
 (2.93, 7.09, (-0.9, -1.0, 0.55), (-0.35, -1.15, 0.45), (0, 0, 0), (0, 0, 0)),
 (7.09, 11.12, (0.0, -0.25, 1.75), (0.0, -0.18, 1.55), (0, 0, 0), (0, 0, 0)),
 (11.12, 15.39, (0.9, -1.1, 0.7), (0.7, -0.9, 0.55), (0, 0, -0.1), (0, 0, -0.2)),
 (15.39, 19.72, (0.0, -0.25, 1.8), (0.0, -0.18, 1.6), (0, 0, 0), (0, 0, 0)),
 (19.72, 26.0, (0.9, -0.9, 0.35), (0.6, -0.8, 0.28), (0, 0, 0.02), (0, 0, 0.02)),
 (26.0, 30.4, (0.0, -1.5, 0.55), (2.6, -1.5, 0.55), (0.0, 0, 0.3), (2.6, 0, 0.3)),
 (30.4, 99.0, (0.9, -1.35, 0.7), (0.55, -1.15, 0.5), (0, 0, 0), (0, 0, 0)),
]
for s0, s1, c0, c1, t0, t1 in SHOTS:
    if s0 <= T < s1:
        k = sstep(s0, s1, T) if False else (T - s0) / (s1 - s0); k = min(k, 1.0); co.location = V(c0, c1, k); tgt.location = V(t0, t1, k); break
c = co.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True); print('RENDERED', OUT)
