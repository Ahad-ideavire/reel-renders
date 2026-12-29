# Blender scene: "Why are manhole covers round?"  usage: blender -b -P scene.py -- FRAME OUT.png [SAMPLES] [gpu]
import bpy, sys, math
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FRAME = int(A[0]) if A else 1; OUT = A[1] if len(A) > 1 else r'C:\Users\PC\reel-renders\test.png'; SAMPLES = int(A[2]) if len(A) > 2 else 48; USE_GPU = len(A) > 3 and A[3] == 'gpu'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = 720, 1280; sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, 2092; sc.frame_set(FRAME)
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


# ================= LIFT SCENE BODY =================
T = FRAME / 30.0
def sstep(a, b, t):
    x = max(0.0, min(1.0, (t - a) / (b - a))); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * k
def V3(a, b, k): return tuple(lerp(a[i], b[i], k) for i in range(3))

def cube(name, sx, sy, sz, loc, mat, bevel=0.0, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.active_object; o.name = name; o.scale = (sx, sy, sz); bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 2
    if parent: o.parent = parent
    return o
def cylz(name, r, h, loc, mat, rot=(0, 0, 0), verts=32, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot); o = bpy.context.active_object; o.name = name; o.data.materials.append(mat); bpy.ops.object.shade_smooth()
    if parent: o.parent = parent
    return o
def sph(name, r, loc, mat, scale=(1, 1, 1), parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=32, ring_count=16); o = bpy.context.active_object; o.name = name; o.scale = scale; o.data.materials.append(mat); bpy.ops.object.shade_smooth()
    if parent: o.parent = parent
    return o
def mat_basic(name, col, rough=0.5, metal=0.0, sss=0.0, emit=None, emit_s=0.0):
    m, nt = new_mat(name); out = N(nt, 'ShaderNodeOutputMaterial'); bs = N(nt, 'ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = col; bs.inputs['Roughness'].default_value = rough; bs.inputs['Metallic'].default_value = metal
    if sss and 'Subsurface Weight' in bs.inputs: bs.inputs['Subsurface Weight'].default_value = sss; bs.inputs['Subsurface Radius'].default_value = (0.8, 0.3, 0.2); bs.inputs['Subsurface Scale'].default_value = 0.05
    if emit is not None:
        bs.inputs['Emission Color'].default_value = emit; bs.inputs['Emission Strength'].default_value = emit_s
    L(nt, bs.outputs['BSDF'], out.inputs['Surface']); return m
def steel(name='Steel', col=(0.55, 0.57, 0.6, 1), rough=0.28, streak=True):
    m, nt = new_mat(name); out = N(nt, 'ShaderNodeOutputMaterial'); bs = N(nt, 'ShaderNodeBsdfPrincipled'); tc = N(nt, 'ShaderNodeTexCoord')
    bs.inputs['Base Color'].default_value = col; bs.inputs['Metallic'].default_value = 1.0
    mp = N(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 60, 1); L(nt, tc.outputs['Object'], mp.inputs['Vector'])
    nz = N(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; nz.inputs['Detail'].default_value = 4; L(nt, mp.outputs['Vector'], nz.inputs['Vector'])
    rr = ramp(nt, [(0, (rough * 0.6,) * 3 + (1,)), (1, (rough * 1.5,) * 3 + (1,))]); L(nt, nz.outputs['Fac'], rr.inputs['Fac']); L(nt, rr.outputs['Color'], bs.inputs['Roughness'])
    bm = N(nt, 'ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.15; bm.inputs['Distance'].default_value = 0.002; L(nt, nz.outputs['Fac'], bm.inputs['Height']); L(nt, bm.outputs['Normal'], bs.inputs['Normal']); L(nt, bs.outputs['BSDF'], out.inputs['Surface']); return m
def emit_m(name, col, s):
    m, nt = new_mat(name); out = N(nt, 'ShaderNodeOutputMaterial'); e = N(nt, 'ShaderNodeEmission'); e.inputs['Color'].default_value = col; e.inputs['Strength'].default_value = s; L(nt, e.outputs['Emission'], out.inputs['Surface']); return m

# ---- materials ----
M_STEEL = steel(); M_DARK = steel('DarkSteel', (0.12, 0.12, 0.13, 1), 0.35)
M_CONC = concrete(); M_FLOOR = mat_basic('Floor', (0.09, 0.09, 0.1, 1), 0.35)
M_SKIN = mat_basic('Skin', (0.62, 0.42, 0.32, 1), 0.5, sss=0.4); M_HAIR = mat_basic('Hair', (0.02, 0.015, 0.012, 1), 0.6)
M_SHIRT = mat_basic('Shirt', (0.09, 0.25, 0.55, 1), 0.75); M_PANTS = mat_basic('Pants', (0.38, 0.32, 0.22, 1), 0.8); M_SHOE = mat_basic('Shoe', (0.04, 0.04, 0.04, 1), 0.5)
M_TSHIRT = mat_basic('TShirt', (0.9, 0.45, 0.05, 1), 0.7); M_TPANTS = mat_basic('TPants', (0.1, 0.12, 0.2, 1), 0.8)
M_BLACK = black(); M_WALL = mat_basic('Wall', (0.5, 0.48, 0.44, 1), 0.9)
M_GREEN = emit_m('Green', (0.1, 1.0, 0.4, 1), 10); M_RED = emit_m('Red', (1.0, 0.1, 0.08, 1), 10); M_BLUE = emit_m('Blue', (0.2, 0.55, 1.0, 1), 9)
M_PHONE = emit_m('Phone', (0.7, 0.85, 1.0, 1), 3.5); M_AMBER = emit_m('Amber', (1.0, 0.6, 0.15, 1), 8)

# ---- world: dark interior ----
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); bg = N(nt, 'ShaderNodeBackground'); bg.inputs['Color'].default_value = (0.05, 0.06, 0.09, 1); bg.inputs['Strength'].default_value = 1.0; wo = N(nt, 'ShaderNodeOutputWorld'); L(nt, bg.outputs['Background'], wo.inputs['Surface'])

# ---- geometry: building section, shaft, cabin ----
CX, CY, CZ = 0.95, 0.85, 2.3        # half width, half depth, height of cabin
LIFT_Z = 0.0
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); bpy.data.objects.remove(bpy.context.active_object)
# shaft walls (cross-section): back wall, side walls, floor slabs
cube('ShaftBack', 4.2, 0.2, 14, (0, 1.55, 3.5), M_CONC)
cube('ShaftL', 0.3, 3.4, 14, (-1.7, 0.0, 3.5), M_CONC); cube('ShaftR', 0.3, 3.4, 14, (1.7, 0.0, 3.5), M_CONC)
cube('SlabLow', 4.2, 3.4, 0.4, (0, 0.0, -0.45), M_CONC); cube('SlabHigh', 4.2, 3.4, 0.4, (0, 0.0, 5.0), M_CONC)
# rails
for sx in (-1.12, 1.12): cube('Rail', 0.06, 0.14, 14, (sx, 0.55, 3.5), M_STEEL)
# cabin (cutaway front)
cab = bpy.data.objects.new('Cab', None); sc.collection.objects.link(cab)
cube('CabFloor', 2 * CX, 2 * CY, 0.1, (0, 0, 0.0), M_FLOOR, 0.005, cab)
cube('CabCeil', 2 * CX, 2 * CY, 0.1, (0, 0, CZ), M_DARK, 0.005, cab)
cube('CabBackL', CX - 0.02, 0.06, CZ, (-CX / 2 - 0.5 * 0.0 - 0.0, CY, CZ / 2), M_STEEL, 0.003, cab).location = (-CX * 0.5 - 0.35 * (1 - sstep(59.2, 62.0, T) if T < 62 else 0) - 0.02 * 0, CY, CZ / 2)
cube('CabBackR', CX - 0.02, 0.06, CZ, (CX * 0.5, CY, CZ / 2), M_STEEL, 0.003, cab).location = (CX * 0.5 + 0.0, CY, CZ / 2)
cube('CabSideL', 0.06, 2 * CY, CZ, (-CX, 0, CZ / 2), M_STEEL, 0.003, cab); cube('CabSideR', 0.06, 2 * CY, CZ, (CX, 0, CZ / 2), M_STEEL, 0.003, cab)
cab.location = (0, 0, 0.05)
# door panels on back wall (two panels), slide apart
open_k = 0.0
if 28.6 < T < 35.4: open_k = 0.32 * sstep(29.2, 31.5, T) * (1 - sstep(33.8, 35.2, T))
if T >= 59.2: open_k = 0.78 * sstep(59.4, 61.4, T)
DW = 0.46
for sgn in (-1, 1):
    px = sgn * (DW / 2 + open_k * 0.9)
    p = cube('Door', DW, 0.05, 2.0, (px, CY - 0.07, 1.1), M_STEEL, 0.004, cab); p.location.z = 1.1
# lintel / back wall above door
cube('Lintel', 2 * CX - 0.04, 0.06, CZ - 2.1, (0, CY, 2.1 + (CZ - 2.1) / 2), M_STEEL, 0.003, cab)
# behind-door set: shaft wall (dark) or corridor (warm)
if T < 59.2:
    cube('BehindWall', 1.6, 0.05, 2.1, (0, CY + 0.35, 1.1), M_CONC); cube('BehindBlack', 3.0, 0.05, 3.0, (0, CY + 0.9, 1.5), M_BLACK)
else:
    cube('CorrFloor', 5, 3, 0.1, (0, CY + 1.6, 0.0), mat_basic('CorrF', (0.5, 0.45, 0.4, 1), 0.4)); cube('CorrBack', 5, 0.1, 3.2, (0, CY + 3.2, 1.55), mat_basic('CorrB', (0.85, 0.8, 0.7, 1), 0.9))
    bpy.ops.object.light_add(type='AREA', location=(0, CY + 2.0, 2.6)); lg = bpy.context.active_object; lg.data.energy = 220; lg.data.size = 2.2; lg.data.color = (1.0, 0.82, 0.6)
# floor number plate
for i, ch in enumerate('14'):
    bpy.ops.object.text_add(location=(-0.11 + i * 0.22, CY - 0.06, 2.22)); t_ = bpy.context.active_object; t_.data.body = ch; t_.data.size = 0.22; t_.data.extrude = 0.01; t_.rotation_euler = (math.radians(90), 0, math.radians(180)); t_.location = (0.11 - i * 0.22 + 0.0, CY - 0.05, 2.18); t_.data.materials.append(M_AMBER); t_.parent = cab
# control panel on back wall right + alarm button + emergency plate
cube('Panel', 0.2, 0.03, 0.55, (0.62, CY - 0.06, 1.15), M_DARK, 0.004, cab)
btn_press = 0.0
if 14.4 < T < 17.5: btn_press = 1.0 if 15.3 < T < 15.5 else 0.0
if 18.8 < T < 20.9: btn_press = 1.0 if int((T - 18.8) * 7) % 2 == 0 else 0.0
ab = cylz('AlarmBtn', 0.03, 0.02, (0.62, CY - 0.085 + 0.012 * btn_press, 1.32), M_RED if btn_press else mat_basic('AlarmOff', (0.5, 0.05, 0.04, 1), 0.3), (math.radians(90), 0, 0)); ab.parent = cab
cube('EmgPlate', 0.34, 0.01, 0.2, (-0.62, CY - 0.045, 1.35), mat_basic('Emg', (0.9, 0.9, 0.9, 1), 0.5, emit=(1, 1, 1, 1), emit_s=0.4), 0.002, cab)
cube('EmgBar', 0.28, 0.012, 0.03, (-0.62, CY - 0.052, 1.40), M_RED, 0, cab); cube('EmgBar2', 0.22, 0.012, 0.03, (-0.62, CY - 0.052, 1.32), M_BLACK, 0, cab)
# roof hatch
cube('Hatch', 0.5, 0.5, 0.02, (0, 0, CZ - 0.06), mat_basic('Hatch', (0.2, 0.2, 0.22, 1), 0.4, 1.0), 0.004, cab)
# vent grill top + air arrows (L8)
cube('Vent', 0.45, 0.2, 0.02, (0.55, -0.45, CZ - 0.06), M_DARK, 0.003, cab)
if 49.0 < T < 54.5:
    for k in range(4):
        ph = ((T - 49.0) * 0.7 + k * 0.25) % 1.0; y_ = lerp(0.0, 0.0, ph)
        a = cube('Air', 0.025, 0.025, 0.2, (0.55 - 0.04 * math.sin(ph * 6 + k), -0.45 + 0.0, CZ - 0.22 - ph * 0.9), M_BLUE, 0.0, cab)
# brakes on rails at cabin top (S1), highlighted green
for sx in (-1, 1):
    for z_ in (CZ + 0.06, 0.0 + 0.18):
        pulse = 1.0
        b_ = cube('Brake', 0.14, 0.28, 0.22, (sx * (CX + 0.12), 0.55, z_ + 0.05), M_DARK, 0.004, cab)
        if 7.3 < T < 12.8:
            g_ = cube('BrakeGlow', 0.03, 0.30, 0.24, (sx * (CX + 0.04), 0.55, z_ + 0.05), M_GREEN, 0.0, cab)
# cables up
for sx in (-0.3, 0.0, 0.3): cube('Cable', 0.02, 0.02, 12, (sx, 0.2, CZ + 6.0), M_DARK, 0.0, cab)
# staircase beside the lift (visible when doors open at the end)
for s in range(6): cube('Step', 1.2, 0.5, 0.12, (CX + 0.6 + s * 0.0, CY + 1.0 + s * 0.45, 0.2 + s * 0.2), M_CONC)

# ---- lights ----
bpy.ops.object.light_add(type='AREA', location=(0, 0, CZ - 0.12)); lamp = bpy.context.active_object; lamp.data.size = 0.9; lamp.data.color = (1.0, 0.95, 0.85); lamp.rotation_euler = (math.radians(180), 0, 0)
flick = 1.0
if T < 6.7:
    base = 1.0 - sstep(2.6, 2.8, T) * 0.0
    flick = 0.0 if (2.9 < T < 3.1 or 3.5 < T < 3.62 or 4.1 < T < 4.25 or 4.7 < T < 4.78) else 1.0
lamp.data.energy = 420 * flick + 6
bpy.ops.object.light_add(type='AREA', location=(0, -3, 1.6)); fill = bpy.context.active_object; fill.data.size = 3; fill.data.energy = 160; fill.rotation_euler = (math.radians(90), 0, 0); fill.data.color = (0.8, 0.88, 1.0)
if 54.7 < T < 59.2:
    bpy.ops.object.light_add(type='POINT', location=(0.3, -0.5, 1.2)); pl = bpy.context.active_object; pl.data.energy = 25; pl.data.color = (0.7, 0.85, 1.0)

# ---- characters ----
def build_man(name, shirt, pants, hair=True):
    d = {}
    root = bpy.data.objects.new(name + 'Root', None); sc.collection.objects.link(root); d['root'] = root
    d['torso'] = bpy.data.objects.new(name + 'Torso', None); sc.collection.objects.link(d['torso']); d['torso'].parent = root; d['torso'].location = (0, 0, 0.95)
    sph(name + 'Chest', 0.2, (0, 0, 0.3), shirt, (1.05, 0.55, 1.45), d['torso'])
    cylz(name + 'Hips', 0.17, 0.2, (0, 0, 0.02), pants, parent=d['torso']).scale = (1.05, 0.7, 1.0)
    d['neck'] = bpy.data.objects.new(name + 'Neck', None); sc.collection.objects.link(d['neck']); d['neck'].parent = d['torso']; d['neck'].location = (0, 0, 0.6)
    sph(name + 'Head', 0.15, (0, 0, 0.17), M_SKIN, (0.95, 0.95, 1.05), d['neck'])
    if hair: sph(name + 'Hair', 0.158, (0, -0.02, 0.21), M_HAIR, (0.97, 0.95, 0.8), d['neck'])
    M_W = mat_basic('EyeW', (0.95, 0.95, 0.95, 1), 0.2); M_P = mat_basic('EyeP', (0.02, 0.015, 0.01, 1), 0.2)
    for sx in (-1, 1):
        sph(name + 'EyeW', 0.028, (sx * 0.055, 0.125, 0.2), M_W, (1, 0.6, 1.1), d['neck']); sph(name + 'EyeP', 0.014, (sx * 0.055, 0.14, 0.2), M_P, (1, 0.6, 1), d['neck'])
        cube(name + 'Brow', 0.05, 0.012, 0.012, (sx * 0.055, 0.128, 0.245), M_HAIR, 0.004, d['neck'])
    sph(name + 'Nose', 0.02, (0, 0.148, 0.165), M_SKIN, (1, 1, 1), d['neck']); cube(name + 'Mouth', 0.05, 0.01, 0.01, (0, 0.14, 0.115), mat_basic('Mouth', (0.35, 0.08, 0.07, 1), 0.5), 0.003, d['neck'])
    sph(name + 'EarL', 0.03, (-0.145, 0.0, 0.17), M_SKIN, (0.5, 0.8, 1), d['neck']); sph(name + 'EarR', 0.03, (0.145, 0.0, 0.17), M_SKIN, (0.5, 0.8, 1), d['neck'])
    for s in (-1, 1):
        sh = bpy.data.objects.new(name + 'Sh', None); sc.collection.objects.link(sh); sh.parent = d['torso']; sh.location = (s * 0.23, 0, 0.5); d['sh' + str(s)] = sh
        cylz(name + 'UA', 0.045, 0.28, (0, 0, -0.14), shirt, parent=sh)
        el = bpy.data.objects.new(name + 'El', None); sc.collection.objects.link(el); el.parent = sh; el.location = (0, 0, -0.28); d['el' + str(s)] = el
        cylz(name + 'FA', 0.038, 0.26, (0, 0, -0.13), M_SKIN, parent=el); sph(name + 'Hand', 0.05, (0, 0, -0.28), M_SKIN, parent=el)
        hp = bpy.data.objects.new(name + 'Hp', None); sc.collection.objects.link(hp); hp.parent = d['torso']; hp.location = (s * 0.1, 0, 0.0); d['hp' + str(s)] = hp
        cylz(name + 'UL', 0.07, 0.45, (0, 0, -0.22), pants, parent=hp)
        kn = bpy.data.objects.new(name + 'Kn', None); sc.collection.objects.link(kn); kn.parent = hp; kn.location = (0, 0, -0.45); d['kn' + str(s)] = kn
        cylz(name + 'LL', 0.055, 0.44, (0, 0, -0.22), pants, parent=kn); cube(name + 'Shoe', 0.1, 0.24, 0.07, (0, 0.05, -0.47), M_SHOE, 0.01, kn)
    return d
def pose(d, px, py, yaw, lean=0.0, sit=0.0, arms=((0, 0), (0, 0)), head=(0.0, 0.0), z=0.0):
    d['root'].location = (px, py, z); d['root'].rotation_euler = (0, 0, yaw)
    d['torso'].location.z = lerp(0.95, 0.45, sit); d['torso'].rotation_euler = (lean, 0, 0)
    for k, s in enumerate((-1, 1)):
        d['sh' + str(s)].rotation_euler = (arms[k][0], 0, s * 0.08); d['el' + str(s)].rotation_euler = (arms[k][1], 0, 0)
        d['hp' + str(s)].rotation_euler = (lerp(0, -1.5, sit), 0, 0); d['kn' + str(s)].rotation_euler = (lerp(0, 1.6, sit), 0, 0)
    d['neck'].rotation_euler = (head[0], 0, head[1])

man = build_man('A', M_SHIRT, M_PANTS)
Y = 0.0
S = lambda a, b: sstep(a, b, T)
# default stance: facing camera (yaw=pi), at center
px, py, yaw, lean, sit, z = 0.0, 0.0, math.pi, 0.0, 0.0, 0.0
arms = [(0.05, 0.1), (0.05, 0.1)]; head = (0.0, 0.0)
bob = 0.012 * math.sin(T * 5)
if T < 6.7:
    yaw = math.pi + 0.0; head = (0.0, 0.4 * math.sin(T * 1.1)); lean = 0.03 * S(2.8, 3.2)
    if T > 2.9: arms = [(0.4 * S(2.9, 3.4) * 0 + 0.05, 0.1), (0.05, 0.1)]
elif T < 13.4:
    yaw = math.pi; head = (0.0, 0.0); arms = [(0.2, 0.3), (0.2, 0.3)]
    if T > 8.0: arms = [(-0.3 * math.sin((T - 8) * 2), 0.3), (-0.3 * math.sin((T - 8) * 2 + 1), 0.3)]
elif T < 21.4:
    yaw = 0.0; px, py = 0.25, 0.35; head = (0.0, 0.0)
    ex = 1.35 if (15.3 < T < 15.6 or (18.8 < T < 20.9 and int((T - 18.8) * 7) % 2 == 0)) else 1.15
    arms = [(0.1, 0.1), (ex, 1.2)]; px = 0.45
elif T < 28.0:
    yaw = math.pi; arms = [(0.1, 0.2), (1.2, 1.8)]; head = (0.45, 0.0) if T > 24 else (0.0, 0.0); py = 0.1
elif T < 35.1:
    yaw = 0.0; py = 0.45; arms = [(1.35, 0.3), (1.35, 0.3)]; lean = -0.05 * math.sin((T - 29) * 2.5)
    if 30.0 < T < 34.0: py = 0.45 - 0.03 * math.sin((T - 30) * 6)
elif T < 40.8:
    yaw = math.pi; head = (-0.9 * S(35.6, 36.4), 0.0); arms = [(2.6 * S(37.0, 38.0), 0.2), (2.6 * S(37.0, 38.0), 0.2)]; lean = -0.1 * S(36.5, 37.5)
elif T < 47.6:
    yaw = math.pi; z = 0.35 * S(41.5, 43.5) * (1 - S(44.5, 46.0)); head = (-0.5, 0.0); arms = [(2.8, 0.1), (2.8, 0.1)]
    if T > 44.5: arms = [(0.5, 0.3), (0.5, 0.3)]
elif T < 54.7:
    yaw = math.pi; px = -0.55; py = 0.4; sit = 1.0; arms = [(0.9, 1.6), (0.9, 1.6)]; head = (0.0, 0.0); lean = 0.04 * math.sin(T * 2.2)
elif T < 59.2:
    yaw = math.pi; px = -0.55; py = 0.4; sit = 1.0; arms = [(1.3, 1.6), (1.4, 1.7)]; head = (0.25, 0.0)
elif T < 63.9:
    yaw = math.pi; px = -0.4; py = 0.1; sit = 0.0; arms = [(0.1, 0.1), (0.1, 0.1)]; head = (0.0, 0.35 * S(60.0, 61.5))
else:
    yaw = math.pi; px = -0.4; py = 0.1; arms = [(0.1, 0.1), (0.4 * math.sin((T - 64) * 3), 0.9)]; head = (0.0, -0.25)
pose(man, px, py, yaw, lean, sit, tuple(arms), head, z + bob)
# phone in hand (L4, L9)
if 22.0 < T < 28.0 or 54.7 < T < 59.2:
    ph = cube('Phone', 0.07, 0.01, 0.15, (0, 0, 0), M_PHONE, 0.004)
    ph.parent = man['el1']; ph.location = (-0.02, 0.0, -0.28); ph.rotation_euler = (math.radians(-80), 0, 0)
    if T < 28.0: cube('NoNet', 0.05, 0.012, 0.01, (0, 0, 0), M_RED).parent = ph
# technician
if T >= 59.2:
    tech = build_man('B', M_TSHIRT, M_TPANTS)
    pose(tech, 0.25, CY + 1.5 - 0.5 * S(61.0, 63.0), 0.0 + math.pi, 0.0, 0.0, ((0.1, 0.1), (0.1, 0.1)) if T < 64.2 else ((0.1, 0.1), (1.2 * S(64.2, 64.8), 0.9)), (0.0, 0.0))
    tech['root'].rotation_euler = (0, 0, math.pi)
# danger marker (S7)
if 42.0 < T < 46.5:
    wt = cube('Warn', 0.5, 0.02, 0.5, (0, -1.2, 3.1), M_RED); wt.rotation_euler = (0, math.radians(45), 0); wt.scale = (1, 1, 1)
    cube('WarnBar', 0.08, 0.03, 0.3, (0, -1.19, 3.1), M_BLACK).rotation_euler = (0, 0, 0)

# ---- camera ----
cam = bpy.data.cameras.new('Cam'); cam.lens = 30; cam.dof.use_dof = True; cam.dof.aperture_fstop = 4.0; co = bpy.data.objects.new('Cam', cam); sc.collection.objects.link(co); sc.camera = co
tgt = bpy.data.objects.new('T', None); sc.collection.objects.link(tgt); cam.dof.focus_object = tgt
SHOTS = [
 (0.0, 6.71, (0.0, -5.2, 1.7), (0.0, -4.2, 1.5), (0, 0.4, 1.25), (0, 0.4, 1.2)),
 (6.71, 13.47, (0.0, -4.6, 2.2), (0.0, -3.6, 2.5), (0, 0.5, 2.3), (0, 0.5, 2.5)),
 (13.47, 18.63, (-1.0, -1.7, 1.45), (-0.6, -1.4, 1.4), (0.5, 0.8, 1.2), (0.55, 0.8, 1.25)),
 (18.63, 21.41, (-0.6, -1.4, 1.4), (-0.5, -1.2, 1.4), (0.55, 0.8, 1.25), (0.55, 0.8, 1.25)),
 (21.41, 28.0, (0.3, -1.8, 1.45), (0.1, -1.4, 1.4), (0.0, 0.0, 1.35), (0.0, 0.0, 1.3)),
 (28.0, 35.09, (0.0, -2.4, 1.4), (0.0, -2.0, 1.35), (0, 0.8, 1.15), (0, 0.8, 1.15)),
 (35.09, 40.77, (0.0, -2.4, 1.3), (0.0, -1.9, 1.7), (0, 0.0, 1.6), (0, 0.0, 2.0)),
 (40.77, 47.58, (0.0, -5.5, 1.8), (0.0, -4.8, 1.9), (0, 0.0, 1.6), (0, 0.0, 1.8)),
 (47.58, 54.74, (0.5, -2.5, 1.0), (0.3, -2.0, 0.9), (-0.3, 0.3, 0.8), (-0.4, 0.4, 0.8)),
 (54.74, 59.16, (0.3, -1.5, 0.95), (0.0, -1.1, 0.9), (-0.55, 0.4, 0.8), (-0.55, 0.4, 0.85)),
 (59.16, 64.2, (0.0, -1.9, 1.35), (0.0, -1.5, 1.3), (0, 1.0, 1.2), (0, 1.3, 1.25)),
 (64.2, 99.0, (0.0, -2.6, 1.3), (0.4, -3.6, 1.5), (0.0, 0.8, 1.2), (0.3, 1.0, 1.2)),
]
for s0, s1, c0, c1, t0, t1 in SHOTS:
    if s0 <= T < s1:
        k = min(1.0, (T - s0) / (s1 - s0)); k = k * k * (3 - 2 * k); co.location = V3(c0, c1, k); tgt.location = V3(t0, t1, k); break
c = co.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True); print('RENDERED', OUT)
