"""Skin weights (numpy). Deterministic, and fine on open or overlapping meshes.

segment(): each vertex belongs to the nearest bone segment; across a joint it blends into the
neighbouring bone with a smoothstep over +-1 x the joint's section radius (measured along the
child bone, fading out sideways beyond ~2 radii so a wide body does not pick up a leg).
limb(): LimbSegment skins (hm_limb): the same blend, but along the limb's own axis A-B.
flex(): cables and hoses: the segment blend over the bones the part names, with a wide band
(a third of the shorter bone at each joint) so the cable bends smoothly instead of kinking.
All return (bone indices (N,4) int, weights (N,4) float), sums 1, at most 4 influences.
"""
import numpy as np

from .geom import seg_dist

MAX_INF = 4
BAND = 1.0


def _smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def _pack(W, cols):
    """W (N,K) raw weights over bone indices cols -> top MAX_INF, normalised."""
    N, K = W.shape
    k = min(MAX_INF, K)
    order = np.argsort(-W, axis=1)[:, :k]
    w = np.take_along_axis(W, order, axis=1)
    s = w.sum(axis=1, keepdims=True)
    s[s <= 0] = 1.0
    w = w / s
    w[w < 1e-4] = 0.0
    w = w / w.sum(axis=1, keepdims=True)
    idx = np.asarray(cols)[order]
    if k < MAX_INF:
        idx = np.concatenate([idx, np.repeat(idx[:, :1], MAX_INF - k, axis=1)], axis=1)
        w = np.concatenate([w, np.zeros((N, MAX_INF - k))], axis=1)
    idx = np.where(w > 0, idx, idx[:, :1])
    return idx.astype(np.int64), w


def _dir(b):
    d = np.asarray(b["tail"], float) - np.asarray(b["head"], float)
    n = np.linalg.norm(d)
    return d / n if n > 1e-12 else np.array([0.0, 0.0, 1.0])


def segment(P, plan, names, joint_r):
    """P (N,3) world points; names: candidate bones; joint_r: {child bone: section radius}."""
    bi = {b["name"]: i for i, b in enumerate(plan["bones"])}
    bones = [plan["bones"][bi[n]] for n in names]
    K = len(bones)
    if K == 1:
        return _pack(np.ones((len(P), 1)), [bi[names[0]]])
    D = np.stack([seg_dist(P, b["head"], b["tail"])[0] for b in bones], axis=1)
    near = np.argmin(D, axis=1)
    W = np.zeros((len(P), K))
    local = {n: k for k, n in enumerate(names)}
    for k, b in enumerate(bones):
        rows = near == k
        if not rows.any():
            continue
        Q = P[rows]
        own = np.ones(len(Q))
        raw = np.zeros((len(Q), K))
        par = b["parent"]
        if par in local:
            r = max(1e-4, joint_r.get(b["name"], 0.05))
            s = (Q - np.asarray(b["head"])) @ _dir(b)
            g = 1.0 - _smooth((np.linalg.norm(Q - np.asarray(b["head"]), axis=1) - 1.5 * r) / r)
            f = 1.0 - (1.0 - _smooth((s + BAND * r) / (2 * BAND * r))) * g
            raw[:, local[par]] += 1.0 - f
            own *= f
        for c, cb in enumerate(bones):
            if cb["parent"] != b["name"]:
                continue
            r = max(1e-4, joint_r.get(cb["name"], 0.05))
            s = (Q - np.asarray(cb["head"])) @ _dir(cb)
            g = 1.0 - _smooth((np.linalg.norm(Q - np.asarray(cb["head"]), axis=1) - 1.5 * r) / r)
            f = _smooth((s + BAND * r) / (2 * BAND * r)) * g
            raw[:, c] += f
            own *= (1.0 - f)
        raw[:, k] += own
        W[rows] = raw
    return _pack(W, [bi[n] for n in names])


def limb(P, plan, bone, A, B, rA, rB):
    """LimbSegment skin on `bone`: blends into the parent near A and into the child near B."""
    bi = {b["name"]: i for i, b in enumerate(plan["bones"])}
    b = plan["bones"][bi[bone]]
    A, B = np.asarray(A, float), np.asarray(B, float)
    d = B - A
    L = np.linalg.norm(d)
    d = d / max(L, 1e-12)
    cols = [bi[bone]]
    raw = [np.ones(len(P))]
    s_head = (P - A) @ d
    if b["parent"] and b["parent"] != "root":
        f = _smooth((s_head + BAND * rA) / (2 * BAND * rA))
        raw[0] = raw[0] * f
        cols.append(bi[b["parent"]])
        raw.append(1.0 - f)
    kids = [c for c in plan["bones"] if c["parent"] == bone]
    if kids:
        c = min(kids, key=lambda c: np.linalg.norm(np.asarray(c["head"]) - B))
        if np.linalg.norm(np.asarray(c["head"]) - B) < 0.3 * L + rB:
            s = (P - np.asarray(c["head"])) @ d          # along the limb's own axis: a ring stays one ring
            f = _smooth((s + BAND * rB) / (2 * BAND * rB))
            raw[0] = raw[0] * (1.0 - f)
            cols.append(bi[c["name"]])
            raw.append(f)
    return _pack(np.stack(raw, axis=1), cols)


def flex(P, plan, names, joint_r):
    """Cables and hoses: segment() over the named bones with a band of a third of the shorter
    bone at each joint (at least the joint's section radius)."""
    bi = {b["name"]: i for i, b in enumerate(plan["bones"])}
    if len(P) == 0:
        return np.zeros((0, MAX_INF), np.int64), np.zeros((0, MAX_INF))
    wide = dict(joint_r)
    for n in names:
        b = plan["bones"][bi[n]]
        if b["parent"] in names:
            p = plan["bones"][bi[b["parent"]]]
            L = min(np.linalg.norm(np.subtract(b["tail"], b["head"])), np.linalg.norm(np.subtract(p["tail"], p["head"])))
            wide[n] = max(joint_r.get(n, 0.0), L / 3.0 / (2 * BAND))
    return segment(P, plan, names, wide)


def health(idx, w):
    """(max |sum - 1|, max influences)"""
    if len(w) == 0:
        return 0.0, 0
    return float(np.abs(w.sum(axis=1) - 1.0).max()), int((w > 0).sum(axis=1).max())


def joint_radii(plan, verts_by_bone):
    """Section radius at each joint (keyed by the child bone): how far the child's parts reach out
    from its axis just past the joint (90th percentile of the distance from the bone axis of its
    vertices between -15% and +30% of its length), and at least the old estimate (60th percentile
    of the distances from the joint of nearby vertices of both bones)."""
    bi = {b["name"]: i for i, b in enumerate(plan["bones"])}
    out = {}
    for b in plan["bones"][1:]:
        par = plan["bones"][bi[b["parent"]]] if b["parent"] in bi else None
        J = np.asarray(b["head"], float)
        d = np.asarray(b["tail"], float) - J
        Lc = float(np.linalg.norm(d))
        Lp = np.linalg.norm(np.asarray(par["tail"]) - np.asarray(par["head"])) if par is not None else Lc
        R0 = max(1e-3, 0.4 * min(Lc, Lp) if min(Lc, Lp) > 1e-6 else 0.4 * max(Lc, Lp, 0.05))
        pts = [verts_by_bone.get(b["name"])]
        if par is not None:
            pts.append(verts_by_bone.get(par["name"]))
        pts = [p for p in pts if p is not None and len(p)]
        r = None
        if pts:
            Q = np.concatenate(pts)
            dist = np.linalg.norm(Q - J, axis=1)
            dist = dist[dist < R0]
            if len(dist) >= 8:
                r = float(np.percentile(dist, 60))
        r = r if r is not None else 0.5 * R0
        C = verts_by_bone.get(b["name"])
        if C is not None and len(C) and Lc > 1e-6:
            u = d / Lc
            s = (C - J) @ u
            m = (s >= -0.15 * Lc) & (s <= 0.3 * Lc)
            if m.sum() >= 8:
                perp = np.linalg.norm((C[m] - J) - np.outer(s[m], u), axis=1)
                r = max(r, min(float(np.percentile(perp, 90)), max(Lc, Lp)))
        out[b["name"]] = max(1e-3, r)
    return out
