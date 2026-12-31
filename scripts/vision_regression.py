# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline functional and counterexample checks in a new directory. Does not open a scene."""
import sys, json, math
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import vision_runtime as R

def run(out,folder,reviewed_digest):
    if not __debug__:raise RuntimeError("Assertions required")
    out.mkdir(exist_ok=False)
    cv=R.start(folder,reviewed_digest=reviewed_digest)
    import vision_photo as P,vision_shape as S,vision_texture as T,vision_checks as V
    M=P.M
    passed=[];guards=[]
    def test(i,name,cond):
        assert len(passed)==i-1 and bool(cond),(i,name)
        passed.append(name)
    def guard(name,f):
        try:f()
        except (ValueError,RuntimeError,PermissionError,FileNotFoundError):guards.append(name)
        else:raise AssertionError('Should reject '+name)
    def check(name,v):
        assert v,name
        guards.append(name)
    gen=np.random.default_rng(170)
    a=gen.uniform(.08,.7,(256,256,3)).astype('float32')
    blank=np.full_like(a,.23);ones=np.ones(a.shape[:2],np.float32);empty=1-ones
    K=np.array([[240,0,128],[0,240,128],[0,0,1]],np.float64)
    test(1,'calibrated lens',np.allclose(a,P.undistort(a,K,[0]*5)) and not np.allclose(a,P.undistort(a,K,[.15,0,0,0])))
    guard('unknown lens',lambda:P.undistort(a,K,[]))
    sheet=blank*0
    quad=np.int32([[22,34],[206,20],[240,235],[39,208]])
    cv.fillConvexPoly(sheet,quad,(.73,.73,.73))
    corrected,points,H=P.rectify(sheet,144)
    test(2,'plane detection',abs(points-quad).max()<4 and corrected[6:-6,6:-6].min()>.7)
    guard('no reliable plane',lambda:P.rectify(blank,64))
    guard('crossed corners',lambda:P.rectify(a,64,corners=quad[[0,2,1,3]]))
    balanced,gain=P.white_balance(blank*[.7,1,1.2],ones)
    test(3,'neutral target',np.ptp(balanced[0,0])<1e-5 and gain[0]>1)
    guard('empty neutral',lambda:P.white_balance(a,empty))
    test(4,'broad light',P.lighting(blank*np.linspace(.2,1,256)[None,:,None])[1]>.45 and P.lighting(blank)[1]<1e-4)
    hot=blank.copy();hot[60:64,60:64]=1
    test(5,'highlight mask',P.highlights(hot).sum()==16)
    noisy=blank+gen.normal(0,.01,a.shape)
    test(6,'edge aware filter',P.denoise(noisy).std()<noisy.std())
    q,valid,H,metrics=P.align(a,np.roll(a,(7,-5),(0,1)))
    test(7,'align pair',np.allclose(H[:2,2],[5,-7],atol=.1) and np.mean(abs(q[valid]-a[valid]))<.002)
    guard('textureless alignment',lambda:P.align(blank,blank))
    f=P.repair(hot,P.highlights(hot))
    test(8,'masked repair',np.abs(f-blank).max()<.05 and np.array_equal(f[:55],hot[:55]))
    guard('large repair',lambda:P.repair(a,ones))
    sample=blank.copy();sample[16:72,16:72]=sample[128:184,128:184]=a[:56,:56]
    pairs,heat=T.matches(M.luma(sample),24,threshold=.92)
    test(9,'known duplicate',any(abs(abs(x['at'][0]-x['to'][0])-112)<2 for x in pairs) and heat.max()>.96)
    info,heat,spots=T.repetition(sample,patches=(12,24,32))
    test(10,'three scales',len(info['scales'])==3 and all(k['pairs'] for k in info['scales']) and spots.max()>.02)
    check('no forced positive on flat',not T.matches(M.luma(blank),16)[0])
    left=blank.copy();left[:,65:67]=a[:,65:67]
    mask,path,cost=T.seam(a,left)
    test(11,'minimum cost path',cost<1e-6 and abs(path-65).max()<=1 and abs(np.diff(path)).max()<=1)
    mixed=T.multiband(a,blank,mask)
    test(12,'multiband wrap',np.allclose(T.multiband(a,blank,empty),a,atol=2e-6) and mixed.shape==a.shape and not np.array_equal(mixed,a))
    guard('wrong pyramid mask',lambda:T.multiband(a,blank,mask[:-1]))
    stripe=blank.copy();stripe[:,::4]=.95
    test(13,'periodic signal',T.regularity(stripe)['peak']>.2 and T.regularity(a)['peak']<.05)
    test(14,'excess edge energy',T.sharpening(stripe)[1].max()>.2 and T.sharpening(blank)[1].max()<.0001)
    test(15,'reference features',T.compare(a,a)['rms']==0 and T.compare(a,blank)['rms']>.01)
    guard('scale mismatch',lambda:T.compare(a,blank[1:]))
    protect=empty.copy();protect[61:]=1
    m=T.repair_mask(P.highlights(hot),ones,protect)
    test(16,'bounded proposal',m[:61].max()>0 and m[61:].max()==0)
    shape=empty.copy();cv.rectangle(shape,(60,20),(200,220),1,-1);cv.circle(shape,(128,100),22,0,-1)
    paths,h,edge=S.outline(shape)
    test(17,'inner contour',len(paths)==2 and max(h[:,3])==0 and edge.max()==1)
    sample=blank*0
    for j in range(15,248,40):cv.line(sample,(128,25),(j,246),(1,1,1),2)
    lines,vanish=S.lines(sample)
    test(18,'converging lines',len(lines)>=4 and any(np.linalg.norm(np.array(v['px'])-[128,25])<10 for v in vanish))
    check('no vanishing point',S.lines(blank)[1]==[])
    disc=empty.copy();cv.ellipse(disc,(88,85),(55,25),13,0,360,1,-1);cv.circle(disc,(186,185),38,1,-1)
    fits=S.ellipses(disc)
    test(19,'circle and ellipse',len(fits)==2 and sum(t['circle'] for t in fits)==1)
    pts=gen.uniform(-1,1,(16,3));uv=cv.projectPoints(pts,np.array([.01,.2,.05]),np.array([0.,0.,5.]),K,None)[0].reshape(-1,2)
    pose=S.pose(pts,uv,K)
    test(20,'reprojection',pose['max_px']<.01 and abs(pose['t'][2]-5)<.001)
    guard('coplanar ambiguity',lambda:S.pose(pts*[1,1,0],uv,K))
    guard('reject wrong landmark',lambda:S.pose(pts,uv+np.eye(16,2)*80,K))
    shift=np.roll(shape,5,1)
    overlay,iou=S.overlay(shape,shift)
    test(21,'silhouette overlap',.8<iou<1 and S.overlay(shape,shape)[1]==1.)
    delta,stats=S.deviation(shape,shift)
    test(22,'signed distance',delta.min()==-5 and delta.max()==5 and stats['missing_px']==stats['excess_px'])
    guard('empty silhouette',lambda:S.outline(empty))
    h=M.luma(a)
    rc=V.registration(dict(base=h,height=h.copy(),orm=np.roll(h,3,0),metal=empty))
    test(23,'registered channels',rc['height']['state']=='PASS' and rc['orm']['state']=='REVIEW' and abs(rc['orm']['shift_px'][1]-3)<.1)
    check('flat channel unknown',rc['metal']['state']=='UNVERIFIED')
    n=M.normal(h,.45,.0014);dx=n.copy();dx[:,:,1]=1.-dx[:,:,1]
    test(24,'normal angular error',V.normal_height(dx,h,.45,.0014,dx=True)[1]['state']=='PASS' and V.normal_height(dx,h,.45,.0014)[1]['state']=='REVIEW')
    mark=empty.copy();mark[:,126:130]=1
    join=blank.copy();join[:,128:]=.68
    test(25,'declared join',V.boundary(join,mark)[1]['state']=='REVIEW' and V.boundary(blank,mark)[1]['state']=='PASS')
    check('protected boundary',V.boundary(join,mark,allow=mark)[1]['state']=='UNVERIFIED')
    diff,col=V.difference(hot,blank)
    test(26,'heatmap',(diff>0).sum()==16 and col.dtype==np.uint8)
    test(27,'loss of detail',V.detail_loss(a,cv.GaussianBlur(a,(7,7),2))[1]['fraction']>.8 and V.detail_loss(a,a)[1]['fraction']==0)
    test(28,'unapproved changes',V.outside(hot,blank,empty)['state']=='FAIL' and V.outside(hot,blank,P.highlights(hot))['state']=='PASS')
    check('no protected pixels',V.outside(hot,blank,ones)['state']=='UNVERIFIED')
    roi=empty.copy();roi[48:208,48:208]=1
    f=V.flow([np.roll(a,j,1) for j in [0,2,4,6]],roi)
    test(29,'stance drift',V.flow([a,a,a],roi)['state']=='PASS' and f['state']=='REVIEW' and abs(f['peak_drift_px']-6)<.5)
    check('occlusion or no tracks',V.flow([blank,blank],roi)['state']=='UNVERIFIED')
    cycle=[blank*(1+.4*math.sin(i*math.pi/8)) for i in range(16)]
    test(30,'loop endpoints',V.loop([a,a,a,a],roi)['state']=='PASS' and V.loop([a,a,a,blank],roi)['state']=='REVIEW'
         and V.loop(cycle,roi,duplicate_endpoint=False)['state']=='PASS')
    check('abrupt reversal',V.loop([blank,blank*.9,blank*.8,blank*.9],roi,duplicate_endpoint=False)['state']=='REVIEW')
    guard('too few loop samples',lambda:V.loop([a,a],roi))
    guard('second worker denied',lambda:R.start(folder,reviewed_digest=reviewed_digest))
    for name in ('socket.connect','socket.getaddrinfo','socket.sendto','socket.bind','urllib.Request','http.client.connect','os.system','subprocess.Popen'):
        guard(name,lambda:sys.audit(name))
    assert len(R.events)==8 and len(passed)==30
    data=dict(status='OK',cv=cv.__version__,passed=passed,negative=guards,blocked=R.events)
    (out/'summary.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    print('VISION',len(passed),len(guards))
if __name__=='__main__':
    if len(sys.argv)!=4:raise SystemExit('Expected new-output runtime-dir reviewed-sha256')
    run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])

