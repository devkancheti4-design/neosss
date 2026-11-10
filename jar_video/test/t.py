import bpy, time
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
print("engines:", [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items])
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1, depth=2)
jar = bpy.context.object
m = bpy.data.materials.new("metal"); m.use_nodes = True
b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.25
b.inputs["Base Color"].default_value = (0.6, 0.65, 0.75, 1)
jar.data.materials.append(m)
bpy.ops.object.text_add(location=(-2.5, -1.5, 1.4)); t = bpy.context.object; t.data.body = "THE JAR"; t.data.extrude = 0.08
t.data.font = bpy.data.fonts.load("/System/Library/Fonts/Supplemental/Arial Black.ttf")
e = bpy.data.materials.new("glow"); e.use_nodes = True; nt = e.node_tree; nt.nodes.clear()
em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (0.2, 0.7, 1.0, 1); em.inputs[1].default_value = 6
out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], out.inputs[0]); t.data.materials.append(e)
bpy.ops.object.light_add(type='AREA', location=(3, -3, 5)); bpy.context.object.data.energy = 800
bpy.ops.object.camera_add(location=(0, -9, 2.5), rotation=(1.35, 0, 0)); sc.camera = bpy.context.object
w = sc.world or bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.01, 0.012, 0.02, 1)
try:
    sc.eevee.use_raytracing = True
except Exception as ex: print("no raytracing prop", ex)
sc.render.filepath = "//frame.png"
t0 = time.time(); bpy.ops.render.render(write_still=True); print("RENDER_SECONDS", round(time.time() - t0, 2), sc.render.engine)
