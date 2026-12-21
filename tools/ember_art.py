"""Item icons, keeper portraits and the tiling forest floor for Emberwood, rendered in headless Blender.
blender -b --factory-startup -P tools/ember_art.py -- <outdir> icons|portraits|ground"""
import sys, os, runpy, math, random
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from ember_models import *
WHAT=NAMES[0]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
cycles(48); S=C.scene; S.cycles.use_denoising=True; S.view_settings.view_transform='Standard'
def pm(name,col,rough=.45,metal=0,glow=None,gs=1.0,glass=0):
    m=bpy.data.materials.get(name)
    if m: return m
    m=bpy.data.materials.new(name); m.use_nodes=True; b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=lin(col); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Transmission Weight'].default_value=glass
    if glow:
        N=m.node_tree.nodes.new; L=m.node_tree.links.new; lw=N('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.45; r=N('ShaderNodeValToRGB'); r.color_ramp.elements[0].color=lin(glow[0]); r.color_ramp.elements[1].color=lin(glow[1]); L(lw.outputs[1],r.inputs[0]); L(r.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=gs
    return m
FIRE=lambda:pm('fire','#200800',.6,glow=('#ffd257','#e8480c')); CORE=lambda:pm('core','#201000',.6,glow=('#fff6cf','#ffc23a')); ICE=lambda:pm('ice','#04101c',.4,glow=('#f0fbff','#3f9bff')); GOLD=lambda:pm('gold','#f0b63c',.28,.9); IRON=lambda:pm('iron2','#aab0bd',.3,.9); LEATH=lambda:pm('leath','#8a5230',.6); WAX=lambda:pm('wax','#f0e2c0',.5)
def flame(k,x,y,z,s):
    k.tube([(x,y,z),(x-.05*s,y+.32*s,z),(x+.09*s,y+.8*s,z),(x-.04*s,y+1.35*s,z)],[.12*s,.42*s,.27*s,.01],FIRE(),20); k.tube([(x+.2*s,y+.15*s,z),(x+.38*s,y+.5*s,z),(x+.34*s,y+.95*s,z)],[.16*s,.15*s,.01],FIRE(),14); k.tube([(x,y+.08*s,z+.26*s),(x,y+.35*s,z+.3*s),(x+.03*s,y+.72*s,z+.2*s)],[.1*s,.2*s,.01],CORE(),14)
def slab(k,pts,d,m): n=len(pts); k.add([(x,y,-d) for x,y in pts]+[(x,y,d) for x,y in pts],[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m)
I={}
def ic(f): I[f.__name__]=f; return f
@ic
def bolt(k):
    k.blob((-.3,-.3,.1),.42,CORE(),.03); k.blob((-.26,-.26,0),.5,FIRE(),.06,3)
    for a,b,r in ((.1,.2,.3),(-.22,.34,.2),(.34,-.18,.2)): k.tube([(-.25,-.25,0),(a,b,0),(a+.5,b+.55,0)],[.42,r,.01],FIRE(),16)
@ic
def moth(k):
    bd=pm('mb','#5a3018',.7)
    for s in (-1,1):
        k.blob((s*.48,.22,0),(.44,.42,.05),FIRE(),fn=lambda x,y,z,s=s:(x,y+.35*x*s,z)); k.blob((s*.34,-.36,0),(.3,.34,.05),FIRE()); k.blob((s*.52,.27,.06),(.16,.16,.03),CORE()); k.blob((s*.36,-.36,.06),(.1,.12,.03),CORE()); k.tube([(s*.03,.4,.05),(s*.14,.68,.05),(s*.32,.84,.05)],[.03,.025,.03],bd,8)
    k.tube([(0,.48,.06),(0,.1,.1),(0,-.5,.04)],[.11,.13,.02],bd,14)
@ic
def lash(k):
    for r,w,m in ((.98,.17,FIRE()),(.7,.12,FIRE()),(.45,.08,CORE())): k.tube([(-.55+math.cos(a)*r*1.15,-.55+math.sin(a)*r*1.15,0) for a in [i/8*1.75-.09 for i in range(9)]],[.01]+[w*math.sin(i/8*math.pi)+.02 for i in range(1,8)]+[.01],m,14,flat=.6)
    k.blob((-.6,-.6,0),.17,CORE())
@ic
def spark(k): slab(k,[(.12,.95),(-.62,-.12),(-.1,-.12),(-.3,-.95),(.62,.24),(.1,.24),(.46,.95)],.13,ICE()); [k.blob((x,y,0),r,ICE(),sub=2) for x,y,r in ((-.62,.5,.07),(.66,-.35,.08),(.38,-.68,.05))]
@ic
def trail(k): r=pm('rock','#4a4450',.8); k.blob((0,-.72,0),(.95,.17,.4),r,.05,3); flame(k,-.55,-.66,0,.62); flame(k,.0,-.66,.05,.85); flame(k,.5,-.66,0,1.1)
@ic
def star(k):
    P=[]
    for i in range(10): a=math.pi/2+i/10*TAU+.25; r=.58 if i%2==0 else .27; P.append((-.25+math.cos(a)*r,-.25+math.sin(a)*r))
    slab(k,P,.13,CORE())
    for a,b,r in ((.75,.9,.2),(.95,.45,.12),(.3,.95,.12)): k.tube([(-.15+a*.2,-.15+b*.2,-.15),(a,b,-.2)],[r,.01],FIRE(),14)
@ic
def wick(k): k.lathe([(-.9,.36),(-.1,.33),(.02,.3)],WAX(),amp=.02); k.lathe([(-.95,.62),(-.88,.66),(-.84,.6)],GOLD()); k.tube([(.33,-.05,0),(.38,-.35,0),(.36,-.5,0)],[.07,.08,.09],WAX(),12); k.tube([(0,0,0),(.02,.16,0)],[.03,.025],pm('blk','#221814'),8); flame(k,0,.1,0,.62)
@ic
def glass(k):
    k.tube([(math.cos(i/16*TAU)*.55-.14,math.sin(i/16*TAU)*.55+.2,0) for i in range(17)],[.09]*17,GOLD(),12); k.blob((-.14,.2,0),(.5,.5,.07),pm('lens','#2f6fa8',.1,glow=('#3f8fd0','#9fdcff'),gs=.55)); k.blob((-.3,.38,.07),(.13,.08,.02),pm('hl','#ffffff',glow=('#ffffff','#ffffff'))); k.tube([(.26,-.2,0),(.75,-.72,0)],[.1,.13],LEATH(),14); k.tube([(.24,-.18,0),(.34,-.29,0)],[.13,.13],GOLD(),14,steps=2)
@ic
def oil(k): k.lathe([(-.85,.42),(-.7,.6),(-.35,.66),(.05,.5),(.3,.24),(.55,.22)],pm('amber','#c8660f',.12,glow=('#ff9a1f','#8a3404'),gs=.75)); k.lathe([(.5,.29),(.62,.29)],GOLD(),steps=1); k.lathe([(.62,.18),(.86,.2)],pm('cork','#a87a4a',.8),steps=1); k.blob((-.26,-.1,.5),(.07,.2,.04),pm('hl','#ffffff',glow=('#ffffff','#ffffff')))
@ic
def boots(k): m=LEATH(); k.tube([(-.2,.8,0),(-.22,.2,0),(-.2,-.35,0)],[.36,.31,.33],m,24,amp=.02); k.blob((.12,-.5,0),(.62,.28,.32),m,.02); k.blob((.1,-.74,0),(.68,.1,.36),pm('sole','#3a261a',.8)); k.lathe([(.68,.43),(.86,.45)],WAX(),(-.2,0,0),steps=1,amp=.03,freq=6); k.tube([(-.55,-.02,.0),(-.2,-.1,.33),(.12,-.1,.1)],[.05,.05,.05],GOLD(),8)
@ic
def cloak(k): m=pm('clk','#4a67b8',.8); k.lathe([(-.9,.85),(-.4,.68),(.2,.44),(.5,.3)],m,folds=9,fold=.13,hem=.05); k.tube([(-.34,.42,.14),(0,.36,.4),(.34,.42,.14)],[.17,.19,.17],pm('furw','#e8e2d4',.95),18,amp=.05,freq=8); k.blob((0,.66,-.1),(.42,.4,.36),m,.02); k.blob((0,.62,.14),(.27,.29,.2),pm('ins','#131a30',.9)); k.blob((0,.33,.6),.1,GOLD())
@ic
def lure(k):
    r=pm('mag','#cc3a30',.4); k.tube([(-.5,.25,0),(-.5,-.2,0),(-.3,-.62,0),(0,-.75,0),(.3,-.62,0),(.5,-.2,0),(.5,.25,0)],[.21]*7,r,18,flat=.9)
    for s in (-1,1): k.tube([(s*.5,.2,0),(s*.5,.52,0)],[.225,.225],IRON(),18,flat=.9,steps=2); k.blob((s*.3,.86,0),.09,ICE(),sub=2)
    k.blob((0,.72,0),.13,CORE(),sub=2)
@ic
def heart(k): m=pm('hrt','#d8322e',.25); k.blob((0,0,0),(.86,.86,.42),m,fn=lambda x,y,z:(x,y*.88+abs(x)*(.62-.12*abs(x))-.18,z*(1-.25*max(0,-y)))); k.blob((-.42,.42,.34),(.15,.1,.04),pm('hl','#ffffff',glow=('#ffffff','#ffffff')))
@ic
def ash(k):
    k.blob((0,-.42,0),(.88,.5,.6),pm('ashm','#8d8a90',.95),.14,3.5,fn=lambda x,y,z:(x,max(y,-.35),z)); r=random.Random(3)
    for i in range(9): a=r.uniform(-.65,.65); k.blob((a,-.18+.3*(1-a*a*1.6)*r.random(),.42),r.uniform(.05,.1),FIRE(),sub=2)
    k.tube([(.1,.1,0),(-.08,.4,0),(.12,.7,0),(0,.95,0)],[.05,.06,.045,.01],pm('smk','#b7b4bd',.9),10)
def studio(scale,target=(0,0,0),d=(.18,-1,.16),res=192):
    S.render.film_transparent=True; S.render.resolution_x=S.render.resolution_y=res; w=S.world or bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; next(n for n in w.node_tree.nodes if n.type=='BACKGROUND').inputs[0].default_value=(.35,.38,.5,1)
    for e,c,r in ((4.2,(1,.9,.75),(50,0,35)),(2.2,(.55,.7,1),(60,0,-130))): l=bpy.data.objects.new('l',bpy.data.lights.new('l','SUN')); l.data.energy=e; l.data.color=c; l.data.angle=.2; l.rotation_euler=[math.radians(a) for a in r]; S.collection.objects.link(l)
    c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); c.data.type='ORTHO'; c.data.ortho_scale=scale; d=Vector(d).normalized(); c.location=B(target)+d*12; c.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); S.collection.objects.link(c); S.camera=c
def shoot(path,mode='RGBA',q=88): i=S.render.image_settings; i.file_format='WEBP'; i.color_mode=mode; i.quality=q; S.render.filepath=path; bpy.ops.render.render(write_still=True)
if WHAT=='icons':
    studio(2.25)
    for n,f in I.items():
        k=Kit(); f(k); o=k.obj(n)
        if n in('spark','star'): b=o.modifiers.new('b','BEVEL'); b.width=.05; b.segments=3; [setattr(p,'use_smooth',False) for p in o.data.polygons]
        shoot(f'{OUT}/i_{n}.webp'); o.hide_render=True
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(OUT,'set_icons.blend')))
elif WHAT=='portraits':
    studio(1.75,(0,1.42,.1),(.22,-1,.12),256)
    kb=Kit(); A['keeper_body'][0](kb); bo=kb.obj('b'); kc=Kit(); A['keeper_cloth'][0](kc); cl=kc.obj('c'); g=pm('lamp','#201000',.5,glow=('#fff6d8','#ffcf6a'),gs=1.4); q=Kit(); q.blob((.55,1.6,.6),(.07,.1,.07),g); q.obj('l')
    for m in list(kb.mats)+list(kc.mats): # turn the bake materials into lit ones
        t=m.node_tree; e=next(n for n in t.nodes if n.type=='EMISSION'); o=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL'); src=e.inputs[0].links[0].from_socket; p=t.nodes.new('ShaderNodeBsdfPrincipled'); p.inputs['Roughness'].default_value=.8; mx=t.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; rg=[s for s in mx.inputs if s.type=='RGBA']; t.links.new(src,rg[0]); rg[1].default_value=(1,1,1,1); m['tint']=1; t.links.new([s for s in mx.outputs if s.type=='RGBA'][0],p.inputs['Base Color']); t.links.new(p.outputs[0],o.inputs[0])
        if m.name=='cloth': tint=rg[1]
    for n,c in (('rowan','#c8502e'),('tansy','#4f9a6a'),('flint','#5673c9')): tint.default_value=lin(c); shoot(f'{OUT}/k_{n}.webp')
else:
    # 14 x 14 m of forest floor; everything that crosses an edge is repeated on the other side
    T=14; n=280; rg=np.random.default_rng(5); r=random.Random(5)
    def per(beta,cut): # periodic noise from filtered white noise
        f=np.fft.fft2(rg.standard_normal((n,n))); q=np.hypot(*np.meshgrid(np.fft.fftfreq(n)*n,np.fft.fftfreq(n)*n)); w=np.where(q>0,1/np.maximum(q,1)**beta,0)*np.exp(-(q/cut)**2); a=np.fft.ifft2(f*w).real; return (a-a.mean())/a.std()
    big,mid,fine=per(1.2,9),per(1,30),per(.4,110); h=.07*big+.035*mid+.014*fine; idx=np.arange(n+1)%n; H=h[np.ix_(idx,idx)]
    gx,gy=np.meshgrid(np.linspace(0,T,n+1),np.linspace(0,T,n+1)); co=np.stack([gx,gy,H],-1).reshape(-1,3); a=np.arange(n)[None,:]+np.arange(n)[:,None]*(n+1); f=np.stack([a,a+1,a+n+2,a+n+1],-1).reshape(-1,4)
    me=bpy.data.meshes.new('g'); me.from_pydata(co.tolist(),[],f.tolist()); c=lambda h:np.array(lin(h)[:3]); ss=lambda x,a,b:np.clip((x-a)/(b-a),0,1)[...,None]
    moss=.75*big+.45*mid+.4*fine; m1=ss(moss,-.05,.45); d1=ss(mid+.8*fine,-1.4,1.4); soil=c('#3b3023')*(1-d1)+c('#5d4d38')*d1; d2=ss(mid*.6+fine,-1.6,1.6); gr=c('#37451f')*(1-d2)+c('#5c6b34')*d2; col=soil*(1-m1)+gr*m1; col=col*(1+.13*fine[...,None]).clip(.6,1.4)
    at=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); at.data.foreach_set('color',np.concatenate([col[np.ix_(idx,idx)],np.ones((n+1,n+1,1))],-1).reshape(-1).astype('f4')); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); g=bpy.data.objects.new('g',me); S.collection.objects.link(g)
    m=bpy.data.materials.new('gm'); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); v=t.nodes.new('ShaderNodeVertexColor'); v.layer_name='Col'; e=t.nodes.new('ShaderNodeEmission'); o=t.nodes.new('ShaderNodeOutputMaterial'); ao=t.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value=.25; t.links.new(v.outputs[0],ao.inputs[0]); t.links.new(ao.outputs[0],e.inputs[0]); t.links.new(e.outputs[0],o.inputs[0]); me.materials.append(m)
    k=Kit(); hz=lambda x,y:h[int(y/T*n)%n,int(x/T*n)%n]
    def place(x,y,rad,fn):
        for dx in (-T,0,T):
            for dy in (-T,0,T):
                if -rad<x+dx<T+rad and -rad<y+dy<T+rad: fn(x+dx,-(y+dy),hz(x,y)) # game z = -blender y
    LV=[mat('lf%d'%i,a,b,8,edge=.2,ao=.8) for i,(a,b) in enumerate((('#6e4020','#94602c'),('#573220','#7a482a'),('#86642c','#a68440'),('#4a3a26','#6a5636'),('#66301f','#874530')))]; PB=mat('peb','#55585e','#807f7e',9,edge=.4); TW=mat('twg','#4a3626','#785a3e',9); GR=[mat('gr1','#3d5224','#6c8340',9,edge=0),mat('gr2','#5c6630','#8f9048',9,edge=0)]
    for i in range(900):
        x,y,a,s,b=r.random()*T,r.random()*T,r.random()*TAU,r.uniform(.08,.17),r.uniform(-.03,.05); ml=LV[int(r.random()**1.4*5)]; ca,sa=math.cos(a),math.sin(a)
        def leaf(X,Z,H0):
            P=[(-1.25,0,0),(-.8,.02,0),(-.35,.05,.42),(.25,.06,.4),(1,.03,0),(.25,.06,-.4),(-.35,.05,-.42),(-.05,0,0)]; k.add([(X+(px*ca-pz*sa)*s,H0+.03+py*.5+b*px*.6+abs(pz)*.05,Z+(px*sa+pz*ca)*s) for px,py,pz in P],[(0,1,7),(1,2,7),(2,3,7),(3,4,7),(4,5,7),(5,6,7),(6,1,7)],ml)
        place(x,y,.3,leaf)
    for i in range(150):
        x,y,s=r.random()*T,r.random()*T,r.uniform(.03,.1)*(1.6 if i%17==0 else 1); place(x,y,.3,lambda X,Z,H0:k.blob((X,H0,Z),(s,s*.6,s*.8),PB,s*.3,6,2,i))
    for i in range(46):
        x,y,a,l=r.random()*T,r.random()*T,r.random()*TAU,r.uniform(.25,.6); place(x,y,.8,lambda X,Z,H0:k.tube([(X-math.cos(a)*l,H0+.02,Z-math.sin(a)*l),(X+.04,H0+.05,Z-.04),(X+math.cos(a)*l,H0+.03,Z+math.sin(a)*l)],[.022,.018,.006],TW,6,steps=3))
    for i in range(5200):
        x,y,q=r.random()*T,r.random()*T,r.random()*TAU
        if moss[int(y/T*n)%n,int(x/T*n)%n]<.15: continue
        gm=k._mat(GR[0 if i%5 else 1])
        def tuft(X,Z,H0):
            for j in range(5): a=q+j*1.25; l=.06+.03*(j%3); o_=len(k.v); k.v+=[B(p) for p in ((X+math.sin(a)*.011,H0,Z-math.cos(a)*.011),(X-math.sin(a)*.011,H0,Z+math.cos(a)*.011),(X+math.cos(a)*l,H0+.07,Z+math.sin(a)*l))]; k.f.append((o_,o_+1,o_+2)); k.m.append(gm)
        place(x,y,.3,tuft)
    k.obj('scatter'); S.cycles.samples=32; S.render.resolution_x=S.render.resolution_y=1536; c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); c.data.type='ORTHO'; c.data.ortho_scale=T; c.location=(T/2,T/2,8); S.collection.objects.link(c); S.camera=c
    shoot(f'{OUT}/ground_c.webp','RGB',84)
    nm=bpy.data.materials.new('nm'); nm.use_nodes=True; t=nm.node_tree; t.nodes.clear(); ge=t.nodes.new('ShaderNodeNewGeometry'); vm=t.nodes.new('ShaderNodeVectorMath'); vm.operation='MULTIPLY_ADD'; vm.inputs[1].default_value=(.5,.5,.5); vm.inputs[2].default_value=(.5,.5,.5); e=t.nodes.new('ShaderNodeEmission'); o=t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(ge.outputs['Normal'],vm.inputs[0]); t.links.new(vm.outputs[0],e.inputs[0]); t.links.new(e.outputs[0],o.inputs[0]); C.view_layer.material_override=nm; S.view_settings.view_transform='Raw'; S.cycles.samples=8; shoot(f'{OUT}/ground_n.webp','RGB',80)
