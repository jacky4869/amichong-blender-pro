# SPDX-License-Identifier: GPL-3.0-or-later
"""Factory-only functional and fault tests. Run again in a fresh process for readback."""
import sys, json, math, copy
from pathlib import Path
import bpy
from mathutils import Vector
if (not bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv
        or "--" not in sys.argv or not __debug__):
    raise RuntimeError("Isolated factory Blender required")
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import motion_qa as Q, motion_rig as R, motion_fbx as F
D=Path(sys.argv[-1]).resolve()
def rejected(fn,kind=ValueError):
    try:
        fn()
    except kind:
        return
    raise AssertionError("Fault was not rejected")
if sys.argv[-2]=='readback':
    report=json.loads((D/'pre.json').read_text())
    actual=F.readback(D/'transfer')
    print('FBX QA',actual,flush=True)
    assert actual['state']=='CHECKED' and actual['frames']==31 and actual['meshes']==1
    assert actual['source_range']==actual['import_range']==[1,31]
    proof=json.loads((D/'transfer/proof.json').read_text())['data']
    fault=copy.deepcopy(proof)
    fault["frames"][12]["hips"][0][2]+=.08
    fault["frames"].pop()
    fault["parents"]["hips"]=None
    failed=F.compare(proof,fault)
    assert failed["state"]=="FAIL" and "frame_count" in failed["errors"] and "parents" in failed["errors"]
    assert failed['peak_mm_deg_scale'][0]>79
    report.update(fbx=actual,status="OK")
    report['passed'].append('15 FBX take and fault detection')
    assert len(report['passed'])==15
    (D/'report.json').write_text(json.dumps(report,indent=2))
else:
    D.mkdir(parents=True,exist_ok=False)
    passed=[]
    def ok(name):
        passed.append(name)
        print('MOTION',name,flush=True)
    opts=dict(subject="fixture",action="walk",reference="measured synthetic cycle",
              load="free",support="left heel then ball",force_chain="root to pelvis",
              phases=[(1,'contact'),(9,'passing'),(16,'contact R'),(31,'repeat')],
              fps=30,mode="in_place",cycle=True,
              gait=dict(steps_min=120,step_cm=70,lean_deg=6))
    brief=Q.plan(**opts)
    assert brief["state"]=="WAIT_FOR_USER"
    rejected(lambda:Q.plan(**dict(opts,reference="")))
    ok("01 biomechanics brief")
    assert brief['gait']['cycle_frames']==30 and brief['gait']['speed_cm_s']==140
    rejected(lambda:Q.plan(**dict(opts,gait=dict(steps_min=0,step_cm=1,lean_deg=1))))
    ok("02 gait")
    sc=bpy.context.scene
    sc.render.fps=30
    sc.frame_start,sc.frame_end=1,31
    sc.frame_set(5)
    bpy.ops.object.armature_add(enter_editmode=True)
    rig=bpy.context.object
    rig.name="TestRig"
    bones=rig.data.edit_bones
    bones.remove(bones[0])
    def add(k,h,t,parent=None,connect=False):
        b=bones.new(k)
        b.head=h
        b.tail=t
        if parent:
            b.parent=bones[parent]
            b.use_connect=connect
    add("root",(0,0,0),(0,1,0))
    add("hips",(0,0,1),(0,0,1.2),"root")
    add("chest",(0,0,1.2),(0,0,1.5),"hips",True)
    add("head",(0,0,1.5),(0,0,1.8),"chest",True)
    add("thigh",(0,0,1),(0,-.18,.54),"hips")
    add("shin",(0,-.18,.54),(0,0,0),"thigh",True)
    add("ankle",(0,0,0),(0,-.20,0),"shin",True)
    add("ball",(0,-.2,0),(0,-.25,0),"ankle",True)
    add("shoulder",(0,0,1.46),(.32,0,1.46),"chest")
    add("elbow",(.32,0,1.46),(.61,0,1.46),"shoulder",True)
    add("wrist",(.61,0,1.46),(.72,0,1.46),"elbow",True)
    add("grip",(.72,0,1.46),(.82,0,1.46),"root")
    bpy.ops.object.mode_set(mode='OBJECT')
    for b in rig.pose.bones:
        b.rotation_mode="QUATERNION"
    names=list(rig.pose.bones.keys())
    bpy.context.view_layer.update()
    test=R.Work(rig,"Block",purpose="blocking")
    test.key("hips",1,loc=(0,0,0))
    rejected(lambda:test.follow([("wrist","X",0,1)],[(1,2)]),PermissionError)
    rejected(lambda:R.Work(rig,"Bad",purpose="approved"),PermissionError)
    w=R.Work(rig,"Polish",purpose="existing",scope=names)
    w.key('wrist',1,degrees=0)
    w.key('wrist',5,degrees=66)
    t=Q.sample(w.rig,names,1,10)
    assert Q.limits(t,[("wrist","X",-10,10)])["issues"]
    assert Q.limits(t,[("wrist","X",-10,10,1,1)])["state"]=="CHECKED"
    assert Q.limits(t,[])["state"]=="UNVERIFIED"
    ok("03 joint limits")
    w.key('hips',1,loc=(0,0,0))
    w.key('hips',9,loc=(.1,0,0))
    target,ik=w.plant("thigh","shin",2,9,(0,0,0))
    w.key("thigh",14,degrees=22)
    leg=Q.sample(w.rig,["ankle","thigh"],1,14)
    pinned=Q.planted(leg,[("ankle",2,9)],mode="stationary",tolerance_mm=2.)
    print("CONTACT",pinned,flush=True)
    assert pinned["state"]=="CHECKED" and Vector(leg["xyz"]["ankle"][-1]).length>.03
    assert rig.animation_data is None and not rig.pose.bones["shin"].constraints
    ok("04 IK stance FK recovery")
    w.coordinate("hips","chest","head",[(1,0,0),(9,12,-21)],axis="Y",stability=1)
    torso=Q.sample(w.rig,["hips","chest","head"],1,9)
    assert torso["local_deg"]["hips"][-1][1]>10 and torso["local_deg"]["chest"][-1][1]<-18
    assert Q.dynamics(torso,"head",max_deg_s=100,max_accel=2000)["peak_deg_s"]<2
    ok("05 torso and head")
    w.follow([("shoulder","X",0,1),("elbow","X",1,.7),("wrist","X",2,.3)],[(12,0),(17,50),(22,0)])
    upper=Q.sample(w.rig,["shoulder","elbow","wrist"],12,24)
    peaks=[max(range(13),key=lambda i:upper["local_deg"][b][i][0])+12 for b in upper["xyz"]]
    assert peaks==[17,18,19],peaks
    ok("06 timed chain")
    game=R.Work(rig,"Game",purpose="existing",scope=names)
    for f in range(1,32):
        game.key("root",f,loc=(0,-1.4*(f-1)/30,0))
        game.key("chest",f,axis="Y",degrees=8*math.sin(math.tau*(f-1)/30))
    game.rig.animation_data.action.name="Travel"
    opts=dict(root="root",mode="root",forward=(0,-1,0),loop=True,speed_cm_s=140,
              profiles=[("chest","Y",-12,12)],contacts=[("ankle",2,8)],chains=[("thigh","shin")],
              feet=[("ankle","ball")],max_deg_s=500,max_accel=9000)
    before=sc.frame_current
    report=Q.audit(game.rig,names,1,31,**opts)
    assert before==sc.frame_current and report["foot"]["state"]=="REVIEW"
    assert report["diagnostics"]["loop"]["pass"],report["diagnostics"]["loop"]
    assert report["channels"]["chest"]["state"]=="CHECKED"
    assert Q.dynamics(t,"wrist",max_deg_s=120,max_accel=2000)["spikes"]
    game.key("chest",31,axis="Y",degrees=30)
    assert not Q.vendor(game.rig,1,31,loop=True,root="root")["loop"]["pass"]
    game.key("chest",31,axis="Y",degrees=0)
    ok("07 drift spike loop")


    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,.5))
    support=bpy.context.object
    balance=Q.vendor(game.rig,1,31,body=[support],cog="hips")['balance']
    assert balance["rows"][0]["balanced"] and 31 in balance["off_balance"]
    ok("08 balance")
    marker=R.Work(rig,"Anticipate",purpose="existing",scope=["grip"])
    for f,x,z in [(1,0,0),(4,-.2,.1),(8,.3,.3),(12,.7,.15),(15,.8,0)]:
        marker.key("grip",f,loc=(0,x,z))
    tr=Q.sample(marker.rig,["grip"],1,15)
    arcs=Q.path_report(tr,"grip",release=4,impact=12,direction=(1,0,0),mass_kg=2)
    print("ARC",arcs['preload_cm'],arcs['follow_cm'],flush=True)
    assert abs(arcs["preload_cm"]-20)<.01
    rejected(lambda:marker.key("wrist",4,degrees=40),PermissionError)
    ok("09 anticipation")
    assert len(arcs["arc_turns_deg"])>=10 and max(a for _,a in arcs["arc_turns_deg"])>20
    ok("10 arcs")
    assert abs(arcs["follow_cm"]-10)<.01
    assert len(arcs["momentum_kg_m_s"])==14 and len(arcs["acceleration_m_s2"])==13
    ok("11 momentum follow")
    socket=bpy.data.objects.new("PropAnchor",None)
    sc.collection.objects.link(socket)
    for f,y in [(1,0),(9,.2)]:
        socket.location=(.75,y,1.25)
        socket.keyframe_insert("location",frame=f)
    w.lock("grip",socket,2,8)
    grip=Q.socket(Q.sample(w.rig,["grip"],1,9),"prop",socket)
    assert Q.grip(grip,"grip","prop",2,8)["state"]=="CHECKED"
    assert Q.grip(grip,"grip","prop",1,9)["state"]=="REVIEW"
    ok("12 prop contact")
    bpy.ops.mesh.primitive_cube_add(size=.5)
    gear=bpy.context.object
    for f,x in [(1,-2),(5,.4),(9,2)]:
        gear.location=(x,0,.5)
        gear.keyframe_insert("location",frame=f)
    cross=Q.collisions([(support,gear)],[1,5,9])
    assert [i["frame"] for i in cross["surface_hits"]]==[5]
    ok("13 mesh interference")
    t=Q.sample(game.rig,names,1,31)
    assert Q.travel(t,"root","root",(0,-1,0),target_cm_s=140)["state"]=="CHECKED"
    assert Q.travel(t,"root","root",(0,-1,0),target_cm_s=180)["state"]=="REVIEW"
    # In-place foot counter-motion plus missing character displacement
    spans=[("ankle",1,9)]
    assert Q.planted(t,spans,mode="in_place")["state"]=="UNVERIFIED"
    assert Q.planted(t,spans,mode="in_place",carrier=[(0,1.4*i/30,0) for i in range(31)])["state"]=="CHECKED"
    ok("14 root speed and carrier")
    bpy.ops.mesh.primitive_cube_add(size=.20,location=(0,0,1.3))
    mesh=bpy.context.object
    mesh.name="TestSkin"
    mesh.parent=game.rig
    group=mesh.vertex_groups.new(name="chest")
    group.add([v.index for v in mesh.data.vertices],1.,"REPLACE")
    arm=mesh.modifiers.new("Transfer",'ARMATURE')
    arm.object=game.rig
    bpy.context.view_layer.update()
    def snapshot():
        return sc.frame_start,sc.frame_end,sc.frame_current,bpy.context.object.name,set(o.name for o in bpy.context.selected_objects)
    test.key("hips",9,loc=(.05,0,0))
    fixture=mesh.copy()
    fixture.data=mesh.data.copy()
    fixture.parent=test.rig
    fixture.modifiers["Transfer"].object=test.rig
    sc.collection.objects.link(fixture)
    camera=bpy.data.objects['Camera']
    camera.location=(1,-1.5,1.4)
    camera.rotation_euler=(Vector((0,0,1.3))-camera.location).to_track_quat('-Z','Y').to_euler()
    initial=snapshot()
    previews=Q.previews(D/'blocking',[fixture],[camera],[bpy.data.objects['Light']],
                        1,6,size=(96,96),samples=1)
    assert previews[0]['exposures']==6 and snapshot()==initial
    sc.frame_set(1)
    bpy.context.preferences.filepaths.file_preview_type="NONE"
    bpy.ops.wm.save_as_mainfile(filepath=str(D/'blocking-fixture.blend'))
    ticket=R.blocking(brief,test.rig,"fixture-01",[previews[0]['clip']])
    # Non-transferable test-only data. Never use as a real approval.
    reply=dict(token=ticket["token"],decision="approved",quote="synthetic test only")
    rejected(lambda:R.Work(test.rig,"Denied",purpose="approved",ticket=ticket,
                reply=dict(reply,token=ticket["token"] + "-different-revision")),PermissionError)
    approved=R.Work(test.rig,"FixtureCopy",purpose="approved",ticket=ticket,reply=reply)
    assert approved.spline(["hips"],interpolation="LINEAR")>0
    assert approved.rig.animation_data.action!=test.rig.animation_data.action
    sc.frame_set(5)
    assert abs(test.rig.pose.bones['hips'].location.x)<.0001
    assert abs(approved.rig.pose.bones['hips'].location.x-.025)<.0001
    fixture.modifiers["Transfer"].object=approved.rig
    fixture.parent=approved.rig
    Q.previews(D/'spline',[fixture],[camera],[bpy.data.objects['Light']],1,6,size=(96,96),samples=1)
    clip=Q.side_by_side(D/'blocking/angle-00',D/'spline/angle-00',D/'compare',fps=30,slow=3)
    assert clip.stat().st_size>1000
    import surface
    before_img,after_img=[surface.pixels(D/k/'angle-00/f000006.png') for k in ('blocking','spline')]
    assert abs(before_img-after_img).max()>.01
    initial=snapshot()
    F.export_take(game.rig,D/'transfer',first=1,last=31,meshes=[mesh])
    assert initial==snapshot() and rig.animation_data is None
    assert len(passed)==14
    (D/'pre.json').write_text(json.dumps(dict(passed=passed,pin=pinned,root=report['root'],
        loop=report['diagnostics']['loop'],collision=cross,peaks=peaks),indent=2))
