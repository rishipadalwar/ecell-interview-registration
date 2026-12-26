# Renders the intro frames with Blender (pip install bpy).
# Usage: python render.py WIDTH HEIGHT SAMPLES PREFIX FRAMES   e.g. python render.py 960 600 16 frames/ 20-74
import bpy, math, random, sys, bmesh
from mathutils import Vector
random.seed(5)
FPS=24; END=80
S=bpy.context.scene
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
def ss(a,b,x):
    x=max(0,min(1,(x-a)/(b-a))); return x*x*x*(x*(6*x-15)+10)
# ---------- materials
FOG=(.36,.165,.115,1)
def mat(name,build):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links; N.clear()
    out=N.new('ShaderNodeOutputMaterial'); sh=build(N,L)
    cam=N.new('ShaderNodeCameraData'); lp=N.new('ShaderNodeLightPath')
    d=N.new('ShaderNodeMath'); d.operation='DIVIDE'; L.new(cam.outputs['View Distance'],d.inputs[0]); d.inputs[1].default_value=-2300
    e=N.new('ShaderNodeMath'); e.operation='EXPONENT'; L.new(d.outputs[0],e.inputs[0])
    o=N.new('ShaderNodeMath'); o.operation='SUBTRACT'; o.inputs[0].default_value=1; L.new(e.outputs[0],o.inputs[1])
    k=N.new('ShaderNodeMath'); k.operation='MULTIPLY'; L.new(o.outputs[0],k.inputs[0]); L.new(lp.outputs['Is Camera Ray'],k.inputs[1])
    fe=N.new('ShaderNodeEmission'); fe.inputs[0].default_value=FOG; fe.inputs[1].default_value=1
    mx=N.new('ShaderNodeMixShader'); L.new(k.outputs[0],mx.inputs[0]); L.new(sh,mx.inputs[1]); L.new(fe.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],out.inputs[0])
    return m
def P(N,col,rough=.6,metal=0,em=None,es=0):
    p=N.new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value=(*col,1); p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metal
    if em: p.inputs['Emission Color'].default_value=(*em,1); p.inputs['Emission Strength'].default_value=es
    return p
def rough(col,r=.7,scale=.4,var=.35,bump=.0):
    def b(N,L):
        p=P(N,col,r); tc=N.new('ShaderNodeTexCoord'); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=8; L.new(tc.outputs['Object'],n.inputs['Vector'])
        r_=N.new('ShaderNodeMapRange'); r_.inputs[3].default_value=1-var; r_.inputs[4].default_value=1+var; r_.inputs[1].default_value=.3; r_.inputs[2].default_value=.7; L.new(n.outputs[0],r_.inputs[0])
        m=N.new('ShaderNodeVectorMath'); m.operation='SCALE'; m.inputs[0].default_value=col; L.new(r_.outputs[0],m.inputs['Scale']); L.new(m.outputs[0],p.inputs['Base Color'])
        if bump:
            bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; L.new(n.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],p.inputs['Normal'])
        return p.outputs[0]
    return b
def emis(c,s): 
    def b(N,L): 
        e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(*c,1); e.inputs[1].default_value=s; return e.outputs[0]
    return b
def facade(frame,glass,w,h,mort,lit,warm,strength,met=.0):
    def b(N,L):
        uv=N.new('ShaderNodeUVMap')
        br=N.new('ShaderNodeTexBrick'); br.offset=0; br.squash=1
        br.inputs['Color1'].default_value=(0,0,0,1); br.inputs['Color2'].default_value=(1,1,1,1); br.inputs['Mortar'].default_value=(0,0,0,1)
        br.inputs['Scale'].default_value=1; br.inputs['Mortar Size'].default_value=mort; br.inputs['Mortar Smooth'].default_value=0
        br.inputs['Brick Width'].default_value=w; br.inputs['Row Height'].default_value=h
        oi=N.new('ShaderNodeObjectInfo'); add=N.new('ShaderNodeVectorMath'); add.operation='ADD'
        c=N.new('ShaderNodeCombineXYZ'); mu=N.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=400; fl=N.new('ShaderNodeMath'); fl.operation='FLOOR'; mw=N.new('ShaderNodeMath'); mw.operation='MULTIPLY'; mw.inputs[1].default_value=w
        L.new(oi.outputs['Random'],mu.inputs[0]); L.new(mu.outputs[0],fl.inputs[0]); L.new(fl.outputs[0],mw.inputs[0]); L.new(mw.outputs[0],c.inputs[0])
        L.new(uv.outputs[0],add.inputs[0]); L.new(c.outputs[0],add.inputs[1]); L.new(add.outputs[0],br.inputs['Vector'])
        g=P(N,glass,.06,met); g.inputs['Specular IOR Level'].default_value=1.0
        sep=N.new('ShaderNodeSeparateColor'); L.new(br.outputs['Color'],sep.inputs[0])
        r=N.new('ShaderNodeMapRange'); r.inputs[1].default_value=1-lit; r.inputs[2].default_value=1; r.inputs[3].default_value=0; r.inputs[4].default_value=1; r.interpolation_type='SMOOTHSTEP'; L.new(sep.outputs[0],r.inputs[0])
        nz=N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=.55; nz.inputs['Detail'].default_value=5; L.new(add.outputs[0],nz.inputs['Vector'])
        m1=N.new('ShaderNodeMath'); m1.operation='MULTIPLY'; L.new(r.outputs[0],m1.inputs[0]); L.new(nz.outputs[0],m1.inputs[1])
        m2=N.new('ShaderNodeMath'); m2.operation='MULTIPLY'; L.new(m1.outputs[0],m2.inputs[0]); v=N.new('ShaderNodeValue'); v.name='LIT'; v.outputs[0].default_value=strength*.05; v.outputs[0].keyframe_insert('default_value',frame=30); v.outputs[0].default_value=strength*.36; v.outputs[0].keyframe_insert('default_value',frame=66); L.new(v.outputs[0],m2.inputs[1])
        hx=N.new('ShaderNodeMix'); hx.data_type='RGBA'; n2=N.new('ShaderNodeTexWhiteNoise'); n2.noise_dimensions='1D'; L.new(sep.outputs[0],n2.inputs['W']); L.new(n2.outputs[0],hx.inputs[0]); hx.inputs[6].default_value=(1,.44,.13,1); hx.inputs[7].default_value=(*warm,1); L.new(hx.outputs[2],g.inputs['Emission Color'])
        bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.9; bp.inputs['Distance'].default_value=.25; L.new(br.outputs['Fac'],bp.inputs['Height']); L.new(m2.outputs[0],g.inputs['Emission Strength'])
        f=P(N,frame,.55,.2); L.new(bp.outputs[0],f.inputs['Normal'])
        mx=N.new('ShaderNodeMixShader'); L.new(br.outputs['Fac'],mx.inputs[0]); L.new(g.outputs[0],mx.inputs[1]); L.new(f.outputs[0],mx.inputs[2]); return mx.outputs[0]
    return b
def wet(col,sc):
    def b(N,L):
        p=P(N,col,.4); tc=N.new('ShaderNodeTexCoord'); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=4; L.new(tc.outputs['Object'],n.inputs['Vector'])
        m=N.new('ShaderNodeMapRange'); m.inputs[1].default_value=.44; m.inputs[2].default_value=.60; m.inputs[3].default_value=.05; m.inputs[4].default_value=.62; L.new(n.outputs[0],m.inputs[0]); L.new(m.outputs[0],p.inputs['Roughness'])
        g=N.new('ShaderNodeTexNoise'); g.inputs['Scale'].default_value=38; g.inputs['Detail'].default_value=3; L.new(tc.outputs['Object'],g.inputs['Vector'])
        bs=N.new('ShaderNodeMapRange'); bs.inputs[1].default_value=.46; bs.inputs[2].default_value=.62; bs.inputs[3].default_value=0; bs.inputs[4].default_value=.55; L.new(n.outputs[0],bs.inputs[0])
        bp=N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value=.012; L.new(bs.outputs[0],bp.inputs['Strength']); L.new(g.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],p.inputs['Normal'])
        c=N.new('ShaderNodeVectorMath'); c.operation='SCALE'; c.inputs[0].default_value=col; k=N.new('ShaderNodeMapRange'); k.inputs[1].default_value=.35; k.inputs[2].default_value=.65; k.inputs[3].default_value=.6; k.inputs[4].default_value=2.2; L.new(g.outputs[0],k.inputs[0]); L.new(k.outputs[0],c.inputs['Scale']); L.new(c.outputs[0],p.inputs['Base Color'])
        return p.outputs[0]
    return b
W=(1,.62,.28); C=(.95,.82,.62)
FAC=[mat('f0',facade((.28,.27,.26),(.02,.03,.04),3,3.6,.5,.42,W,5)),
     mat('f1',facade((.05,.055,.06),(.03,.05,.065),1.6,3.8,.09,.36,C,3.6,.5)),
     mat('f2',facade((.30,.20,.145),(.02,.02,.025),2.6,3.4,.62,.45,W,5)),
     mat('f3',facade((.12,.13,.14),(.03,.045,.06),6,3.7,.22,.4,C,3.6,.4)),
     mat('f4',facade((.42,.40,.37),(.02,.03,.04),2.2,3.5,.45,.38,W,5))]
TOW=mat('tow',facade((.10,.075,.05),(.05,.045,.04),1.8,4,.10,.40,(1,.66,.32),5.5,.7))
ROOF=mat('roof',rough((.12,.12,.12),.85))
CONC=mat('conc',rough((.30,.29,.275),.85,1.2,.3,.1)); ASPH=mat('asph',wet((.022,.022,.025),.10))

def brickb(N,L):
    p=P(N,(.3,.1,.06),.85); uv=N.new('ShaderNodeUVMap'); b=N.new('ShaderNodeTexBrick'); b.inputs['Color1'].default_value=(.27,.085,.05,1); b.inputs['Color2'].default_value=(.16,.055,.036,1); b.inputs['Mortar'].default_value=(.3,.27,.24,1)
    b.inputs['Scale'].default_value=1; b.inputs['Brick Width'].default_value=.24; b.inputs['Row Height'].default_value=.08; b.inputs['Mortar Size'].default_value=.007
    L.new(uv.outputs[0],b.inputs['Vector']); L.new(b.outputs[0],p.inputs['Base Color']); bp=N.new('ShaderNodeBump'); bp.invert=True; bp.inputs['Strength'].default_value=.5; bp.inputs['Distance'].default_value=.01; L.new(b.outputs['Fac'],bp.inputs['Height']); L.new(bp.outputs[0],p.inputs['Normal']); return p.outputs[0]
BRICK=mat('brick',brickb); STEEL=mat('steel',rough((.42,.40,.37),.38,2,.2)); DARK=mat('dark',rough((.03,.03,.03),.5)); WOOD=mat('wood',rough((.22,.12,.06),.6,3))
LAMP=mat('lamp',emis((1,.66,.33),45)); WHT=mat('wht',emis((1,.86,.66),9)); RED=mat('red',emis((1,.07,.03),7)); LINE=mat('line',rough((.55,.54,.5),.7,3,.4)); SIGN=mat('sign',emis((1,.52,.20),4.5)); AVI=mat('avi',emis((1,.03,.02),12)); CROWN=mat('crown',emis((1,.50,.16),3.2))
def leafb(N,L):
    p=P(N,(.05,.09,.03),.7); oi=N.new('ShaderNodeTexCoord'); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=2.5; L.new(oi.outputs['Object'],n.inputs['Vector']); r=N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color=(.018,.035,.012,1); r.color_ramp.elements[1].color=(.10,.14,.04,1); L.new(n.outputs[0],r.inputs[0]); L.new(r.outputs[0],p.inputs['Base Color']); return p.outputs[0]
LEAF=mat('leaf',leafb)
# ---------- geometry
def boxes(name,bs,mats,parent=None):
    """bs: (x0,y0,z0,x1,y1,z1,side_mat,top_mat); UV in metres"""
    v=[];f=[];uv=[];mi=[]
    for x0,y0,z0,x1,y1,z1,sm,tm in bs:
        i=len(v); v+=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        for q,w in (((0,1,5,4),x1-x0),((1,2,6,5),y1-y0),((2,3,7,6),x1-x0),((3,0,4,7),y1-y0)):
            f.append([i+a for a in q]); uv+=[(0,0),(w,0),(w,z1-z0),(0,z1-z0)]; mi.append(sm)
        f.append([i+4,i+5,i+6,i+7]); uv+=[(0,0),(x1-x0,0),(x1-x0,y1-y0),(0,y1-y0)]; mi.append(tm)
    m=bpy.data.meshes.new(name); m.from_pydata(v,[],f); ul=m.uv_layers.new(name='UVMap')
    for i,c in enumerate(uv): ul.data[i].uv=c
    for a in mats: m.materials.append(a)
    for i,p in enumerate(m.polygons): p.material_index=mi[i]
    o=bpy.data.objects.new(name,m); S.collection.objects.link(o); return o
R=6000
boxes('ground',[(-R,-R,-.5,R,R,0,0,0)],[ASPH])
PITCH=40; ROAD=14; B=PITCH-ROAD
slabs=[];lines=[];trails=[[],[]];lamps=[];poles=[]
NX,NY0,NY1=9,-4,15
for i in range(-NX,NX+1):
    for j in range(NY0,NY1):
        cx,cy=i*PITCH,j*PITCH; h=B/2+1.6
        slabs.append((cx-h,cy-h,0,cx+h,cy+h,.16,0,0))
        for sx in (-1,1):
            if abs(i)<6 and j<9: 
                lx,ly=cx+sx*(h-.6),cy; poles.append((lx-.07,ly-.07,0,lx+.07,ly+.07,7.5,0,0)); poles.append((lx-.05 if sx>0 else lx-1.6,ly-.05,7.4,lx+1.6 if sx>0 else lx+.05,ly+.05,7.5,0,0)); q=lx+sx*1.5; lamps.append((q-.32,ly-.14,7.28,q+.32,ly+.14,7.4,0,0))
for i in range(-NX,NX+1):
    x=(i+.5)*PITCH
    y=-170
    while y<600:
        lines.append((x-.07,y,0,x+.07,y+3,.012,0,0)); y+=7
    for s,k in ((-1,1),(1,0)):
        y=-170
        while y<600:
            l=random.uniform(3,24); 
            if random.random()<.55: trails[k].append((x+s*2.6-.62,y,.62,x+s*2.6-.54,y+l,.68,0,0)); trails[k].append((x+s*2.6+.54,y,.62,x+s*2.6+.62,y+l,.68,0,0))
            y+=l+random.uniform(8,45)
for j in range(NY0,NY1):
    y=(j+.5)*PITCH; x=-380
    while x<380:
        if abs((x+20)%40)>4: lines.append((x,y-.07,0,x+3,y+.07,.012,0,0))
        x+=7
boxes('slabs',slabs,[CONC]); boxes('yard',[(-13.5,-14.55,.1,13.5,14,.166,0,0)],[mat('yard',wet((.035,.033,.032),.32))]); boxes('lines',lines,[LINE]); boxes('poles',poles,[DARK]); boxes('lamps',lamps,[LAMP])
T=[boxes('t0',trails[0],[WHT]),boxes('t1',trails[1],[RED])]
for o in T:
    for f,h in ((26,True),(27,False)): o.hide_render=h; o.keyframe_insert('hide_render',frame=f)
def rise(o,h,f0,d=24):
    for f in range(0,END+1,2):
        k=ss(f0,f0+d,f); o.location.z=-(h+3)*(1-k); o.keyframe_insert('location',index=2,frame=f)
def bldg(cx,cy,w,d,h,kind):
    bs=[]; x0,x1,y0,y1=cx-w/2,cx+w/2,cy-d/2,cy+d/2
    pod=random.choice((0,0,8)); 
    if h>70:
        a=h*random.uniform(.55,.8); s=random.uniform(2,4)
        bs+=[(x0,y0,0,x1,y1,a,0,1),(x0+s,y0+s,a,x1-s,y1-s,h,0,1)]; t=(x0+s,y0+s,x1-s,y1-s)
    else: bs+=[(x0,y0,0,x1,y1,h,0,1)]; t=(x0,y0,x1,y1)
    # parapet
    X0,Y0,X1,Y1=t
    for q in ((X0-.2,Y0-.2,X1+.2,Y0+.25),(X0-.2,Y1-.25,X1+.2,Y1+.2),(X0-.2,Y0,X0+.25,Y1),(X1-.25,Y0,X1+.2,Y1)): bs.append((q[0],q[1],h-.3,q[2],q[3],h+1.1,1,1))
    for _ in range(4):
        a=random.uniform(X0+2,X1-6); b=random.uniform(Y0+2,Y1-6); bs.append((a,b,h,a+random.uniform(2,4),b+random.uniform(2,4),h+random.uniform(1.2,3.5),1,1))
    return boxes('b',bs,[FAC[kind],ROOF])
for i in range(-NX,NX+1):
    for j in range(NY0,NY1):
        if (i,j)==(0,0) or (i==0 and j<0) or (j<0 and abs(i)<=1) : continue
        cx,cy=i*PITCH,j*PITCH; dist=math.hypot(i,j)
        f0=22+dist*2.6
        if (i,j)==(0,2):
            bs=[(-13,67,0,13,93,110,0,1),(-10.5,69.5,110,10.5,90.5,165,0,1),(-7.5,72.5,165,7.5,87.5,200,0,1)]
            for z,r in ((110,13),(165,10.5),(200,7.5)):
                for q in ((-r-.3,80-r-.3,r+.3,80-r),(-r-.3,80-r,-r,80+r),(r,80-r,r+.3,80+r)): bs.append((q[0],q[1],z-.8,q[2],q[3],z+.5,2,1))
            bs+=[(-3,77,200,3,83,212,2,1),(-.3,79.7,212,.3,80.3,230,1,1),(-.6,79.4,230,.6,80.6,231.2,3,3)]
            rise(boxes('tower',bs,[TOW,ROOF,CROWN,AVI]),232,23,34); continue
        base=20 if (i,j)==(0,1) else random.uniform(16,46) if dist<1.6 else random.uniform(24,95)
        if dist>3 and random.random()<.18: base=random.uniform(100,150)
        if j<0: base=random.uniform(9,24)
        if random.random()<.35 and dist>1.5:
            for sx in (-1,1):
                h=base*random.uniform(.6,1.1); rise(bldg(cx+sx*6.8,cy,12.2,B-1,h,random.randrange(5)),h,f0+random.uniform(0,3))
        else: rise(bldg(cx,cy,B-random.uniform(0,3),B-random.uniform(0,3),base,random.randrange(5)),base,f0)
# far skyline
far=[]
for _ in range(420):
    a=random.uniform(-1500,1500); b=random.uniform(620,2300); w=random.uniform(18,40); h=random.uniform(15,70)*(1.6 if random.random()<.12 else 1); far.append((a,b,0,a+w,b+w,h,0,1))
o=boxes('far',far,[FAC[0],ROOF]); rise(o,130,30,30)
# ---------- garage
g=[(-3.6,3.6,.16,3.6,3.85,3.5,0,0),(-3.85,-3.6,.16,-3.6,3.85,3.5,0,0),(3.6,-3.6,.16,3.85,3.85,3.5,0,0),(-3.85,-3.85,.16,-2.4,-3.6,3.5,0,0),(2.4,-3.85,.16,3.85,-3.6,3.5,0,0),(-2.4,-3.85,2.75,2.4,-3.6,3.5,0,0),
   (-4.05,-4.05,3.5,4.05,4.05,3.72,1,1),(-2.4,-3.8,.16,2.4,-3.6,.162,1,1)]
boxes('garage',g,[BRICK,CONC])
sl=[]
z=1.75
while z<2.75: sl.append((-2.4,-3.74,z,2.4,-3.70,z+.075,0,0)); sl.append((-2.4,-3.72,z+.075,2.4,-3.69,z+.1,0,0)); z+=.1
sl+=[(-2.45,-3.80,1.68,2.45,-3.66,1.76,0,0),(-2.5,-3.88,.16,-2.4,-3.6,2.8,0,0),(2.4,-3.88,.16,2.5,-3.6,2.8,0,0)]
boxes('shutter',sl,[STEEL])
inn=[(-1.9,1.2,.95,1.9,2.3,1.02,0,0)]+[(a,b,.16,a+.08,b+.08,.95,0,0) for a in (-1.85,1.77) for b in (1.25,2.15)]+[(-3.4,3.2,z,3.4,3.58,z+.04,0,0) for z in (1.3,1.9,2.4)]
boxes('bench',inn,[WOOD])
stuff=[(random.uniform(-3.2,2.8),3.25,1.34+.0,0,0,0,0,0) for _ in range(0)]
for z in (1.34,1.94):
    x=-3.2
    while x<3:
        w=random.uniform(.2,.55); stuff.append((x,3.25,z,x+w,3.5,z+random.uniform(.15,.42),random.randrange(3),0)); x+=w+random.uniform(.03,.25)
stuff+=[(-1.2,1.45,1.02,-.45,1.5,1.5,3,3),(-1.2,1.35,1.02,-.45,1.75,1.05,2,2),(.3,1.5,1.02,.8,1.9,1.3,1,1),(-3.2,-2.6,.16,-2.6,-1.6,.8,1,1),(2.7,-1.8,.16,3.3,-.8,1.0,0,0)]
boxes('stuff',stuff,[STEEL,WOOD,DARK,mat('scr',emis((.5,.75,1),4))])
cu=bpy.data.curves.new('txt','FONT'); cu.body='E-CELL'; cu.size=.62; cu.extrude=.03; cu.align_x='CENTER'; cu.space_character=1.15
to=bpy.data.objects.new('txt',cu); to.location=(0,-3.93,2.9); to.rotation_euler=(math.pi/2,0,0); S.collection.objects.link(to); cu.materials.append(SIGN)
def light(t,loc,e,col,size=.3,rot=None):
    l=bpy.data.lights.new('l',t); l.energy=e; l.color=col
    if t=='AREA': l.size=size
    else: l.shadow_soft_size=size
    o=bpy.data.objects.new('l',l); o.location=loc; 
    if rot: o.rotation_euler=rot
    S.collection.objects.link(o); return l
light('AREA',(0,-.2,3.3),260,(1,.66,.36),2.2)
light('POINT',(0,-5.2,3.3),50,(1,.7,.42),.15)
PL=light('AREA',(0,-9,11),450,(1,.6,.28),9); PL.keyframe_insert('energy',frame=26); PL.energy=5200; PL.keyframe_insert('energy',frame=62)
for x,y in ((-14.1+-1.5,0),(14.1+1.5,0),(-15.6,-40),(15.6,-40),(-15.6,40),(15.6,40)): light('POINT',(x,y,7.1),900,(1,.62,.30),.2)
# trees
def treemesh(seed):
    R_=random.Random(seed); v=[];f=[]
    cl=[(R_.uniform(-1,1)*1.35,R_.uniform(-1,1)*1.35,R_.uniform(2.5,5.2),R_.uniform(.6,1.05)) for _ in range(26)]
    for _ in range(15000):
        c=R_.choice(cl); d=Vector((R_.gauss(0,1),R_.gauss(0,1),R_.gauss(0,1))).normalized(); p=Vector(c[:3])+d*c[3]*R_.uniform(.55,1.0)**.5
        a=Vector((R_.gauss(0,1),R_.gauss(0,1),R_.gauss(0,.6))).normalized(); b=a.cross(Vector((R_.gauss(0,1),R_.gauss(0,1),R_.gauss(0,1)))).normalized(); l=R_.uniform(.06,.11); w=l*.5; n=len(v)
        v+=[p-a*l,p+b*w,p+a*l,p-b*w]; f.append((n,n+1,n+2,n+3))
    me=bpy.data.meshes.new('t'); me.from_pydata(v,[],f); me.materials.append(LEAF); return me
TM=[treemesh(k) for k in range(3)]; TN=0
def tree(x,y,s):
    global TN
    TN+=1; o=bpy.data.objects.new('t',TM[TN%3]); o.location=(x,y,0); o.scale=(s,s,s*random.uniform(.9,1.1)); o.rotation_euler=(0,0,random.uniform(0,6)); S.collection.objects.link(o)
    boxes('tr',[(x-.11*s,y-.11*s,0,x+.11*s,y+.11*s,3*s,0,0)],[WOOD])
GR=mat('grass',rough((.028,.045,.016),.9,.8,.5,.3))
boxes('lawn',[(-13.5,-53.5,.1,13.5,-26.5,.2,0,0),(-13.5,-93.5,.1,13.5,-66.5,.2,0,0),(-53.5,-53.5,.1,-26.5,-26.5,.2,0,0),(26.5,-53.5,.1,53.5,-26.5,.2,0,0)],[GR])
for cx,cy in ((0,-40),(0,-80),(-40,-40),(40,-40)):
    for _ in range(13):
        x=random.uniform(-12,12); y=random.uniform(-12,12)
        if cx==0 and abs(x)<4: x=math.copysign(random.uniform(5,12),x)
        tree(cx+x,cy+y,random.uniform(1.0,1.6))
for x,y,s in ((-9.2,1,1.15),(9.6,3,1.3),(-11,-6,.9),(-7,10,1.25),(6.5,10.5,1.15),(12,-5,.85)): tree(x,y,s)
# ---------- sky
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; nt=w.node_tree; bg=[n for n in nt.nodes if n.type=='BACKGROUND'][0]
tc=nt.nodes.new('ShaderNodeTexCoord'); sx=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'],sx.inputs[0]); rp=nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(sx.outputs[2],rp.inputs[0])
e=rp.color_ramp.elements; e[0].position=0; e[0].color=(.40,.175,.105,1); e[1].position=1; e[1].color=(.010,.022,.065,1)
for p,c in ((.05,(.44,.165,.10)),(.13,(.20,.10,.125)),(.27,(.055,.062,.135)),(.55,(.016,.030,.082))): q=e.new(p); q.color=(*c,1)
nz=nt.nodes.new('ShaderNodeTexNoise'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1.5,1.5,9); nt.links.new(tc.outputs['Generated'],mp.inputs[0]); nt.links.new(mp.outputs[0],nz.inputs['Vector']); nz.inputs['Scale'].default_value=2.2; nz.inputs['Detail'].default_value=9
cr=nt.nodes.new('ShaderNodeMapRange'); cr.inputs[1].default_value=.5; cr.inputs[2].default_value=.75; cr.inputs[3].default_value=0; cr.inputs[4].default_value=.55; nt.links.new(nz.outputs[0],cr.inputs[0])
mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; nt.links.new(cr.outputs[0],mx.inputs[0]); nt.links.new(rp.outputs[0],mx.inputs[6]); mx.inputs[7].default_value=(.40,.17,.15,1); nt.links.new(mx.outputs[2],bg.inputs[0]); bg.inputs[1].default_value=1.0
sun=light('SUN',(0,0,50),.9,(1,.55,.32),.05); sun.angle=.05
[o for o in S.objects if o.type=='LIGHT' and o.data.type=='SUN'][0].rotation_euler=(math.radians(-80),0,math.radians(-38))
# ---------- camera
cd=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cd); S.collection.objects.link(co); S.camera=co; cd.clip_end=8000; cd.sensor_width=36
A=(Vector((2.2,-17.5,1.7)),Vector((0,0,2.7)),30); Z=(Vector((13,-272,120)),Vector((0,60,92)),25.5)
for f in range(0,END+1):
    k=ss(20,72,f); q=k**1.35
    p=A[0].lerp(Z[0],q); p.z=A[0].z+(Z[0].z-A[0].z)*k**1.05; 0
    t=A[1].lerp(Z[1],k**.8); co.location=p; co.rotation_euler=(t-p).to_track_quat('-Z','Y').to_euler(); cd.lens=A[2]+(Z[2]-A[2])*k
    co.keyframe_insert('location',frame=f); co.keyframe_insert('rotation_euler',frame=f); cd.keyframe_insert('lens',frame=f)
# ---------- render
S.render.engine='CYCLES'; cy=S.cycles; cy.device='CPU'; cy.use_adaptive_sampling=True; cy.adaptive_threshold=.05; cy.max_bounces=5; cy.diffuse_bounces=2; cy.glossy_bounces=3; cy.transmission_bounces=1; cy.sample_clamp_indirect=4; cy.caustics_reflective=False; cy.caustics_refractive=False; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=.62
S.render.use_persistent_data=True; S.render.image_settings.file_format='PNG'; S.frame_start=0; S.frame_end=END; S.render.fps=FPS
a=sys.argv[1:]; W_,H_,SP=int(a[0]),int(a[1]),int(a[2]); S.render.resolution_x=W_; S.render.resolution_y=H_; cy.samples=SP
import time
for f in map(int,a[4].split(',')) if ',' in a[4] or '-' not in a[4] else range(int(a[4].split('-')[0]),int(a[4].split('-')[1])+1):
    t=time.time(); S.frame_set(f); S.render.filepath=f'{a[3]}{f:03d}.png'; bpy.ops.render.render(write_still=True); print('FRAME',f,round(time.time()-t,1),flush=True)
