"""Collects every Emberwood model in one .blend, textures packed.
blender -b --factory-startup -P tools/ember_showcase.py -- <build dir> <out.blend> <render prefix>"""
import bpy, sys, os, json, math
from mathutils import Vector
SRC,DST,PNG=sys.argv[sys.argv.index('--')+1:][:3]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
S=bpy.context.scene
def col(name,parent=None): c=bpy.data.collections.new(name); (parent or S.collection).children.link(c); return c
def load(blend,names):
    with bpy.data.libraries.load(os.path.join(SRC,blend),link=False) as (a,b): b.objects=[n for n in names if n in a.objects]
    return {o.name:o for o in b.objects}
lin=lambda h:tuple((v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for v in (int(h[i:i+2],16)/255 for i in (1,3,5)))+(1,)
ob=load('set_shade.blend',['shade','skitter','snuffer','spitter','husk'])|load('set_brute.blend',['brute','keeper_cloth','keeper_body'])|load('set_brute.blend',['stag','chest'])|load('set_tree0.blend','tree0 tree1 tree2 log shroom fern camp'.split())
IC='bolt moth lash spark trail star wick glass oil boots cloak lure heart ash'.split(); ic=load('set_icons.blend',IC)
cE,cK,cW,cI,cL,cX=[col(n) for n in ('Enemies','Keepers','World','Item icons','Labels','Stage')]
def emis(name,h,s):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(0,0,0,1); b.inputs['Emission Color'].default_value=lin(h); b.inputs['Emission Strength'].default_value=s; return m
def ball(name,p,r,m,parent,c):
    me=bpy.data.meshes.new(name); import bmesh; bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=2,radius=r); bm.to_mesh(me); bm.free(); me.materials.append(m); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); o=bpy.data.objects.new(name,me); c.objects.link(o); o.location=(p[0],-p[2],p[1]); o.parent=parent; return o
txm=emis('label','#f3e6c8',.9)
def label(t,x,y,s=.34,z=.03):
    f=bpy.data.curves.new('L_'+t,'FONT'); f.body=t; f.align_x='CENTER'; f.size=s; f.extrude=.01; f.materials.append(txm); o=bpy.data.objects.new('L_'+t,f); o.location=(x,y,z); o.rotation_euler=(math.radians(35),0,0); cL.objects.link(o)
def put(o,c,x,y,t,front): c.objects.link(o); o.location=(x,y,0); o.hide_render=False; o.hide_viewport=False; o.name=t; label(t,x,y-front)
EY=dict(shade='#ffd36b',skitter='#ff6b6b',snuffer='#7fe3ff',husk='#ffa24d',spitter='#c8ff6b',brute='#ff5040',stag='#c9a0ff')
for n,x,y,t,f in (('shade',-9.6,0,'Shade',1.1),('skitter',-7.1,0,'Skitter',1.3),('snuffer',-4.8,0,'Snuffer',1.1),('spitter',-2.4,0,'Spitter',1.1),('husk',.8,0,'Husk',1.6),('brute',4.9,0,'Brute',1.8),('stag',9.4,.6,'The Hollow Stag',3.3)):
    o=ob[n]; put(o,cE,x,y,t,f); m=emis('eye_'+n,EY[n],4)
    for i,e in enumerate(json.load(open(os.path.join(SRC,n+'.json')))['eyes']): ball(f'{t} eye {i+1}',e[:3],e[3],m,o,cE)
lamp=emis('lantern glow','#ffd98a',6)
for i,(t,h) in enumerate((('Rowan','#c8502e'),('Tansy','#4f9a6a'),('Flint','#5673c9'))):
    b=ob['keeper_body'].copy(); c=ob['keeper_cloth'].copy(); c.data=c.data.copy(); m=c.data.materials[0].copy(); m.name='cloth '+t; c.data.materials[0]=m; nt=m.node_tree; p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); src=p.inputs['Base Color'].links[0].from_socket
    q=nt.nodes.new('ShaderNodeMix'); q.data_type='RGBA'; q.blend_type='MULTIPLY'; q.inputs[0].default_value=1; r=[s for s in q.inputs if s.type=='RGBA']; nt.links.new(src,r[0]); r[1].default_value=lin(h); nt.links.new([s for s in q.outputs if s.type=='RGBA'][0],p.inputs['Base Color'])
    put(b,cK,-9.2+i*2.2,-4.6,t,1.0); cK.objects.link(c); c.name=t+' cloth'; c.parent=b; c.location=(0,0,0); c.hide_render=False; ball(t+' lantern',(.55,1.6,.6),.08,lamp,b,cK)
for n,x,t,f in (('camp',-2.2,'Bonfire',1.5),('chest',.5,'Chest',.9),('log',3.1,'Log',.9),('shroom',5.4,'Mushrooms',.8),('fern',7.4,'Fern',1.2),('tree2',10,'Boulders',1.3)): put(ob[n],cW,x,-4.6,t,f)
put(ob['tree0'],cW,-8,6.5,'Dead oak',1.6); put(ob['tree1'],cW,-3.4,6.5,'Pine',2.0)
NM=dict(bolt='Firebolt',moth='Fire Moths',lash='Flare Lash',spark='Chain Spark',trail='Cinder Trail',star='Falling Star',wick='Quick Wick',glass='Wide Glass',oil='Hot Oil',boots='Soft Boots',cloak='Warm Cloak',lure='Ember Lure',heart='Heart',ash='Ash')
for i,n in enumerate(IC): o=ic[n]; put(o,cI,-10.4+i*1.6,-8.2,NM[n],.75); o.scale=(.6,)*3; o.location.z=.62; bpy.data.objects['L_'+NM[n]].data.size=.22
# floor with the tiling ground texture (one tile = 14 m)
me=bpy.data.meshes.new('floor'); me.from_pydata([(-28,-28,0),(28,-28,0),(28,28,0),(-28,28,0)],[],[(0,1,2,3)]); uv=me.uv_layers.new(name='UVMap'); [setattr(uv.data[i],'uv',v) for i,v in enumerate(((0,0),(4,0),(4,4),(0,4)))]
fl=bpy.data.objects.new('Forest floor',me); cW.objects.link(fl); fl.location.z=-.03; m=bpy.data.materials.new('forest floor'); m.use_nodes=True; t=m.node_tree; p=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED'); p.inputs['Roughness'].default_value=.95; a=t.nodes.new('ShaderNodeTexImage'); a.image=bpy.data.images.load(os.path.join(SRC,'ground_c.webp')); t.links.new(a.outputs[0],p.inputs['Base Color']); b=t.nodes.new('ShaderNodeTexImage'); b.image=bpy.data.images.load(os.path.join(SRC,'ground_n.webp')); b.image.colorspace_settings.name='Non-Color'; n=t.nodes.new('ShaderNodeNormalMap'); t.links.new(b.outputs[0],n.inputs['Color']); t.links.new(n.outputs[0],p.inputs['Normal']); me.materials.append(m)
for n,e,c,r in (('Key',3.6,(1,.86,.68),(50,0,32)),('Fill',1.1,(.55,.68,1),(55,0,-120))): l=bpy.data.objects.new(n,bpy.data.lights.new(n,'SUN')); l.data.energy=e; l.data.color=c; l.data.angle=.06; l.rotation_euler=[math.radians(q) for q in r]; cX.objects.link(l)
w=S.world or bpy.data.worlds.new('World'); S.world=w; w.use_nodes=True; next(n for n in w.node_tree.nodes if n.type=='BACKGROUND').inputs[0].default_value=(.1,.13,.22,1)
def cam(n,loc,at,lens): c=bpy.data.objects.new(n,bpy.data.cameras.new(n)); c.data.lens=lens; c.location=loc; c.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); cX.objects.link(c); return c
cs=[cam('Overview',(0,-27,17),(.2,-1.6,.8),38),cam('Enemies cam',(.6,-19,9),(.5,.6,2.3),30),cam('World cam',(.4,-15.5,5.5),(.4,-4.6,.9),24)]
S.camera=cs[0]; S.render.engine='CYCLES'; S.cycles.samples=64; S.cycles.use_denoising=True; S.render.resolution_x=1920; S.render.resolution_y=1080; S.view_settings.view_transform='AgX'
try: S.view_settings.look='AgX - Medium High Contrast'
except TypeError: pass
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.file.pack_all()
for sc in bpy.data.screens: # open in material preview, looking through the camera
    for ar in sc.areas:
        if ar.type=='VIEW_3D': ar.spaces[0].shading.type='MATERIAL'; ar.spaces[0].region_3d.view_perspective='CAMERA'
bpy.ops.wm.save_as_mainfile(filepath=DST,compress=True)
ims=[i for i in bpy.data.images if i.type=='IMAGE']; print('@@ images',len(ims),'packed',sum(bool(i.packed_file) for i in ims),'empty',[i.name for i in ims if not i.has_data and not i.packed_file]); print('@@ objects',len(bpy.data.objects))
p=bpy.context.preferences.addons['cycles'].preferences
for ty in ('OPTIX','CUDA'):
    try:
        p.compute_device_type=ty; p.get_devices()
        if any(d.type==ty for d in p.devices): [setattr(d,'use',d.type==ty) for d in p.devices]; S.cycles.device='GPU'; break
    except Exception: pass
S.render.image_settings.file_format='JPEG'
for c in cs: S.camera=c; S.render.filepath=f'{PNG}_{c.name.split()[0].lower()}.jpg'; bpy.ops.render.render(write_still=True)
