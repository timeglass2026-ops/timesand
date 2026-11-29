import bpy, math, sys, time
from mathutils import Vector
import os
OUT=os.environ.get("OUT","proba3d-out")
import os; os.makedirs(OUT,exist_ok=True)
ENG = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "CYCLES"
NF = int(sys.argv[sys.argv.index("--")+2]) if "--" in sys.argv else 3
SAMP=int(sys.argv[sys.argv.index("--")+4]) if "--" in sys.argv and len(sys.argv)>sys.argv.index("--")+4 else 16
RES = float(sys.argv[sys.argv.index("--")+3]) if "--" in sys.argv else 0.5
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
FPS=30; sc.render.fps=FPS

def mat(name, col, emit=0.0, rough=0.6):
    m = bpy.data.materials.new(name); m.use_nodes=True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col,1); b.inputs["Roughness"].default_value=rough
    if emit:
        b.inputs["Emission Color"].default_value=(*col,1); b.inputs["Emission Strength"].default_value=emit
    return m

SIL = mat("sil",(0.004,0.003,0.006),rough=0.9)
SIL.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value=0.15
def obj_add(o, m=None, parent=None):
    if m: o.data.materials.append(m)
    if parent: o.parent=parent
    for p in o.data.polygons: p.use_smooth=True
    return o

def capsule(name, length, r, m=SIL, parent=None):
    """segment hanging down from its origin (joint) along -Z"""
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=length, vertices=20, location=(0,0,-length/2))
    c = bpy.context.object; c.name=name
    bpy.ops.object.transform_apply(location=True)
    for z in (0,-length):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=20, ring_count=10, location=(0,0,z))
        s=bpy.context.object; obj_add(s,m); s.parent=c
    obj_add(c,m,parent); return c

def empty(name, loc, parent=None):
    e=bpy.data.objects.new(name,None); sc.collection.objects.link(e); e.location=loc
    if parent: e.parent=parent
    return e

class Person:
    def __init__(s, name, h=1.75, cap=False, hair=False):
        k=h/1.75; s.k=k
        s.root=empty(name,(0,0,0))
        s.hip=empty(name+"_hip",(0,0,0.95*k),s.root)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.17*k, location=(0,0,0.28*k)); t=bpy.context.object
        t.scale=(1,0.7,1.9); obj_add(t,SIL); t.parent=s.hip
        s.chest=empty(name+"_ch",(0,0,0.55*k),s.hip)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12*k, location=(0,0,0.20*k)); hd=bpy.context.object
        obj_add(hd,SIL); hd.parent=s.chest
        if cap:
            bpy.ops.mesh.primitive_cylinder_add(radius=0.125*k, depth=0.06*k, location=(0.03*k,0,0.29*k)); c=bpy.context.object
            c.scale=(1.25,1,1); obj_add(c,SIL); c.parent=s.chest
        if hair:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.08*k, location=(-0.1*k,0,0.18*k)); c=bpy.context.object
            obj_add(c,SIL); c.parent=s.chest
        s.limbs={}
        for side,y in (("L",0.2),("R",-0.2)):
            sh=empty(name+"sh"+side,(0,y*k,0.02*k),s.chest)
            ua=capsule(name+"ua"+side,0.30*k,0.05*k,parent=sh); 
            el=empty(name+"el"+side,(0,0,-0.30*k),ua)
            la=capsule(name+"la"+side,0.28*k,0.045*k,parent=el)
            hp=empty(name+"hp"+side,(0,y*0.5*k,0),s.hip)
            th=capsule(name+"th"+side,0.45*k,0.075*k,parent=hp)
            kn=empty(name+"kn"+side,(0,0,-0.45*k),th)
            sn=capsule(name+"sn"+side,0.45*k,0.06*k,parent=kn)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07*k, location=(0.07*k,0,-0.47*k)); f=bpy.context.object
            f.scale=(1.7,0.8,0.6); obj_add(f,SIL); f.parent=sn
            s.limbs[side]=dict(sh=sh,el=el,hp=hp,kn=kn)
    def pose(s, fr, x, y, face, run=0.0, phase=0.0, kick=0.0, jump=0.0, arms_up=0.0):
        """run 0..1 speed, kick 0..1 (right leg swing), all continuous -> smooth"""
        k=s.k; ph=phase
        bob = abs(math.sin(ph))*0.06*run*k + jump
        s.root.location=(x,y,bob); s.root.rotation_euler=(0,0,face)
        s.hip.rotation_euler=(0,0.12*run,0)
        s.chest.rotation_euler=(0,0.10*run - 0.15*kick,0.15*math.sin(ph)*run)
        for side,sg in (("L",1),("R",-1)):
            L=s.limbs[side]; sw=math.sin(ph)*sg
            th=-0.75*run*sw; knee=0.9*run*max(0,math.sin(ph+sg*1.4)*sg)+0.15*run
            if side=="R" and kick>0:
                a=math.sin(kick*math.pi); th = th*(1-a) + (-1.3*math.sin(kick*math.pi*1.0) + 0.6*(1-kick))*a
                knee = knee*(1-a) + 0.9*max(0,1-kick*1.6)*a
            if jump>0: th=-0.5; knee=1.0
            L["hp"].rotation_euler=(0,th,0); L["kn"].rotation_euler=(0,knee,0)
            arm=0.8*run*sw; up=arms_up
            L["sh"].rotation_euler=(sg*0.25*up,arm*(1-up)+(-2.8)*up,0)
            L["el"].rotation_euler=(0,-0.9*run-0.2,0)
        for o in [s.root,s.hip,s.chest]+[v for L in s.limbs.values() for v in L.values()]:
            o.keyframe_insert("location" if o is s.root else "rotation_euler",frame=fr)
            if o is s.root: o.keyframe_insert("rotation_euler",frame=fr)

# --- world: sunset sky
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True
nt=w.node_tree; bg=nt.nodes["Background"]
tc=nt.nodes.new("ShaderNodeTexCoord"); sep=nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"],sep.inputs[0])
cr=nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(sep.outputs[2],cr.inputs[0])
el=cr.color_ramp.elements; el[0].position=0.0; el[0].color=(1.0,0.55,0.12,1); el[1].position=0.45; el[1].color=(0.10,0.05,0.22,1)
for p,c in ((0.04,(1.0,0.38,0.10,1)),(0.12,(0.85,0.22,0.25,1)),(0.25,(0.38,0.12,0.38,1))):
    e=el.new(p); e.color=c
nt.links.new(cr.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=1.6
bpy.ops.mesh.primitive_uv_sphere_add(radius=9,location=(4,140,9)); sunb=bpy.context.object
sm=mat("sunm",(1.0,0.75,0.35),emit=25.0); obj_add(sunb,sm)
# ground
bpy.ops.mesh.primitive_plane_add(size=200); g=bpy.context.object; obj_add(g, mat("grass",(0.03,0.07,0.02),rough=0.95))
# sun lamp
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(-84),0,math.radians(-3))); sun=bpy.context.object
sun.data.energy=5.0; sun.data.color=(1,0.62,0.35); sun.data.angle=math.radians(2)
# goal
GM=mat("white",(0.9,0.9,0.9))
for yy in (-1.8,1.8):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.05,depth=2.0,location=(7,yy,1.0)); obj_add(bpy.context.object,GM)
bpy.ops.mesh.primitive_cylinder_add(radius=0.05,depth=3.6,location=(7,0,2.0),rotation=(math.radians(90),0,0)); obj_add(bpy.context.object,GM)
# trees in back
import random; random.seed(3)
TM=mat("tree",(0.03,0.06,0.03))
for i in range(22):
    x=random.uniform(-25,35); yb=random.uniform(22,45)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.25,depth=3,location=(x,yb,1.5)); obj_add(bpy.context.object,SIL)
    R=random.uniform(1.8,3.0)
    for j in range(5):
        bpy.ops.mesh.primitive_ico_sphere_add(radius=R*random.uniform(0.55,0.8),subdivisions=3,location=(x+random.uniform(-R,R)*0.6,yb+random.uniform(-1,1),3.2+R*random.uniform(0.3,1.0)))
        o=bpy.context.object; obj_add(o,TM); md=o.modifiers.new("d","DISPLACE"); tx=bpy.data.textures.new("n%d%d"%(i,j),"CLOUDS"); tx.noise_scale=0.6; md.texture=tx; md.strength=0.5
# ball
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11,segments=24,ring_count=12); ball=bpy.context.object; obj_add(ball,mat("ball",(0.95,0.95,0.9),emit=0.6))

dad=Person("dad",1.8,cap=True); kid=Person("kid",1.2,hair=True); kid2=Person("kid2",1.1)
T=4.0; N=int(T*FPS)
def lerp(a,b,u): return a+(b-a)*u
def ease(u): return u*u*(3-2*u)
for f in range(N+1):
    t=f/FPS
    # kid runs with ball toward goal, passes to dad at t=1.5, dad kicks at t=2.6 into goal
    kx=lerp(-6,0.5,ease(min(t/1.6,1))); kid.pose(f+1,kx,-0.6,0,run=1.0 if t<1.6 else max(0,1-(t-1.6)*2),phase=t*11,kick=min(1,max(0,(t-1.25)/0.35)) if t<1.6 else 0, arms_up=ease(min(1,max(0,(t-3.0)/0.4))))
    dx=lerp(-1,2.2,ease(min(1,max(0,(t-1.0)/1.6)))); dad.pose(f+1,dx,0.5,0,run=0.8 if 1.0<t<2.6 else 0.15,phase=t*9,kick=min(1,max(0,(t-2.3)/0.4)) if t<2.75 else 0, jump=0.25*max(0,math.sin(min(1,max(0,(t-3.0)/0.6))*math.pi)), arms_up=ease(min(1,max(0,(t-2.9)/0.3))))
    k2x=lerp(-4,-1.5,ease(min(1,t/3))); kid2.pose(f+1,k2x,-2.2,0.3,run=0.9 if t<3 else 0,phase=t*12+1, jump=0.3*abs(math.sin(max(0,t-3.0)*6)) if t>3 else 0, arms_up=1.0 if t>3 else 0)
    # ball
    if t<1.5: bx=kx+0.35; by=-0.6; bz=0.11; spin=t*20
    elif t<2.5:
        u=(t-1.5)/1.0; bx=lerp(1.0,dx+0.35,u); by=lerp(-0.6,0.5,u); bz=0.11+0.6*math.sin(u*math.pi)
    else:
        u=min(1,(t-2.5)/0.6); bx=lerp(2.55,6.9,u); by=lerp(0.5,0.8,u); bz=0.11+1.4*math.sin(u*math.pi*0.85)
    ball.location=(bx,by,bz); ball.rotation_euler=(0,t*15,0); ball.keyframe_insert("location",frame=f+1); ball.keyframe_insert("rotation_euler",frame=f+1)
# camera: low, slowly tracking
cd=bpy.data.cameras.new("cam"); cd.lens=34; cam=bpy.data.objects.new("cam",cd); sc.collection.objects.link(cam); sc.camera=cam
for f in range(0,N+1,5):
    t=f/FPS; cx=lerp(-4,3.5,ease(t/T)); cam.location=(cx,-6.0,0.7); 
    tgt=Vector((cx+0.8,0,2.1)); d=tgt-cam.location; cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); cam.keyframe_insert("location",frame=f+1); cam.keyframe_insert("rotation_euler",frame=f+1)
for fc in (cam.animation_data.action.fcurves if hasattr(cam.animation_data.action,"fcurves") else []):
    for kp in fc.keyframe_points: kp.interpolation="BEZIER"

sc.frame_start=1; sc.frame_end=N+1
r=sc.render; r.resolution_x=1080; r.resolution_y=1920; r.resolution_percentage=int(RES*100)
r.engine=ENG
if ENG=="CYCLES" and os.environ.get("TG_DEVICE","CPU")!="CPU":
    pr=bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type=os.environ["TG_DEVICE"]; pr.get_devices()
    for d in pr.devices: d.use=True
    print("devices",[(d.name,d.type) for d in pr.devices])
if ENG=="CYCLES":
    sc.cycles.samples=SAMP; sc.cycles.use_denoising=True; sc.cycles.device=("CPU" if os.environ.get("TG_DEVICE","CPU")=="CPU" else "GPU"); sc.cycles.max_bounces=3
r.use_motion_blur=True
try: sc.view_settings.view_transform="AgX"; sc.view_settings.look="AgX - Medium High Contrast"
except Exception: pass
r.image_settings.file_format="PNG"; r.filepath=OUT+"/f_"
step=max(1,N//NF) if NF<N else 1
t0=time.time()
for i,f in enumerate(range(1,N+2,step)):
    sc.frame_set(f)
    if os.path.exists(OUT+f"/{ENG}_{f:04d}.png") and NF>=N: continue
    r.filepath=OUT+f"/{ENG}_{f:04d}.png"; bpy.ops.render.render(write_still=True)
    if i+1>=NF: break
print("TIME/frame",ENG,(time.time()-t0)/NF)
