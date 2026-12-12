"""Concept 13 • primary forms. Blender 5.3 background script, no add-ons.
blender -b --factory-startup --python-exit-code 1 -P tools/sculpt/forms.py -- front turn side back
Set FH_OUTPUT to a new directory to preserve manual edits. No photo inputs.
"""
from pathlib import Path
from math import radians, sin, cos, pi
import sys
import os
import bpy
import numpy as np
from mathutils import Vector

if not bpy.app.background:
    raise RuntimeError('Run in a fresh background Blender process.')
bpy.ops.wm.read_factory_settings(use_empty=True)
root = Path(__file__).resolve().parents[2]
out = Path(os.environ.get('FH_OUTPUT', root / 'Avatar Studio' / '03 - Primary forms')).resolve()
out.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
scene.name = '13  /  Primary forms'
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = .1

# Coordinates from the approved 1254 px turnaround. X is distance from the
# front midline, Y down from top of the front panel, S right in the profile.
# The profile panel has been aligned by eye line and chin, not by its crop.
def xyz(x, y, s):
    return np.stack(np.broadcast_arrays(x, s-325, 242-y), axis=-1)/200

def collection(name):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col

forms = collection('01   Craniofacial forms')
eyes = collection('02   Eye volumes')
hair = collection('03   Hair mass • hide to inspect skull')
lights = collection('04   Review cameras and lights')

def clay(name, value, roughness):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (value, value*.95, value*.91, 1)
    node = mat.node_tree.nodes.get('Principled BSDF')
    node.inputs['Base Color'].default_value = mat.diffuse_color
    node.inputs['Roughness'].default_value = roughness
    return mat

stone = clay('Limestone', .41, .64)
plaster = clay('Eye study', .50, .52)
slate = clay('Hair study', .325, .65)

def shell(name, col, mat, grid, reverse=False, subdivision=0):
    """Closed ring grid with two pole fans. Rings must have nonzero radii."""
    h,w,_ = grid.shape
    points = np.vstack([grid.reshape(-1,3),grid[0].mean(0),grid[-1].mean(0)])
    assert np.isfinite(points).all()
    j = np.arange(w)
    a = np.arange((h-1)*w).reshape(h-1,w)
    b = np.roll(a,-1,axis=1)
    q = np.stack([a,b,b+w,a+w],axis=-1).reshape(-1,4)
    start = np.stack([np.roll(j,-1), j, j*0+h*w],axis=1)
    end = np.stack([j+(h-1)*w,np.roll(j,-1)+(h-1)*w,j*0+h*w+1],axis=1)
    tris = np.vstack([start,end])
    if reverse:
        q, tris = q[:,::-1], tris[:,::-1]
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(points))
    mesh.vertices.foreach_set('co',points.astype('f').ravel())
    mesh.loops.add(q.size+tris.size)
    mesh.loops.foreach_set('vertex_index',np.concatenate([q.ravel(),tris.ravel()]).astype('i'))
    mesh.polygons.add(len(q)+len(tris))
    mesh.polygons.foreach_set('loop_start',np.r_[0:q.size:4,q.size:q.size+tris.size:3].astype('i'))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),bool))
    mesh.update()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name,mesh)
    col.objects.link(obj)
    if subdivision:
        mod = obj.modifiers.new('Editable cage','SUBSURF')
        mod.levels = mod.render_levels = subdivision
    return obj

def stations(v,table):
    # Shape-preserving tangents avoid extra bumps between measured contours.
    keys,*channels = np.asarray(table,float).T
    spans = np.diff(keys)
    i = np.clip(np.searchsorted(keys,v)-1,0,len(spans)-1)
    t = np.clip((v-keys[i])/spans[i],0,1)
    for ch in channels:
        slopes = np.diff(ch)/spans
        p,q = slopes[:-1],slopes[1:]
        m = np.r_[slopes[0],np.divide(2*p*q,p+q,out=np.zeros_like(p),where=p*q>0),slopes[-1]]
        yield ch[i]+(ch[i+1]-ch[i])*t*t*(3-2*t)+spans[i]*t*(1-t)*((1-t)*m[i]-t*m[i+1])

def fall(v,r):
    return np.exp(-(v/r)**2)

def soften(v):
    t = np.clip(v,0,1)
    return t*t*(3-2*t)

def angles(n):
    return np.arange(n)[None,:]*2*pi/n

# Y, half breadth, anterior plane before features, occiput, underside lift.
# Above the fringe and behind the ears the skull is an anatomical estimate.
sections = [
 (57,4,323,332,0),(60,28,293,367,0),(70,56,258,400,0),
 (89,85,222,434,0),(118,109,194,461,0),(157,120,177,474,0),
 (190,122,172,478,0),(223,119,171,472,0),(245,116,176,464,0),
 (267,115,184,453,0),(287,114,182,440,1),(310,108,180,422,4),
 (335,104,181,400,10),(357,98,182,382,19),(378,91,186,365,30),
 (390,81,187,349,40),(403,68,188,327,47),(417,49,188,303,51),
 (429,32,192,274,50),(435,18,203,246,40),(437,3,221,229,28)]

eye_x, eye_y, eye_s, radius = 54.5,267,237,35

def orbit(a,y,s):
    # Both lid margins follow a real sphere. The surface recedes into the
    # globe only within the aperture, with a separate upper fold and lower pad.
    u = (a-eye_x)/28.5
    arc = np.maximum(0,1-u*u)**.72
    line = 269.7-3.45*u
    upper = line-12.8*arc
    lower = line+9.6*arc
    outside = 28.5*np.maximum(np.abs(u)-1,0)
    edge = np.maximum(upper-y,y-lower)
    edge = np.where(outside>0,np.hypot(outside,edge),edge)
    rr = (a-eye_x)**2+(y-eye_y)**2
    globe = eye_s-np.sqrt(np.maximum(1,radius**2-rr))
    influence = soften((34.8-np.sqrt(rr))/6.3)
    weight = soften((22-edge)/21)*influence
    upper_side = soften((line-y+4)/8)
    lid = 4.8+1.75*upper_side + 1.65*fall(edge-3,3)-2.5*soften((u-.34)/.55)
    lid -= 3.8*upper_side*fall(edge-8,2.6)
    margin = np.tanh(edge/1.5)*lid
    # Reserve a socket around the hidden part of the globe. Continue the
    # tangent beyond the circular silhouette so no white can break through.
    r = np.sqrt(rr)
    tangent = np.sqrt(radius**2-31**2)
    bound = eye_s-tangent+(r-31)*31/tangent-2.6
    bound = np.where(r<31,globe-2.6,bound)
    socket = .5*(s+bound-np.hypot(s-bound,6))
    s = s+(socket-s)*soften((45-r)/8)
    return s*(1-weight)+(globe-margin)*weight

def planes(x,y,s):
    s = s.copy()
    a = np.abs(x)
    def pad(dx,dy,w,h):
        return fall(a-dx,w)*fall(y-dy,h)
    # Glabella, brow ledge, temples and orbital hollows.
    s -= 4*pad(0,248,19,20)
    s -= 14*pad(60,244-.15*(a-44),39,10)
    s += 9*pad(87,264,22,22)+10*pad(48,266,29,18)
    s += 2*pad(25,283,11,16)
    # Zygomatic arch and soft cheek turning into the sides of the muzzle.
    s -= 10.5*pad(66,308-.18*(a-65),37,29)+6*pad(49,328,38,38)
    s -= 3*pad(77,350,24,29)
    s -= 4*pad(0,358,41,26)
    # Nasal bridge, cartilage, alae and a shallow undercut.
    s -= 5.3*pad(0,298,13,31)+5.9*pad(0,315,19,23)
    s -= 20.5*pad(0,325,19,16)+6*pad(0,338,8,10)
    s -= 15*pad(21,331,10,11)
    s += 3.3*pad(32,333,4.4,10)+8.6*pad(15,335+.14*(a-15),7.2,3.1)
    s += 1*pad(0,345,25,7)
    # Philtrum, bowed lip volumes, commissures, lower lip to chin transition.
    s -= 1.3*pad(7,352,4,11)
    m = np.clip(1-(x/50)**2,0,1)
    seam = 373-9*(a/50)**2+.85*fall(x,6)
    s -= m**.79*(8.35*fall(y-seam+5+1.6*fall(a-10,7),6.4)
                 +10.4*fall(y-seam-6.2,7.2)-8.6*fall(y-seam,1.5))
    s += 6*pad(48,366,5,5)+1.75*pad(0,391,31,9)
    s += 1.1*pad(55+.55*(y-365),363,5,12)
    s -= 4.5*pad(0,413,35,16)
    return orbit(a,y,s)

def skull():
    # More samples at the front and at the narrow lid and lip transitions.
    u = angles(576)
    t = u-.59*np.sin(u)
    y = np.r_[57:218:1.7,218:390:.65,390:437:1,437][:,None]
    w,front,back,lift = stations(y,sections)
    c = np.cos(t)
    x = w*np.sin(t)
    # Blend the oval skull into the flatter facial mask below the forehead.
    flat = .12*soften((y-98)/115)*soften((432-y)/74)
    s = front+(back-front)*(.5*(1-c)-flat*np.maximum(c,0)*(1-c*c))
    # Regression: shaping the face once put a second nose on the occiput.
    # Snapshot the entire rear half before applying the facial mask.
    posterior = c[0] <= 0
    before = s[:,posterior].copy()
    s -= (s-planes(x,y,s))*soften(c/.5)
    if not np.array_equal(s[:,posterior],before):
        raise ValueError("Facial displacement reached the back of the skull")
    rear = s[:,len(posterior)//2]
    if np.any(np.diff(rear[y[:,0] >= 195]) > 0):
        raise ValueError("Extra projection in the lower rear profile")
    yy = y-lift*soften((s-213)/151)
    # Turn the tip and wings down over the nasal base.
    yy += (4*fall(y-331,9)*fall(x,32)+2*fall(y-333,7)*fall(np.abs(x)-22,10))*soften(c/.65)
    return shell('Head • brow to jaw',forms,stone,xyz(x,yy,s),reverse=True)

def globe(sign):
    t = angles(96)
    p = np.linspace(.015,pi-.015,60)[:,None]
    return shell('Eyeball',eyes,plaster,xyz(sign*eye_x+radius*np.sin(t)*np.sin(p),
        eye_y-radius*np.cos(p),eye_s-radius*np.cos(t)*np.sin(p)),reverse=True)

def neck():
    t = angles(128)
    v = np.linspace(0,1,76)[:,None]
    w,front,back = stations(v,[(0,58,236,412),(.05,61,237,429),(.14,67,240,411),
        (.23,70,244,405),(.42,76,250,402),(.6,77,264,402),
        (.8,84,281,410),(.91,107,277,427),(1,130,264,447)])
    c = np.cos(t)
    y = 273+276*v
    s = front+(back-front)*(.5-.5*c)
    a = np.arccos(c)
    muscle = 4*fall(a-(1.73-1.45*v),.16)*fall(v-.69,.32)
    x = np.sin(t)*(w+muscle)
    s -= c*muscle
    return shell('Neck • provisional join',forms,stone,xyz(x,y,s),reverse=True,subdivision=1)

def pinna(sign):
    t = angles(96)
    p = np.linspace(.015,pi-.015,76)[:,None]
    u = np.cos(t)*np.sin(p)
    v = np.sin(t)*np.sin(p)
    r = np.sin(p)
    depth = np.cos(p)
    # Local ear plane faces both outward and forward.
    h = (31-6*v)*u-6*v
    z = 11*depth
    z = z + soften(depth/.26)*(9*fall(r-.84,.115)-8*fall(u+.14,.36)*fall(v-.12,.35)
            +6*fall(r-.49-.08*v,.12)+5*fall(v-.72,.22)+5*fall(u+.55,.2)*fall(v-.18,.17))
    x = sign*(119+.58*h+.81*z)
    y = 304+47*v-4*u
    s = 360+.81*h-.58*z+2*v
    return shell('Ear • outer volume',forms,stone,xyz(x,y,s),reverse=sign<0,subdivision=1)

head = skull()
neck()
for sign in (-1,1):
    globe(sign)
    pinna(sign)

def hair_shell():
    # One underlying mass and broad swept planes. No strand or texture pass.
    t = angles(144)
    u = np.linspace(.002,1,72)[:,None]
    a = np.arccos(np.cos(t))
    bottom, = stations(a,[(0,185),(.78,184),(1.06,199),(1.28,278),
                          (1.48,246),(1.75,245),(1.96,312),(2.4,365),(pi,384)])
    y = 33+(bottom-33)*u
    w,front,back,lift = stations(57+(y-33)*.928,sections)
    c = np.cos(t)
    s = front+(back-front)*(.5-.5*c-.15*np.maximum(0,c)*(1-c*c))
    h = (13+5*np.sin(4*t+u*3))*np.sqrt(u)-30*soften((u-.87)/.13)
    x = (w+h)*np.sin(t)
    s -= h*c
    # Return the rim into the skull before closing the underside.
    inner = xyz(x[-1]*.78, y[-1]*.68+46, 327+(s[-1]-327)*.72)
    shell('Crown • overall volume',hair,slate,np.vstack([xyz(x,y,s),inner[None]]),True,1)

def unit(v):
    return v/np.linalg.norm(v,axis=-1,keepdims=True)

def sweep(name, path, width, thickness):
    # Four Bezier controls in the same design coordinates as the face.
    p = np.asarray(path,float)
    u = np.linspace(.012,.986,22)[:,None]
    v = 1-u
    center = v**3*p[0]+3*v*v*u*p[1]+3*u*u*v*p[2]+u**3*p[3]
    tangent = unit(np.gradient(center,axis=0))
    radial = (center-[0,185,324])/[140,161,171]
    side = unit(np.cross(radial,tangent))
    normal = unit(np.cross(tangent,side))
    t = angles(16).T
    taper = np.sin(pi*u)**.74*(1.39-.93*u)
    x = width*np.sin(t)
    z = thickness*(np.cos(t)+.15*np.cos(3*t))
    ring = center[:,None,:]+taper[:,None,:]*(side[:,None,:]*x+normal[:,None,:]*z)
    shell(name,hair,slate,xyz(*ring.transpose(2,0,1)),False,1)

def silhouette():
    hair_shell()
    # Fan the fringe out from the off-centre part. Keep each major shape
    # editable on its own, including the breaks at both temples.
    fringe = [
      ((-66,102,202),(-101,102,168),(-129,142,185),(-121,210,229),26,15),
      ((-64,92,226),(-103,90,184),(-117,151,183),(-105,219,203),27,17),
      ((-62,85,211),(-82,117,159),(-103,141,167),(-90,200,174),23,16),
      ((-60,85,203),(-86,125,133),(-65,163,149),(-42,203,159),26,17),
      ((-61,80,213),(-57,129,131),(-32,168,145),(-8,205,157),28,17),
      ((-58,97,183),(-22,128,128),(9,177,142),(31,199,166),28,16),
      ((-63,82,198),(-8,97,121),(32,175,148),(72,204,178),29,19),
      ((-47,93,195),(26,87,143),(75,162,166),(105,192,213),33,19),
      ((-36,89,186),(47,76,146),(104,147,198),(129,208,244),33,18),
      ((-58,88,175),(-82,110,119),(-63,153,134),(-30,161,146),19,14),
      ((-50,83,200),(-39,103,130),(1,125,142),(34,143,144),20,14)]
    for a,b,c,d,w,h in fringe:
        sweep('Fringe',(a,b,c,d),w,h)
    for sign in (-1,1):
        for path in [
            [(85,117,233),(124,129,211),(133,197,234),(110,250,260)],
            [(104,114,238),(131,147,235),(137,198,275),(115,274,294)],
            [(95,82,265),(144,113,245),(150,193,294),(122,246,333)],
            [(93,111,288),(157,132,291),(151,203,347),(120,260,385)],
            [(110,108,339),(143,147,357),(143,222,419),(100,300,425)],
            [(92,115,393),(133,160,403),(116,241,451),(88,320,433)],
            [(64,117,447),(105,179,472),(80,262,464),(51,348,414)],
            [(28,144,469),(71,201,503),(54,292,459),(25,371,401)],
            [(4,119,441),(29,202,521),(11,295,467),(0,381,395)]]:
            sweep('Temple and nape',[(x*sign,y,s) for x,y,s in path],31,17)
    for path in [
        [(-52,104,175),(-76,57,166),(-102,43,195),(-100,43,226)],
        [(-52,94,178),(-89,92,152),(-117,93,197),(-157,131,236)],
        [(-52,87,188),(-66,35,179),(-33,19,225),(-17,12,253)],
        [(-53,82,184),(-40,31,181),(1,22,215),(40,9,271)],
        [(-48,84,178),(-12,38,158),(55,37,212),(83,22,260)],
        [(-41,88,180),(4,56,138),(74,64,189),(117,55,244)],
        [(-41,86,177),(39,66,146),(100,97,190),(151,109,256)],
        [(-54,87,203),(-88,44,176),(-124,85,240),(-149,108,300)],
        [(-77,70,229),(-80,17,261),(-124,84,325),(-143,150,369)],
        [(-64,74,243),(-105,54,310),(-95,82,400),(-132,107,427)],
        [(-52,73,231),(-18,11,261),(-89,47,384),(-107,78,444)],
        [(-57,80,225),(-43,-3,299),(-6,52,389),(-80,76,464)],
        [(-49,66,224),(-20,12,302),(54,12,364),(16,74,469)],
        [(-37,64,221),(20,22,243),(91,26,346),(95,72,429)],
        [(-28,67,222),(53,39,239),(121,59,313),(143,106,343)],
        [(21,94,243),(119,83,238),(140,121,283),(153,164,324)],
        [(-66,112,224),(-116,75,227),(-146,111,277),(-159,157,324)],
        [(-48,92,209),(-88,55,195),(-79,43,222),(-71,29,258)],
        [(42,63,340),(122,73,323),(150,122,374),(138,169,398)]]:
        sweep('Crown sweep',path,30,17)
    for i in range(9):
        a = (i-4)*.31
        x,s = np.sin(a),np.cos(a)
        sweep('Occipital sweep',[(21,73,387),(99*x+16,76,352+120*s),
             (160*x+6,167,338+177*s),(132*x-18,253+31*s,328+152*s)],30,18)

silhouette()


# STUDIO

def aim(obj, center):
    obj.rotation_euler = (Vector(center)-obj.location).to_track_quat('-Z','Y').to_euler()

def lamp(name, pos, energy, size, hue):
    data = bpy.data.lights.new(name,'AREA')
    data.energy, data.size, data.color = energy,size,hue
    data.shape = 'DISK'
    obj = bpy.data.objects.new(name,data)
    lights.objects.link(obj)
    obj.location = pos
    aim(obj,(0,0,0))

lamp('Key',(-3.4,-4,3.6),450,2.6,(1,.936,.85))
lamp('Card',(.4,-3,-1.5),17,3,(1,.89,.78))
lamp('Fill',(3,-3,.6),90,3.6,(.73,.82,1))
lamp('Crown',(1,2,3),300,2.4,(1,.92,.85))
lamp('Edge',(-2.7,3,.4),190,2.5,(.67,.78,1))
scene.world = bpy.data.worlds.new('Indigo')
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.033,.031,.057,1)
scene.render.engine = 'CYCLES'
scene.cycles.samples = int(os.getenv('FH_SAMPLES','18'))
scene.cycles.max_bounces = 3
scene.cycles.use_denoising = True
scene.render.resolution_x = scene.render.resolution_y = int(os.getenv('FH_SIZE','960'))
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'

def camera(name, yaw):
    data = bpy.data.cameras.new(name)
    data.type = 'ORTHO'
    data.ortho_scale = 2.68
    obj = bpy.data.objects.new(name,data)
    lights.objects.link(obj)
    obj.location = (6*sin(radians(yaw)),-6*cos(radians(yaw)),0)
    aim(obj,(0,0,0))
    return obj

cams = {k:camera(k,v) for k,v in [('front',0),('turn',39),('side',90),('back',180)]}
scene.camera = cams['turn']
lights.hide_viewport = True
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space = area.spaces.active
        space.overlay.show_overlays = False
        space.shading.color_type = 'MATERIAL'
        space.shading.show_cavity = True
        space.region_3d.view_rotation = scene.camera.rotation_euler.to_quaternion()
        space.region_3d.view_perspective = 'ORTHO'
        space.region_3d.view_distance = 3.9
bpy.context.preferences.filepaths.save_version = 1
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Concept 13.blend'))
if '--' in sys.argv:
    for view in sys.argv[sys.argv.index('--')+1:]:
        hair.hide_render = view.startswith('bare-')
        scene.camera = cams[view.removeprefix('bare-')]
        scene.render.filepath = str(out/(view+'.png'))
        bpy.ops.render.render(write_still=True)
