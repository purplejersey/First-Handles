"""First Handles • static head study. Run in a fresh Blender background process.
blender -b --factory-startup --python-exit-code 1 -P tools/sculpt/head.py -- front turn side back
"""
from pathlib import Path
import os
import sys
from math import sin, cos, radians, pi
import bpy
import numpy as np
from mathutils import Vector

if not bpy.app.background:
    raise RuntimeError("Use background mode to protect open projects.")
bpy.ops.wm.read_factory_settings(use_empty=True)
root = Path(__file__).resolve().parents[2]
out = Path(os.getenv('FH_OUTPUT', root / 'Avatar Studio'))
out.mkdir(exist_ok=True)
scene = bpy.context.scene
scene.name = "First Handles | 13 • Form study"
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = .1

# Design coordinates measured in the original 249 x 419 front illustration.
# x is relative to facial midline, y down from crown, d out towards viewer.
EYE = 41
NOSE = 1.0
SMILE = 8
JAW = 1.0
def material(name, color, rough=.68):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    bs = mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*color, 1)
    bs.inputs['Roughness'].default_value = rough
    return mat

clay = material('Warm clay', (.67,.386,.26))
lip = material('Clay • lip planes', (.59,.183,.142))
crease = material('Recess', (.102,.041,.027))
brow = material('Brow guide', (.26,.109,.052))
white = material('Porcelain', (.71,.665,.625), .38)
iris = material('Slate', (.082,.15,.164), .27)
pupil = material('Ink', (.009,.012,.016), .22)
catch = material('Reflection', (1,1,1), .1)
hair = material('Copper clay', (.37,.078,.018))
def group(name):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col

base = group('01   Head and neck')
details = group('02   Facial landmarks')
cap = group('03   Hair silhouette • removable')
stage = group('04   Studio')
def world(x,y,d):
    return (x/150, -d/150, (174-y)/150)

def surface(name, col, mat, xyz, wrap=True, closed=False, flip=False, smooth=0):
    pts = np.stack(np.broadcast_arrays(*world(*xyz)), axis=-1)
    h,w,_ = pts.shape
    idx = np.arange(h*w).reshape(h,w)
    a = idx[:-1] if wrap else idx[:-1,:-1]
    b = np.roll(idx[:-1],-1,axis=1) if wrap else idx[:-1,1:]
    faces = np.stack((a,b,b+w,a+w),axis=-1).reshape(-1,4)
    if flip:
        faces = faces[:,::-1]
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(h*w)
    mesh.vertices.foreach_set('co', np.ascontiguousarray(pts,dtype='f').ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set('vertex_index', np.ascontiguousarray(faces,dtype='i').ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set('loop_start', np.arange(0,faces.size,4,dtype='i'))
    mesh.update()
    if closed:
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(mesh)
        # Fan caps keep the tiny ends of the sculpt and locks triangulated.
        bm.verts.ensure_lookup_table()
        vertices=list(bm.verts)
        for start in (0,(h-1)*w):
            rim=[vertices[start+i] for i in range(w)]
            center=bm.verts.new(sum((v.co for v in rim),Vector())/w)
            if name.startswith('Head |'):
                center.co.z += (.003 if start==0 else -.002)
            for a,b in zip(rim,rim[1:]+rim[:1]):
                bm.faces.new((a,b,center))
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name,mesh)
    col.objects.link(obj)
    if smooth:
        mod=obj.modifiers.new('Soften','SUBSURF')
        mod.levels=mod.render_levels=smooth
    return obj

def stroke(name,mat,coords,radius):
    path=bpy.data.curves.new(name,'CURVE')
    path.dimensions='3D'
    path.bevel_depth=1/150
    path.bevel_resolution=3
    path.use_fill_caps=True
    spline=path.splines.new('POLY')
    pts=np.stack(np.broadcast_arrays(*world(*coords)),axis=-1)
    spline.points.add(len(pts)-1)
    for p,co,r in zip(spline.points,pts,np.broadcast_to(radius,len(pts))):
        p.co=(*co,1)
        p.radius=max(.02,r)
    obj=bpy.data.objects.new(name,path)
    details.objects.link(obj)
    path.materials.append(mat)
    return obj

# Cubic Hermite sections avoid hard transitions between measured stations.
def spline(y,keys):
    t,*vals=np.array(keys,dtype=float).T
    i=np.clip(np.searchsorted(t,y)-1,0,len(t)-2)
    h=t[i+1]-t[i]
    a=np.clip((y-t[i])/h,0,1)
    for v in vals:
        m=np.gradient(v,t)
        yield (v[i]*(1+2*a)+m[i]*h*a)*(1-a)**2 + (v[i+1]*(3-2*a)-m[i+1]*h*(1-a))*a*a

# height, half-width, face, back of skull, lift at nape
skull=[
 (27,2.5,2.6,-3,0),(29,21,23,-26,0),(41,55,61,-67,0),
 (64,82,91,-104,0),(103,100,109,-124,0),(140,102,114,-129,0),
 (169,98,112,-126,0),(191,96,106,-119,0),(213,93,107,-109,0),
 (242,87,106,-87,0),(268,79,105,-60,5),(286,69,102,-38,12),
 (302,48,102,-13,19),(315,31,96,10,24),(320,22,89,20,26),
 (323,15,77,29,28),(325,1,50,47,30)]

def g(x,w):
    return np.exp(-(x/w)**2)

def smile(x):
    return 273-SMILE*(x/38)**2 + .8*g(x,6)

def lids(u):
    span=np.maximum(0,1-u*u)**.72
    line=191.5-1.7*u
    return line-9.0*span, line+5.5*span

def cornea(u,y):
    return 106-4*u-6*u*u-.018*(y-189)**2

def feature(x,y):
    a=np.abs(x)
    u=(a-EYE)/22
    # Forehead, brow arch, cheeks and muzzle.
    z=3*g(a-43,34)*g(y-168+.055*a,10)-8*g(u,1.09)*g(y-189,15)
    z+=6*g(a-54,37)*g(y-220,31)+4*g(a,43)*g(y-261,21)
    z-=2.4*g(a-67,17)*g(y-253,25)
    # Soft bridge, bulb, alae, nostril recess and philtrum.
    z+=NOSE*(13*g(x,14)*g(y-218,33)+17*g(x,15)*g(y-235,12)
             +10*g(a-16,7)*g(y-240,8)+6*g(x,6)*g(y-244,6)
             -2.4*g(a-12,4)*g(y-244,2.5)-2*g(a-23,3)*g(y-241,6))
    z+=1.55*g(a-5,3.2)*g(y-256,8)
    line=smile(x)
    mask=np.maximum(0,1-(a/39)**2)
    z+=mask*(4.5*g(y-line+4,5)+5.9*g(y-line-4.3,6)-2.4*g(y-line,1.55))
    z-=2.35*g(a-37,6)*g(y-265,6)+2.0*g(x,26)*g(y-287,8)
    z+=2.65*g(x,31)*g(y-302,16)
    return z

def face(x,y):
    w,f,r,_=spline(y,skull)
    c=np.sqrt(np.maximum(0,1-(x/w)**2))
    return depth(x,y,c,f,r)

def depth(x,y,c,f,r):
    # Front quadrants flattened across the cheekbones.
    z=r+(f-r)*(.5+.5*c+.13*c*(1-c*c))
    weight=np.clip(c*3,0,1)
    z+=weight*feature(x,y)
    u=(np.abs(x)-EYE)/22
    top,bottom=lids(u)
    edge=np.maximum(top-y,y-bottom)
    edge=np.hypot(np.maximum(edge,0),22*np.maximum(0,np.abs(u)-1))
    mask=g(edge,9)*weight
    lid=cornea(u,y)+1.1+1.15*g(edge-1.8,2)-1.25*g(y-top+5,1.7)
    return z+(lid-z)*mask

def angle(n):
    return np.arange(n)[None,:]*(2*pi/n)

# Optional, editable color guide on the sculpt's vertices. No photographic input.
def guide(obj,rgb):
    mesh=obj.data
    layer=mesh.color_attributes.new(name='Study',type='FLOAT_COLOR',domain='POINT')
    rgba=np.ones((len(mesh.vertices),4),dtype=np.float32)
    rgba[:-2,:3]=rgb.reshape(-1,3)
    rgba[-2:,:3]=rgb[[0,-1]].mean(axis=1)
    layer.data.foreach_set('color',rgba.ravel())
    mat=mesh.materials[0].copy()
    mesh.materials[0]=mat
    tree=mat.node_tree
    colors=tree.nodes.new('ShaderNodeVertexColor')
    colors.layer_name=layer.name
    colors.location=(-350,250)
    tree.links.new(colors.outputs[0],tree.nodes.get('Principled BSDF').inputs['Base Color'])

def complexion(obj,x,y,c):
    a=np.abs(x)
    warm=g(a-52,31)*g(y-218,23)+.84*g(a,20)*g(y-236,15)
    eyes=g(a-EYE,26)*g(y-188,16)
    ochre=g(a,46)*g(y-262,22)
    front=np.maximum(0,c)
    rgb=np.array([.68,.37,.246])+(
        warm[...,None]*[.07,-.1,-.055]+eyes[...,None]*[-.055,-.067,-.03]
        +ochre[...,None]*[.02,-.029,-.02])*front[...,None]
    rng=np.random.default_rng(131)
    specks=np.zeros_like(x)
    for i in range(150):
        px=rng.uniform(-73,73)
        py=rng.normal(213-.09*abs(px),6)
        size=rng.uniform(.52,1.28)
        # Only evaluate near this spot.
        rows=np.abs(y[:,0]-py)<4
        specks[rows]+=rng.uniform(.13,.48)*g(x[rows]-px,size)*g(y[rows]-py,size)
    rgb*=1-np.clip(specks*front,0,.58)[...,None]*[.68,1,1]
    guide(obj,rgb)


def build_head():
    t=angle(480)
    y=np.linspace(27,325,355)[:,None]
    w,f,r,lift=spline(y,skull)
    x=w*np.sin(t)*(1+(JAW-1)*g(y-278,27))
    c=np.cos(t)
    z=depth(x,y,c,f,r)
    # Lift underside into the jaw hinge.
    yy=y-lift*np.clip((90-z)/83,0,1)**1.6
    head=surface('Head | continuous facial surface',base,clay,(x,yy,z),closed=True)
    complexion(head,x,y,c)
    y=np.linspace(212,410,48)[:,None]
    w,d,offset=spline(y,[(212,55,55,-20),(265,51,60,-13),(316,46,55,-6),
                         (365,51,59,-14),(392,71,68,-18),(410,84,73,-19)])
    surface('Neck | collar attachment',base,clay,(w*np.sin(t),y,d*np.cos(t)+offset),closed=True)

def build_ear(side):
    t=angle(80)
    r=np.linspace(.002,1,32)[:,None]
    u=r*np.cos(t)
    v=r*np.sin(t)
    offset=3+8*g(r-.85,.11)+5*g(r-.50-.14*v,.115)-6*g(u+.15,.24)*g(v-.12,.36)
    offset+=5*g(u+.49,.19)*g(v-.16,.22)+7*g(v-.75,.32)-4*r**9
    x=side*(94+15*u*(1-.18*v)-6*v+offset*.64)
    y=206+36*v
    d=5-13*u+offset*.94+4*v
    ear=surface('Pinna',base,clay,(x,y,d),flip=side>0)
    solid=ear.modifiers.new('Ear thickness','SOLIDIFY')
    solid.thickness=.031
    solid.offset=-.6
    bevel=ear.modifiers.new('Rounded helix','BEVEL')
    bevel.width=.012
    bevel.segments=3

def build_eye(side):
    u=np.linspace(-.999,.999,81)[None,:]
    top,bottom=lids(u)
    x=side*(EYE+22*u)
    y=top+(bottom-top)*np.linspace(0,1,27)[:,None]
    def shell(u,y):
        return cornea(u,y)+1.5+.55*g(u,.55)*g(y-189,9)
    surface('Eye | aperture',details,white,(x,y,shell(u,y)),wrap=False,flip=side>0)
    for name,mat,radius,offset,dx,dy in [
        ('Limbus',pupil,9,.08,0,0),('Iris',iris,7.6,.16,0,0),
        ('Pupil',pupil,5.45,.24,0,0),('Catchlight',catch,1.25,.38,-side*3.4,-3.6)]:
        r=np.linspace(.001,radius,14)[:,None]
        t=angle(80)
        a=(r*np.cos(t)+dx)/22
        b=189+dy+r*np.sin(t)
        high,low=lids(a)
        b=np.clip(b,high,low)
        surface(name,details,mat,(side*(EYE+22*a),b,shell(a,b)+offset),flip=side<0)
    u=u.ravel()
    for high,line in enumerate([bottom.ravel(),top.ravel()]):
        z=shell(u,line)
        coords=(x.ravel(),line,z)
        stroke('Lid rim',clay,coords,(1.25 if high else .97)*(1-u*u)**.36)
        if high:
            stroke('Upper lash',crease,(x.ravel(),line+.42,z+.94),1.04*(1-u*u)**.5)
    x=side*(44+26*u)
    y=171-3.5*(1-u*u)-1.4*u
    stroke('Brow',brow,(x,y,face(x,y)-.48),2.8*(1-u*u)**.6*(1-.35*u))

def build_mouth():
    x=np.linspace(-37,37,129)[None,:]
    mask=np.maximum(0,1-(x/37)**2)
    mid=smile(x)
    top=mid-(6+1.7*g(np.abs(x)-8,6))*mask**.72
    bottom=mid+10*mask**1.15
    y=top+(bottom-top)*np.linspace(0,1,19)[:,None]
    surface('Lip planes',details,lip,(x,y,face(x,y)+.36),wrap=False,flip=True)
    stroke('Smile',crease,(x.ravel(),mid.ravel(),face(x,mid).ravel()+.75),.45+.52*mask.ravel())
    for side in (-1,1):
        t=np.linspace(-1,1,36)
        a=side*(12+4.6*t)
        b=244-1.25*(1-t*t)-.55*t
        stroke('Nostril',crease,(a,b,face(a,b)+.35),1.04*(1-t*t)**.55)

build_head()
for side in (-1,1):
    build_ear(side)
    build_eye(side)
build_mouth()


# A separate, removable study of the outer hairstyle. Each lock follows a
# spherical arc from the part to its tip with a ridged, tapered cross-section.
def hairline(t):
    a=np.arccos(np.cos(t))
    y,=spline(a,[(0,125),(.82,121),(1.03,131),(1.26,185),
                  (1.5,163),(1.75,171),(2.03,216),(2.58,231),(pi,243)])
    return np.arccos((138-y)/132)

def scalp(t,p,h=0):
    return ((109+h)*np.sin(t)*np.sin(p),
            138-(132+h)*np.cos(p),
            (132+h)*np.cos(t)*np.sin(p)-6)

def build_hair():
    rng=np.random.default_rng(13)
    shades=[material('Copper %d'%i,(.35+.038*i,.066+.011*i,.014+.003*i)) for i in range(5)]
    t=angle(160)
    v=np.linspace(.002,1,65)[:,None]
    x,y,d=scalp(t,v*hairline(t),2-11*v**36)
    # Stop the underside just inside the skull.
    shell=surface('Hair | base volume',cap,hair,(x,y,d),flip=True)
    solid=shell.modifiers.new('Cap','SOLIDIFY')
    solid.thickness=.045
    def normalize(a):
        return a/np.linalg.norm(a,axis=-1,keepdims=True)
    def direction(t,p):
        return np.stack(np.broadcast_arrays(np.sin(t)*np.sin(p),-np.cos(p),
                                            np.cos(t)*np.sin(p)),axis=-1).reshape(-1,3)
    for row,(count,end,thick) in enumerate([(55,1,4.6),(44,.802,6),(35,.59,7),(23,.38,7),(15,.24,6)]):
        for i in range(count):
            a=2*pi*(i+.46*(row%2)+rng.uniform(-.18,.18))/count
            p=hairline(a)*end+rng.uniform(-.105,.105)+(.068 if row==0 and cos(a)>.5 else 0)
            start=p*[.59,.49,.34,.1,-.6][row]
            sweep=.29+.27*cos(a)+rng.uniform(-.26,.28)
            if 4.35<a<5.79:
                sweep=-.24+rng.uniform(-.14,.26)
            u=np.linspace(.005,.997,19)[:,None]
            az=a-sweep*(1-u)**1.55 + .085*np.sin(pi*u)
            elev=start+(p-start)*u
            radial=direction(az,elev)
            # Offset the crown whorl to his right.
            radial=normalize(radial+np.array([-.24,0,.12])*np.exp(-6*elev**2))
            tangent=normalize(np.gradient(radial,axis=0))
            lateral=normalize(np.cross(tangent,radial))
            radius=thick+rng.uniform(-2,2)
            height=radius*(.4+np.sin(pi*u)**.7)+u**3*rng.uniform(2,14) + max(0,cos(a)) * row * 2.2*u**4
            if row==0:
                height-=5*u**4
            center=np.array([0,138,-6])+radial*(np.array([109,132,132])+height)
            ring=angle(12).T
            width=(rng.uniform(8,16) if row<2 else rng.uniform(9,17))
            taper=(np.sin(pi*u)**.77*(1.52-1.08*u))[:,None,:]
            pts=center[:,None,:]+taper*(lateral[:,None,:]*width*np.sin(ring)
                +radial[:,None,:]*radius*(np.cos(ring)+.18*np.cos(3*ring)))
            tone=shades[(i*7+row)%3+min(row,2)]
            surface('Lock %d.%02d'%(row+1,i+1),cap,tone,pts.transpose(2,0,1),
                    closed=True,smooth=1)

build_hair()


def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

def light(name,pos,power,size,tint):
    data=bpy.data.lights.new(name,'AREA')
    data.energy=power
    data.shape='DISK'
    data.size=size
    data.color=tint
    obj=bpy.data.objects.new(name,data)
    stage.objects.link(obj)
    obj.location=pos
    aim(obj,(0,0,0))

light('Softbox',(-3,-4,4),420,3.6,(1,.94,.87))
light('Reflector',(0,-3,-2),22,3,(1,.79,.67))
light('Bounce',(3,-3,.5),137,4,(.78,.84,1))
light("Nape",(-3,4,1),165,4,(.76,.84,1))
light('Rim',(1,2,3),365,2.5,(1,.81,.62))
scene.world=bpy.data.worlds.new('Slategrey')
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.045,.036,.077,1)
scene.render.engine='CYCLES'
scene.cycles.samples=int(os.getenv('FH_SAMPLES','12'))
scene.cycles.use_denoising=True
scene.cycles.max_bounces=3
scene.render.resolution_x=scene.render.resolution_y=int(os.getenv('FH_SIZE','850'))
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
def camera(name,yaw):
    cam=bpy.data.cameras.new(name)
    cam.type='ORTHO'
    cam.ortho_scale=3.12
    obj=bpy.data.objects.new(name,cam)
    stage.objects.link(obj)
    obj.location=(6*sin(radians(yaw)),-6*cos(radians(yaw)),-.15)
    aim(obj,(0,0,-.15))
    return obj

cams={k:camera(k,v) for k,v in [('front',0),('turn',35),('side',90),('back',180)]}
stage.hide_viewport=True
scene.camera=cams['turn']
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.overlay.show_overlays=False
        space.shading.color_type='MATERIAL'
        space.shading.show_cavity=True
        space.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
        space.region_3d.view_perspective='ORTHO'
        space.region_3d.view_location=(0,0,-.2)
        space.region_3d.view_distance=4.15
bpy.context.preferences.filepaths.save_version=1
bpy.ops.wm.save_as_mainfile(filepath=str(out/'02 - Painted Sculpt.blend'))
if '--' in sys.argv:
    for view in sys.argv[sys.argv.index('--')+1:]:
        scene.camera=cams[view]
        scene.render.filepath=str(out/(view+'.png'))
        bpy.ops.render.render(write_still=True)



