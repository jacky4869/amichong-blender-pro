# SPDX-License-Identifier: GPL-3.0-or-later
"""Blender-independent dimensional helpers. Positions and distances in millimetres."""
from math import isfinite, ceil, acos, pi


def stations(span, width, count, margin=0):
    """等距排列，左右邊界固定，傳回每個零件的中心座標。"""
    if not all(map(isfinite,(span,width,margin))) or type(count) is not int or count<1:
        raise ValueError("Invalid dimensions or count")
    space = span - 2*margin - count*width
    if margin<0 or width<=0 or space < -1e-9:
        raise ValueError("Parts do not fit")
    if count==1:
        return [span/2]
    pitch = width + space/(count-1)
    return [margin + width/2 + i*pitch for i in range(count)]


def circle_segments(radius, error):
    """完整圓周的段數，依輪廓容許弦高誤差決定，向上取到 4 的倍數。"""
    if not 0 < error < radius or not isfinite(radius) or 1-error/radius == 1:
        raise ValueError("Require a representable error smaller than radius")
    return 4*ceil(pi/(4*acos(1-error/radius)))


def frame(width, height, profile, mm_per_bu=1000):
    """在 XZ 平面製作連續直角框。profile 是 (內縮, Y 深度) 的簡單閉合截面，免重複起點。"""
    if not all(map(isfinite,(width,height,mm_per_bu))) or min(width,height,mm_per_bu)<=0:
        raise ValueError("Invalid dimensions")
    p = [tuple(pt) for pt in profile]
    if len(p)<3 or len(set(p))!=len(p) or min(d for d,y in p)!=0:
        raise ValueError("Supply a simple profile with unique points starting at zero inset")
    if any(not isfinite(d) or not isfinite(y) or 2*d >= min(width,height) for d,y in p):
        raise ValueError("Profile would collapse the opening")
    def cross(a,b,c):
        return (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
    def on(a,b,c):
        return all(min(x,y)<=z<=max(x,y) for x,y,z in zip(a,b,c))
    n = len(p)
    for i,a in enumerate(p):
        b = p[(i+1)%n]
        if not cross(p[i-1],a,b):
            raise ValueError("Remove collinear profile points")
        for j in range(i+2,n):
            if i==0 and j==n-1:
                continue
            c,d = p[j],p[(j+1)%n]
            u,v,w,t = cross(a,b,c),cross(a,b,d),cross(c,d,a),cross(c,d,b)
            if ((u*v<0 and w*t<0) or (not u and on(a,b,c)) or (not v and on(a,b,d))
                or (not w and on(c,d,a)) or (not t and on(c,d,b))):
                raise ValueError("Self-intersecting profile")
    area = sum(cross((0,0),p[i-1],p[i]) for i in range(n))
    if area<0:
        p.reverse()
    verts,faces = [],[]
    for i,(d,y) in enumerate(p):
        for j,(x,z) in enumerate(((d,d),(width-d,d),(width-d,height-d),(d,height-d))):
            verts.append((x/mm_per_bu,y/mm_per_bu,z/mm_per_bu))
            a,b = 4*i,4*((i+1)%n)
            k = (j+1)%4
            faces.append((a+j,a+k,b+k,b+j))
    return verts,faces
