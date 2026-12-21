"""Builds and bakes every Emberwood model in headless Blender.
blender -b --factory-startup --python-exit-code 1 -P tools/ember_models.py -- <outdir> name [name...]
Shapes are written in game coordinates (x right, y up, z forward) and converted to Blender's z-up."""
import bpy, bmesh, sys, os, math, json, random
import numpy as np
from mathutils import Vector, noise
OUT=sys.argv[sys.argv.index('--')+1]; NAMES=sys.argv[sys.argv.index('--')+2:]
os.makedirs(OUT,exist_ok=True)
TAU=math.tau; C=bpy.context; B=lambda p:Vector((p[0],-p[2],p[1]))
def lin(h):
    h=h.lstrip('#'); return tuple(((v/12.92) if v<=.04045 else ((v+.055)/1.055)**2.4) for v in (int(h[i:i+2],16)/255 for i in (0,2,4)))+(1,)

# ---------- materials: a surface pattern per kind drives colour and bumps; output as emission so it bakes clean ----------
KIND=dict(bark='bark',barkx='bark',charlog='bark',sh='cloth',cloth='cloth',scarf='knit',fur='fur',stf='fur',beard='fur',moss='fur',sk='shell',skl='shell',sn='shell',hide='shell',stone='stone',stone2='stone',plank='wood',wood='wood',rings='wood',staff='wood',horn='wood',bone='stone',claw='wood',pine='needle',spst='leaf',sph='leaf',petal='leaf',fern='leaf',ashbed='stone')
BUMP=dict(bark=.055,cloth=.012,knit=.02,fur=.035,shell=.016,stone=.03,wood=.016,needle=.05,leaf=.014,soft=.008)
def mat(name,a,b,scale=4,stretch=(1,1,1),edge=.35,top=None,low=None,ao=.8,rough=.55):
    m=bpy.data.materials.get(name)
    if m: return m
    kind=KIND.get(name,'soft'); m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); N=t.nodes.new; L=t.links.new
    def math_(op,x,y=0,z=0):
        n=N('ShaderNodeMath'); n.operation=op
        for i,v in enumerate((x,y,z)):
            if isinstance(v,(int,float)): n.inputs[i].default_value=v
            else: L(v,n.inputs[i])
        return n.outputs[0]
    def rng(src,a0,a1,b0,b1):
        n=N('ShaderNodeMapRange'); n.clamp=True
        for i,v in enumerate((a0,a1,b0,b1),1): n.inputs[i].default_value=v
        L(src,n.inputs[0]); return n.outputs[0]
    def mix(op,fac,c1,c2):
        n=N('ShaderNodeMix'); n.data_type='RGBA'; n.blend_type=op; q=[s for s in n.inputs if s.type=='RGBA']
        if isinstance(fac,(int,float)): n.inputs[0].default_value=fac
        else: L(fac,n.inputs[0])
        for s_,v in zip(q,(c1,c2)):
            if isinstance(v,tuple): s_.default_value=v
            else: L(v,s_)
        return [o for o in n.outputs if o.type=='RGBA'][0]
    co=N('ShaderNodeTexCoord').outputs['Object']
    def noise_(sc,st=(1,1,1),det=5,ro=.6,dist=0):
        mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=[sc*q for q in st]; L(co,mp.inputs['Vector']); n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1; n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=ro; n.inputs['Distortion'].default_value=dist; L(mp.outputs[0],n.inputs['Vector']); return n.outputs[0]
    def cells(sc,st=(1,1,1),warp=.25,feat='DISTANCE_TO_EDGE'):
        w=N('ShaderNodeTexNoise'); w.inputs['Scale'].default_value=sc*.6; L(co,w.inputs['Vector']); ad=N('ShaderNodeVectorMath'); ad.operation='MULTIPLY_ADD'; L(w.outputs[1],ad.inputs[0]); ad.inputs[1].default_value=(warp/sc*4,)*3; L(co,ad.inputs[2])
        mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=[sc*q for q in st]; L(ad.outputs[0],mp.inputs['Vector']); v=N('ShaderNodeTexVoronoi'); v.feature=feat; v.inputs['Scale'].default_value=1; L(mp.outputs[0],v.inputs['Vector']); return v.outputs['Distance']
    crack=None
    if kind=='bark': ax=stretch; crack=rng(math_('ABSOLUTE',math_('ADD',noise_(6.5,ax,4,.55,.6),-.5)),0,.075,0,1); p=math_('ADD',math_('MULTIPLY',crack,.4),math_('MULTIPLY',noise_(19,ax,6,.65,.4),.62))
    elif kind=='fur': p=math_('ADD',math_('MULTIPLY',noise_(26,(1,1,.17),4,.65,.5),.75),math_('MULTIPLY',noise_(7,(1,1,.4),3),.25))
    elif kind=='cloth': p=math_('ADD',math_('MULTIPLY',noise_(30,(1,1,.12),3),.5),math_('MULTIPLY',noise_(60,(1,1,1),2),.5))
    elif kind=='knit': w=N('ShaderNodeTexWave'); w.bands_direction='Z'; w.inputs['Scale'].default_value=9; w.inputs['Distortion'].default_value=1.2; L(co,w.inputs['Vector']); p=math_('ADD',math_('MULTIPLY',w.outputs[1],.6),math_('MULTIPLY',noise_(40),.4))
    elif kind=='shell': p=math_('ADD',math_('MULTIPLY',noise_(8,(1,1,1),3,.5,.4),.6),math_('MULTIPLY',noise_(34,(1,1,1),3),.4))
    elif kind=='stone': crack=rng(cells(2.6,(1,1,1),.5),0,.05,.25,1); p=math_('ADD',math_('MULTIPLY',noise_(11,(1,1,1),8,.72),.85),math_('MULTIPLY',crack,.15))
    elif kind=='wood': p=noise_(11,stretch,7,.68,.8)
    elif kind=='needle': p=noise_(24,(1,1,.3),4,.7,.4)
    elif kind=='leaf': p=math_('ADD',math_('MULTIPLY',noise_(24,(1,1,.2),4,.55,.3),.65),math_('MULTIPLY',noise_(7,(1,1,1),3),.35))
    else: p=noise_(14,(1,1,1),5)
    big=noise_(1.6,(1,1,1),2,.4); v=math_('ADD',math_('MULTIPLY',p,.78),math_('MULTIPLY',big,.22))
    rp=N('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position=.3; rp.color_ramp.elements[1].position=.68; rp.color_ramp.elements[0].color=lin(a); rp.color_ramp.elements[1].color=lin(b); L(v,rp.inputs[0]); col=rp.outputs[0]
    if crack: col=mix('MULTIPLY',rng(crack,0,.9,.62,0),col,(.2,.17,.17,1))
    g=N('ShaderNodeNewGeometry'); sp=N('ShaderNodeSeparateXYZ'); L(g.outputs['Normal'],sp.inputs[0])
    if edge: # worn edges are a lighter shade of the same colour, creases a darker one
        br=mix('MULTIPLY',1,col,(1.7,1.62,1.5,1)); col=mix('MIX',rng(g.outputs['Pointiness'],.53,.62,0,edge),col,br); col=mix('MULTIPLY',rng(g.outputs['Pointiness'],.48,.4,0,.65),col,(.3,.25,.3,1))
    if low: ps=N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'],ps.inputs[0]); col=mix('MIX',rng(ps.outputs[2],0,low[1],.8,0),col,lin(low[0]))
    if top: # moss gathers only on the parts that face the sky
        cov=math_('ADD',sp.outputs[2],math_('MULTIPLY',math_('ADD',noise_(5,(1,1,1),6,.7),-.5),1.1)); mc=mix('MIX',rng(noise_(38,(1,1,1),3),.35,.65,0,1),tuple(q*.42 for q in lin(top)[:3])+(1,),lin(top)); col=mix('MIX',rng(cov,.8,.92,0,1),col,mc)
    ao_n=N('ShaderNodeAmbientOcclusion'); ao_n.samples=12; ao_n.only_local=True; # otherwise the low copy on top casts dark triangles
    ao_n.inputs['Distance'].default_value=.35; col=mix('MULTIPLY',ao,col,ao_n.outputs['Color'])
    e=N('ShaderNodeEmission'); L(col,e.inputs[0]); bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=1; bp.inputs['Distance'].default_value=BUMP[kind]; L(p,bp.inputs['Height']); d=N('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(0,0,0,1); L(bp.outputs[0],d.inputs['Normal'])
    ad=N('ShaderNodeAddShader'); L(e.outputs[0],ad.inputs[0]); L(d.outputs[0],ad.inputs[1]); o=N('ShaderNodeOutputMaterial'); L(ad.outputs[0],o.inputs[0]); return m

# ---------- shape helpers ----------
class Kit:
    def __init__(s): s.v=[];s.f=[];s.m=[];s.mats=[];s.fuse={}
    def _mat(s,m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def add(s,v,f,m,amp=0,freq=3,ridge=(1,1,1),seed=0):
        """vertices in game space; amp pushes them along the normal with fractal noise"""
        bm=bmesh.new(); vs=[bm.verts.new(B(p)) for p in v]
        for q in f:
            try: bm.faces.new([vs[i] for i in q])
            except ValueError: pass
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.normal_update()
        if amp:
            off=Vector((seed*7.3,seed*3.1,seed))
            for x in bm.verts: x.co+=x.normal*amp*noise.fractal(Vector((x.co.x*ridge[0],x.co.y*ridge[2],x.co.z*ridge[1]))*freq+off,1,2,4)
        bm.verts.index_update(); o=len(s.v); s.v+=[x.co.copy() for x in bm.verts]; mi=s._mat(m)
        for q in bm.faces: s.f.append([x.index+o for x in q.verts]); s.m.append(mi)
        bm.free(); return s
    def blob(s,c,r,m,amp=0,freq=3,sub=4,seed=0,ridge=(1,1,1),fn=None):
        r=(r,)*3 if isinstance(r,(int,float)) else r; bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1); bm.verts.index_update()
        v=[(p.co.x,p.co.z,-p.co.y) for p in bm.verts]
        if fn: v=[fn(*p) for p in v]
        v=[(c[0]+x*r[0],c[1]+y*r[1],c[2]+z*r[2]) for x,y,z in v]; f=[[q.index for q in g.verts] for g in bm.faces]; bm.free(); return s.add(v,f,m,amp,freq,ridge,seed)
    def tube(s,pts,rad,m,seg=14,amp=0,freq=3,ridge=(1,1,1),seed=0,flat=1,steps=6,lobes=0,lobe=0):
        """smooth swept tube through pts; rad per point (0 closes to a tip)"""
        P=[Vector(p) for p in pts]; n=len(P); rad=list(rad) if hasattr(rad,'__len__') else [rad]*n; Q=[];R=[]
        for i in range(n-1):
            p0,p1,p2,p3=P[max(0,i-1)],P[i],P[i+1],P[min(n-1,i+2)]
            for k in range(steps):
                t=k/steps; Q.append(.5*((2*p1)+(p2-p0)*t+(2*p0-5*p1+4*p2-p3)*t*t+(3*p1-p0-3*p2+p3)*t**3)); R.append(rad[i]+(rad[i+1]-rad[i])*t)
        Q.append(P[-1]);R.append(rad[-1]); v=[];f=[]; up=Vector((0,0,1)) if abs((Q[1]-Q[0]).normalized().z)<.9 else Vector((1,0,0)); T0=(Q[1]-Q[0]).normalized(); X=T0.cross(up).normalized()
        for i,q in enumerate(Q):
            T=(Q[min(i+1,len(Q)-1)]-Q[max(i-1,0)]).normalized(); X=(X-T*X.dot(T)).normalized(); Y=T.cross(X)
            for k in range(seg):
                a=k/seg*TAU; r=max(R[i],.002)*(1+lobe*math.cos(a*lobes)); v.append(tuple(q+X*math.cos(a)*r+Y*math.sin(a)*r*flat))
            if i:
                for k in range(seg): a=(i-1)*seg;b=i*seg;j=(k+1)%seg; f.append((a+k,a+j,b+j,b+k))
        v+= [tuple(Q[0]),tuple(Q[-1])]; e=len(v)
        for k in range(seg): j=(k+1)%seg; f.append((e-2,j,k)); f.append((e-1,(len(Q)-1)*seg+k,(len(Q)-1)*seg+j))
        return s.add(v,f,m,amp,freq,ridge,seed)
    def lathe(s,prof,m,c=(0,0,0),seg=64,folds=0,fold=0,sharp=1,hem=0,amp=0,freq=3,seed=0,lean=(0,0),steps=5):
        """revolved profile [(height,radius)] with cloth folds that grow towards the first point"""
        pr=[];n=len(prof)
        for i in range(n-1):
            for k in range(steps): t=k/steps; pr.append([prof[i][j]+(prof[i+1][j]-prof[i][j])*t for j in (0,1)])
        pr.append(list(prof[-1])); v=[];f=[];h0,h1=pr[0][0],pr[-1][0]
        for i,(y,r) in enumerate(pr):
            t=(y-h0)/((h1-h0) or 1); g=max(0,1-t)
            for k in range(seg):
                a=k/seg*TAU; w=math.cos(a*folds+1.7*math.sin(a*2+seed)+seed); w=math.copysign(abs(w)**sharp,w); q=r*(1+fold*g*w)
                v.append((c[0]+math.cos(a)*q+lean[0]*t*t,c[1]+y+(hem*g**6*w),c[2]+math.sin(a)*q+lean[1]*t*t))
            if i:
                for k in range(seg): a=(i-1)*seg;b=i*seg;j=(k+1)%seg; f.append((a+k,a+j,b+j,b+k))
        e=len(v); v+=[(c[0],c[1]+pr[0][0]+(.05 if pr[0][1]>.1 else 0),c[2]),(c[0]+lean[0],c[1]+pr[-1][0],c[2]+lean[1])]; l=(len(pr)-1)*seg
        for k in range(seg): j=(k+1)%seg; f.append((e,j,k)); f.append((e+1,l+k,l+j))
        return s.add(v,f,m,amp,freq,(1,1,1),seed)
    def box(s,c,d,m,amp=0,cut=5,bev=.03,seed=0,ry=0):
        bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
        for q in bm.verts: q.co=Vector((q.co.x*d[0],q.co.y*d[1],q.co.z*d[2]))
        bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=2,affect='EDGES'); bmesh.ops.triangulate(bm,faces=bm.faces[:]); bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=cut,use_grid_fill=True); bm.verts.index_update()
        k,h=math.cos(ry),math.sin(ry); v=[(c[0]+p.co.x*k+p.co.z*h,c[1]+p.co.y,c[2]-p.co.x*h+p.co.z*k) for p in bm.verts]; f=[[q.index for q in g.verts] for g in bm.faces]; bm.free(); return s.add(v,f,m,amp,4,(1,1,1),seed)
    def obj(s,name):
        out=[]; F={m.name:q for m,q in s.fuse.items()}
        for mi in range(len(s.mats)):
            fs=[f for f,x in zip(s.f,s.m) if x==mi]; ids=sorted({i for f in fs for i in f}); mp={v:i for i,v in enumerate(ids)}; me=bpy.data.meshes.new(name); me.from_pydata([s.v[i] for i in ids],[],[[mp[i] for i in f] for f in fs]); me.update(); me.materials.append(s.mats[mi]); o=bpy.data.objects.new(name,me); C.scene.collection.objects.link(o); q=F.get(s.mats[mi].name)
            if q: modapply(o,'REMESH',mode='VOXEL',voxel_size=q[0],use_smooth_shade=True); modapply(o,'SMOOTH',factor=.5,iterations=q[1]); o.data.materials.clear(); o.data.materials.append(s.mats[mi]); o.data.polygons.foreach_set('material_index',[0]*len(o.data.polygons))
            o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons)); out.append(o)
        only(*out)
        if len(out)>1: bpy.ops.object.join()
        o=out[-1]; o.name=name; return o

# ---------- the models ----------
A={}; BARK=lambda:mat('bark','#3a2c22','#7a624c',5,(1,1,.16),edge=.35,top='#5a7038')
def reg(tris,tex=512,vox=.028,eyes=None):
    def d(fn): A[fn.__name__]=(fn,tris,tex,vox,eyes or []); return fn
    return d
@reg(1000,1024,eyes=[(.11,1.37,.34,.055),(-.11,1.37,.34,.055)])
def shade(k):
    cl=mat('sh','#3f3268','#7763ab',3.5,(1,1,.5),.45,low=('#2a2148',.5)); vd=mat('void','#0c0916','#191230',3,edge=0); bn=mat('claw','#6d6390','#b3a8cc',6); k.fuse={cl:(.02,5)}
    k.lathe([(0,.66),(.25,.55),(.7,.4),(1.05,.31),(1.18,.2)],cl,folds=9,fold=.2,sharp=.8,hem=.1,amp=.03,seed=2)
    k.blob((0,1.38,-.02),(.35,.38,.36),cl,.04,3,fn=lambda x,y,z:(x*(1-.3*max(0,y)),y+.5*max(0,y)**2*(1 if z<.3 else .7),z-.45*max(0,y)**2-(.34*max(0,z)**2 if abs(x)<.62 else 0)))
    k.blob((0,1.34,.17),(.2,.25,.16),vd)
    for s in (-1,1):
        k.tube([(s*.24,1.08,0),(s*.5,.92,.2),(s*.42,.88,.52)],[.12,.15,.17],cl,amp=.03,lobes=5,lobe=.12)
        for j in (-1,0,1): k.tube([(s*.42+j*.06,.88,.5),(s*.42+j*.09,.86,.68),(s*.42+j*.07,.74,.8)],[.034,.028,.004],bn,8)
@reg(760,vox=.017,eyes=[(.09,.5,.62,.045),(-.09,.5,.62,.045),(.17,.56,.55,.03),(-.17,.56,.55,.03)])
def skitter(k):
    sh=mat('sk','#6a2f3c','#b8606a',5,edge=.35); dk=mat('skl','#3a1e2c','#7d4452',7,edge=.5); bn=mat('fang','#a8957a','#e0d0b0',6); k.fuse={sh:(.016,5)}
    k.blob((0,.42,.3),(.27,.21,.32),sh,.03,4); k.blob((0,.52,-.32),(.38,.34,.46),sh,.05,3,seed=2)
    for i in range(7): a=(i-3)*.42; k.tube([(math.sin(a)*.3,.62+.17*math.cos(a),-.3-.05*(i%2)),(math.sin(a)*.46,.76+.24*math.cos(a),-.46)],[.06,.003],bn,7)
    for s in (-1,1):
        k.tube([(s*.09,.36,.55),(s*.17,.3,.74),(s*.04,.24,.82)],[.05,.04,.004],bn,8)
        for z,b in ((.36,.32),(.12,.06),(-.1,-.24),(-.28,-.6)): k.tube([(s*.2,.42,z*.8),(s*.5,.76,b*.9),(s*.68,.42,b*1.2),(s*.8,.0,b*1.45)],[.066,.055,.04,.008],dk,9,amp=.012,freq=9)
@reg(700,eyes=[(0,1.17,.43,.125)])
def snuffer(k):
    sk=mat('sn','#2c6688','#74b8cc',3.5,(1,1,.6),.5,low=('#173a5c',.7)); dk=mat('sno','#0e1f33','#1b3a55',4,edge=0); k.fuse={sk:(.018,6)}
    k.blob((0,1.15,0),(.42,.46,.42),sk,.05,3,fn=lambda x,y,z:(x*(1+.16*max(0,-y)),y+.32*max(0,y)**3,z-.3*max(0,y)**2)); k.blob((0,1.17,.27),(.21,.19,.17),dk)
    for s in (-1,1): k.tube([(s*.22,1.45,-.05),(s*.42,1.68,-.1),(s*.38,1.92,-.24)],[.09,.06,.005],sk,9)
    for i in range(7):
        a=i/7*TAU; x,z=math.cos(a)*.3,math.sin(a)*.26; k.tube([(x,.95,z),(x*1.25,.62,z-.06),(x*.8,.32,z-.24),(x*1.2,.08+.05*(i%3),z-.42)],[.13,.085,.05,.004],sk,9,amp=.02)
@reg(1300,1024,vox=.03,eyes=[(.21,1.66,.6,.085),(-.21,1.66,.6,.085)])
def husk(k):
    bk=BARK(); vd=mat('void2','#120c09','#2a1a12',4,edge=0); cp=mat('cap','#a8452e','#dd8256',5,top='#efb585'); st=mat('stem','#cbb898','#efe2c8',6); wd=mat('wood','#9a7448','#cda873',9,(1,1,.4)); k.fuse={bk:(.028,5)}
    k.tube([(0,0,0),(.03,.6,-.03),(-.02,1.3,0),(.02,2.05,.05)],[.88,.66,.62,.6],bk,40,amp=.14,freq=2.4,ridge=(1.6,.3,1.6),lobes=7,lobe=.07)
    for i in range(9): a=i/9*TAU; r=.42; h=.35+.45*((i*37%10)/10); k.tube([(math.cos(a)*r,1.9,math.sin(a)*r+.05),(math.cos(a)*r*1.12,2.0+h,math.sin(a)*r*1.12+.05)],[.18,.01],wd if i%2 else bk,7,amp=.02)
    for s in (-1,1):
        k.blob((s*.21,1.66,.52),(.16,.14,.12),vd); k.tube([(s*.45,1.4,.1),(s*1.05,1.35,.2),(s*1.12,.75,.48),(s*1.02,.35,.62)],[.27,.21,.2,.25],bk,16,amp=.08,ridge=(1.5,.6,1.5))
        for j in (-1,0,1): k.tube([(s*1.02+j*.12,.4,.62),(s*1.04+j*.2,.16,.86),(s*1.0+j*.17,.02,.98)],[.09,.06,.006],bk,8)
    k.tube([(-.3,1.27,.6),(0,1.2,.68),(.3,1.27,.6)],[.03,.1,.03],vd,10,flat=.8)
    for i in range(6): a=i/6*TAU+.4; k.tube([(math.cos(a)*.6,.3,math.sin(a)*.6),(math.cos(a)*1.0,.07,math.sin(a)*1.0),(math.cos(a)*1.25,-.03,math.sin(a)*1.25)],[.27,.14,.02],bk,10,amp=.05)
    for x,y,z,r in ((.5,1.9,.1,.2),(.62,1.62,-.15,.15),(-.55,1.75,-.12,.17)): k.tube([(x,y-.12,z),(x*1.25,y+.14,z)],[.05,.045],st,8); k.blob((x*1.25,y+.15,z),(r,r*.6,r),cp,fn=lambda x,y,z:(x,max(y,-.15),z),sub=3)
@reg(900,vox=.022,eyes=[(.2,1.98,.3,.06),(-.2,1.98,.3,.06)])
def spitter(k):
    sm=mat('spst','#3c5c2c','#7ba04c',5,(1,1,.4),.5); hd=mat('sph','#6c8f35','#b4c95c',4,edge=.5); pt=mat('petal','#a03468','#e48aa8',4,edge=.5); tt=mat('tooth','#d8c9a0','#fff2d0',6); vd=mat('void3','#2a0818','#5a1734',5,edge=0); k.fuse={sm:(.018,4)}
    k.tube([(0,0,0),(.09,.5,-.13),(-.05,1.1,-.13),(0,1.55,0)],[.2,.14,.12,.17],sm,14,amp=.03); k.blob((0,1.75,.02),(.42,.4,.42),hd,.05,3); k.blob((0,1.68,.34),(.25,.21,.15),vd)
    for i in range(9): a=i/9*TAU; x,y=math.cos(a),math.sin(a); k.tube([(x*.24,1.68+y*.2,.36),(x*.38,1.68+y*.34,.52),(x*.56,1.68+y*.52,.46)],[.08,.14,.01],pt,10,flat=.3)
    for i in range(8): a=i/8*TAU+.2; x,y=math.cos(a),math.sin(a); k.tube([(x*.2,1.68+y*.17,.42),(x*.09,1.68+y*.07,.56)],[.04,.004],tt,6)
    for i in range(7): a=i/7*TAU+.3; x,z=math.cos(a),math.sin(a); k.tube([(x*.08,.08,z*.08),(x*.4,.38,z*.4),(x*.76,.1,z*.76)],[.07,.17,.01],sm,10,flat=.25)
    for s in (-1,1): k.tube([(s*.02,.9,-.13),(s*.42,1.14,.04),(s*.72,.92,.2)],[.05,.15,.01],sm,10,flat=.28)
@reg(2400,1024,vox=.036,eyes=[(.27,3.12,1.13,.1),(-.27,3.12,1.13,.1)])
def brute(k):
    fu=mat('fur','#43201b','#8c4a38',3.2,edge=.3,top='#5d7238',low=('#241210',.7)); sk=mat('hide','#6d4236','#a87058',4,edge=.3); hn=mat('horn','#8f7850','#dcc696',6,(1,1,.3)); vd=mat('void4','#1a0c0a','#351714',4,edge=0); k.fuse={fu:(.036,9),sk:(.026,4)}
    k.blob((0,2.3,-.12),(1.2,1.05,.95),fu,.14,2.2,5); k.blob((0,1.45,0),(.86,.8,.72),fu,.08,2.4); k.blob((0,3.0,.6),(.6,.56,.58),fu,.05,3); k.blob((0,2.83,1.04),(.37,.29,.3),sk,.02,4); k.tube([(-.24,2.72,1.27),(0,2.67,1.35),(.24,2.72,1.27)],[.03,.07,.03],vd,9)
    for s in (-1,1):
        k.blob((s*1.0,2.72,-.02),(.62,.58,.6),fu,.08,3); k.tube([(s*.95,2.6,0),(s*1.55,2.05,.12),(s*1.66,1.3,.38),(s*1.52,.72,.62)],[.52,.46,.42,.36],fu,24,amp=.05,freq=2.5)
        k.tube([(s*1.56,.9,.54),(s*1.5,.55,.7),(s*1.46,.3,.8)],[.27,.34,.33],sk,18,flat=.85)
        for j in range(4): u=(j-1.5)*.17; k.tube([(s*1.46+u,.36,.95),(s*1.46+u*1.25,.2,1.2),(s*1.46+u*1.2,.05,1.27)],[.13,.115,.05],sk,10)
        k.tube([(s*.4,1.35,0),(s*.62,.85,.12),(s*.62,.42,.05),(s*.64,.12,.08)],[.5,.42,.33,.34],fu,20,amp=.04); k.blob((s*.65,.13,.26),(.34,.16,.44),sk,.02)
        for j in range(3): k.blob((s*.65+(j-1)*.2,.1,.68),(.11,.09,.13),sk,sub=3)
        k.tube([(s*.4,3.36,.52),(s*1.0,3.55,.52),(s*1.28,4.0,.72),(s*1.08,4.45,1.02)],[.2,.18,.13,.015],hn,14,amp=.02,freq=8,ridge=(.3,2,.3)); k.tube([(s*.19,2.7,1.24),(s*.25,2.98,1.42)],[.06,.01],hn,8); k.blob((s*.27,3.12,1.02),(.14,.12,.12),vd,sub=3)
@reg(2300,1024,vox=.036,eyes=[(.21,4.2,2.3,.1),(-.21,4.2,2.3,.1)])
def stag(k):
    fu=mat('stf','#2f2a50','#665a8c',3,(1.6,1.6,.5),.45,top='#45623f',low=('#1c1836',1.2)); bo=mat('bone','#b5a88c','#f3ead2',6,edge=.3); vd=mat('void5','#0d0a1a','#201a3a',4,edge=0); ms=mat('moss','#33492c','#6d8c4a',7); k.fuse={fu:(.036,10),bo:(.022,2)}
    k.blob((0,2.45,-.35),(.82,.88,1.65),fu,.14,2.2,5,ridge=(1.4,.7,1)); k.blob((0,2.6,.75),(.74,.85,.7),fu,.1,2.6); k.tube([(0,2.9,.9),(0,3.5,1.4),(0,4.05,1.6)],[.62,.44,.32],fu,20,amp=.12,ridge=(2,.5,2)); k.tube([(0,2.6,-1.6),(0,2.95,-2.05),(0,2.6,-2.4)],[.26,.2,.02],fu,12)
    k.blob((0,4.2,1.8),(.32,.33,.42),bo,.03,4); k.tube([(0,4.12,2.0),(0,3.92,2.5),(0,3.82,2.75)],[.27,.18,.13],bo,16,amp=.02,flat=.9)
    for s in (-1,1):
        k.blob((s*.2,4.2,2.13),(.13,.13,.13),vd,sub=3); k.blob((s*.07,3.86,2.82),(.035,.05,.06),vd,sub=2); k.tube([(s*.3,4.2,1.6),(s*.62,4.3,1.5)],[.1,.01],fu,8,flat=.5)
        for z,b in ((.75,.12),(-1.4,-.18)): k.tube([(s*.46,2.4,z),(s*.56,1.5,z+b),(s*.5,.85,z-b*.8),(s*.52,.1,z+.05)],[.46,.25,.14,.13],fu,18,amp=.03); k.blob((s*.42,2.25,z),(.4,.6,.48),fu,.05,3); k.tube([(s*.52,.24,z+.05),(s*.52,0,z+.13)],[.12,.19],vd,10)
        an=[(s*.17,4.45,1.65),(s*.6,4.95,1.45),(s*1.15,5.45,1.4),(s*1.3,6.15,1.55),(s*1.05,6.7,1.75)]; k.tube(an,[.12,.105,.09,.065,.008],bo,10,amp=.02,freq=6)
        for a,b,c in ((an[1],(s*.55,5.35,1.85),(s*.62,5.65,2.15)),(an[2],(s*1.7,5.6,1.35),(s*2.1,6.0,1.5)),(an[2],(s*.95,5.8,1.75),(s*.85,6.2,1.95)),(an[3],(s*1.75,6.4,1.6),(s*2.0,6.8,1.75)),(an[1],(s*.95,4.95,1.1),(s*1.3,5.1,.85))): k.tube([a,b,c],[.08,.055,.006],bo,8)
        for y,z in ((5.35,1.42),(5.85,1.48)): k.tube([(s*1.2,y,z),(s*1.24,y-.45,z)],[.08,.008],ms,8,amp=.04,freq=9)
    for i in range(7): z=1.0-i*.42; k.tube([((i%2-.5)*.5,3.15,z),((i%2-.5)*1.2,2.8,z),((i%2-.5)*1.55,2.0,z)],[.12,.11,.01],ms,8,flat=.5,amp=.05,freq=6)
CLOTH=lambda:mat('cloth','#9a9a9a','#e6e6e6',5,(1,1,.4),.35,low=('#6a6a6a',.35))
@reg(1100,1024,vox=.016)
def keeper_cloth(k):
    c=CLOTH(); k.fuse={c:(.016,3)}; k.lathe([(0,.56),(.2,.5),(.6,.36),(1.0,.25),(1.2,.17)],c,folds=8,fold=.16,sharp=.9,hem=.05,amp=.015)
    k.tube([(.2,1.05,.04),(.42,.95,.16),(.52,.98,.27)],[.11,.13,.13],c,12,amp=.01); k.tube([(-.2,1.05,.04),(-.4,.82,.1),(-.34,.62,.26)],[.11,.13,.13],c,12,amp=.01)
    k.blob((0,1.585,0),(.6,.055,.6),c,sub=4,amp=.004,fn=lambda x,y,z:(x,y+1.1*math.sin(math.atan2(z,x)*2+.6)*(x*x+z*z)**2,z)); k.tube([(0,1.58,0),(0,1.8,-.02),(.02,2.05,-.12),(.09,2.2,-.32),(.1,2.12,-.5)],[.3,.235,.15,.08,.012],c,18,amp=.02,freq=5)
@reg(1200,1024,vox=None)
def keeper_body(k):
    sk=mat('skin','#d99a72','#f5c9a2',5,edge=.15); sc=mat('scarf','#c9a35a','#f3dc9c',9,(1,1,3),.4); br=mat('beard','#b9a68e','#efe4d2',9,(2,2,.5),.4); wd=mat('staff','#4e3826','#8f6b46',9,(1,1,.3)); br2=mat('brass','#8a6426','#e0b75a',6,edge=.35); bt=mat('boot','#3a2a20','#6d5040',6); bd=mat('band','#3a2a20','#5f4430',6)
    k.blob((0,1.42,.03),(.24,.24,.23),sk,sub=3); k.blob((0,1.4,.27),(.05,.05,.06),sk,sub=2); k.blob((0,1.28,.15),(.2,.21,.14),br,.05,7,sub=3,fn=lambda x,y,z:(x*(1+.3*min(0,y)),y,z))
    k.lathe([(1.12,.24),(1.19,.29),(1.27,.24)],sc,folds=6,fold=.06); k.tube([(-.16,1.18,.16),(-.22,.95,.33),(-.2,.72,.38)],[.08,.085,.06],sc,8,flat=.4); k.lathe([(1.61,.305),(1.7,.275)],bd,steps=1)
    for s in (-1,1): k.blob((s*.17,.07,.12),(.12,.09,.2),bt,sub=2); k.blob((s*.09,1.46,.235),.024,bt,sub=1)
    k.blob((.55,1.0,.33),.085,sk,sub=2); k.blob((-.33,.6,.33),.08,sk,sub=2); k.tube([(.55,0,.33),(.55,1,.33),(.56,1.85,.28),(.55,2.05,.42),(.55,1.98,.6)],[.04,.036,.034,.03,.025],wd,8,amp=.015,freq=6)
    k.tube([(.55,1.98,.6),(.55,1.86,.6)],[.012,.012],br2,5); k.lathe([(1.74,.15),(1.8,.1),(1.87,.03)],br2,(.55,0,.6),12,steps=1); k.lathe([(1.4,.12),(1.46,.13)],br2,(.55,0,.6),12,steps=1)
    for i in range(4): a=i/4*TAU+.78; x,z=.55+math.cos(a)*.11,.6+math.sin(a)*.11; k.tube([(x,1.44,z),(x,1.76,z)],[.012,.012],br2,4,steps=1)
@reg(1200,1024,vox=.04)
def tree0(k): # dead oak
    b=BARK(); r=random.Random(4); k.tube([(0,-.1,0),(.05,1,.04),(-.08,2.3,0),(.1,3.6,.08),(.02,4.9,-.1),(.2,6,-.05)],[.4,.29,.24,.17,.1,.01],b,24,amp=.1,freq=2.2,ridge=(1.8,.35,1.8),lobes=5,lobe=.08)
    for i in range(6): a=i/6*TAU+.3; k.tube([(math.cos(a)*.2,.4,math.sin(a)*.2),(math.cos(a)*.6,.1,math.sin(a)*.6),(math.cos(a)*1.0,-.06,math.sin(a)*1.0)],[.2,.12,.02],b,10,amp=.04)
    for y,a,l in ((2.1,.3,1.7),(2.6,2.6,1.9),(3.2,4.4,1.6),(3.7,1.3,1.4),(4.3,3.4,1.1),(4.7,5.6,.9)):
        x,z=math.cos(a),math.sin(a); e=(x*l,y+l*.75,z*l); m=(x*l*.55,y+l*.25,z*l*.55); k.tube([(0,y,0),m,e],[.13,.085,.012],b,10,amp=.03); a2=a+r.choice((-.7,.7)); k.tube([m,(m[0]+math.cos(a2)*.5,m[1]+.45,m[2]+math.sin(a2)*.5),(m[0]+math.cos(a2)*.7,m[1]+.95,m[2]+math.sin(a2)*.7)],[.07,.045,.006],b,8)
@reg(1200,1024,vox=.04)
def tree1(k): # pine with ragged, snowless boughs
    b=BARK(); g=mat('pine','#17342a','#44704a',4,edge=.35); k.tube([(0,-.1,0),(0,.7,0),(0,1.4,0)],[.32,.22,.18],b,14,amp=.06)
    for i,(y,r,h) in enumerate(((.62,1.3,1.05),(1.25,1.08,.95),(1.85,.82,.85),(2.4,.55,.95))): k.lathe([(y-.16,r),(y+.12,r*.72),(y+h*.55,r*.36),(y+h,.03)],g,folds=9-i,fold=.24,sharp=.7,hem=-.16,amp=.05,freq=4,seed=i*2+1)
@reg(420,vox=.04)
def tree2(k): # mossy boulders
    s=mat('stone','#4b505c','#878c96',3,edge=.35,top='#5b7440'); f=lambda q:(lambda x,y,z:tuple(round(c*q)/q*.45+c*.55 for c in (x,y,z))); k.blob((0,.34,0),(.82,.66,.74),s,.16,1.6,4,fn=f(3)); k.blob((.72,.18,.32),(.42,.36,.4),s,.1,2,4,3,fn=f(3)); k.blob((-.5,.12,.5),(.28,.22,.26),s,.07,2.5,3,5,fn=f(3))
@reg(560,vox=.025)
def log(k):
    b=mat('barkx','#3a2c22','#7a624c',5,(.16,1,1),edge=.35,top='#5a7038'); w=mat('rings','#8a6640','#d0a672',12); m=mat('cap2','#b8963c','#f0dc8c',6); k.tube([(-1.15,.24,.05),(-.3,.27,0),(.5,.25,.05),(1.15,.24,-.05)],[.3,.27,.26,.23],b,24,amp=.07,freq=2.5,ridge=(.4,2,2)); k.blob((-1.16,.24,.05),(.05,.24,.24),w,sub=3); k.blob((1.16,.24,-.05),(.05,.18,.18),w,sub=3); k.tube([(.2,.3,0),(.35,.7,.12),(.32,.95,.2)],[.1,.07,.05],b,10)
    for i,(x,z) in enumerate(((-.6,.24),(-.4,.27),(-.1,.25),(.62,.22))): k.blob((x,.3+.06*(i%2),z),(.13,.05,.11),m,sub=2)
@reg(420,256,vox=.02)
def shroom(k):
    c=mat('cap','#a8452e','#dd8256',5); s=mat('stem','#cbb898','#efe2c8',6); d=mat('dots','#efe6d0','#fffbea',5)
    for x,z,h,r in ((0,0,.42,.24),(.28,.12,.28,.17),(-.2,.2,.2,.13)):
        k.tube([(x,0,z),(x+.02,h*.6,z),(x,h,z)],[.07,.05,.055],s,10,amp=.01); k.blob((x,h,z),(r,r*.75,r),c,.012,5,3,fn=lambda x,y,z:(x,max(y,-.12),z))
        for i in range(5): a=i*2.4; q=.35+.1*i; k.blob((x+math.cos(a)*r*q,h+r*.75*math.sqrt(1-q*q),z+math.sin(a)*r*q),(.03,.016,.03),d,sub=1)
@reg(420,256,vox=None)
def fern(k):
    g=mat('fern','#3a5f34','#86a852',5,edge=.3,low=('#22391f',.2))
    for i in range(7):
        a=i/7*TAU+.2*(i%2); x,z=math.cos(a),math.sin(a); l=.75+.15*(i%3); k.tube([(0,.02,0),(x*l*.5,.42,z*l*.5),(x*l,.2,z*l)],[.02,.015,.004],g,4,steps=3)
        for j in range(1,7):
            t=j/7; px,pz=x*l*t,z*l*t; py=.02+1.55*t*(1-t)+.18*t*t; w=.24*(1-t)+.05
            for s in (-1,1): k.add([(px,py,pz),(px-z*s*w*.6+x*.04,py+.035,pz+x*s*w*.6+z*.04),(px-z*s*w+x*.12,py-.04,pz+x*s*w+z*.12),(px+x*.07,py,pz+z*.07)],[(0,1,2,3)],g)
@reg(900,vox=.022)
def camp(k):
    s=mat('stone2','#5a5a62','#a09c98',4,edge=.35); b=mat('charlog','#3a2a22','#7c5a40',6,(1,1,.2),top='#2a1c16'); e=mat('ashbed','#2a2422','#6c5f58',9)
    k.blob((0,0,0),(.82,.09,.82),e,.05,4)
    for i in range(10): a=i/10*TAU; k.blob((math.cos(a)*.95,.1,math.sin(a)*.95),(.2+.05*(i%3),.17+.03*(i%2),.2),s,.06,3,3,i)
    for i in range(6): a=i/6*TAU; k.tube([(math.cos(a)*.66,.06,math.sin(a)*.66),(math.cos(a)*.3,.5,math.sin(a)*.3),(-math.cos(a)*.06,.98,-math.sin(a)*.06)],[.12,.11,.08],b,12,amp=.03,freq=5,seed=i)
@reg(1200,vox=None)
def chest(k,lod=0):
    w=mat('plank','#58341c','#9a6638',5,(.12,1.6,1.6),.35); i=mat('iron','#7a5820','#d9ae50',6,edge=.45); d=mat('void6','#1a0f08','#2a1a10',4,edge=0); lo=lod==1; g=16 if lo else 40; bx=dict(cut=0,bev=.02) if lo else dict(cut=4,bev=.02)
    k.box((0,.27,0),(1.02,.52,.7),w,**bx); k.tube([(-.5,.53,0),(.5,.53,0)],[.345,.345],w,g,steps=1 if lo else 12)
    for x in (-.4,.4): k.box((x,.28,0),(.13,.56,.76),i,**bx); k.tube([(x-.058,.53,0),(x+.058,.53,0)],[.392,.392],i,g,steps=1 if lo else 3)
    k.box((0,.53,0),(1.07,.07,.75),i,**bx); k.box((0,.5,.39),(.22,.27,.08),i,**bx); k.blob((0,.47,.43),(.035,.05,.02),d,sub=1 if lo else 3)

# ---------- bake ----------
def cycles(samples=12):
    s=C.scene; s.render.engine='CYCLES'; s.cycles.samples=samples; s.cycles.use_denoising=False; s.render.bake.margin=10
    p=C.preferences.addons['cycles'].preferences
    for t in ('OPTIX','CUDA'):
        try:
            p.compute_device_type=t; p.get_devices()
            if any(d.type==t for d in p.devices):
                for d in p.devices: d.use=d.type==t
                s.cycles.device='GPU'; return
        except Exception: pass
def only(*obs):
    C.view_layer.update()
    for o in list(C.view_layer.objects): o and o.select_set(o in obs)
    C.view_layer.objects.active=obs[-1]
def modapply(o,kind,**kw):
    m=o.modifiers.new('m',kind)
    for a,b in kw.items(): setattr(m,a,b)
    only(o); bpy.ops.object.modifier_apply(modifier=m.name)
def ntris(o): o.data.calc_loop_triangles(); return len(o.data.loop_triangles)
def save_img(img,path,q=86):
    img.file_format='WEBP'; img.filepath_raw=path; img.save(quality=q)
def build(name):
    fn,tris,tex,vox,eyes=A[name]; k=Kit(); fn(k); hi=k.obj(name+'_hi')
    if name=='chest': k=Kit(); fn(k,1); lo=k.obj(name)
    else: lo=hi.copy(); lo.data=hi.data.copy(); lo.name=name; C.scene.collection.objects.link(lo)
    if vox: modapply(lo,'REMESH',mode='VOXEL',voxel_size=vox,use_smooth_shade=True)
    n=ntris(lo)
    if n>tris: modapply(lo,'DECIMATE',ratio=tris/n,use_collapse_triangulate=True)
    me=lo.data; me.materials.clear(); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4); bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=1e-4); bmesh.ops.triangulate(bm,faces=bm.faces); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    if vox: # thin tips can break off as tiny flakes: drop them
        todo=set(bm.verts); bad=[]
        while todo:
            q=[todo.pop()]; isl=q[:]
            while q:
                for e in q.pop().link_edges:
                    for v in e.verts:
                        if v in todo: todo.remove(v); q.append(v); isl.append(v)
            if len(isl)<9: bad+=isl
        bmesh.ops.delete(bm,geom=bad,context='VERTS')
    for f in bm.faces: f.smooth=True; f.material_index=0
    bm.to_mesh(me); bm.free()
    only(lo); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(60),island_margin=.006); bpy.ops.object.mode_set(mode='OBJECT')
    # how far does the low model stray from the detailed one? the bake rays must start outside that
    from mathutils.bvhtree import BVHTree
    hm=hi.data; hm.calc_loop_triangles(); tree=BVHTree.FromPolygons([v.co for v in hm.vertices],[t.vertices for t in hm.loop_triangles]); me.calc_loop_triangles(); gap=sorted(tree.find_nearest((me.vertices[t.vertices[0]].co+me.vertices[t.vertices[1]].co+me.vertices[t.vertices[2]].co)/3)[3] for t in me.loop_triangles); far=gap[int(len(gap)*.995)]
    m=bpy.data.materials.new(name+'_bake'); m.use_nodes=True; me.materials.append(m); t=m.node_tree; imgs={}
    bs=max(hi.dimensions)
    for kind,size in (('EMIT',tex),('NORMAL',max(256,tex//2))):
        im=bpy.data.images.new(name+kind,size,size)
        if kind=='NORMAL': im.colorspace_settings.name='Non-Color'
        nd=t.nodes.new('ShaderNodeTexImage'); nd.image=im; t.nodes.active=nd; nd.select=True; only(hi,lo)
        b=C.scene.render.bake; b.use_selected_to_active=True; b.cage_extrusion=max(.015,far*1.4); b.max_ray_distance=max(.04,far*3.2); bpy.ops.object.bake(type=kind,use_clear=True); imgs[kind]=im; save_img(im,os.path.join(OUT,f'{name}_{"c" if kind=="EMIT" else "n"}.webp'),84 if kind=='EMIT' else 80)
    # geometry back in game space, split only where uv/normal differ
    me.calc_loop_triangles(); uv=me.uv_layers.active.data; seen={};P=[];N=[];U=[];I=[]
    cn=me.corner_normals
    for tr in me.loop_triangles:
        for li in tr.loops:
            v=me.vertices[me.loops[li].vertex_index].co; n=cn[li].vector; w=uv[li].uv; key=(round(v.x,4),round(v.y,4),round(v.z,4),round(w.x,4),round(w.y,4),round(n.x,2),round(n.y,2),round(n.z,2))
            if key not in seen: seen[key]=len(P)//3; P+=[v.x,v.z,-v.y]; N+=[n.x,n.z,-n.y]; U+=[w.x,w.y]
            I.append(seen[key])
    json.dump(dict(p=[round(x,4) for x in P],n=[round(x,3) for x in N],u=[round(x,5) for x in U],i=I,eyes=eyes),open(os.path.join(OUT,name+'.json'),'w'))
    nt=m.node_tree; nt.nodes.clear(); a=nt.nodes.new('ShaderNodeBsdfPrincipled'); a.inputs['Roughness'].default_value=.85; o=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(a.outputs[0],o.inputs[0]); x=nt.nodes.new('ShaderNodeTexImage'); x.image=imgs['EMIT']; nt.links.new(x.outputs[0],a.inputs['Base Color']); y=nt.nodes.new('ShaderNodeTexImage'); y.image=imgs['NORMAL']; z=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(y.outputs[0],z.inputs['Color']); nt.links.new(z.outputs[0],a.inputs['Normal'])
    hi.hide_render=True; print('@@',name,'gap',round(far,3),'black',round(float(np.mean(np.array(imgs['EMIT'].pixels[:]).reshape(-1,4)[:,:3].max(1)<.004)),3),'tris',ntris(lo),'verts',len(P)//3,'size',[round(d,2) for d in lo.dimensions]); return lo
def preview(obs,path,res=420):
    s=C.scene; w=s.world or bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.12,.15,.25,1) if 'Background' in w.node_tree.nodes else None
    sun=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); sun.data.energy=4; sun.data.color=(1,.85,.65); sun.rotation_euler=(math.radians(48),0,math.radians(28)); s.collection.objects.link(sun)
    ca=bpy.data.objects.new('c',bpy.data.cameras.new('c')); ca.data.type='ORTHO'; s.collection.objects.link(ca); s.camera=ca; s.render.resolution_x=s.render.resolution_y=res; s.cycles.samples=24; s.view_settings.view_transform='Standard'; s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGB'
    bb=[o.matrix_world@Vector(c) for o in obs for c in o.bound_box]; lo_=Vector([min(b[i] for b in bb) for i in range(3)]); hi_=Vector([max(b[i] for b in bb) for i in range(3)]); mid=(lo_+hi_)/2; ca.data.ortho_scale=(hi_-lo_).length*.86
    d=Vector((.45,-1,.62)).normalized(); ca.location=mid+d*20; ca.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); s.render.filepath=path; bpy.ops.render.render(write_still=True)
    for o in (sun,ca): bpy.data.objects.remove(o)
if __name__=='__main__':
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    cycles(); done=[]
    for n in NAMES:
        o=build(n); done.append(o)
        for q in done: q.hide_render=q is not o
        if n=='keeper_body' and 'keeper_cloth' in NAMES: done[NAMES.index('keeper_cloth')].hide_render=False
        preview([o],os.path.join(OUT,'pv_'+n+'.png'))
    for q in done: q.hide_render=False
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(OUT,'set_'+NAMES[0]+'.blend')))
