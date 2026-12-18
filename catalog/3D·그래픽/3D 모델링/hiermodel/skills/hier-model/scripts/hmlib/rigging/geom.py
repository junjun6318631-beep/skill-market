"""Mesh data as numpy arrays (runs in Blender)."""
import numpy as np


def mesh_arrays(ob, dg=None, world=True):
    """(verts (N,3) float64, tris (M,3) int64) of the evaluated object (modifiers applied),
    in world space unless world=False."""
    import bpy
    dg = dg or bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        n = len(me.vertices)
        v = np.empty(n * 3, dtype=np.float64)
        me.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3)
        me.calc_loop_triangles()
        m = len(me.loop_triangles)
        t = np.empty(m * 3, dtype=np.int64)
        me.loop_triangles.foreach_get("vertices", t)
        t = t.reshape(-1, 3)
    finally:
        ev.to_mesh_clear()
    if world:
        v = transform(np.array(ob.matrix_world), v)
    return v, t


def transform(M, P):
    M = np.asarray(M, dtype=np.float64)
    return P @ M[:3, :3].T + M[:3, 3]


def seg_dist(P, A, B):
    """Distance from points P (N,3) to the segment A-B, and the segment parameter t (N,)."""
    A = np.asarray(A, dtype=np.float64)
    ab = np.asarray(B, dtype=np.float64) - A
    L2 = float(ab @ ab)
    if L2 < 1e-18:
        return np.linalg.norm(P - A, axis=1), np.zeros(len(P))
    t = np.clip((P - A) @ ab / L2, 0.0, 1.0)
    return np.linalg.norm(P - (A + t[:, None] * ab), axis=1), t


def edges_of(tris):
    e = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    e.sort(axis=1)
    return np.unique(e, axis=0)
