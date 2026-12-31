# SPDX-License-Identifier: GPL-3.0-or-later
"""Create a standalone offline review. Never embeds file paths, textures, videos or scene names."""
import json
import math
from pathlib import Path
import re

ZH = ["修正前","修正後","播放","暫停","速度","檢視","並排","疊圖","前後滑桿","自由旋轉","正面","側面","俯視",
      "重設","本機參考影片","移除","時間差 (秒)","透明度","影格","前一處","下一處","項目","對象","量測比較",
      "拖曳旋轉，滾輪縮放。方向鍵逐幀檢查，空白鍵播放。","影片只在這個分頁開啟。黃色標記需複查，數值不代表核准。",
      "不在影片範圍","無法解碼","參考縮放","待複查","對齊骨盆","固定雙視角","分界","校準 X","校準 Y","顯示關節名稱",
      "篩選","全部","無標記","時間軸","參考影片","單位","公尺","請在本機選取影片"]
EN = ["Before","After","Play","Pause","Speed","Layout","Side by side","Overlay","Wipe","Orbit","Front","Side","Top",
      "Reset","Local reference video","Remove","Offset (s)","Opacity","Frame","Previous issue","Next issue","Metric","Target","Measured comparison",
      "Drag to orbit, scroll to zoom. Arrows step, Space plays.","Video stays in this tab. Amber flags require review. Numbers do not grant approval.",
      "Outside video","Cannot decode","Video zoom","Review","Center hips","Two angles","Divider","Adjust X","Adjust Y","Joint labels",
      "Filter","All","No flags","Timeline","Reference","Units","meters","Select a local video"]


def capture(rig, mapping, parents, frames):
    """Map public display aliases to actual bones. Parent connections use only aliases."""
    import bpy
    if not mapping or set(mapping)!=set(parents) or not set(parents.values())<=(set(mapping)|{None}):
        raise ValueError("Map every point and parent")
    frames=list(frames)
    sc=bpy.context.scene
    u=sc.unit_settings.scale_length if sc.unit_settings.system!='NONE' else 1.
    pos=sc.frame_current,sc.frame_subframe
    rows=[]
    try:
        for f in frames:
            sc.frame_set(f)
            ob=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
            rows.append([[round(float(v*u),6) for v in (ob.matrix_world @ ob.pose.bones[b].matrix).translation]
                         for b in mapping.values()])
    finally:
        sc.frame_set(pos[0],subframe=pos[1])
    return dict(names=list(mapping),parents=[list(mapping).index(parents[k]) if parents[k] else -1 for k in mapping],
                frames=frames,fps=sc.render.fps/sc.render.fps_base,positions=rows)


def compare(scans, aliases, *, metric_names, fallback=None, headings=None):
    """Turn two comparable surface evaluations into frame flags and measured peaks.
    Keep all raw issues in the scans. Use one flag at each group's worst frame per take.
    """
    first,last=scans
    if (first['frames']!=last['frames'] or first['measured']!=last['measured']
        or first['binding']['vertices']!=last['binding']['vertices']):
        raise ValueError("Match time, topology and checks")
    labels=headings or ('修正前','修正後','告警影格','影格','最大邊長比','最小邊長比','倍')
    events=[]
    for prefix,scan in zip(labels[:2],scans):
        for item in scan['summary']:
            bone=aliases.get(item['bone'],fallback)
            if bone is None:raise ValueError(" supply a display alias or explicit fallback")
            events.append((item['frame'],bone,prefix+' · '+metric_names[item['metric']]))
    summary=[(labels[2],labels[3],*[len(s['flagged_frames']) for s in scans])]
    for key,fn,label in [('max_edge',max,labels[4]),('min_edge',min,labels[5])]:
        summary.append((label,labels[6],*[fn(x[key] for x in s['samples']) for s in scans]))
    return dict(events=sorted(set(events)),metrics=summary)


def write(file,before,after,*,title,metrics,events,center,locale,labels=None):
    """Metrics (label,unit,before,after) and events (frame,alias,reason) are explicit inputs."""
    def label(s):
        if (not isinstance(s,str) or not s.strip() or len(s)>180 or
            re.search(r'[\x00-\x1f<>@/\\]|[a-zA-Z]:|(?:https?|data):',s)):
            raise ValueError("Use short display labels without paths, markup or addresses")
        return s
    if not re.fullmatch(r'[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*',locale):raise ValueError("Use BCP 47")
    if labels is None:
        labels=ZH if locale.lower() in ('zh','zh-hant','zh-tw') else EN if locale.lower().split('-')[0]=='en' else []
    if len(labels)!=len(EN):raise ValueError("Supply a full translation list")
    for k in ('names','parents','frames','fps'):
        if before[k]!=after[k]:raise ValueError("Need matching sample times, rig layout and display axes")
    names=[label(x) for x in before['names']]
    pa=before['parents']
    f=before['frames']
    if (len(set(names))!=len(names) or len(names)<2 or len(pa)!=len(names)
            or any(type(k)!=int or not -1<=k<len(names) or k==i for i,k in enumerate(pa))
            or len(f)<2 or any(type(i)!=int for i in f) or list(f)!=list(range(f[0],f[-1]+1))
            or not 0<before['fps']<=480):
        raise ValueError("Invalid rig or timeline")
    clips=[]
    for t in (before,after):
        p=t['positions']
        if len(p)!=len(f) or any(len(row)!=len(names) or
                any(len(v)!=3 or not all(map(math.isfinite,v)) for v in row) for row in p):
            raise ValueError("Missing or invalid coordinates")
        clips.append([[[float(v) for v in point] for point in row] for row in p])
    flags=[]
    for frame,bone,reason in events:
        if frame not in f or bone not in names:raise ValueError("Unknown event location")
        flags.append([frame-f[0],names.index(bone),label(reason)])
    if not metrics:raise ValueError("Supply explicit comparable metrics")
    measures=[[label(a),label(b),float(c),float(d)] for a,b,c,d in metrics]
    info=dict(title=label(title),lang=locale,l=[label(x) for x in labels],first=f[0],fps=before['fps'],
              names=names,pa=pa,clips=clips,center=names.index(center),flags=sorted(flags),metrics=measures)
    template=(Path(__file__).parent.parent/'references/motion-view.html').read_text('utf8')
    encoded=json.dumps(info,ensure_ascii=True,allow_nan=False,separators=(',',':')).replace('<',r'\u003c')
    doc=template.replace('/*DATA*/null',encoded)
    fpath=Path(file)
    if fpath.suffix.lower()!='.html':raise ValueError("Use a new HTML file")
    with fpath.open('x',encoding='utf8') as stream:stream.write(doc)
    return dict(state='REVIEW',frames=len(f),flags=len(flags),metrics=len(measures))

