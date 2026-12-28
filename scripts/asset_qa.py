# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only static mesh checks. Run through runpy in Blender. Units in millimetres."""
import math
from collections import Counter, defaultdict
from contextlib import contextmanager
import bpy
from mathutils.kdtree import KDTree


def _number(x):
    if isinstance(x, bool) or not isinstance(x, (float, int)) or not math.isfinite(x):
        raise ValueError("Expected a finite number")
    return x


def _delta(values, target, tol):
    if len(target) != 3 or all(v is None for v in target):
        raise ValueError("Expected X/Y/Z targets, use None to skip one axis")
    return any(t is not None and abs(v - _number(t)) > tol for v, t in zip(values, target))


def _mesh(obj, graph, unit, cfg, tol, weld, limit):
    ev = obj.evaluated_get(graph)
    mesh = ev.to_mesh(preserve_all_data_layers=True, depsgraph=graph)
    try:
        if not mesh or not mesh.polygons:
            raise ValueError("Empty evaluated mesh")
        world = ev.matrix_world
        det = world.to_3x3().determinant()
        # 保持世界座標和物件原點在相同單位，檢查經過修改器的網格。
        pts = [tuple(v * unit for v in (world @ p.co)) for p in mesh.vertices]
        if not math.isfinite(det) or not all(math.isfinite(x) for p in pts for x in p):
            raise ValueError("Non-finite geometry")
        lo = [min(p[j] for p in pts) for j in range(3)]
        hi = [max(p[j] for p in pts) for j in range(3)]
        size = [b-a for a,b in zip(lo, hi)]
        pivot = [v * unit for v in world.translation]
        issues, review = [], []
        if det <= 0:
            issues.append("mirrored_world" if det < 0 else "singular_transform")
        if any(v < 0 for v in obj.scale):
            issues.append("negative_local_scale")
        elif any(abs(v-1) > 1e-5 for v in obj.scale):
            review.append("local_scale")
        if "size_mm" in cfg and _delta(size, cfg["size_mm"], tol):
            issues.append("size_mm")
        if "pivot_mm" in cfg and _delta(pivot, cfg["pivot_mm"], tol):
            issues.append("pivot_mm")
        # 幾何重合是檢查線索；保留刻意的拆面和重疊 UV。
        near = None
        if len(pts) <= limit:
            tree = KDTree(len(pts))
            for i, p in enumerate(pts):
                tree.insert(p, i)
            tree.balance()
            near = sum(any(k != i and d <= weld for _, k, d in tree.find_n(p, 2))
                       for i, p in enumerate(pts))
            if near:
                review.append("close_vertices")
        else:
            review.append("near_check_skipped")
        edges, faces, used = defaultdict(list), set(), set()
        duplicate = flat = 0
        for face in mesh.polygons:
            ids = list(face.vertices)
            key = tuple(sorted(ids))
            duplicate += key in faces
            faces.add(key)
            used.add(face.material_index)
            flat += face.area <= 0
            for a, b in zip(ids, ids[1:] + ids[:1]):
                edges[min(a,b), max(a,b)].append((face.index, a < b))
        boundary = sum(len(e)==1 for e in edges.values())
        crowded = sum(len(e)>2 for e in edges.values())
        flipped = sum(len(e)==2 and e[0][1]==e[1][1] for e in edges.values())
        loose = len(mesh.edges) - len(edges)
        isolated = len(pts) - len({v for e in mesh.edges for v in e.vertices})
        if boundary and not cfg.get("open_ok", False):
            issues.append("open_boundary")
        for flag, count in (("nonmanifold_fan",crowded), ("winding",flipped),
                            ("duplicate_face_indices",duplicate), ("zero_area",flat),
                            ("loose_edges",loose), ("isolated_vertices",isolated)):
            if count:
                issues.append(flag)
        mesh.calc_loop_triangles()
        tris = len(mesh.loop_triangles)
        if "max_tris" in cfg and tris > _number(cfg["max_tris"]):
            issues.append("triangle_budget")
        # 以各封閉殼的有向體積找出整殼反向。空腔內壁也可能出現負值。
        inward = None
        if not (boundary or crowded or flipped or duplicate or flat):
            parent = list(range(len(mesh.polygons)))
            def find(i):
                while parent[i] != i:
                    parent[i] = parent[parent[i]]
                    i = parent[i]
                return i
            for sides in edges.values():
                a, b = (find(f) for f, _ in sides)
                parent[a] = b
            volumes = Counter()
            anchors = {}
            for tri in mesh.loop_triangles:
                shell = find(tri.polygon_index)
                a,b,c = (mesh.vertices[k].co for k in tri.vertices)
                o = anchors.setdefault(shell, a.copy())
                volumes[shell] += (a-o).dot((b-o).cross(c-o))
            inward = sum(v <= 0 for v in volumes.values())
            if inward:
                review.append("nonpositive_shell")
        uvs = [layer.name for layer in mesh.uv_layers]
        layer_index = cfg.get("uv_index", 0)
        if not isinstance(layer_index,int) or layer_index < 0:
            raise ValueError("Bad UV index")
        bad_uv = None
        if layer_index >= len(uvs):
            if cfg.get("require_uv", True):
                issues.append("missing_uv")
        else:
            layer = mesh.uv_layers[layer_index].uv
            bad_uv = 0
            for tri in mesh.loop_triangles:
                a,b,c = (layer[k].vector for k in tri.loops)
                area = (b.x-a.x)*(c.y-a.y) - (b.y-a.y)*(c.x-a.x)
                bad_uv += not math.isfinite(area) or abs(area) < 1e-12
            if bad_uv and cfg.get("require_uv", True):
                review.append("degenerate_uv")
        slots = [m.name if m else None for m in mesh.materials]
        for i, slot in enumerate(ev.material_slots):
            if i < len(slots) and slot.link == 'OBJECT':
                slots[i] = slot.material.name if slot.material else None
        unused = sorted(set(range(len(slots))) - used)
        if unused:
            review.append("unused_slots")
        if cfg.get("require_material",True) and any(i >= len(slots) or not slots[i] for i in used):
            issues.append("unassigned_material")
        if "slots" in cfg and cfg["slots"] != slots:
            issues.append("material_order")
        return dict(name=obj.name, errors=issues, review=review, min_mm=lo, max_mm=hi,
                    size_mm=size, pivot_mm=pivot, scale=list(obj.scale), determinant=det,
                    vertices=len(pts), triangles=tris, close_vertices=near, open_edges=boundary,
                    fan_edges=crowded, inconsistent_edges=flipped, isolated_vertices=isolated,
                    loose_edges=loose, duplicate_faces=duplicate, zero_faces=flat,
                    nonpositive_closed_shells=inward, uv_layers=uvs, uv_index=layer_index,
                    bad_uv_triangles=bad_uv, slots=slots, unused_slots=unused)
    finally:
        ev.to_mesh_clear()


@contextmanager
def evaluated_targets(names):
    """Temporarily enable named meshes only. Never count an unevaluated fallback."""
    layer = bpy.context.view_layer
    if bpy.context.mode != 'OBJECT' or not names or isinstance(names, str):
        raise ValueError("Named meshes in Object Mode required")
    obs = [layer.objects.get(n) for n in names]
    if any(o is None or o.type != 'MESH' for o in obs):
        raise ValueError("Supply meshes in the active view layer")
    disabled = [o for o in obs if o.hide_viewport]
    hidden = []
    try:
        for o in disabled:
            o.hide_viewport = False
        layer.update()
        # Generated LOD meshes use per-view-layer hiding, independent of hide_viewport.
        for o in obs:
            if o.hide_get(view_layer=layer):
                o.hide_set(False,view_layer=layer)
                hidden.append(o)
        if hidden:
            layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        live = {o.original for o in dg.objects}
        missing = [o.name for o in obs if o not in live]
        if missing:
            raise ValueError(f"Cannot evaluate excluded/disabled collection: {missing}")
        yield obs
    finally:
        for o in hidden:
            o.hide_set(True,view_layer=layer)
        for o in disabled:
            o.hide_viewport = True
        if disabled or hidden:
            layer.update()


def audit(targets, *, seams=(), tol_mm=0.1, near_mm=0.001, mm_per_bu=None,
          near_limit=150000, max_tris=None):
    with evaluated_targets(targets):
        return _audit(targets, seams=seams, tol_mm=tol_mm, near_mm=near_mm,
                      mm_per_bu=mm_per_bu, near_limit=near_limit, max_tris=max_tris)


def _audit(targets, *, seams, tol_mm, near_mm, mm_per_bu, near_limit, max_tris):
    """targets = {exact_object_name: {optional checks}}. No selection fallback."""
    if not isinstance(targets, dict) or not targets or bpy.context.mode != 'OBJECT':
        raise ValueError("Supply explicit mesh targets in Object Mode")
    units = bpy.context.scene.unit_settings
    if mm_per_bu is None:
        if units.system == 'NONE':
            raise ValueError("Unitless scene: specify mm_per_bu")
        mm_per_bu = 1000 * units.scale_length
    if _number(mm_per_bu) <= 0 or _number(tol_mm) < 0 or _number(near_mm) <= 0:
        raise ValueError("Invalid units or tolerance")
    graph = bpy.context.evaluated_depsgraph_get()
    rows = {}
    keys = {'size_mm','pivot_mm','open_ok','max_tris','uv_index','require_uv','require_material','slots'}
    for name, cfg in targets.items():
        obj = bpy.context.view_layer.objects.get(name)
        if not obj or obj.type != 'MESH' or not isinstance(cfg,dict) or set(cfg)-keys:
            raise ValueError(f"Check target, view layer or options: {name}")
        rows[name] = _mesh(obj,graph,mm_per_bu,cfg,tol_mm,near_mm,near_limit)
        rows[name]["modifiers"] = [m.name for m in obj.modifiers if m.show_viewport]
        rows[name]["render_differences"] = [m.name for m in obj.modifiers if m.show_render != m.show_viewport]
        if rows[name]["render_differences"]:
            rows[name]["review"].append("viewport_render_modifier_difference")
        rows[name]["mirror_normals"] = {
            "negative_axes": [a for a,s in zip("XYZ",obj.scale) if s < 0],
            "mirrored_world": rows[name]["determinant"] < 0,
            "inconsistent_edges": rows[name]["inconsistent_edges"],
            "inward_shells": rows[name]["nonpositive_closed_shells"],
        }
    gaps, errors = [], []
    for first,second,axis,expected in seams:
        if first == second or axis not in ('X','Y','Z'):
            raise ValueError("Specify distinct meshes and positive X/Y/Z axis")
        i = 'XYZ'.index(axis)
        a,b = rows[first],rows[second]
        gap = b['min_mm'][i] - a['max_mm'][i]
        overlap = [min(a['max_mm'][k],b['max_mm'][k])-max(a['min_mm'][k],b['min_mm'][k])
                   for k in range(3) if k != i]
        ok = min(overlap)>0 and abs(gap-_number(expected)) <= tol_mm
        gaps.append(dict(pair=[first,second],axis=axis,gap_mm=gap,expected_mm=expected,
                         transverse_overlap_mm=overlap,within_tolerance=ok))
        if not ok:
            errors.append(f"bounds_gap:{first}/{second}")
    total = sum(row['triangles'] for row in rows.values())
    if max_tris is not None and total > _number(max_tris):
        errors.append("total_triangle_budget")
    state = 'FAIL' if errors or any(r['errors'] for r in rows.values()) else (
        'REVIEW' if any(r['review'] for r in rows.values()) else 'CHECKED')
    return dict(state=state, errors=errors, mm_per_bu=mm_per_bu, tol_mm=tol_mm,
                near_mm=near_mm, triangles=total, objects=rows, bounds_seams=gaps,
                scope="Evaluated mesh only. Check instances, surface contact, UV overlap, visual fidelity and engine import separately.")
