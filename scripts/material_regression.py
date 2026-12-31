# SPDX-License-Identifier: GPL-3.0-or-later
"""Run outside production scenes against disposable synthetic inputs. No external models for unit tests."""
from pathlib import Path
import json,sys,hashlib,runpy
import numpy as np
from PIL import Image,PngImagePlugin
sys.path.insert(0,str(Path(__file__).resolve().parent))
import material_build as M, material_checks as Q, material_catalog as C, material_infer as AI
def run(d):
    assert __debug__
    d=Path(d);d.mkdir(exist_ok=False)
    good=[];rejected=[]
    def record(title,condition=True):
        assert condition,title
        good.append(title)
    def refuses(title,fn):
        try:fn()
        except (ValueError,PermissionError,RuntimeError,FileNotFoundError,FileExistsError):
            rejected.append(title)
        else:raise AssertionError(title)
    rng=np.random.default_rng(8192)
    n=128
    y,x=np.indices((n,n),dtype=np.float32)
    field=M.grain((n,n),134)
    a=M.sat(.2+.05*field[:,:,None]*np.array([1.,.9,.65]))
    corners=((0,0),(127,0),(127,127),(0,127))
    record('rectify identity',np.allclose(M.rectify(a,corners,n),a,atol=1e-6))
    record('perspective crop',np.allclose(M.rectify(a,((12,16),(105,3),(123,113),(31,111)),n)[0,0],a[16,12]))
    refuses('crossed quadrilateral',lambda:M.rectify(a,corners[::-1],n))
    biased=a*(x[:,:,None]+50)/100.
    record('light gain',M.luma(M.delight(biased)).std()<M.luma(biased).std()*.65)
    maps=M.photo(a,.5,.0015)
    record('relative depth / roughness',maps['height'].std()>.02 and maps['roughness'].std()>.01 and maps['metallic'].max()==0)
    external=M.photo(a,.5,.002,depth=field,appearance=dict(base=a,roughness=field,metallic=field*0))
    record('registered IID',np.allclose(external['roughness'],M.periodic({'r':field})['r']))
    refuses('depth registration',lambda:M.photo(a,.5,.002,depth=field[0]))
    refuses('coordinate mismatch',lambda:M.photo(a,.5,.002,rough=field[:1]))
    refuses('different layouts',lambda:M.periodic({'a':a,'b':field[1:]}))
    record('pitch',M.scale_metres(2,.5)==4)
    refuses('scale',lambda:M.scale_metres(1,0))
    record('periodic seeds',np.array_equal(field,M.grain(field.shape,134)) and not np.array_equal(field,M.grain(field.shape,135)))
    mapped=dict(maps,ao=maps['roughness'])
    large=M.remix(mapped,.5,.0015,5)
    record('registered synthesis',large['base'].shape==(256,256,3) and np.array_equal(large['ao'],large['roughness']))
    record('nonrepeating variants',not np.array_equal(large['base'][:128],large['base'][128:]))
    wear=runpy.run_path(str(Path(__file__).with_name('surface.py')))['wear']
    opts=dict(up=field*0+1,wet=field*0+1,sheltered=field,edge=field,contact=(x<52).astype(np.float32),seed=2,width_m=.5,relief_m=.0015)
    worn,mask=M.weather(maps,wear,**opts)
    record('localized ageing',mask[:,0].max()==0 and mask[:,80].max()>.02 and np.allclose(maps['base'][:,:50],worn['base'][:,:50]))
    refuses('nonferrous rust',lambda:M.weather(maps,wear,kind='rust',**opts))
    record('blend locks',np.allclose(M.layer(maps,worn,0*field,.5,.0015)['height'],maps['height']))
    folder=M.export(d/'Granite01',maps)
    refuses('no clobber',lambda:M.export(folder,maps))
    rec=dict(asset='Unit Test',license='OWN',sha256=hashlib.sha256(a.tobytes()).hexdigest(),commercial=True,reviewed=True,purpose='source')
    opts=dict(expected=maps,roles=Q.ROLES,width_m=.5,observed_m=.5,relief_m=.0015,sources=[rec],lights=[a,a*.6])
    check=lambda p=folder,**kw:Q.validate(p,**{**opts,**kw})
    base=check()
    assert base['state']=='PASS',base
    failures=[]
    def test(i,result):
        fault=result['checks'][Q.NAMES[i-1]]['state']
        assert fault in ('REVIEW','FAIL'),(i,result)
        failures.append([i,fault])
    def alter(num,f,new):
        p=d/str(num);p.mkdir()
        for original in folder.iterdir():
            if original.name==f:
                if callable(new):new(p/f)
                elif new is not None:M.write(p/f,new)
            else:(p/original.name).write_bytes(original.read_bytes())
        return check(p)
    test(1,alter(1,C.FILES[1],None))
    test(2,alter(2,C.FILES[1],maps['normal'][1:]))
    test(3,check(roles=dict(Q.ROLES,BaseColor='Non-Color')))
    test(4,alter(4,'Normal_DX.png',maps['normal']))
    test(5,alter(5,'ORM.png',M.read(folder/'ORM.png')[:,:,::-1]))
    bad=M.srgb(a);bad[:,:2,0]=1
    fault=alter(6,'BaseColor.png',bad);test(6,fault);test(7,fault)
    blob=M.srgb(a);blob[31:84,29:75]=.955
    test(8,alter(8,'BaseColor.png',blob))
    test(9,check(observed_m=.9))
    test(10,alter(10,'BaseColor.png',M.srgb(biased)))
    noise=np.repeat(((x+y)%2)[:,:,None],3,2)
    test(11,alter(11,'BaseColor.png',noise))
    test(12,alter(12,'ORM.png',np.ones_like(a)))
    test(13,alter(13,'Normal_GL.png',np.roll(maps['normal'],52,axis=0)))
    test(14,check(lights=[a,a]))
    test(15,check(sources=[dict(rec,license='NC')]))
    def hidden(file):
        info=PngImagePlugin.PngInfo();info.add_text('comment','unit fixture')
        Image.fromarray((a*255).astype('uint8')).save(file,pnginfo=info)
    record('metadata rejected',alter(16,'BaseColor.png',hidden)['checks']['rights_privacy']['state']=='FAIL')
    record('unmeasured is not pass',check(lights=None)['state']=='UNVERIFIED')
    lib=C.Library(d/'index')
    before=C.records_key(folder)
    record('index',lib.add(folder,'S01',['granite','rough'],.5,[rec])['added'])
    record('tags',lib.search('rough')[0]['family']=='stone' and lib.search('other')==[])
    record('duplicate',lib.add(folder,'S02',['rock'],.5,[rec])['duplicate']=='S01')
    refuses('rights',lambda:lib.add(folder,'S03',['rock'],.5,[dict(rec,reviewed=False)]))
    refuses('failed sample',lambda:lib.add(folder,'S04',['rock'],.5,[rec],qa='FAIL'))
    record('invalid rights payload',not C.verify_sources([dict(rec,license=[])]))
    record('thumbnail',len(lib.db.execute('SELECT preview FROM items').fetchone()[0])>100)
    record('readonly',before==C.records_key(folder) and folder in list(C.find_sets(d.resolve())))
    lib.close()
    file=d/'fixture.safetensors'
    file.write_bytes(b'not model data')
    registry={'A':file}
    approved={'A':('Apache-2.0',AI.fingerprint(file))}
    record('explicit model selection',AI.select('A',registry,approved=approved)==file)
    refuses('no fallback',lambda:AI.select('B',registry,approved=approved))
    refuses('wrong license',lambda:AI.select('A',registry,approved={'A':('CC-BY-NC-4.0',AI.fingerprint(file))}))
    refuses('official model lock',lambda:AI.select('sdxl-base-1.0',{'sdxl-base-1.0':file},approved={'sdxl-base-1.0':approved['A']}))
    file.write_bytes(b'changed')
    refuses('weight change',lambda:AI.select('A',registry,approved=approved))
    refuses('missing budget',lambda:AI.wait_for_budget(lambda:None,5,0))
    refuses('insufficient memory',lambda:AI.wait_for_budget(lambda:2,5,0))
    record('GPU budget',AI.wait_for_budget(lambda:99,85,0)==99)
    measures=iter([0,1,105])
    record('GPU recheck',AI.wait_for_budget(lambda:next(measures),85,5)==105)
    # Emit synthetic audit events in this disposable process. No network calls.
    events=AI.offline()
    for event in ('socket.connect','socket.getaddrinfo','socket.sendto','socket.bind','http.client.connect','urllib.Request'):
        refuses(event,lambda:sys.audit(event))
    record('network denial',len(events)==6)
    report=dict(status='OK',passed=good,rejected=rejected,faults=failures,clean=base)
    (d/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print('MATERIAL_REGRESSION',len(good),len(rejected),len(failures))
if __name__=='__main__':run(sys.argv[-1])

