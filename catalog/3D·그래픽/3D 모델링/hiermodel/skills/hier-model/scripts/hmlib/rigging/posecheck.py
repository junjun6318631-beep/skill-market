"""Pose check: run standard poses and measure what the rest pose did not already have.

Poses (kin.py values):
    hinge  min, max, middle          ball   +-swing about two perpendicular axes, +-twist
    slide  min, max                  spin   90, 180, 270
    all_min / all_max  every joint at 90% of its limits at once (crouch / stretch)
    random:N           N random poses inside the limits, fixed seed (rig.check.random_poses)
Single-joint poses of mirror zones are skipped (their result is the source's, mirrored).

Metrics, each against the rest pose (overlap in the rest pose is on purpose and is subtracted):
    penetration  per pair of parts on bones that moved apart: volume where both are solid,
                 on a voxel grid (model height / 256, finer for small parts, coarser for huge
                 ones), counting only points deeper than max(2 mm, 0.6 cell) inside the other part. Solid = a cell
                 centre inside by ray parity along the three axes, 2 of 3 votes (open lofts and
                 flipped faces still work). New volume > 5% of the smaller part fails; within the
                 joint's section radius of the joint centres between the two parts, 25%; the whole
                 model's new volume > 0.5% of its parts' volume fails too.
    detached     rest contact graph (closest distance <= max(2 mm, 0.2% of the model size)); a
                 pose fails if it has more connected groups than the rest pose.
    stretch      skin/flex edge length ratio posed/rest; fails if fewer than 98% are in 0.7..1.4.
    rest drift   (from binding) max vertex move with the rig at rest; fails above 0.01 mm.
All thresholds can be changed in model.json rig.check.
"""
import math
import random
import time

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from . import plan as P
from .geom import edges_of, transform
from .kin import about, rot

CELL_CAP = 300000          # voxel cells per part grid
SAMPLE_CAP = 40000         # solid sample points per part
JITTER = 0.3183
MIN_CELLS = 400            # aim for at least this many solid cells in a small part
DEPTH_SAMPLES = 800        # overlap points checked for depth per pair (more are subsampled)


# ---------------------------------------------------------------- voxels
def voxelize(V, F, lo, h, dims):
    """Solid cells of a triangle mesh: bool (nx, ny, nz). Ray parity along each axis through cell
    centres; a cell is solid when 2 of the 3 axes say so."""
    dims = tuple(int(x) for x in dims)
    votes = np.zeros(dims, np.uint8)
    if len(F) == 0:
        return votes.astype(bool)
    T = V[F]
    for ax in range(3):
        a, b = [k for k in range(3) if k != ax]
        na, nb, nz = dims[a], dims[b], dims[ax]
        ua, ub, uz = T[:, :, a], T[:, :, b], T[:, :, ax]
        i0 = np.ceil((ua.min(1) - lo[a]) / h - 0.5).astype(np.int64)
        i1 = np.floor((ua.max(1) - lo[a]) / h - 0.5).astype(np.int64)
        j0 = np.ceil((ub.min(1) - lo[b]) / h - 0.5).astype(np.int64)
        j1 = np.floor((ub.max(1) - lo[b]) / h - 0.5).astype(np.int64)
        i0, j0 = np.maximum(i0, 0), np.maximum(j0, 0)
        i1, j1 = np.minimum(i1, na - 1), np.minimum(j1, nb - 1)
        ni, nj = i1 - i0 + 1, j1 - j0 + 1
        ok = (ni > 0) & (nj > 0)
        if not ok.any():
            continue
        tid = np.nonzero(ok)[0]
        cnt = (ni * nj)[tid]
        tot = int(cnt.sum())
        rep = np.repeat(tid, cnt)
        off = np.arange(tot) - np.repeat(np.cumsum(cnt) - cnt, cnt)
        njr = nj[rep]
        ii = i0[rep] + off // njr
        jj = j0[rep] + off % njr
        pu = lo[a] + (ii + 0.5) * h
        pv = lo[b] + (jj + 0.5) * h
        u0, u1, u2 = ua[rep, 0], ua[rep, 1], ua[rep, 2]
        v0, v1, v2 = ub[rep, 0], ub[rep, 1], ub[rep, 2]
        d = (u1 - u0) * (v2 - v0) - (u2 - u0) * (v1 - v0)
        good = np.abs(d) > 1e-18
        d = np.where(good, d, 1.0)
        w1 = ((pu - u0) * (v2 - v0) - (u2 - u0) * (pv - v0)) / d
        w2 = ((u1 - u0) * (pv - v0) - (pu - u0) * (v1 - v0)) / d
        w0 = 1.0 - w1 - w2
        hit = good & (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        if not hit.any():
            continue
        z = (w0 * uz[rep, 0] + w1 * uz[rep, 1] + w2 * uz[rep, 2])[hit]
        col = (ii * nb + jj)[hit]
        order = np.lexsort((z, col))
        col, z = col[order], z[order]
        first = np.r_[True, col[1:] != col[:-1]]
        start = np.maximum.accumulate(np.where(first, np.arange(len(col)), 0))
        rank = np.arange(len(col)) - start
        nxt_same = np.r_[col[1:] == col[:-1], False]
        k = np.nonzero((rank % 2 == 0) & nxt_same)[0]
        if len(k) == 0:
            continue
        zin, zout, c = z[k], z[k + 1], col[k]
        k0 = np.maximum(np.ceil((zin - lo[ax]) / h - 0.5).astype(np.int64), 0)
        k1 = np.minimum(np.floor((zout - lo[ax]) / h - 0.5).astype(np.int64), nz - 1)
        n = k1 - k0 + 1
        m = n > 0
        if not m.any():
            continue
        c, k0, n = c[m], k0[m], n[m]
        tot = int(n.sum())
        repc = np.repeat(np.arange(len(c)), n)
        kk = k0[repc] + (np.arange(tot) - np.repeat(np.cumsum(n) - n, n))
        ia, ib = c[repc] // nb, c[repc] % nb
        idx = [None, None, None]
        idx[a], idx[b], idx[ax] = ia, ib, kk
        flat = np.ravel_multi_index((idx[0], idx[1], idx[2]), dims)
        np.add.at(votes.reshape(-1), flat, 1)
    return votes >= 2


def grid_for(lo, hi, h0, cap=CELL_CAP, min_cells=MIN_CELLS):
    ext = np.maximum(np.asarray(hi) - np.asarray(lo), 1e-6)
    h = h0
    mn = float(ext.min())
    if mn < 3 * h:
        h = max(mn / 3.0, h0 / 8.0)
    # small parts get finer cells, so one cell is not several percent of the part
    h = max(min(h, float((np.prod(ext) * 0.5 / min_cells) ** (1.0 / 3.0))), h0 / 8.0)
    dims = np.ceil(ext / h).astype(np.int64) + 2
    if int(np.prod(dims)) > cap:
        h = float((np.prod(ext + 2 * h) / cap) ** (1.0 / 3.0))
        dims = np.ceil(ext / h).astype(np.int64) + 2
    lo2 = np.asarray(lo) - h + JITTER * h * 0.5
    return lo2, h, dims


def lookup(grid, lo, h, pts):
    if len(pts) == 0:
        return np.zeros(0, bool)
    ijk = np.floor((pts - lo) / h).astype(np.int64)
    ok = np.all((ijk >= 0) & (ijk < np.asarray(grid.shape)), axis=1)
    out = np.zeros(len(pts), bool)
    if ok.any():
        q = ijk[ok]
        out[ok] = grid[q[:, 0], q[:, 1], q[:, 2]]
    return out


def lbs(Pts, idx, w, Wb):
    """Linear blend skinning of points (N,3) with (N,4) bone indices/weights."""
    out = np.zeros_like(Pts)
    for k in range(idx.shape[1]):
        M = Wb[idx[:, k]]
        out += w[:, k:k + 1] * (np.einsum("nij,nj->ni", M[:, :3, :3], Pts) + M[:, :3, 3])
    return out


def _align(d0, d1):
    d0 = d0 / max(np.linalg.norm(d0), 1e-12)
    d1 = d1 / max(np.linalg.norm(d1), 1e-12)
    c = np.cross(d0, d1)
    s = np.linalg.norm(c)
    if s < 1e-9:
        return np.eye(3)
    return rot(c / s, math.degrees(math.atan2(s, float(d0 @ d1))))


# ---------------------------------------------------------------- the checker
class Checker:
    def __init__(self, spec, res, cfg):
        self.spec, self.res, self.cfg = spec, res, cfg
        self.kin = res.kin
        self.parts = [p for p in res.parts if len(p.V) and len(p.F)]
        self.plan = res.plan
        H = self.plan["height"]
        b = spec.get("bounds") or {}
        size = max(H, max((b.get("max", [0] * 3)[i] - b.get("min", [0] * 3)[i]) for i in range(3)) if b else H)
        self.h0 = H / 256.0
        self.tol = max(cfg["contact_mm"] / 1000.0, cfg["contact_pct"] / 100.0 * size)
        self.lo = np.array([p.V.min(axis=0) for p in self.parts])
        self.hi = np.array([p.V.max(axis=0) for p in self.parts])
        self.bones_of = []
        for p in self.parts:
            if p.bind in ("skin", "flex"):
                self.bones_of.append(sorted(set(int(x) for x in np.unique(p.idx[p.w > 0]))))
            elif p.bind == "aim":
                self.bones_of.append(sorted({p.bi, self.kin.index[p.rec["aim_bone"]]}))
            else:
                self.bones_of.append([p.bi])
        self._occ, self._tree, self._base, self._edges = {}, {}, {}, {}
        self.mirror_zones = {z["id"] for z in spec["zones"] if z.get("mirror_of")}
        self.joint_r = res.joint_r

    # -- per part
    def occ(self, i):
        if i in self._occ:
            return self._occ[i]
        p = self.parts[i]
        lo, h, dims = grid_for(self.lo[i], self.hi[i], self.h0)
        g = voxelize(p.V, p.F, lo, h, dims)
        X = (np.argwhere(g) + 0.5) * h + lo
        wpt = h ** 3
        if len(X) > SAMPLE_CAP:
            step = int(math.ceil(len(X) / SAMPLE_CAP))
            X = X[::step]
            wpt *= step
        pw = None
        if p.bind in ("skin", "flex") and len(X):
            pw = p.wfn(X) if p.wfn is not None else (np.full((len(X), 4), p.bi), np.r_[[1.0, 0, 0, 0]] * np.ones((len(X), 1)))
        o = {"lo": lo, "h": h, "grid": g, "X": X, "wpt": wpt, "vol": len(X) * wpt, "pw": pw}
        self._occ[i] = o
        return o

    def tree(self, i):
        if i not in self._tree:
            p = self.parts[i]
            self._tree[i] = BVHTree.FromPolygons([tuple(v) for v in p.V], [tuple(int(c) for c in f) for f in p.F])
        return self._tree[i]

    # -- transforms in a pose
    def pose_state(self, Wb):
        """Per part: 4x4 transform (rigid / aim) or posed vertices (skin)."""
        st = []
        for p in self.parts:
            if p.bind in ("skin", "flex"):
                st.append(("skin", lbs(p.V, p.idx, p.w, Wb)))
            elif p.bind == "aim":
                Ta = Wb[p.bi]
                Tb = Wb[self.kin.index[p.rec["aim_bone"]]]
                piv = np.asarray(p.rec["aim_pivot"], float)
                at = np.asarray(p.rec["aim_at"], float)
                pp = Ta[:3, :3] @ piv + Ta[:3, 3]
                d0 = Ta[:3, :3] @ (at - piv)
                d1 = (Tb[:3, :3] @ at + Tb[:3, 3]) - pp
                st.append(("rigid", about(_align(d0, d1), pp) @ Ta))
            else:
                st.append(("rigid", Wb[p.bi]))
        return st

    def posed_points(self, i, st, Wb, X=None, pw=None):
        kind, T = st[i]
        o = None
        if X is None:
            o = self.occ(i)
            X, pw = o["X"], o["pw"]
        if kind == "rigid":
            return transform(T, X)
        return lbs(X, pw[0], pw[1], Wb)

    def classes(self, Wb):
        """Bones that move together get one class id."""
        keys = {}
        cls = np.empty(len(Wb), np.int64)
        for i, M in enumerate(Wb):
            k = tuple(np.round(M[:3, :4].ravel(), 7))
            cls[i] = keys.setdefault(k, len(keys))
        part_cls = np.array([cls[b[0]] if all(cls[x] == cls[b[0]] for x in b) else -1 for b in self.bones_of])
        return cls, part_cls

    def aabbs(self, st):
        lo = np.empty_like(self.lo)
        hi = np.empty_like(self.hi)
        for i, (kind, T) in enumerate(st):
            if kind == "skin":
                lo[i], hi[i] = T.min(axis=0), T.max(axis=0)
            else:
                c = np.array([[x, y, z] for x in (self.lo[i, 0], self.hi[i, 0]) for y in (self.lo[i, 1], self.hi[i, 1])
                              for z in (self.lo[i, 2], self.hi[i, 2])])
                c = transform(T, c)
                lo[i], hi[i] = c.min(axis=0), c.max(axis=0)
        return lo, hi

    def candidate_pairs(self, lo, hi, part_cls, margin=0.0):
        n = len(lo)
        ov = np.all((lo[:, None, :] <= hi[None, :, :] + margin) & (hi[:, None, :] + margin >= lo[None, :, :]), axis=2)
        ch = (part_cls[:, None] != part_cls[None, :]) | (part_cls[:, None] < 0) | (part_cls[None, :] < 0)
        m = np.triu(ov & ch, 1)
        a, b = np.nonzero(m)
        return list(zip(a.tolist(), b.tolist()))

    # -- penetration of one pair
    def overlap(self, i, j, st, Wb, centres):
        """(sampler, target, solid volume of the sampler, overlap volume, overlap near joints)."""
        oi, oj = self.occ(i), self.occ(j)
        if oi["vol"] <= 0 or oj["vol"] <= 0:
            return None
        s, t = (i, j) if oi["vol"] <= oj["vol"] else (j, i)
        os_, ot = self.occ(s), self.occ(t)
        pts = self.posed_points(s, st, Wb)
        kind_t, Tt = st[t]
        if kind_t == "skin":
            tlo, thi = Tt.min(axis=0) - ot["h"], Tt.max(axis=0) + ot["h"]
        else:
            c = np.array([[x, y, z] for x in (self.lo[t, 0], self.hi[t, 0]) for y in (self.lo[t, 1], self.hi[t, 1])
                          for z in (self.lo[t, 2], self.hi[t, 2])])
            c = transform(Tt, c)
            tlo, thi = c.min(axis=0) - ot["h"], c.max(axis=0) + ot["h"]
        m = np.all((pts >= tlo) & (pts <= thi), axis=1)
        if not m.any():
            return s, t, os_["vol"], 0.0, 0.0
        q = pts[m]
        if kind_t == "rigid":
            inside = lookup(ot["grid"], ot["lo"], ot["h"], transform(np.linalg.inv(Tt), q))
        else:
            qlo, qhi = np.maximum(q.min(axis=0), tlo), np.minimum(q.max(axis=0), thi)
            lo2, h2, dims = grid_for(qlo, qhi, ot["h"])
            g = voxelize(Tt, self.parts[t].F, lo2, h2, dims)
            inside = lookup(g, lo2, h2, q)
        if not inside.any():
            return s, t, os_["vol"], 0.0, 0.0
        hitp = q[inside]
        # only count points deeper than the tolerance: grazing contact is not a penetration and a
        # voxel's worth of surface noise would otherwise read as one
        dtol = max(self.cfg["contact_mm"] / 1000.0, 0.6 * ot["h"])
        if kind_t == "rigid":
            tree, loc = self.tree(t), transform(np.linalg.inv(Tt), hitp)
        else:
            tree, loc = BVHTree.FromPolygons([tuple(v) for v in Tt], [tuple(int(c) for c in f) for f in self.parts[t].F]), hitp
        n = len(hitp)
        pick = np.arange(n) if n <= DEPTH_SAMPLES else np.random.default_rng(7).choice(n, DEPTH_SAMPLES, replace=False)
        deep = np.zeros(len(pick), bool)
        for k, i in enumerate(pick):
            hit = tree.find_nearest(Vector(loc[i]), dtol)
            deep[k] = hit[0] is None
        if not deep.any():
            return s, t, os_["vol"], 0.0, 0.0
        scale = n / len(pick)
        hitp = hitp[pick[deep]]
        near = np.zeros(len(hitp), bool)
        for c, r in centres:
            near |= np.linalg.norm(hitp - c, axis=1) < r
        return s, t, os_["vol"], len(hitp) * os_["wpt"] * scale, int(near.sum()) * os_["wpt"] * scale

    def joint_centres(self, i, j, Wb):
        out = []
        for k in self.kin.path(self.parts[i].bi, self.parts[j].bi):
            c = Wb[k][:3, :3] @ self.kin.head[k] + Wb[k][:3, 3]
            out.append((c, self.joint_r.get(self.kin.bones[k]["name"], 0.05)))
        return out

    def baseline(self, i, j):
        key = (i, j)
        if key not in self._base:
            Wr = self.rest_W
            r = self.overlap(i, j, self.rest_st, Wr, self.joint_centres(i, j, Wr))
            self._base[key] = (0.0, 0.0) if r is None else (r[3], r[4])
        return self._base[key]

    # -- contact graph
    def contact(self, i, j, st=None):
        """Closest distance <= tol (or the surfaces cross), in the rest pose or in state st."""
        pi, pj = self.parts[i], self.parts[j]
        tol = self.tol
        if st is None:
            ti, tj = self.tree(i), self.tree(j)
            if ti.overlap(tj):
                return True
            A, tree_b = pi.V, tj
        else:
            ki, Ti = st[i]
            kj, Tj = st[j]
            Vi = Ti if ki == "skin" else transform(Ti, pi.V)
            if kj == "skin":
                tree_b = BVHTree.FromPolygons([tuple(v) for v in Tj], [tuple(int(c) for c in f) for f in pj.F])
                A = Vi
            else:
                M = np.linalg.inv(Tj)
                A = transform(M, Vi)
                tree_b = self.tree(j)
            ta = BVHTree.FromPolygons([tuple(v) for v in A], [tuple(int(c) for c in f) for f in pi.F])
            if ta.overlap(tree_b):
                return True
        if st is None:
            lo, hi = self.lo[j] - tol, self.hi[j] + tol
        else:
            lo, hi = (pj.V.min(axis=0) - tol, pj.V.max(axis=0) + tol) if st[j][0] == "rigid" else \
                (st[j][1].min(axis=0) - tol, st[j][1].max(axis=0) + tol)
        cand = A[np.all((A >= lo) & (A <= hi), axis=1)]
        if len(cand) > 600:
            cand = cand[:: len(cand) // 600]
        for v in cand:
            hit = tree_b.find_nearest(Vector(v), tol)
            if hit[0] is not None:
                return True
        return False

    def build_graph(self):
        n = len(self.parts)
        rest_cls = np.zeros(n, np.int64)
        pairs = self.candidate_pairs(self.lo, self.hi, np.arange(n), margin=self.tol)
        edges = []
        for i, j in pairs:
            if self.contact(i, j) or self.contact(j, i):
                edges.append((i, j))
        self.edges = edges
        # parts on one rigid bone never move apart: merge them first
        parent = list(range(n))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        self.cross = []
        for i, j in edges:
            bi, bj = self.bones_of[i], self.bones_of[j]
            if len(bi) == 1 and bi == bj:
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[ri] = rj
            else:
                self.cross.append((i, j))
        self.super = [find(i) for i in range(n)]
        del rest_cls
        self.rest_groups = self.count_groups(self.cross)

    def count_groups(self, edges):
        parent = {}

        def find(x):
            parent.setdefault(x, x)
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for s in set(self.super):
            parent[s] = s
        for i, j in edges:
            ri, rj = find(self.super[i]), find(self.super[j])
            if ri != rj:
                parent[ri] = rj
        return len({find(s) for s in parent}), find

    # -- poses
    def pose_list(self, only="", joint="", poses=""):
        """poses: comma list of single, global (all_min, all_max), random or random:N, or pose names."""
        kin = self.kin
        out = []
        toks = [x.strip() for x in poses.split(",") if x.strip()] if poses else []
        n_random = int(self.cfg.get("random_poses", 8))
        for t in toks:
            if t.startswith("random:"):
                n_random = int(t.split(":", 1)[1])
        kinds = {t.split(":")[0] for t in toks} & {"single", "global", "random"}
        names = {t for t in toks if t.split(":")[0] not in ("single", "global", "random")}
        want = (kinds, names) if toks else None
        onlys = [x for x in only.split(",") if x] if only else []
        movable = [i for i, b in enumerate(kin.bones) if b["joint"].get("type", "fixed") != "fixed" and b["parent"]]
        for i in movable:
            b = kin.bones[i]
            if b.get("zone") in self.mirror_zones:
                continue
            if joint and b["name"] != joint and not b["name"].endswith(":" + joint) and b.get("anchor") != joint:
                continue
            if onlys and not any(b["name"] == o or b.get("zone") == o or b["name"].startswith(o + ":") for o in onlys):
                continue
            j = b["joint"]
            t = j["type"]
            if t == "hinge":
                for lab, v in (("min", j["min"]), ("max", j["max"]), ("mid", (j["min"] + j["max"]) / 2)):
                    out.append((f"{b['name']} hinge {lab} ({v:+.0f}°)", {b["name"]: v}, "single", i))
            elif t == "ball":
                s, tw = j["swing"], j["twist"]
                for lab, v in (("swing +a", (s, 0, 0)), ("swing -a", (-s, 0, 0)), ("swing +b", (0, s, 0)),
                               ("swing -b", (0, -s, 0)), ("twist +", (0, 0, tw)), ("twist -", (0, 0, -tw))):
                    if lab.startswith("twist") and not tw:
                        continue
                    if lab.startswith("swing") and not s:
                        continue
                    out.append((f"{b['name']} ball {lab} ({max(abs(x) for x in v):.0f}°)", {b["name"]: v}, "single", i))
            elif t == "slide":
                for lab, v in (("min", j["min"]), ("max", j["max"])):
                    out.append((f"{b['name']} slide {lab} ({v:+.3f} m)", {b["name"]: v}, "single", i))
            elif t == "spin":
                for v in (90, 180, 270):
                    out.append((f"{b['name']} spin {v}°", {b["name"]: v}, "single", i))
        if not joint and not onlys:
            for lab, k in (("all_min", -1), ("all_max", 1)):
                pose = {}
                for i in movable:
                    j = kin.bones[i]["joint"]
                    t = j["type"]
                    if t in ("hinge", "slide"):
                        pose[kin.bones[i]["name"]] = 0.9 * (j["min"] if k < 0 else j["max"])
                    elif t == "ball":
                        pose[kin.bones[i]["name"]] = (0.9 * k * j["swing"], 0.0, 0.9 * k * j["twist"])
                out.append((lab, pose, "global", None))
            rng = random.Random(int(self.cfg.get("seed", 1)))
            for r in range(n_random):
                pose = {}
                for i in movable:
                    j = kin.bones[i]["joint"]
                    t = j["type"]
                    if t in ("hinge", "slide"):
                        pose[kin.bones[i]["name"]] = rng.uniform(j["min"], j["max"])
                    elif t == "ball":
                        phi = rng.uniform(0, 2 * math.pi)
                        mag = j["swing"] * math.sqrt(rng.random())
                        pose[kin.bones[i]["name"]] = (mag * math.cos(phi), mag * math.sin(phi),
                                                      rng.uniform(-j["twist"], j["twist"]))
                    elif t == "spin":
                        pose[kin.bones[i]["name"]] = rng.uniform(0, 360)
                out.append((f"random {r + 1}", pose, "random", None))
        if want:
            kinds, names = want
            out = [p for p in out if p[2] in kinds or p[0] in names or p[0].split(" ")[0] in names]
        return out

    # -- one pose
    def check_pose(self, name, pose, total_vol):
        cfg = self.cfg
        Wb = self.kin.world(pose)
        st = self.pose_state(Wb)
        cls, part_cls = self.classes(Wb)
        lo, hi = self.aabbs(st)
        fails, worst = [], {"pen": 0.0}
        new_total = 0.0
        for i, j in self.candidate_pairs(lo, hi, part_cls):
            centres = self.joint_centres(i, j, Wb)
            r = self.overlap(i, j, st, Wb, centres)
            if r is None or r[3] <= 0:
                continue
            s, t, vol_s, ov, ov_near = r
            b_tot, b_near = self.baseline(i, j)
            new_far = max(0.0, (ov - ov_near) - (b_tot - b_near))
            new_all = max(0.0, ov - b_tot)
            new_total += new_all
            pf = 100 * new_far / max(vol_s, 1e-12)
            pa = 100 * new_all / max(vol_s, 1e-12)
            worst["pen"] = max(worst["pen"], pf)
            if pf > cfg["penetration_pct"] or pa > cfg["joint_pct"]:
                lim = cfg["penetration_pct"] if pf > cfg["penetration_pct"] else cfg["joint_pct"]
                val = pf if pf > cfg["penetration_pct"] else pa
                fails.append({"kind": "penetration", "a": self.parts[t].name, "b": self.parts[s].name,
                              "pct": round(val, 1), "limit": lim, "near_joint": lim == cfg["joint_pct"],
                              "text": f"{self.parts[t].name} x {self.parts[s].name} +{val:.1f}% of the smaller part "
                                      f"(limit {lim:g}%{' at the joint' if lim == cfg['joint_pct'] else ''})"})
        tp = 100 * new_total / max(total_vol, 1e-12)
        if tp > cfg["total_pct"]:
            fails.append({"kind": "penetration_total", "pct": round(tp, 2), "limit": cfg["total_pct"],
                          "text": f"model total +{tp:.2f}% of all parts' volume (limit {cfg['total_pct']:g}%)"})
        # detached
        keep = []
        broken = []
        for (i, j) in self.cross:
            ci, cj = part_cls[i], part_cls[j]
            if ci >= 0 and ci == cj:
                keep.append((i, j))
            elif self.contact(i, j, st) or self.contact(j, i, st):
                keep.append((i, j))
            else:
                broken.append((i, j))
        groups, find = self.count_groups(keep)
        det = groups - self.rest_groups[0]
        if det > 0:
            lost = [f"{self.parts[i].name} / {self.parts[j].name}" for i, j in broken
                    if find(self.super[i]) != find(self.super[j])][:4]
            fails.append({"kind": "detached", "count": det,
                          "text": f"{det} part group(s) lose contact: " + "; ".join(lost)})
        # stretch
        smax, smin, bad = 1.0, 1.0, None
        lo_s, hi_s = cfg["stretch"]
        for k, p in enumerate(self.parts):
            if p.bind not in ("skin", "flex") or part_cls[k] >= 0:
                continue
            E = self._edges.get(k)
            if E is None:
                E = edges_of(p.F)
                L0 = np.linalg.norm(p.V[E[:, 0]] - p.V[E[:, 1]], axis=1)
                keep_e = L0 > 1e-6
                E, L0 = E[keep_e], L0[keep_e]
                self._edges[k] = E = (E, L0)
            E, L0 = E
            X = st[k][1]
            ratio = np.linalg.norm(X[E[:, 0]] - X[E[:, 1]], axis=1) / L0
            if len(ratio) == 0:
                continue
            smax, smin = max(smax, float(ratio.max())), min(smin, float(ratio.min()))
            share = 100.0 * np.mean((ratio >= lo_s) & (ratio <= hi_s))
            if share < cfg["stretch_share"] and (bad is None or share < bad[1]):
                bad = (p.name, share, float(ratio.min()), float(ratio.max()))
        if bad:
            fails.append({"kind": "stretch", "part": bad[0], "share": round(bad[1], 1),
                          "text": f"{bad[0]}: only {bad[1]:.1f}% of edges stay within {lo_s:g}..{hi_s:g} "
                                  f"(min {bad[2]:.2f}, max {bad[3]:.2f})"})
        return {"pose": name, "failed": bool(fails), "fails": fails, "stretch_max": round(smax, 3),
                "stretch_min": round(smin, 3), "detached": max(0, det), "penetration_max_pct": round(worst["pen"], 1),
                "total_pct": round(tp, 3)}


def run(spec, res, only="", joint="", poses="", rig_poses=False, log=None):
    t0 = time.time()
    cfg = P.check_settings(spec)
    ck = Checker(spec, res, cfg)
    ck.rest_W = ck.kin.world({})
    ck.rest_st = ck.pose_state(ck.rest_W)
    ck.build_graph()
    t_graph = time.time() - t0
    pl = ck.pose_list(only, joint, poses)
    # the model's solid volume: closed parts by their mesh volume (cheap and exact)
    total = 0.0
    for p in ck.parts:
        T = p.V[p.F]
        total += abs(float(np.einsum("ij,ij->i", T[:, 0], np.cross(T[:, 1], T[:, 2])).sum()) / 6.0)
    results = [ck.check_pose(n, pose, total) for (n, pose, kind, _) in pl]
    # the same poses in Blender (armature + modifiers) against this module's numpy kinematics
    match = None
    if getattr(res, "arm", None) is not None and pl:
        picks = [pl[0]] + [p for p in pl if p[2] != "single"][:2]
        match = blender_match(res, [p[1] for p in picks])
    failed = [r for r in results if r["failed"]]
    drift = (res.report or {}).get("rest_drift_mm", 0.0)
    drift_fail = drift > cfg["rest_drift_mm"]
    wh = (res.report or {}).get("weights", {})
    weight_fail = wh.get("sum_error", 0) > 0.001 or wh.get("max_influences", 0) > 4
    out = {"poses": len(results), "failed": len(failed) + int(drift_fail) + int(weight_fail),
           "failed_poses": len(failed), "detached_max": max([r["detached"] for r in results] or [0]),
           "stretch_max": max([r["stretch_max"] for r in results] or [1.0]),
           "stretch_min": min([r["stretch_min"] for r in results] or [1.0]),
           "penetration_max_pct": max([r["penetration_max_pct"] for r in results] or [0.0]),
           "rest_drift_mm": drift, "rest_drift_fail": drift_fail, "weights": wh, "weight_fail": weight_fail,
           "contact_edges": len(ck.edges), "rest_groups": ck.rest_groups[0], "tolerance_mm": round(ck.tol * 1000, 2),
           "cell_mm": round(ck.h0 * 1000, 2), "seconds": round(time.time() - t0, 1),
           "graph_seconds": round(t_graph, 1), "blender_match_mm": match, "results": results, "settings": cfg,
           "pose_values": [[n, {k: (list(v) if isinstance(v, tuple) else v) for k, v in pose.items()}]
                           for (n, pose, kind, _) in pl]}
    return out


def blender_match(res, poses):
    """Largest distance (mm) between Blender's evaluated vertices (armature, bone parents, aim
    constraints) and this module's kinematics, over the given poses."""
    import bpy
    from .armature import pose as set_pose
    from .geom import mesh_arrays
    ck = Checker.__new__(Checker)
    ck.kin, ck.parts = res.kin, [p for p in res.parts if len(p.V)]
    worst = 0.0
    try:
        for pose in poses:
            set_pose(res.arm, res.kin, pose)
            dg = bpy.context.evaluated_depsgraph_get()
            Wb = res.kin.world(pose)
            st = Checker.pose_state(ck, Wb)
            for (kind, T), p in zip(st, ck.parts):
                X = T if kind == "skin" else transform(T, p.V)
                Y = mesh_arrays(p.ob, dg)[0]
                if len(Y) == len(X):
                    worst = max(worst, float(np.abs(Y - X).max()))
    finally:
        set_pose(res.arm, res.kin, None)
    return round(worst * 1000, 4)


def text(rig_rep, pc):
    """The report lines (hm.py prints them)."""
    lines = []
    if rig_rep:
        b = rig_rep.get("binds", {})
        lines.append(f"rig: {rig_rep.get('bone_summary', '')} · {b.get('rigid', 0)} rigid · {b.get('skin', 0)} skin · "
                     f"{b.get('flex', 0)} flex · {b.get('aim', 0)} aim  ({rig_rep.get('mode')})")
    if not pc:
        return lines
    if pc.get("error"):
        lines.append("posecheck error: " + pc["error"])
        return lines
    lines.append(f"poses: {pc['poses']} checked, {pc['failed_poses']} failed  ({pc['seconds']}s)")
    for r in pc["results"]:
        for f in r["fails"][:3]:
            lines.append(f"  FAIL {r['pose']}: {f['text']}")
    if pc.get("rest_drift_fail"):
        lines.append(f"  FAIL rest drift {pc['rest_drift_mm']:.3f} mm (limit {pc['settings']['rest_drift_mm']} mm)")
    if pc.get("weight_fail"):
        lines.append(f"  FAIL weights: sum error {pc['weights'].get('sum_error')} / {pc['weights'].get('max_influences')} influences")
    lines.append(f"detached {pc['detached_max']} · stretch {pc['stretch_min']:.2f}..{pc['stretch_max']:.2f} · "
                 f"rest drift {pc['rest_drift_mm']:.3f} mm · worst new penetration {pc['penetration_max_pct']:.1f}%"
                 + (f" · Blender vs check {pc['blender_match_mm']:.3f} mm" if pc.get("blender_match_mm") is not None else ""))
    return lines
