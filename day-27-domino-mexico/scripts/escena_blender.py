"""Build and render the 3D domino scene in Blender 4.5."""
import bpy
import csv
import json
import math
import sys
from pathlib import Path
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

root = Path(__file__).resolve().parents[1]
output = root/"maps"
rows=list(csv.DictReader((root/"data/processed/domino-municipios.csv").open()))
rings=json.loads((root/"data/processed/base-escena.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine="BLENDER_WORKBENCH"
scene.display.shading.light="STUDIO"
scene.display.shading.studiolight_rotate_z=0.5
scene.display.shading.show_shadows=True
scene.display.shading.show_cavity=True
scene.display.shading.cavity_type="BOTH"
scene.display.shading.curvature_ridge_factor=1.2
scene.display.shading.curvature_valley_factor=1.0
scene.display.shading.show_specular_highlight=True
scene.display.shading.color_type="MATERIAL"
scene.display.shading.background_type="WORLD"
scene.display.render_aa="8"
scene.world=bpy.data.worlds.new("Fondo carbón")
scene.world.color=(.035,.052,.068)
scene.view_settings.view_transform="Standard"
scene.render.resolution_x=1080
scene.render.resolution_y=850
scene.render.resolution_percentage=100
scene.render.fps=12
scene.frame_start=1
scene.frame_end=112

def material(name,color):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    return m
base=material("Territorio",(.16,.22,.25))
colors=[material("Menos de 10 mil",(.34,.60,.63)),material("10–49 mil",(.36,.76,.74)),material("50–199 mil",(.70,.87,.77)),material("200–999 mil",(.99,.77,.35)),material("1 millón o más",(.98,.40,.23))]
spot=material("Puntos del dominó",(.07,.13,.16))
# Use a single planar mesh for bases, lightly raised and partitioned by state.
vertices=[]; faces=[]
for ring in rings:
    coords=[Vector((v[0],v[1],-.045)) for v in ring["xy"]]
    if len(coords)<3: continue
    triangles=tessellate_polygon([coords])
    for tri in triangles:
        first=len(vertices)
        vertices.extend([tuple(coords[k]) for k in tri] if isinstance(tri[0],int) else [tuple(v) for v in tri])
        faces.append((first,first+1,first+2))
mesh=bpy.data.meshes.new("Superficie de las 32 entidades")
mesh.from_pydata(vertices,[],faces); mesh.update()
obj=bpy.data.objects.new("Marco geoestadístico 2025",mesh);scene.collection.objects.link(obj);obj.data.materials.append(base)

# Thin upright tiles share one mesh per population class. Origin is the pivot at the bottom.
def tile_mesh(material_color):
    w=.095/2; d=.06/2
    verts=[(-d,-w,0),(d,-w,0),(d,w,0),(-d,w,0),(-d,-w,1),(d,-w,1),(d,w,1),(-d,w,1)]
    faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    # Dark pips on the broad face, with a horizontal dividing groove.
    for cz in (.28,.72):
        for cy in (-.021,.021):
            start=len(verts)
            verts.append((-d-.001,cy,cz))
            for i in range(8):
                a=2*math.pi*i/8
                verts.append((-d-.001,cy+.009*math.cos(a),cz+.038*math.sin(a)))
            for i in range(8): faces.append((start,start+1+i,start+1+(i+1)%8))
    mesh=bpy.data.meshes.new(material_color.name)
    mesh.from_pydata(verts,[],faces);mesh.update()
    mesh.materials.append(material_color);mesh.materials.append(spot)
    for p in mesh.polygons:
        if p.index>=6:p.material_index=1
    return mesh
meshes=[tile_mesh(c) for c in colors]
tiles=bpy.data.collections.new("2478 fichas municipales")
scene.collection.children.link(tiles)
for row in rows:
    pop=int(row["POBTOT"])
    cls=0 if pop<10000 else 1 if pop<50000 else 2 if pop<200000 else 3 if pop<1000000 else 4
    ob=bpy.data.objects.new(row["CVEGEO"]+" "+row["NOM_MUN"],meshes[cls])
    tiles.objects.link(ob)
    ob.location=(float(row["x_scene"]),float(row["y_scene"]),0)
    ob.scale.z=float(row["altura"])
    ob["poblacion_2025"]=pop
    start=int(row["inicio_caida"])
    ob.rotation_euler=(0,0,0)
    ob.keyframe_insert(data_path="rotation_euler",frame=1)
    ob.keyframe_insert(data_path="rotation_euler",frame=start)
    ob.rotation_euler.y=math.radians(82)
    ob.keyframe_insert(data_path="rotation_euler",frame=start+12)
    ob.keyframe_insert(data_path="rotation_euler",frame=112)

camera_data=bpy.data.cameras.new("Cámara ortográfica")
camera=bpy.data.objects.new("Cámara ortográfica",camera_data)
scene.collection.objects.link(camera)
# North is at the top of the frame; the tilt shows heights and the domino faces.
target=Vector((-.4,.4,.15))
camera.location=target+Vector((-12,-25,37))
camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
camera_data.type="ORTHO";camera_data.ortho_scale=36.8
scene.camera=camera
# Briefly zoom into central Mexico while the geographic wave arrives.
wide_target=target.copy()
direction=Vector((-12,-25,37))
for frame,focus,scale in [(1,wide_target,36.8),(15,wide_target,36.8),(45,Vector((3.0,-3.8,.2)),7.5),(77,Vector((3.0,-3.8,.2)),7.5),(96,wide_target,36.8),(112,wide_target,36.8)]:
    camera.location=focus+direction
    camera.rotation_euler=(focus-camera.location).to_track_quat("-Z","Y").to_euler()
    camera_data.ortho_scale=scale
    camera.keyframe_insert(data_path="location",frame=frame)
    camera.keyframe_insert(data_path="rotation_euler",frame=frame)
    camera_data.keyframe_insert(data_path="ortho_scale",frame=frame)
scene.frame_set(1)
scene.render.image_settings.file_format="PNG"
scene.render.filepath=str(output/"escena-inicial.png")
bpy.ops.wm.save_as_mainfile(filepath=str(output/"mexico-domino.blend"))
bpy.ops.render.render(write_still=True)
# Render the optional animation separately to allow a fast preview.
if "--animar" in sys.argv:
    scene.render.resolution_x=1080
    scene.render.resolution_y=850
    scene.display.render_aa="8"
    scene.render.image_settings.file_format="FFMPEG"
    scene.render.ffmpeg.format="MPEG4"
    scene.render.ffmpeg.codec="H264"
    scene.render.ffmpeg.constant_rate_factor="HIGH"
    scene.render.filepath=str(output/"escena-domino.mp4")
    bpy.ops.render.render(animation=True)
