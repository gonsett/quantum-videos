# uso: blender -b -P escena.py -- GLB ANG NOMBRE RES SAMPLES [ROTZ]
import bpy, math, sys, os
from mathutils import Vector
OUT=os.environ.get("OUT","C:/Users/Javier/AppData/Local/Temp/claude/s/639851365152/scratchpad/qc3d/giro/")
a=sys.argv[sys.argv.index('--')+1:]
GLB=a[0]; ANG=float(a[1]); NAME=a[2]; RES=int(a[3]); SAMP=int(a[4]); ROTZ=float(a[5]) if len(a)>5 else 0
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; C=sc.collection
bpy.ops.import_scene.gltf(filepath=GLB)
objs=[o for o in sc.objects if o.type=='MESH']
root=bpy.data.objects.new("pj",None); C.objects.link(root)
for o in sc.objects:
    if o.parent is None and o!=root: o.parent=root
bpy.context.view_layer.update()
pts=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box]
mn=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts)))
mx=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
H=1.42; s=H/(mx.z-mn.z); root.scale=(s,s,s)
cen=(mn+mx)/2; root.location=(-cen.x*s,-cen.y*s,-mn.z*s); root.rotation_euler.z=math.radians(ROTZ)
for o in objs:
    for sl in o.material_slots:
        m=sl.material
        if m and m.use_nodes:
            b=m.node_tree.nodes.get('Principled BSDF')
            if b: b.inputs['Roughness'].default_value=max(0.35,b.inputs['Roughness'].default_value)
    o.modifiers.new("ws",'WEIGHTED_NORMAL') if False else None
def mat(name,col,metal=0,rough=0.5,wood=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=col; b.inputs['Metallic'].default_value=metal; b.inputs['Roughness'].default_value=rough
    if wood:
        w=nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value=3; w.inputs['Distortion'].default_value=6; w.inputs['Detail'].default_value=8
        r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color=(0.035,0.016,0.007,1); r.color_ramp.elements[1].color=(0.13,0.06,0.025,1)
        nt.links.new(w.outputs['Fac'],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs['Base Color']); b.inputs['Coat Weight'].default_value=0.4
    return m
MET=mat("metalnegro",(0.03,0.03,0.03,1),1,0.35); WOOD=mat("nogal",(0.2,0.1,0.05,1),0,0.35,wood=True)
SCR=mat("pantalla",(0.01,0.01,0.012,1),0,0.08)
def box(n,loc,size,m,bev=0.01):
    bpy.ops.mesh.primitive_cube_add(location=loc); o=bpy.context.object; o.name=n; o.scale=(size[0]/2,size[1]/2,size[2]/2)
    bpy.ops.object.transform_apply(scale=True)
    if bev: mo=o.modifiers.new("b",'BEVEL'); mo.width=bev; mo.segments=4
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
DX=-1.0
box("tapa",(DX,-0.30,0.74),(0.75,1.5,0.045),WOOD,0.006)
for sy in(-1,1):
    for sx in(-1,1): box("pataesc",(DX+sx*0.32,-0.30+sy*0.68,0.36),(0.045,0.045,0.72),MET,0.004)
box("pie_mon",(DX-0.12,-0.30,0.775),(0.22,0.18,0.012),MET,0.004)
box("cuello",(DX-0.13,-0.30,0.95),(0.04,0.03,0.34),MET,0.006)
box("monitor",(DX-0.1,-0.30,1.12),(0.03,0.82,0.48),MET,0.006)
box("panel",(DX-0.084,-0.30,1.12),(0.002,0.79,0.45),SCR,0)
box("teclado",(DX+0.15,-0.30,0.772),(0.15,0.44,0.018),MET,0.004)
bpy.ops.mesh.primitive_plane_add(size=40); fl=bpy.context.object; fl.data.materials.append(mat("piso",(0.012,0.011,0.01,1),0,0.5))
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.004,0.004,0.005,1)
def luz(n,loc,e,col,size,tgt=(0,-0.1,0.8)):
    L=bpy.data.lights.new(n,'AREA'); L.energy=e; L.color=col; L.size=size; o=bpy.data.objects.new(n,L); C.objects.link(o); o.location=loc
    o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
piv_loc=Vector((-0.2,-0.1,0.75)); a_=math.radians(ANG)
def orb(r,ang,z): return (piv_loc.x+r*math.sin(ang), piv_loc.y-r*math.cos(ang), z)
# luces atadas a la cámara: key siempre de frente, rims dorados atrás
luz("key",orb(2.6,a_+0.7,3.0),170,(1,0.88,0.74),1.6)
luz("fill",orb(2.6,a_-1.0,1.4),70,(0.7,0.8,1),2.5)
luz("rimoro",orb(2.4,a_+math.pi-0.6,2.2),1100,(1,0.68,0.32),0.8)
luz("rim2",orb(2.4,a_+math.pi+0.6,1.8),800,(1,0.74,0.42),0.8)
luz("pantalla",(DX+0.05,-0.30,1.12),25,(0.6,0.75,1),0.5,tgt=(0,-0.1,1.1))
bpy.ops.mesh.primitive_plane_add(size=1); bg=bpy.context.object; bg.scale=(18,5,1)
bm=bpy.data.materials.new("fondo"); bm.use_nodes=True; nt=bm.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
em=nt.nodes.new('ShaderNodeEmission'); g=nt.nodes.new('ShaderNodeTexGradient'); g.gradient_type='SPHERICAL'
tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1.3,3,1)
nt.links.new(tc.outputs['Generated'],mp.inputs[0]); mp.inputs['Location'].default_value=(-0.15,-1.0,0)
cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=(0,0,0,1); cr.color_ramp.elements[1].color=(0.22,0.12,0.04,1)
nt.links.new(mp.outputs[0],g.inputs[0]); nt.links.new(g.outputs['Fac'],cr.inputs[0]); nt.links.new(cr.outputs[0],em.inputs[0])
nt.links.new(em.outputs[0],nt.nodes['Material Output'].inputs[0]); bg.data.materials.append(bm)
bg.location=(4*math.sin(a_+math.pi)+piv_loc.x, -4*math.cos(a_+math.pi)+piv_loc.y, 1.4); bg.rotation_euler=(math.pi/2,0,a_)
piv=bpy.data.objects.new("piv",None); C.objects.link(piv); piv.location=piv_loc
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); C.objects.link(cam); cam.data.lens=45
f_=max(0.0,-math.sin(a_)); cam.location=orb(3.4-0.3*f_,a_,1.05+1.9*f_**1.5); cam.rotation_euler=(piv.location-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.dof.use_dof=True; cam.data.dof.focus_object=piv; cam.data.dof.aperture_fstop=4
sc.camera=cam
r_=sc.render; r_.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=SAMP; sc.cycles.use_denoising=True
r_.resolution_x=int(os.environ.get('RESX',RES)); r_.resolution_y=RES; cam.data.sensor_fit='VERTICAL'; cam.data.sensor_height=36; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - High Contrast'
r_.filepath=OUT+NAME+".png"; bpy.ops.render.render(write_still=True)
