import bpy
import json
import math
import random
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

out = Path(__file__).resolve().parents[1] / 'output'
work = Path(__file__).resolve().parents[1] / 'build'
out.mkdir(exist_ok=True)
work.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'Laser-welded yttrium and Zr-2.5Nb'
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = .001
scene.unit_settings.length_unit = 'MILLIMETERS'
scene.render.engine = 'BLENDER_WORKBENCH'
scene.render.resolution_x = 1440
scene.render.resolution_y = 650
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.fps = 24
scene.frame_end = 1392
bpy.context.preferences.filepaths.save_version = 0
scene.view_settings.view_transform = 'Standard'
sh = scene.display.shading
sh.light = 'STUDIO'
sh.studio_light = 'paint.sl'
sh.color_type = 'MATERIAL'
sh.show_cavity = True
sh.cavity_type = 'BOTH'
sh.show_shadows = True
sh.show_specular_highlight = True
scene.render.film_transparent = True

def mat(name, color):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    return m

yt = mat('Yttrium | blue-green', (.065,.38,.43))
zr = mat('Zr–2.5Nb | slate', (.23,.30,.40))
weld = mat('Laser weld | brass', (.83,.43,.13))
plate = mat('Hydride platelets | orange', (.98,.30,.075))
solute = mat('Dissolved hydrogen | mint', (.19,.93,.75))

def cube(name, loc, dims, material, bevel):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if bevel:
        mod = obj.modifiers.new('Edge bevel', 'BEVEL')
        mod.width = bevel
        mod.segments = 3
        obj.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL')
    return obj

cube('Y | 10 × 5 × 1 mm', (-5,0,-.5), (10,5,1), yt,.1)
cube('Zr–2.5Nb | 6 × 5 × 1 mm', (3,0,-.5), (6,5,1), zr,.1)
cube('Weld marker | symbolic width', (0,0,-.43), (.24,4.98,1.04), weld,.06)
bpy.ops.object.camera_add(location=(-.55,-22,27))
cam = bpy.context.object
cam.rotation_euler = (Vector((-2,0,-.08))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type = 'ORTHO'
cam.data.ortho_scale = 20.4
scene.camera = cam
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        area.spaces.active.region_3d.view_perspective = 'CAMERA'
        area.spaces.active.shading.color_type = 'MATERIAL'
bpy.context.view_layer.update()
def project(x,y,z):
    p=world_to_camera_view(scene,cam,Vector((x,y,z)))
    return [p.x*1440,(1-p.y)*650]

def visibility(obj, start, stop):
    for frame, hidden in [(1, start != 1), (max(1,start-1), True), (start, False), (stop,False), (stop+1, True)]:
        obj.hide_render = hidden
        obj.hide_viewport = hidden
        obj.keyframe_insert(data_path='hide_render', frame=frame)
        obj.keyframe_insert(data_path='hide_viewport', frame=frame)

rng = random.Random(29)
phases = [
    ('weld',1,120),('charged',121,264),('hold',265,936),
    ('4h',937,1032),('8h',1033,1128),('16h',1129,1224),('32h',1225,1392),
]
profiles = [[0,10,16,23,23,26,27],[0,2,10,14,18,20,22],[0,3,6,8,12,17,17],[0,2,4,6,7,7,10],[0]*7]
# Reuse the same platelet sites in successive schematic cooled views.
sites = []
for station, peak in enumerate(profiles[0]):
    bank = []
    for _ in range(round(peak*.48)):
        x = min(5.84, station+rng.uniform(-.42,.42))
        y = rng.uniform(-2.19,2.19)
        bank.append((x,y,rng.uniform(.15,.31)))
    sites.append(bank)

for stage, counts in zip([phases[1],*phases[3:]],profiles):
    name, first, last = stage
    for station, (count, bank) in enumerate(zip(counts, sites)):
        for i, (x,y,length) in enumerate(bank[:round(count*.48)]):
            obj=cube(f'{name} | hydride {station}.{i}', (x,y,.026), (length,.045,.04),plate,.012)
            obj.rotation_euler.z = math.radians(28)
            visibility(obj,first,last)

def particle(name, x,y,z):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.075,location=(x,y,z))
    obj=bpy.context.object
    obj.name=name
    obj.data.materials.append(solute)
    return obj

for i in range(30):
    obj=particle(f'Post-charge dissolved H in Y {i+1}',rng.uniform(-9.6,-.5),rng.uniform(-2.2,2.2),.055)
    visibility(obj,121,264)

flows=[]
for i in range(62):
    x=rng.uniform(.36,5.7) if i<44 else rng.uniform(-8,-.5)
    y=rng.uniform(-2.15,2.15)
    z=.055
    if i < 35:
        endx = -min(8.5, rng.uniform(1.3,5.5) + (5.7-x)*.55)
    elif i < 44:
        endx = max(.23, x-rng.uniform(.2,1.1))
    else:
        endx = max(-9.6, x-rng.uniform(.4,2))
    endy=max(-2.22,min(2.22,y+rng.uniform(-.55,.55)))
    start=279+round(max(0,x)/5.7*180)+rng.randint(0,46)
    end=752+round(max(0,x)/5.7*163)+rng.randint(0,16)
    obj=particle(f'400 °C | dissolved H {i+1}',x,y,z)
    visibility(obj,265,936)
    for frame,loc in [(265,(x,y,z)),(start,(x,y,z)),(end,(endx,endy,z)),(936,(endx,endy,z))]:
        obj.location=loc
        obj.keyframe_insert(data_path='location',frame=frame)
    flows.append([project(x,y,z),project(endx,endy,z),start,end])

for stage,first,last in phases:
    scene.timeline_markers.new(stage,frame=first)
scene['Scientific scope'] = 'Hydride platelets are schematic and shown only after charging or cooling. Dissolved-H motion at 400 °C illustrates net transport and has no quantitative calibration. Cooled views report 0–6 mm on the Zr–2.5Nb side.'
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'diffusion-couple.blend'))
for stage,first,last in phases:
    if stage == 'hold':
        # Motion is composited from the same projected 3D paths for the presentation video.
        scene.frame_set(1)
    else:
        scene.frame_set(first)
    scene.render.filepath = str(work/(stage+'.png'))
    bpy.ops.render.render(write_still=True)
(work/'projection.json').write_text(json.dumps({'flows':flows,'axis':[project(v,-2.5,0) for v in [-10,-5,0,6]],'points':[project(v,2.5,0) for v in [-5,0,3]]}))
