"""ctx.kit: style-driven parts. The same call builds a different part in every style.

    f = ctx.face(chest, "-Y")
    ctx.kit.dress(f)                       # the style's whole surface treatment: plates, seams,
                                           # edges, inset detail, fasteners
    ctx.kit.panel(f.sub(-0.5, 0, 0, 0.5))  # one plate in the style's form
    ctx.kit.joint(elbow, axis=(1, 0, 0), r=0.04)
    ctx.kit.vent(f.sub(0.1, -0.4, 0.4, -0.1))
    ctx.kit.light(p, normal=(0, -1, 0), r=0.015)
    ctx.kit.pipe([a, b, c], r=0.01)
    ctx.kit.emblem(f.sub(-0.2, 0.2, 0.2, 0.45))
    ctx.kit.fastener(p, normal, size=0.006)
    ctx.kit.greeble(f.sub(...))

Forms and their parameters come from style.kit (hmlib/style_kits.py), which model.json may
override (`"style": {"kit": {"fastener": "dome"}}`). Every method returns the list of parts made
and takes mat= to override the style's material role. ctx.kit.info() describes the kit.
"""
import math

from mathutils import Vector

from . import detail as D
from .ctx import Frame, frame_from_dir


def _short(f):
    return max(1e-4, min(f.w, f.h))


def _round_rect(w, h, r, k=3):
    """Rounded rectangle outline (k points per corner)."""
    r = max(0.0, min(r, w / 2 * 0.999, h / 2 * 0.999))
    if r <= 1e-6:
        return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    pts = []
    for cx, cy, a0 in ((w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0),
                       (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180)):
        for i in range(k + 1):
            a = math.radians(a0 + 90 * i / k)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _cut_rect(w, h, c):
    c = max(0.0, min(c, w / 2 * 0.99, h / 2 * 0.99))
    if c <= 1e-6:
        return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    return [(-w / 2 + c, -h / 2), (w / 2 - c, -h / 2), (w / 2, -h / 2 + c), (w / 2, h / 2 - c),
            (w / 2 - c, h / 2), (-w / 2 + c, h / 2), (-w / 2, h / 2 - c), (-w / 2, -h / 2 + c)]


class Kit:
    def __init__(self, ctx):
        self.ctx = ctx
        self.k = ctx.style.get("kit") or {}
        self.p = self.k.get("panel", {})
        self.m = self.k.get("mats", {})

    # ------------------------------------------------------------------ helpers
    def mat(self, role, override=None):
        m = override or self.m.get(role, role)
        return m if m in self.ctx.mats else ("primary" if "primary" in self.ctx.mats else next(iter(self.ctx.mats)))

    def info(self):
        """One line per part kind: what this style builds."""
        p = self.p
        return (f"panel {p.get('form')} (corner {p.get('corner')}, split {tuple(p.get('split', (1, 1)))}, "
                f"edge {p.get('edge')}, inset {p.get('inset')}); fastener {self.k.get('fastener')}; "
                f"joint {self.k.get('joint')}; vent {self.k.get('vent')}; light {self.k.get('light')}; "
                f"pipe {self.k.get('pipe')}; emblem {self.k.get('emblem')}; greeble {self.k.get('greeble')}")

    # ------------------------------------------------------------------ panel
    def panel(self, f, mat=None, form=None, thick=None, name="panel"):
        """One plate covering frame f, in the style's form (no seams, edges or insets: see dress)."""
        c = self.ctx
        form = form or self.p.get("form", "chamfer")
        mt = self.mat("panel", mat)
        s = _short(f)
        t = thick if thick is not None else max(0.002, s * float(self.p.get("thick", 0.06)))
        corner = float(self.p.get("corner", 0.18)) * s
        at = f.at(0, 0, t / 2)
        if form == "chamfer":
            return [c.prism(at, _cut_rect(f.w, f.h, corner), t, mat=mt, orient=f, name=name)]
        if form == "round":
            return [c.prism(at, _round_rect(f.w, f.h, corner), t, mat=mt, orient=f, name=name)]
        if form == "pillow":
            # soft edge all round: a rounded plate with a thick rounded bevel
            out = c.prism(at, _round_rect(f.w, f.h, corner), t, mat=mt, orient=f, name=name,
                          bevel=min(t * 0.45, corner * 0.8))
            return [out]
        if form == "lump":
            ob = c.prism(at, _round_rect(f.w, f.h, corner), t, mat=mt, orient=f, name=name, smooth=3,
                         bevel=min(t * 0.4, corner * 0.6))
            try:
                c.displace(ob, s * 0.012, s * 0.25, kind="noise", detail=2)
            except Exception:
                pass
            return [ob]
        if form == "slab":
            layers = max(1, int(self.p.get("layers", 1)))
            out, base = [], f
            for k in range(layers):
                sh = 0.86 ** k
                sub = base.sub(-0.5 * sh, -0.5 * sh, 0.5 * sh, 0.5 * sh).offset(t * k)
                out.append(c.box(sub.at(0, 0, t / 2), (sub.w, sub.h, t), mat=mt if k == 0 else self.mat("panel2"),
                                 orient=f, taper=(0.9, 0.9), name=name))
            return out
        if form == "stepped":
            layers = max(1, int(self.p.get("layers", 3)))
            out = []
            for k in range(layers):
                sh = 1.0 - 0.16 * k
                sub = f.sub(-0.5 * sh, -0.5, 0.5 * sh, -0.5 + sh).offset(t * k)
                out.append(c.box(sub.at(0, 0, t / 2), (sub.w, sub.h, t), mat=mt, orient=f, bevel=0, name=name))
            return out
        if form == "facet":
            cut = max(corner, s * 0.2)
            return [c.prism(at, _cut_rect(f.w, f.h, cut), t, mat=mt, orient=f, bevel=0, name=name)]
        if form == "sheet":
            return [c.prism(at, _round_rect(f.w, f.h, corner), t, mat=mt, orient=f, bevel=0, name=name)]
        return [c.box(at, (f.w, f.h, t), mat=mt, orient=f, bevel=0, name=name)]

    def thick(self, f):
        return max(0.002, _short(f) * float(self.p.get("thick", 0.06)))

    # ------------------------------------------------------------------ dress (whole surface)
    def dress(self, f, mat=None, inset=None, edge=None, split=None, fasteners=True):
        """The style's full treatment of a surface: plates split along the style's seam grid, the
        edge treatment, one inset detail and fasteners. Use it on every large face so a big part
        is never bare and every zone shares one vocabulary."""
        out = []
        cols, rows = split or tuple(self.p.get("split", (1, 1)))
        gap = max(0.002, _short(f) * 0.02) if cols * rows > 1 else 0.0
        cw = (f.w - gap * (cols - 1)) / cols
        rh = (f.h - gap * (rows - 1)) / rows
        cells = []
        for i in range(cols):
            for j in range(rows):
                du = -f.w / 2 + cw / 2 + i * (cw + gap)
                dv = -f.h / 2 + rh / 2 + j * (rh + gap)
                cell = Frame(f.at_abs(du, dv), f.u, f.v, f.n, cw, rh)
                cells.append(cell)
                out += self.panel(cell, mat=mat if (i + j) % 2 == 0 or mat else None)
        t = self.thick(cells[0])
        form = self.p.get("form", "chamfer")
        layers = max(1, int(self.p.get("layers", 1))) if form in ("slab", "stepped") else 1
        if form == "slab":       # tapered, stacked plates: the top face is smaller and higher
            sh = 0.9 * 0.86 ** (layers - 1)
            top = [cl.sub(-sh / 2, -sh / 2, sh / 2, sh / 2).offset(t * layers) for cl in cells]
        elif form == "stepped":
            top = [cl.sub(-0.5 * (1 - 0.16 * (layers - 1)), -0.5, 0.5 * (1 - 0.16 * (layers - 1)),
                          -0.5 + (1 - 0.16 * (layers - 1))).offset(t * layers) for cl in cells]
        else:
            top = [cl.offset(t) for cl in cells]
        e = edge or self.p.get("edge", "none")
        for cl, base in zip(top, cells):
            # fasteners sit on the plate; trims and seams wrap its foot on the surface below
            out += self.edge(cl if e in ("bolts", "rivets") else base, e)
        ins = inset or self.p.get("inset", "none")
        if ins != "none":
            big = max(top, key=lambda x: x.w * x.h)
            out += self.inset(big.sub(-0.32, -0.32, 0.32, 0.32), ins)
        if fasteners and self.k.get("fastener", "none") != "none" and e not in ("bolts", "rivets"):
            for cl in top:
                for fu, fv in ((-0.42, -0.42), (0.42, -0.42), (0.42, 0.42), (-0.42, 0.42)):
                    out += self.fastener(cl.at(fu, fv), cl.n, size=_short(cl) * 0.035)
        return out

    def edge(self, f, kind):
        c, out = self.ctx, []
        s = _short(f)
        if kind in ("bolts", "rivets"):
            n_u = max(2, int(f.w / max(s * 0.18, 1e-4)))
            n_v = max(2, int(f.h / max(s * 0.18, 1e-4)))
            for i in range(n_u):
                for j in range(n_v):
                    if 0 < i < n_u - 1 and 0 < j < n_v - 1:
                        continue
                    fu = -0.44 + 0.88 * i / (n_u - 1)
                    fv = -0.44 + 0.88 * j / (n_v - 1)
                    out += self.fastener(f.at(fu, fv), f.n, size=s * 0.03,
                                         kind=("dome" if kind == "rivets" and self.k.get("fastener") in ("hex", "none", "flush") else None))
        elif kind == "rolled":
            r = max(0.001, s * 0.025)
            for a, b in ((f.at(-0.5, -0.5), f.at(0.5, -0.5)), (f.at(0.5, -0.5), f.at(0.5, 0.5)),
                         (f.at(0.5, 0.5), f.at(-0.5, 0.5)), (f.at(-0.5, 0.5), f.at(-0.5, -0.5))):
                out.append(c.between(a, b, r, mat=self.mat("panel"), verts=8, bevel=0, name="rolled_edge"))
        elif kind in ("glow", "chrome", "wire", "weld"):
            mt = {"glow": "light", "chrome": "trim", "wire": "trim", "weld": "frame"}[kind]
            w = max(0.0015, s * (0.03 if kind != "weld" else 0.04))
            h = max(self.thick(f) * 0.7, w * 0.6)
            # a band hugging the plate's foot: half under the plate edge, half outside
            W, H = f.w + w, f.h + w
            sides = ((0, -0.5, W, w), (0, 0.5, W, w), (-0.5, 0, w, H), (0.5, 0, w, H))
            if kind == "glow":
                sides = sides[:1] + sides[2:3]       # an L of light, not a full frame
            for fu, fv, sw, sh in sides:
                out.append(c.box(f.at_abs(fu * f.w, fv * f.h, h / 2), (sw, sh, h), mat=self.mat(mt), orient=f,
                                 bevel=0, name=f"{kind}_edge"))
        return out

    def inset(self, f, kind):
        c, out = self.ctx, []
        s = _short(f)
        if kind == "greeble":
            out += D.greebles(c, f, n=max(3, int(4 + 10 * float(self.k.get("greeble", 0.5)))),
                              mats=(self.mat("greeble"), self.mat("fastener")))
        elif kind == "vent":
            out += self.vent(f)
        elif kind == "hatch":
            out += D.hatch(c, f, mat=self.mat("panel2"), frame_mat=self.mat("frame"))
        elif kind in ("decal", "grime"):
            # flat printed block / stencil bars, or darker grime streaks under the edge
            mt = self.mat("emblem") if kind == "decal" else self.mat("frame")
            n = 3 if kind == "decal" else 4
            for k in range(n):
                w = f.w * (0.9 if kind == "decal" else 0.08)
                h = f.h * (0.12 if kind == "decal" else 0.5) * (1 - 0.15 * k)
                fu = 0 if kind == "decal" else -0.4 + 0.27 * k
                fv = 0.3 - 0.3 * k if kind == "decal" else -0.2
                out.append(c.box(f.at(fu, fv, 0.0004), (w, h, 0.0008), mat=mt, orient=f, bevel=0,
                                 name="decal" if kind == "decal" else "grime"))
        elif kind == "flute":
            n = max(3, int(f.w / max(s * 0.12, 1e-4)))
            for k in range(n):
                fu = -0.45 + 0.9 * k / (n - 1)
                out.append(c.box(f.at(fu, 0, s * 0.02), (f.w * 0.035, f.h, s * 0.04), mat=self.mat("trim"),
                                 orient=f, name="flute"))
        elif kind == "zimmerit":
            n = max(4, int(f.h / max(s * 0.07, 1e-4)))
            for k in range(n):
                fv = -0.46 + 0.92 * k / (n - 1)
                out.append(c.box(f.at(0, fv, s * 0.006), (f.w * 0.96, f.h * 0.025, s * 0.012),
                                 mat=self.mat("panel"), orient=f, bevel=0, name="zimmerit"))
        return out

    # ------------------------------------------------------------------ small parts
    def fastener(self, p, normal, size=None, kind=None, mat=None):
        c = self.ctx
        kind = kind or self.k.get("fastener", "hex")
        r = size or 0.005
        fr = frame_from_dir(normal, p)
        n = tuple(fr.n)
        mt = self.mat("fastener", mat)
        if kind == "none":
            return []
        if kind == "hex":
            return [c.cyl(fr.at(0, 0, r * 0.35), r, r * 0.7, mat=mt, verts=6, dir=n, bevel=0, name="bolt")]
        if kind in ("dome", "brass", "stud"):
            return [c.sphere(tuple(fr.center), r * (1.2 if kind == "brass" else 1.0), mat=mt, verts=10, hemi=True,
                             dir=n, name="rivet")]
        if kind == "flush":
            return [c.cyl(fr.at(0, 0, r * 0.08), r * 0.9, r * 0.16, mat=self.mat("frame"), verts=10, dir=n,
                          bevel=0, name="screw")]
        if kind == "tab":
            return [c.box(fr.at(0, 0, r * 0.15), (r * 2.4, r * 1.0, r * 0.3), mat=mt, orient=fr, bevel=0, name="tab")]
        return []

    def joint(self, center, axis=(1, 0, 0), r=0.03, length=None, mat=None):
        """A pivot along `axis` of radius r: what it looks like is the style's choice."""
        c = self.ctx
        kind = self.k.get("joint", "frame")
        L = length or r * 1.6
        ax = Vector(axis).normalized()
        cv = Vector(center)
        mt = self.mat("joint", mat)
        out = []
        if kind == "frame":
            out.append(c.cyl(tuple(cv), r * 0.75, L, mat=self.mat("frame"), dir=tuple(ax), name="joint_core"))
            for sgn in (-1, 1):
                out.append(c.cyl(tuple(cv + ax * sgn * L * 0.42), r, L * 0.16, mat=mt, dir=tuple(ax), name="joint_cap"))
                out.append(c.cyl(tuple(cv + ax * sgn * L * 0.55), r * 0.35, L * 0.1, mat=self.mat("fastener"),
                                 verts=6, dir=tuple(ax), bevel=0, name="joint_bolt"))
        elif kind == "ball":
            out.append(c.sphere(tuple(cv), r, mat=mt, name="ball_joint"))
            out.append(c.torus(tuple(cv), r * 0.95, r * 0.14, mat=self.mat("frame"), dir=tuple(ax), name="joint_collar"))
        elif kind == "hinge":
            out += D.hinge(c, tuple(cv), tuple(ax), r * 0.7, L * 1.3, knuckles=3, mat=mt, pin_mat=self.mat("frame"))
        elif kind == "soft":
            out.append(c.sphere(tuple(cv), r, mat=self.mat("panel", mat), name="soft_joint"))
        elif kind == "pin":
            out.append(c.cyl(tuple(cv), r * 0.45, L, mat=mt, dir=tuple(ax), name="pin"))
            for sgn in (-1, 1):
                out.append(c.cyl(tuple(cv + ax * sgn * L * 0.52), r * 0.6, L * 0.06, mat=mt, dir=tuple(ax),
                                 name="pin_cap"))
        elif kind == "gear":
            out.append(c.cyl(tuple(cv), r, L * 0.35, mat=mt, dir=tuple(ax), name="gear"))
            fr = frame_from_dir(tuple(ax), tuple(cv))
            n = 12
            for k in range(n):
                a = 2 * math.pi * k / n
                d = fr.u * math.cos(a) + fr.v * math.sin(a)
                out.append(c.box(tuple(cv + d * r * 1.06), (r * 0.22, L * 0.3, r * 0.2), mat=mt,
                                 orient=Frame(cv + d * r, d.cross(fr.n), fr.n, d), bevel=0, name="gear_tooth"))
            out.append(c.cyl(tuple(cv + ax * L * 0.2), r * 0.3, L * 0.12, mat=self.mat("fastener"), verts=6,
                             dir=tuple(ax), bevel=0, name="joint_bolt"))
        elif kind == "bellows":
            n = 5
            out.append(c.cyl(tuple(cv), r * 0.7, L, mat=mt, dir=tuple(ax), name="bellows_core"))
            for k in range(n):
                out.append(c.torus(tuple(cv + ax * (-L / 2 + L * (k + 0.5) / n)), r * 0.78, r * 0.12, mat=mt,
                                   dir=tuple(ax), name="bellows_ring"))
        elif kind == "peg":
            out.append(c.cyl(tuple(cv), r * 0.8, L, mat=self.mat("panel", mat), dir=tuple(ax), name="peg"))
        elif kind == "tab":
            fr = frame_from_dir(tuple(ax), tuple(cv))
            out.append(c.cyl(tuple(cv), r * 0.5, L * 0.5, mat=mt, dir=tuple(ax), bevel=0, name="rivet_pivot"))
            out.append(c.box(fr.at_abs(r * 0.9, 0, 0), (r * 1.2, r * 0.7, L * 0.12), mat=mt, orient=fr, bevel=0, name="tab"))
        else:  # cube
            out.append(c.box(tuple(cv), (r * 1.6, r * 1.6, r * 1.6), mat=self.mat("frame"), bevel=0, name="joint_block"))
        return out

    def vent(self, f, mat=None):
        c = self.ctx
        kind = self.k.get("vent", "slats")
        s = _short(f)
        mt = self.mat("vent", mat)
        if kind == "none":
            return []
        if kind == "slats":
            return D.vent(c, f, slats=max(3, int(f.h / max(s * 0.18, 1e-4))), mat=self.mat("frame"), slat_mat=mt)
        if kind == "honeycomb":
            return D.honeycomb(c, f, cols=5, rows=3, mat=mt)
        if kind == "bold":
            out = [c.box(f.at(0, 0, s * 0.01), (f.w, f.h, s * 0.02), mat=self.mat("frame"), orient=f, name="vent_back")]
            for k in range(3):
                out.append(c.box(f.at(0, -0.3 + 0.3 * k, s * 0.05), (f.w * 0.85, f.h * 0.14, s * 0.06), mat=mt,
                                 orient=f, name="slat"))
            return out
        if kind == "dots":
            n_u = max(3, int(f.w / max(s * 0.12, 1e-4)))
            n_v = max(3, int(f.h / max(s * 0.12, 1e-4)))
            r = s * 0.025
            out = []
            for i in range(n_u):
                for j in range(n_v):
                    out.append(c.cyl(f.at(-0.42 + 0.84 * i / (n_u - 1), -0.42 + 0.84 * j / (n_v - 1), r * 0.1),
                                     r, r * 0.2, mat=mt, verts=10, orient=f, bevel=0, name="grille_hole"))
            return out
        if kind == "speedlines":
            out = []
            for k in range(4):
                out.append(c.box(f.at(0.05 * k, -0.35 + 0.23 * k, s * 0.015), (f.w * (0.9 - 0.12 * k), f.h * 0.06,
                                 s * 0.03), mat=self.mat("trim"), orient=f, name="speed_line"))
            return out
        if kind == "porthole":
            p = f.at(0, 0, 0)
            r = s * 0.42
            out = [c.torus(p, r, r * 0.12, mat=self.mat("trim"), dir=tuple(f.n), name="porthole_rim")]
            for k in range(4):
                a = math.pi * k / 4
                d = f.u * math.cos(a) + f.v * math.sin(a)
                out.append(c.box(f.at(0, 0, r * 0.05), (r * 1.9, r * 0.08, r * 0.08), mat=mt,
                                 orient=Frame(Vector(p), d, f.n.cross(d), f.n), bevel=0, name="grille_bar"))
            return out
        if kind == "glow":
            out = D.vent(c, f, slats=4, mat=self.mat("frame"), slat_mat=mt)
            out.append(c.box(f.at(0, 0, s * 0.004), (f.w * 0.8, f.h * 0.8, s * 0.004), mat=self.mat("light"),
                             orient=f, bevel=0, name="vent_glow"))
            return out
        if kind == "printed":
            out = []
            for k in range(4):
                out.append(c.box(f.at(0, -0.36 + 0.24 * k, 0.0004), (f.w * 0.8, f.h * 0.08, 0.0008),
                                 mat=self.mat("frame"), orient=f, bevel=0, name="printed_slot"))
            return out
        return []

    def light(self, p, normal=(0, -1, 0), r=0.01, mat=None):
        c = self.ctx
        kind = self.k.get("light", "lens")
        fr = frame_from_dir(normal, p)
        n = tuple(fr.n)
        ml = self.mat("light", mat)
        if kind == "lens":
            return D.lens(c, tuple(fr.center), n, r, mat=self.mat("lens"), ring=self.mat("fastener")) + \
                [c.cyl(fr.at(0, 0, -r * 0.05), r * 0.8, r * 0.1, mat=ml, dir=n, bevel=0, name="lamp")]
        if kind == "flat":
            return [c.cyl(fr.at(0, 0, r * 0.1), r, r * 0.2, mat=ml, dir=n, bevel=0, name="lamp"),
                    c.tube(fr.at(0, 0, r * 0.12), r * 1.2, r, r * 0.24, mat=self.mat("frame"), dir=n, bevel=0,
                           name="lamp_rim")]
        if kind == "bulb":
            return [c.sphere(tuple(fr.center), r, mat=ml, hemi=True, dir=n, name="lamp")]
        if kind == "neon":
            a, b = fr.at_abs(-r * 3, 0, r * 0.4), fr.at_abs(r * 3, 0, r * 0.4)
            return [c.between(a, b, r * 0.25, mat=ml, verts=8, bevel=0, name="neon")]
        if kind == "dot":
            return [c.sphere(tuple(fr.center), r * 0.6, mat=ml, verts=10, hemi=True, dir=n, name="lamp")]
        if kind == "cube":
            return [c.box(fr.at(0, 0, r * 0.5), (r * 1.6, r * 1.6, r), mat=ml, orient=fr, bevel=0, name="lamp")]
        if kind == "porthole":
            return [c.cyl(fr.at(0, 0, r * 0.05), r, r * 0.1, mat=self.mat("lens"), dir=n, bevel=0, name="lamp_glass"),
                    c.torus(fr.at(0, 0, r * 0.1), r * 1.05, r * 0.18, mat=self.mat("trim"), dir=n, name="porthole_rim")]
        if kind == "printed":
            return [c.cyl(fr.at(0, 0, 0.0004), r, 0.0008, mat=ml, dir=n, bevel=0, name="printed_lamp")]
        return []

    def pipe(self, points, r=0.008, mat=None):
        c = self.ctx
        kind = self.k.get("pipe", "plain")
        mt = self.mat("pipe", mat)
        if kind == "none":
            return []
        if kind in ("plain", "chrome"):
            return D.pipe(c, points, r, mat=mt, joints=kind == "plain")
        if kind == "flanged":
            out = D.pipe(c, points, r, mat=mt, joints=False)
            for a, b in zip(points, points[1:]):
                a, b = Vector(a), Vector(b)
                d = (b - a).normalized()
                for p in (a + d * r * 1.5, b - d * r * 1.5):
                    out.append(c.cyl(tuple(p), r * 1.6, r * 0.5, mat=mt, dir=tuple(d), name="flange"))
            return out
        if kind in ("cable", "bundle"):
            return D.cable_bundle(c, points, n=2 if kind == "cable" else 4, r=r * (0.7 if kind == "bundle" else 1.0),
                                  mat=mt)
        if kind == "bellows":
            out = []
            for a, b in zip(points, points[1:]):
                out += self.joint(tuple((Vector(a) + Vector(b)) / 2), tuple(Vector(b) - Vector(a)), r,
                                  length=(Vector(b) - Vector(a)).length)
            return out
        return D.pipe(c, points, r, mat=mt)

    def emblem(self, f, mat=None):
        c = self.ctx
        kind = self.k.get("emblem", "stencil")
        s = _short(f)
        me = self.mat("emblem", mat)
        t = max(0.001, s * 0.05)
        if kind == "none":
            return []
        if kind == "v_crest":
            w, h = f.w / 2, f.h / 2
            prof = [(-w, h), (-w * 0.55, h), (0, -h * 0.2), (w * 0.55, h), (w, h), (0, -h)]
            return [c.prism(f.at(0, 0, t / 2), prof, t, mat=me, orient=f, name="crest")]
        if kind == "star":
            pts = []
            for k in range(10):
                a = math.pi / 2 + math.pi * k / 5
                rr = s / 2 if k % 2 == 0 else s / 5
                pts.append((rr * math.cos(a), rr * math.sin(a)))
            return [c.prism(f.at(0, 0, t / 2), pts, t, mat=me, orient=f, name="star")]
        if kind == "sunburst":
            out = [c.cyl(f.at(0, -0.45, t / 2), s * 0.12, t, mat=me, orient=f, name="sun")]
            for k in range(7):
                a = math.radians(20 + 140 * k / 6)
                d = f.u * math.cos(a) + f.v * math.sin(a)
                base = Vector(f.at(0, -0.45, t / 2))
                out.append(c.box(tuple(base + d * s * 0.42), (s * 0.55, s * 0.05, t), mat=me,
                                 orient=Frame(base, d, f.n.cross(d), f.n), name="sun_ray"))
            return out
        if kind == "gear":
            fr = Frame(Vector(f.at(0, 0, t)), f.u, f.v, f.n)
            return self._gear_badge(fr, s / 2, t, me)
        if kind == "badge":
            return [c.prism(f.at(0, 0, t / 2), _round_rect(f.w, f.h, s * 0.4), t, mat=self.mat("trim"), orient=f,
                            name="badge"),
                    c.cyl(f.at(0, 0, t * 1.2), s * 0.28, t * 0.6, mat=me, orient=f, name="badge_mark")]
        if kind == "sign":
            out = [c.box(f.at(0, 0, t / 2), (f.w, f.h, t), mat=self.mat("frame"), orient=f, name="sign")]
            for k in range(3):
                out.append(c.box(f.at(0, 0.28 - 0.28 * k, t * 1.05), (f.w * (0.8 - 0.15 * k), f.h * 0.1, t * 0.2),
                                 mat=self.mat("light"), orient=f, bevel=0, name="sign_glyph"))
            return out
        if kind == "logo":
            return [c.box(f.at(0, 0, 0.0004), (f.w * 0.5, f.h * 0.12, 0.0008), mat=me, orient=f, bevel=0, name="logo")]
        if kind == "printed":
            return [c.cyl(f.at(0, 0, 0.0004), s * 0.4, 0.0008, mat=me, orient=f, bevel=0, name="print"),
                    c.cyl(f.at(0, 0, 0.0009), s * 0.25, 0.0008, mat=self.mat("panel2"), orient=f, bevel=0, name="print")]
        # stencil: block number / unit marking
        out = []
        for k in range(3):
            out.append(c.box(f.at(-0.3 + 0.3 * k, 0, 0.0004), (f.w * 0.2, f.h * 0.6, 0.0008), mat=me, orient=f,
                             bevel=0, name="stencil"))
        return out

    def _gear_badge(self, fr, R, t, mat):
        c = self.ctx
        out = [c.tube(tuple(fr.center), R * 0.82, R * 0.35, t, mat=mat, dir=tuple(fr.n), name="gear")]
        for k in range(10):
            a = 2 * math.pi * k / 10
            d = fr.u * math.cos(a) + fr.v * math.sin(a)
            out.append(c.box(tuple(fr.center + d * R * 0.9), (R * 0.2, R * 0.18, t), mat=mat,
                             orient=Frame(fr.center, d.cross(fr.n), d, fr.n), bevel=0, name="gear_tooth"))
        return out

    def greeble(self, f, n=None):
        dens = float(self.k.get("greeble", 0.5))
        if dens <= 0:
            return []
        n = n or max(2, int(3 + 14 * dens))
        return D.greebles(self.ctx, f, n=n, mats=(self.mat("greeble"), self.mat("fastener")))


def install(cls):
    cls.kit = property(lambda self: self.__dict__.setdefault("_kit", Kit(self)))
