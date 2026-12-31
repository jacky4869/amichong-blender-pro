# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline fixture tests. Blender -b --factory-startup --disable-autoexec --offline-mode
--python-exit-code 9 -P scripts/motion_lab_regression.py -- NEW_DIRECTORY
Repeat on a separate, fully skinned production-like character before installing.
"""
from pathlib import Path
import json
import runpy
import sys
import math
import bpy
import numpy as np
from mathutils import Matrix

if not (__debug__ and bpy.app.background and not bpy.app.online_access and not bpy.data.filepath
        and '--factory-startup' in sys.argv and '--disable-autoexec' in sys.argv and '--' in sys.argv):
    raise RuntimeError("Use an offline factory-startup background job")
sys.dont_write_bytecode=True
out=Path(sys.argv[-1])
out.mkdir(exist_ok=False,parents=True)
passed=[]
blocked=[]


def guard(event,args):
    if event.startswith(('socket.','http.client.','urllib.','subprocess.','os.system')):
        blocked.append(event)
        raise PermissionError("Not required for offline motion")


def fail(fn):
    try:fn()
    except (PermissionError,ValueError,RuntimeError,FileExistsError):return
    raise AssertionError("Failure case accepted")


sys.addaudithook(guard)
root=Path(__file__).resolve().parent
lab=runpy.run_path(str(root/'motion_lab.py'))['open_lab']
fail(lambda:lab(features=('remote',)))
M=lab(features=['inspection','review'])
S,A,U,V=M.stride,M.apply,M.surface,M.review
passed.append('offline feature dispatch')
for fps in (24,30,40,60,24000/1001):
    p=S.stride([(1,120,.52,.62,3,.06),(41,150,.4,.45,6,.09),
                (81,180,.64,.35,10,.12),(106,90,0.,.6,0,0)],fps)
    assert np.min(np.diff(p['phase']))>0
    q,errors=S.root_track(p['root'],p['forward'],p['speed'],fps)
    assert np.max(abs(errors))<1e-8 and np.allclose(q,p['root'])
    for side in p['legs'].values():assert np.min(side['sole'][:,:,1])>=-1e-9
    passed.append('timing and clearance '+str(fps))
stop=S.stride([(1,200,.71,.34,11,.12),(21,200,.71,.34,11,.12),
               (59,100,0,.62,0,0),(93,100,0,.62,0,0)],40,shoe=(.07,.13,.23,.13))
assert min(np.min(v['sole'][:,:,1]) for v in stop['legs'].values())>=-1e-9
passed.append('last toe swing at deceleration')
for name,stance in [('walk',.61),('run',.36)]:
    p=S.stride([(f,120,.4,stance,6,.08) for f in (1,41)],40)
    l,r=[leg['contacts'].any(axis=1) for leg in p['legs'].values()]
    assert np.any(l&r) if name=='walk' else np.any(~(l|r))
    for leg in p['legs'].values():
        points=leg['sole']
        for j in range(3):
            on=leg['contacts'][:,j]
            assert np.allclose(np.diff(points[:,j,0])[on[:-1]&on[1:]],0.,atol=1e-7)
    passed.append(name+' support')
fail(lambda:S.bend([0]*3,[1,0,0],[10,0,0],[0,1,0],.5,.5))
fail(lambda:S.root_track([[0]*3]*2,(0,0,1),[0,0],24))
fail(lambda:S.stride([(1,140,1,.4,0,0)]*2,30))
fail(lambda:S.stride([(1,140,1,.4,0,0),(2,140,1,.4,0,0)],float('nan')))
fail(lambda:S.support_track([np.eye(4)*2],[np.eye(4)]))
fail(lambda:S.support_track([np.eye(4)],[np.eye(4)],local=np.eye(4)*2))
passed.append("geometry, rates and invalid supports rejected")
platform=[Matrix.Translation((.01*j,.02*j,0))@Matrix.Rotation(.02*j,4,'Z') for j in range(12)]
anchor=Matrix.Translation((.1,.4,0))
m=S.support_track(platform,[x@anchor for x in platform])
assert max(m['error_mm'])<.001 and max(m['error_deg'])<.001
passed.append('rotation and translation tracking')
# Disposable minimal rig to enforce approval, time and slot boundaries.
sc=bpy.context.scene
sc.render.fps=40
sc.render.fps_base=1.
rig=bpy.data.objects.new('Joint test',bpy.data.armatures.new('Joint test'))
sc.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
def link(k,head,tail,parent=None):
    b=rig.data.edit_bones.new(k)
    b.head=head
    b.tail=tail
    if parent:b.parent=rig.data.edit_bones[parent]
link('root',(0,0,0),(0,.1,0))
link('hip',(0,0,.92),(0,0,1.1),'root')
bones=dict(root='root',pelvis='hip')
for k,x in [('L',.1),('R',-.1)]:
    a,b,c=bones[k]=['upper'+k,'lower'+k,'foot'+k]
    link(a,(x,0,.92),(x,-.03,.50),'hip')
    link(b,(x,-.03,.50),(x,0,.09),a)
    link(c,(x,0,.09),(x,-.15,.09),b)
bpy.ops.object.mode_set(mode='OBJECT')
draft=M.rig.Work(rig,'Test draft',purpose='blocking')
frames=p['frames']
fail(lambda:A.locomotion(draft,bones,p))
fail(lambda:A.match_speed(draft,frames,'root',p['forward'],p['speed']))
assert not draft.rig.animation_data
test=A.locomotion(draft,bones,p,draft_frames=[1,11,21,31,41])
assert test['state']=='WAIT_FOR_USER' and not rig.animation_data
fail(lambda:M.rig.Work(draft.rig,'Refuse',purpose='approved'))
passed.append('blocking remains gated')
take=M.rig.Work(draft.rig,'Test span',purpose='existing',scope=list(rig.pose.bones.keys()))
A.locomotion(take,bones,p,cycle=True)
trace=M.qa.sample(take.rig,['root','footL','footR'],1,41)
assert abs(trace['xyz']['root'][-1][1]+.8)<1e-5
raw=V.capture(draft.rig,{'Body':'hip','Knee':'lowerL'},{'Body':None,'Knee':'Body'},frames)
fix=V.capture(take.rig,{'Body':'hip','Knee':'lowerL'},{'Body':None,'Knee':'Body'},frames)
assert raw['positions']!=fix['positions']
passed.append('action and capture')
def emit(path,title='Fixture',data=fix,loc='en'):
    return V.write(path,raw,data,title=title,metrics=[('Distance','m',0,.8)],events=[(2,'Knee','Sample')],
                   center='Body',locale=loc)
path=out/'check.html'
assert emit(path)['flags']==1
fail(lambda:emit(path))
fail(lambda:emit(out/'invalid.html',title='<b>'))
fail(lambda:emit(out/'invalid.html',data={**fix,'fps':24}))
fail(lambda:emit(out/'invalid.html',loc='ja'))
assert not (out/'invalid.html').exists()
assert "connect-src 'none'" in path.read_text('utf8')
passed.append('offline report and privacy faults')
rows=[dict(frame=f,bone='Knee',metric='stretch',value=v,limit=1.5) for f,v in [(1,2.),(3,4.),(4,2.)]]
assert U.rank(rows,3)[0]['frame']==3
s=dict(frames=frames,measured={},binding={'vertices':32},summary=U.rank(rows,41),
       samples=[{'max_edge':4,'min_edge':.7}],flagged_frames=[1,3,4])
cmp=V.compare([s,s],{'Knee':'Knee'},metric_names={'stretch':'拉伸'})
assert len(cmp['events'])==2 and cmp['events'][0][0]==3
passed.append('issue peaks and comparison')
r=np.array([[math.cos(t),math.sin(t),z] for z in (0,1) for t in np.arange(0,math.tau,.5)])
groups=[list(range(13)),list(range(13,26))]
width,vol=U.section(r,groups)
r[:,0:2]*=.5
w,v=U.section(r,groups)
assert np.allclose(w/width,.5) and abs(v/vol-.25)<1e-6
passed.append('cross sections and volume proxy')
assert not blocked
(out/'report.json').write_text(json.dumps(dict(passed=passed,status="OK",external_events=blocked),indent=2),'utf8')
print("LOCAL_MOTION_PASS",len(passed))

