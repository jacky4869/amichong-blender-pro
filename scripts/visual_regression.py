# SPDX-License-Identifier: GPL-3.0-or-later
"""Isolated positive and fault cases. No asset or live-scene access."""
import sys, json, math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
if (not __debug__ or not bpy.app.background or bpy.data.filepath or
        "--factory-startup" not in sys.argv or "--" not in sys.argv):
    raise RuntimeError("Use disposable factory background")
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import visual_qa as V, surface as S, showcase as T, review_output as review
D=Path(sys.argv[-1]).resolve()
D.mkdir(parents=True,exist_ok=False)
passed=[]
def ok(name):
    passed.append(name)
    print("VISUAL",name,flush=True)
def reject(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("Expected rejection")
ref=np.zeros((64,64))
ref[10:40,20:40]=1
ref[16:22,24:30]=0
opt=dict(camera_id="locked-1",view="front")
base=V.compare(ref,ref,**opt)[0]
bad,over,diff=V.compare(ref,np.roll(ref,4,axis=1),**opt)
assert base['iou']==1 and .4<bad['iou']<.8 and bad['extra_px']==bad['missing_px']>0
reject(lambda:V.compare(ref,ref[:20],**opt))
ok("01 silhouette")
S.write(D/'overlay.png',over)
S.write(D/'diff.png',diff)
assert np.count_nonzero(S.pixels(D/'diff.png')[:,:,0])>0
reject(lambda:S.write(D/'diff.png',diff))
ok("02 overlay")
cam=bpy.data.objects['Camera']
cam.data.lens=36
cam.location=(0,0,5)
cam.rotation_euler=(0,0,0)
bpy.context.view_layer.update()
xyz=np.array([(x,y,z) for x in (-1,1) for y in (-1,1) for z in (-1,1)])
uv=xyz[:,:2]*[100,-100]/(5-xyz[:,2,None])+50
cam.location.x=.25
bpy.context.view_layer.update()
locked=V.register(cam,xyz,uv,(100,100),held_out=True)
fit=V.register(cam,xyz,uv,(100,100))
assert fit['before_px']>4 and fit['after_px']<.01 and cam.location.x==.25 and locked['before_px']==locked['after_px']
val=V.compare(ref,ref,camera_id="b",view="right",held_out=True)[0]
assert V.views([bad,val])["validation"]==[val] and V.views([bad])['cross_view']=='UNVERIFIED'
ok("03 camera")
known=np.ones_like(ref)
known[0:8]=0
other=ref.copy()
other[:8]=1
res=V.compare(ref,other,visible=known,**opt)[0]
assert res["iou"]==1 and res["unknown_px"]==512
reject(lambda:V.compare(ref,ref,visible=known*0,**opt))
ok("04 unknown")
parts=[dict(id="A",role="door",object="Cube",mount="pin",pivot="left",motion="swing",axis="Z",range=[0,90])]
details=[dict(feature="latch",part="A",source="inferred",method="geometry")]
assert V.inventory(parts,details,actual=["Cube"])["inferred"]==["latch"]
reject(lambda:V.inventory(parts,[dict(details[0],part='B')]))
ok("05 details")
reject(lambda:V.inventory([dict(parts[0],parent="A")],details))
assert V.inventory(parts,details,actual=[])["missing"]==["A"]
ok("06 assembly")
def log(h,r,n,exposure=0):
    return V.review(h,r,revision=str(n),exposure=exposure,finding="hole",cause="shift",
                    change="translate",evidence="overlay.png",level="defect",target="opening")
h=log([],bad,0)
reject(lambda:log(h,base,1,2))
for lang in ["en","zh-TW"]:
    report=review.render(lang,title="QA",summary="IoU",rows=[("IoU",str(bad["iou"]),"1","x","REVIEW")])
    assert "IoU" in report["html"]
ok("07 art review")
for i,r in enumerate([base,bad,bad]):
    h=log(h,r,i+1)
assert h[-1]["stop"] and len(h)==4
reject(lambda:log(h,base,4))
ok("08 capped")
assert h[-1]["best"]=="1" and not h[-1]["improved"] and h[1]["improved"]
ok("09 before after")
wear=S.wear("moss",up=[0,1,1],wet=1,sheltered=0,edge=0,contact=[0,0,1],noise=1)
assert list(wear)==[0,1,0]
assert S.wear("rub",up=0,wet=0,sheltered=0,edge=1,contact=1,noise=1)==1
ok("10 wear")
maps=S.tile(64)
assert np.array_equal(maps["normal"],S.tile(64)["normal"])
maps["ao"]*=.9
assert S.export_set(D/'textures',maps)['state']=="CHECKED"
mat=S.material(D/'textures',"StoneTest")
assert len([n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE'])==3
for k in ['ao','roughness','metallic']:
    S.write(D/(k+'.png'),maps[k])
again=S.import_maps(D/'textures/BaseColor.png',D/'textures/Normal_DX.png',
                    D/'roughness.png',D/'metallic.png',D/'ao.png',normal_y="-Y")
assert np.max(abs(again["normal"]-maps["normal"]))<.006
assert np.max(abs(again["base"]-maps["base"]))<.01
ok("11 PBR")
assert S.verify_orm(D/'textures/ORM.png',dict(maps,metallic=maps['ao']))['state']=="FAIL"
original=(D/'textures/ORM.png').read_bytes()
try:
    S.export_set(D/'textures',maps)
except FileExistsError:
    assert original==(D/'textures/ORM.png').read_bytes()
else:
    raise AssertionError("Existing folder not protected")
ok("12 ORM")
a=bpy.data.objects["Cube"]
a.data.materials.append(mat)
bpy.ops.mesh.primitive_cube_add(size=.5,location=(2,0,0))
b=bpy.context.object
bpy.context.view_layer.update()
assert abs(V.wall(b,400)["min_sample_mm"]-500)<.1 and V.wall(b,540)["state"]=="FAIL"
moves=[Matrix.Translation((x,0,0)) for x in (0,1,4)]
q=V.sweep(a,b,moves,clearance_mm=1)
assert [r['flagged'] for r in q["samples"]]==[False,True,False]
assert V.sweep(a,b,[moves[0]],clearance_mm=800)["state"]=="FAIL"
ok("13 clearance wall interference")
cam.location=(4,-6,3)
cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler()
bpy.context.view_layer.update()
scene=bpy.context.scene
light=bpy.data.objects["Light"]
settings=dict(size=(96,96),samples=2)
def snapshot():
    return (len(bpy.data.scenes),len(bpy.data.objects),len(bpy.data.meshes),
            light.hide_render,cam.matrix_world.copy(),scene.render.filepath,scene.frame_current)
initial=snapshot()
proof=T.lighting(D/'lights',[a],cam,[light],world=scene.world,**settings)
assert len(proof)==4 and snapshot()==initial
assert np.max(abs(S.pixels(proof["lamp-00"])-S.pixels(proof["baseline"])))>.02
alpha=S.pixels(proof['combined'])[:,:,3]
assert 0<alpha.sum()<alpha.size
ok("14 lighting")
turn=T.orbit(D/'turn',[a],cam,[light],(0,0,0),frames=8,fps=8,**settings)
clip=T.movie([proof["baseline"],proof["combined"]]*3,D/'stages',fps=6)
assert turn["seam_mae"]<.01 and clip.stat().st_size>1000 and snapshot()==initial
ok("15 orbit movie")
assert len(passed)==15
(D/'report.json').write_text(json.dumps(dict(status="OK",passed=passed,fit=fit,turn=turn,review=h),indent=2))
