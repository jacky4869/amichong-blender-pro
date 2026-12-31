# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare two reviewed five-map folders. Run with python -IB. No source paths in results."""
from pathlib import Path
import sys, json, argparse, math
sys.path.insert(0,str(Path(__file__).resolve().parent))
import vision_runtime as Runtime

def local(path):
    p=Path(path)
    if not p.is_absolute() or p.drive.startswith(('//',chr(92)*2)) or p.resolve()!=p:raise ValueError('Local absolute paths only')
    return p

def compare(before,after,destination,*,width_m,relief_m):
    import numpy as np
    import material_catalog as C,material_build as M,material_checks as Q
    import vision_texture as T,vision_photo as P,vision_checks as V
    from PIL import Image
    cv=Runtime.library()
    a,b,out=map(local,(before,after,destination))
    if a==b or any(out.is_relative_to(d) for d in [a,b,Path(__file__).resolve().parents[1]]):
        raise ValueError("Separate new output outside skill and sources")
    if not all(math.isfinite(t) and t>0 for t in (width_m,relief_m)):raise ValueError('Metric scales')
    if out.exists():raise FileExistsError('Output exists')
    for src in (a,b):
        if not C.directory_clean(src):raise ValueError('Recheck folder and metadata')
        for name in C.FILES:
            with Image.open(src/name) as im:
                if max(im.size)>4096:raise ValueError('Use a reviewed crop under 4097 pixels')
        checks=Q.validate(src)['checks']
        if any(checks[k]['state']!='PASS' for k in ('files','layout','normal_y')):raise ValueError('PBR layout or normals')
    left,right=M.load(a),M.load(b)
    if M.geometry(left)!=M.geometry(right) or min(M.geometry(left))<64:raise ValueError("Match grid and scale")
    out.mkdir(parents=True)
    data={'version':'1.7.0','opencv':cv.__version__,'scale_m':width_m,'relief_m':relief_m,
          'same_files':{f:C.digest(a/f)==C.digest(b/f) for f in C.FILES}}
    def write(title,image):
        dest=out/(title+'.png')
        with dest.open('xb') as stream:Image.fromarray(image).save(stream,format='PNG')
        if not C.image_clean(dest):raise RuntimeError("Metadata")
    for label,fields in [('before',left),('after',right)]:
        base=fields['base']
        sizes=tuple(n for n in (12,24,48) if min(base.shape[:2])/max(1,max(base.shape[:2])/384)>=3*n)
        if not sizes:raise ValueError('Unsupported aspect ratio')
        repeat,marks,signal=T.repetition(base,patches=sizes)
        order=T.regularity(base)
        error,normal=V.normal_height(fields['normal'],fields['height'],width_m,relief_m)
        phase=V.registration(dict(base=M.luma(base),height=fields['height'],ao=fields['ao'],roughness=fields['roughness']))
        data[label]=dict(pattern=repeat,regularity=order,angles=normal,registration=phase,
            broad_ratio=P.lighting(base,periodic=True)[1],sharp=T.sharpening(base)[0])
        grid=repeat['grid']
        thumb=cv.resize(np.uint8(np.round(255*M.srgb(base))),tuple(grid[::-1]),interpolation=cv.INTER_AREA)
        for index,scale in enumerate(repeat['scales']):
            for pair in scale['pairs']:
                for x,y in (pair['at'],pair['to']):
                    n=pair['size']
                    cv.rectangle(thumb,(x,y),(x+n-1,y+n-1),[(0,242,219),(255,180,20),(255,64,75)][index],1)
        write(label+'-pairs',thumb)
        write(label+'-macro',np.uint8(np.rint(M.sat(signal/.06)*255)))
    d,heat=V.difference(left['base'],right['base'])
    write('change',heat)
    loss,info=V.detail_loss(left['base'],right['base'])
    write('loss',np.uint8(np.rint(loss*255)))
    data.update(details=info,descriptors=T.compare(left['base'],right['base']),max_linear_change=float(d.max()),
                limitations=['similarities_require_review','weak_registration_is_unverified','run_separate_material_checks'])
    if Runtime.events:raise PermissionError('I/O blocked')
    with (out/'analysis.json').open('x',encoding='utf8') as fp:json.dump(data,fp,indent=2,allow_nan=False)
    return data

if __name__=='__main__':
    opt=argparse.ArgumentParser(description=__doc__)
    for name in ('before','after','output'):opt.add_argument(name,type=Path)
    opt.add_argument('--width-m',required=True,type=float)
    opt.add_argument('--relief-m',required=True,type=float)
    opt.add_argument('--runtime',type=Path,required=True)
    opt.add_argument('--runtime-sha256',required=True)
    a=opt.parse_args()
    Runtime.start(a.runtime,reviewed_digest=a.runtime_sha256)
    compare(a.before,a.after,a.output,width_m=a.width_m,relief_m=a.relief_m)
    print('ANALYSIS_READY')

