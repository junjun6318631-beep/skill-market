"""Forward kinematics on the rig plan (numpy). A pose is {bone: value}:
    hinge  angle (degrees) about the joint axis through the bone head
    ball   (swing1, swing2, twist) degrees: swing about e1 / e2 (perpendicular to the bone),
           twist about the bone itself
    slide  metres along the axis
    spin   angle (degrees)
Each bone's delta is expressed in the rest (world) frame and applied about its rest head, so
world(b) = world(parent) @ delta(b). Blender's pose basis for the same pose is
rest^-1 @ delta @ rest (armature_basis())."""
import math

import numpy as np


def rot(axis, deg):
    a = np.asarray(axis, float)
    a = a / max(np.linalg.norm(a), 1e-12)
    t = math.radians(deg)
    c, s = math.cos(t), math.sin(t)
    x, y, z = a
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
                     [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def about(R, p):
    M = np.eye(4)
    M[:3, :3] = R
    p = np.asarray(p, float)
    M[:3, 3] = p - R @ p
    return M


def ball_axes(d):
    d = np.asarray(d, float)
    d = d / max(np.linalg.norm(d), 1e-12)
    up = np.array([0.0, 0.0, 1.0]) if abs(d[2]) < 0.95 else np.array([1.0, 0.0, 0.0])
    e1 = np.cross(d, up)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(d, e1)
    return e1, e2, d


class Kin:
    def __init__(self, plan):
        self.plan = plan
        self.bones = plan["bones"]
        self.index = {b["name"]: i for i, b in enumerate(self.bones)}
        self.parent = np.array([self.index.get(b["parent"], -1) if b["parent"] else -1 for b in self.bones])
        self.head = np.array([b["head"] for b in self.bones], float)
        self.tail = np.array([b["tail"] for b in self.bones], float)
        self.axes = [ball_axes(t - h) for h, t in zip(self.head, self.tail)]
        self.children = {i: [] for i in range(len(self.bones))}
        for i, p in enumerate(self.parent):
            if p >= 0:
                self.children[p].append(i)

    def delta(self, i, v):
        j = self.bones[i]["joint"]
        t = j.get("type", "fixed")
        h = self.head[i]
        if t in ("hinge", "spin"):
            return about(rot(j["axis"], float(v)), h)
        if t == "ball":
            s1, s2, tw = v
            e1, e2, d = self.axes[i]
            R = np.eye(3)
            sv = e1 * s1 + e2 * s2
            mag = float(np.linalg.norm(sv))
            if mag > 1e-12:
                R = rot(sv / mag, mag)
            if tw:
                R = R @ rot(d, tw)
            return about(R, h)
        if t == "slide":
            M = np.eye(4)
            M[:3, 3] = np.asarray(j["axis"], float) * float(v)
            return M
        return np.eye(4)

    def world(self, pose):
        """(B, 4, 4) bone transforms (rest world -> posed world) for pose {name: value}."""
        n = len(self.bones)
        W = np.empty((n, 4, 4))
        for i in range(n):              # parents come first in the plan
            D = self.delta(i, pose[self.bones[i]["name"]]) if self.bones[i]["name"] in pose else np.eye(4)
            W[i] = W[self.parent[i]] @ D if self.parent[i] >= 0 else D
        return W

    def subtree(self, i):
        out, st = [], [i]
        while st:
            k = st.pop()
            out.append(k)
            st += self.children[k]
        return out

    def path(self, a, b):
        """Bones whose joints lie between bone a and bone b (children below the common ancestor)."""
        def chain(x):
            c = []
            while x >= 0:
                c.append(x)
                x = self.parent[x]
            return c
        ca, cb = chain(a), chain(b)
        sb = set(cb)
        lca = next((x for x in ca if x in sb), -1)
        return [x for x in ca if x != lca and (lca < 0 or x in ca[:ca.index(lca)])] + \
               [x for x in cb if x != lca and (lca < 0 or x in cb[:cb.index(lca)])]


def armature_basis(rest, D):
    """Blender pose-bone matrix_basis for delta D (rest world) and the bone's rest matrix
    (armature space, armature at identity)."""
    rest = np.asarray(rest, float)
    return np.linalg.inv(rest) @ D @ rest
