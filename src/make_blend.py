"""character.vrm -> character.fbx (T-pose, textures embedded, plain PBR) and character.blend (toon materials, outlines, helper bones that follow by constraints, idle pose).
python make_blend.py [fbx] [blend] [shot.png] [name=character]          name=... for another file; with HAIR=P in the environment it is character_ponytail (export_gltf.py has to be run before).  TEXDIR, OUTDIR as in export_gltf.py"""
import paths
import sys, os, json, struct, shutil, math, bpy, numpy as np
from mathutils import Matrix, Quaternion, Vector
ROOT = paths.ROOT; EX = os.environ.get('OUTDIR') or ROOT + 'export/'; TEX = os.environ.get('TEXDIR') or ROOT + 'textures/'; NM = next((x[5:] for x in sys.argv if x.startswith('name=')), 'character_ponytail' if os.environ.get('HAIR') == 'P' else 'character')
def read_json(fn):
    b = open(fn, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n])
def load():
    bpy.ops.wm.read_factory_settings(use_empty=True); tmp = EX + f'_import_{NM}.glb'; shutil.copy(EX + NM + '.vrm', tmp); bpy.ops.import_scene.gltf(filepath=tmp, bone_heuristic='TEMPERANCE'); os.remove(tmp)
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); arm.name = 'Student'; arm.data.name = 'Student'; arm.show_in_front = False; ms = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == arm]
    for o in [o for o in bpy.data.objects if o is not arm and o not in ms and o.type != 'EMPTY']: bpy.data.objects.remove(o)            # importer helper (bone shape)
    for im in list(bpy.data.images):                                     # use the lossless atlases instead of the jpegs in the vrm
        p = TEX + im.name.split('.')[0] + '.png'
        if os.path.exists(p): im.unpack(method='REMOVE') if im.packed_file else None; im.source = 'FILE'; im.filepath = p; im.reload(); im.pack()
    return arm, ms
def fbx(arm, ms):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in ms + [arm]]; bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(filepath=EX + NM + '.fbx', use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=False, path_mode='COPY', embed_textures=True, mesh_smooth_type='OFF', use_tspace=True, use_mesh_modifiers=False, use_armature_deform_only=False, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y')
SHADE = dict(Face=(.915, .765, .750), Body=(.905, .750, .735), Cloth=(.725, .738, .805), Hair=(.66, .66, .70), HairFront=(.66, .66, .70)); LINE = dict(Face=(.060, .014, .012), Body=(.115, .030, .026), Cloth=(.045, .045, .085), Hair=(.006, .006, .008), HairFront=(.006, .006, .008))
def toon(mat):
    k = mat.name.replace('M_', ''); nt = mat.node_tree; N, L = nt.nodes, nt.links; im = {n.image.name.split('_')[-1].split('.')[0]: n for n in N if n.type == 'TEX_IMAGE' and n.image}; nm = next((n for n in N if n.type == 'NORMAL_MAP'), None)
    for n in [n for n in N if n.type not in ('TEX_IMAGE', 'NORMAL_MAP')]: N.remove(n)
    base = im['BaseColor']; out = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); L.new(em.outputs[0], out.inputs[0]); mat.use_backface_culling = k in ('Face', 'Body', 'Cloth')
    if k == 'Eye': L.new(base.outputs[0], em.inputs[0]); return
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = (1, 1, 1, 1); s2 = N.new('ShaderNodeShaderToRGB'); bw = N.new('ShaderNodeRGBToBW'); cr = N.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position, e[1].position = (.03, .16) if k == 'Face' else (.30, .42) if k == 'Body' else (.26, .55); cr.color_ramp.interpolation = 'EASE'
    if nm is not None and 'Normal' in im: im['Normal'].image.colorspace_settings.name = 'Non-Color'; L.new(im['Normal'].outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], dif.inputs['Normal'])
    L.new(dif.outputs[0], s2.inputs[0]); L.new(s2.outputs[0], bw.inputs[0]); L.new(bw.outputs[0], cr.inputs[0]); fac = cr.outputs[0]
    if k == 'Face': up = N.new('ShaderNodeMath'); up.operation = 'MULTIPLY_ADD'; up.inputs[1].default_value = .55; up.inputs[2].default_value = .45; L.new(fac, up.inputs[0]); fac = up.outputs[0]          # the drawing lights the face almost flat
    def mix(mode, a, b, f):
        m = N.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = mode; (L.new(f, m.inputs[0]) if not isinstance(f, (int, float)) else setattr(m.inputs[0], 'default_value', f))
        for s, v in ((6, a), (7, b)): (setattr(m.inputs[s], 'default_value', (*v, 1.)) if isinstance(v, tuple) else L.new(v, m.inputs[s]))
        return m.outputs[2]
    lin = tuple(float(c) ** 2.2 for c in SHADE[k]); dark = mix('MULTIPLY', base.outputs[0], lin, 1.)
    if 'ORM' in im:
        im['ORM'].image.colorspace_settings.name = 'Non-Color'; sp = N.new('ShaderNodeSeparateColor'); L.new(im['ORM'].outputs[0], sp.inputs[0])
        if k in ('Face', 'Body'): iv = N.new('ShaderNodeMath'); iv.operation = 'MULTIPLY_ADD'; iv.inputs[1].default_value = -.94; iv.inputs[2].default_value = 1.; L.new(sp.outputs[2], iv.inputs[0]); mn = N.new('ShaderNodeMath'); mn.operation = 'MINIMUM'; L.new(fac, mn.inputs[0]); L.new(iv.outputs[0], mn.inputs[1]); fac = mn.outputs[0]     # neck stays in shade
    col = mix('MIX', dark, base.outputs[0], fac)
    if k.startswith('Hair') and 'ORM' in im: rg = N.new('ShaderNodeMath'); rg.operation = 'MULTIPLY'; rg.inputs[1].default_value = .10; L.new(sp.outputs[2], rg.inputs[0]); col = mix('ADD', col, (1., 1., 1.), rg.outputs[0])
    L.new(col, em.inputs[0])
    for i, n in enumerate(N): n.location = (220 * (i % 7) - 900, -260 * (i // 7) + 200)
def outline(o):
    k = o.material_slots[0].material.name.replace('M_', '')
    if k not in LINE: return
    m = bpy.data.materials.new('M_Line_' + k); m.use_nodes = True; N = m.node_tree.nodes; N.clear(); em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (*LINE[k], 1); ou = N.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(em.outputs[0], ou.inputs[0]); m.use_backface_culling = True; m.use_backface_culling_shadow = True
    try: m.surface_render_method = 'DITHERED'
    except Exception: pass
    at = next((a for a in o.data.attributes if a.name.upper().startswith('_OUTLINE')), None); vg = o.vertex_groups.new(name='outline_width'); n = len(o.data.vertices); w = np.ones(n, np.float32)
    if at is not None and at.domain == 'POINT': at.data.foreach_get('value', w)
    q = np.round(np.clip(w, 0, 1) * 20).astype(int)
    for v in np.unique(q): vg.add(np.nonzero(q == v)[0].tolist(), float(v) / 20, 'REPLACE')
    o.data.materials.append(m); s = o.modifiers.new('Outline', 'SOLIDIFY'); s.thickness = .0009; s.offset = 1.; s.use_flip_normals = True; s.use_rim = False; s.material_offset = 1; s.vertex_group = vg.name; s.thickness_vertex_group = 0.
AX = dict(X=Vector((1, 0, 0)), Y=Vector((0, 0, 1)), Z=Vector((0, -1, 0)))          # axes of the glTF nodes, which stand straight in the T pose, seen in Blender
def helpers(arm):
    """the helper bones at shoulder, elbow, forearm, hip and knee follow their joint by constraints, exactly like VRMC_node_constraint in the engines: a share of its whole turn, or of its turn around one axis only"""
    N = read_json(EX + NM + '.vrm')['nodes']; out = []
    for n in N:
        con = n.get('extensions', {}).get('VRMC_node_constraint', {}).get('constraint')
        if not con: continue
        (kind, k), = con.items(); pb = arm.pose.bones[n['name']]; src = N[k['source']]['name']; w = k['weight']; out.append(n['name'])
        c = pb.constraints.new('COPY_ROTATION' if kind == 'rotation' else 'TRANSFORM'); c.target = arm; c.subtarget = src; c.owner_space = 'LOCAL'
        if kind == 'rotation': c.target_space = 'LOCAL_OWNER_ORIENT'; c.mix_mode = 'REPLACE'; c.influence = w
        else:
            assert kind == 'roll', kind; own = lambda b: max((abs(v), i, 1. if v > 0 else -1.) for i, v in enumerate(arm.data.bones[b].matrix_local.to_3x3().transposed() @ AX[k['rollAxis']]))          # which axis of the bone that is, and its sign
            (ds, i, si), (do, j, sj) = own(src), own(pb.name); assert min(ds, do) > .9999, (src, pb.name); a, b = 'xyz'[i], 'xyz'[j]; to = math.pi * w * si * sj
            c.target_space = 'LOCAL'; c.map_from = c.map_to = 'ROTATION'; c.mix_mode_rot = 'REPLACE'; c.from_rotation_mode = 'SWING_TWIST_' + a.upper(); setattr(c, f'map_to_{b}_from', a.upper())
            for at, v in ((f'from_min_{a}_rot', -math.pi), (f'from_max_{a}_rot', math.pi), (f'to_min_{b}_rot', -to), (f'to_max_{b}_rot', to)): setattr(c, at, v)
    return out
def pose(arm, Q, hips=(0, 0, 0)):
    """glTF node rotations {bone: (x, y, z, w)} relative to the T pose, hips: shift in metres (glTF axes).  Helper bones are left to their constraints"""
    M = lambda q: Quaternion((q[3], q[0], -q[2], q[1])).to_matrix()          # the same turn, seen in Blender axes
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'; B = pb.bone.matrix_local.to_3x3(); q = Q.get(pb.name); pb.rotation_quaternion = (B.transposed() @ M(q) @ B).to_quaternion() if q is not None and not pb.constraints else Quaternion(); pb.location = (B.transposed() @ Vector((hips[0], -hips[2], hips[1]))) if pb.name == 'Hips' else (0, 0, 0)
def idle(arm):
    """the stored idle pose"""
    pose(arm, next(n['extras']['poses']['idle'] for n in read_json(EX + NM + '.vrm')['nodes'] if 'poses' in n.get('extras', {})))
def tidy(arm, help):
    """bones in groups: what one poses, what follows by itself (hidden), and what swings"""
    for nm, ok in (('Body', lambda n: n not in help and not n.startswith(('Hair', 'Bangs', 'Skirt'))), ('Helpers', lambda n: n in help), ('Hair', lambda n: n.startswith(('Hair', 'Bangs'))), ('Skirt', lambda n: n.startswith('Skirt'))):
        g = arm.data.collections.new(nm); [g.assign(b) for b in arm.data.bones if ok(b.name)]; g.is_visible = nm != 'Helpers'
    for g in [g for g in arm.data.collections if g.name not in ('Body', 'Helpers', 'Hair', 'Skirt')]: arm.data.collections.remove(g)
def stage():
    sc = bpy.context.scene
    for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try: sc.render.engine = e; break
        except Exception: pass
    sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x, sc.render.resolution_y = 900, 1400; sc.render.film_transparent = False; w = bpy.data.worlds.new('World'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; bg.inputs[0].default_value = (.90, .90, .89, 1); lp = nt.nodes.new('ShaderNodeLightPath'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value = .35; mr.inputs[4].default_value = 1.; nt.links.new(lp.outputs[0], mr.inputs[0]); nt.links.new(mr.outputs[0], bg.inputs[1])        # bright backdrop, dim fill light
    l = bpy.data.lights.new('Key', 'SUN'); l.energy = 3.2; l.angle = .05; lo = bpy.data.objects.new('Key', l); sc.collection.objects.link(lo); lo.rotation_euler = (math.radians(48), math.radians(-6), math.radians(-28)); lo.location = (-1.5, -2.5, 3)
    c = bpy.data.cameras.new('Camera'); c.lens = 85; co = bpy.data.objects.new('Camera', c); sc.collection.objects.link(co); co.location = (0, -5.6, .98); co.rotation_euler = (math.radians(88.6), 0, 0); sc.camera = co
if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('name=')] or ['fbx', 'blend']; arm, ms = load(); print('objects', [(o.name, len(o.data.vertices), len(o.data.shape_keys.key_blocks) if o.data.shape_keys else 0) for o in ms], 'bones', len(arm.data.bones), flush=True)
    if 'fbx' in a: fbx(arm, ms); print('fbx', round(os.path.getsize(EX + NM + '.fbx') / 1e6, 1), 'MB', flush=True)
    if 'blend' in a or any(x.endswith('.png') for x in a):
        for m in list(bpy.data.materials):
            if m.name.startswith('M_') and m.users: toon(m)
        for o in ms: outline(o)
        for o in ms: o.visible_shadow = o.name != 'HairFront'            # the fringe must not black out the eyes
        H = helpers(arm); idle(arm); tidy(arm, H); stage(); bpy.context.view_layer.update()
        for x in a:
            if x.endswith('.png'): bpy.context.scene.render.filepath = x; bpy.context.scene.render.resolution_percentage = 60; bpy.ops.render.render(write_still=True); bpy.context.scene.render.resolution_percentage = 100
        if 'blend' in a: bpy.context.scene.render.filepath = '//render.png'; bpy.ops.wm.save_as_mainfile(filepath=EX + NM + '.blend', compress=True); print('blend', round(os.path.getsize(EX + NM + '.blend') / 1e6, 1), 'MB', flush=True)
