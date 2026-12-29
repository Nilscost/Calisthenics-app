"""Anatomical figure driven by our clip joints (numpy only: used by render.py in Blender and by previews without it).

The mesh comes from the MakeHuman base mesh and rig weights (CC0, see body/README.md). Every clip keeps its authored joints;
this module only wraps skin around them: one affine map per bone, linear blending, then a delta-mush pass that keeps
elbows, knees, hips and shoulders from collapsing.
"""
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def unit(v, fallback=None):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    if n < 1e-9:
        return np.asarray(fallback if fallback is not None else (0, 0, 1), float)
    return v / n


def perp(v, axis):
    return v - axis * np.dot(v, axis)


def frame(axis, ref):
    """Columns: axis, side = ref made perpendicular, third."""
    a = unit(axis)
    r = perp(np.asarray(ref, float), a)
    if np.linalg.norm(r) < 1e-6:
        r = perp(np.array([1., 0, 0]) if abs(a[0]) < .8 else np.array([0, 1., 0]), a)
    r = unit(r)
    return np.stack([a, r, np.cross(a, r)], 1)


def rotation(axis, angle):
    x, y, z = unit(axis)
    c, s = math.cos(angle), math.sin(angle)
    C = 1 - c
    return np.array([[c + x*x*C, x*y*C - z*s, x*z*C + y*s], [y*x*C + z*s, c + y*y*C, y*z*C - x*s], [z*x*C - y*s, z*y*C + x*s, c + z*z*C]])


def swing(a, b):
    """Smallest rotation taking direction a to direction b."""
    a, b = unit(a), unit(b)
    ax = np.cross(a, b)
    s, c = np.linalg.norm(ax), float(np.dot(a, b))
    if s < 1e-8:
        if c > 0:
            return np.eye(3)
        ax = np.cross(a, [1, 0, 0] if abs(a[0]) < .8 else [0, 1, 0])
        return rotation(ax, math.pi)
    return rotation(ax, math.atan2(s, c))


def twist_angle(axis, a, b):
    """Signed angle about axis from a to b."""
    axis = unit(axis)
    a, b = perp(a, axis), perp(b, axis)
    return math.atan2(np.dot(np.cross(a, b), axis), np.dot(a, b))


def share(angle, part):
    """Part of a twist for a bone in the middle of a limb; fades out towards half a turn, where left and right meet."""
    return part * angle * (1 - smoothstep(abs(angle), 2.0, math.pi))


def _flex(u, R1):
    """How far a thigh is bent forward in the hip. Folded past 180 degrees it keeps counting up instead of jumping to -180."""
    a = math.atan2(float(u @ R1[:, 0]), float(-u @ R1[:, 2]))
    return a + 2 * math.pi if a < -math.pi / 2 else a


def smoothstep(x, a, b):
    t = min(1., max(0., (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def carry(R, rest_dir, now, ref_rest, sign, outward=0.):
    """Trunk frame carried to a raised limb without choosing a twist: the shortest swing near the rest position, a hinge
    about the trunk's left-right axis once the limb is raised (the shortest swing is undefined when it points the other way)."""
    direct = swing(R @ rest_dir, now)
    w = 1 - smoothstep(float(np.dot(R @ rest_dir, now)), -.65, .1)
    ref = direct @ R @ ref_rest
    if w > 0:
        hinge = sign * np.cross(now, R[:, 1]) + outward * perp(R[:, 1], now)   # raised elbows point forward and out
        ref = (1 - w) * unit(ref) + w * hinge
    return frame(now, ref) @ frame(rest_dir, ref_rest).T


HAND = .84                                                      # the scanned hands are large for our arm length
PALM = .017                                                     # wrist joint line to palm skin, scaled hand


class HumanBody:
    def __init__(self, path=None):
        d = np.load(path or os.path.join(HERE, 'body', 'human.npz'))
        self.rest = d['verts'].astype(float)
        self.faces = d['faces']
        self.wi, self.ww = d['wi'].astype(int), d['ww'].astype(float)
        self.bones = [str(b) for b in d['bones']]
        self.J = {str(k): v.astype(float) for k, v in zip(d['joint_names'], d['joints'])}
        self.nb, self.cnt = d['nb'], d['cnt'].astype(float)[:, None]
        self.pad = (self.nb.shape[1] - self.cnt)
        J = self.J
        self.hips = (J['l-upper-leg'] + J['r-upper-leg']) / 2
        self.shoulders = (J['l-shoulder'] + J['r-shoulder']) / 2
        self.trace, self.given, self.grips = {}, {}, None
        self._rest_mush()

    def region(self, *bones):
        """Per vertex: does it belong mainly to one of these bones?"""
        ids = [self.bones.index(b) for b in bones]
        return np.isin(self.wi[np.arange(len(self.wi)), np.argmax(self.ww, 1)], ids)

    def palm_faces(self):
        """Faces of both palms and finger pads, for the coloured palm of the grip close-ups."""
        q = self.rest[self.faces]
        fn = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1])
        fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12
        found = set()
        for side in 'lr':
            J, p = self.J, side + '-'
            u = unit(J[p + 'finger-3-1'] - J[p + 'hand'])
            s = unit(perp(J[p + 'finger-2-1'] - J[p + 'finger-5-1'], u))
            n = np.cross(u, s) if side == 'l' else np.cross(s, u)
            hand = self.region('hand_' + side, *[f'f{i}{k}_{side}' for i in range(2, 6) for k in (1, 2, 3)])
            ok = hand[self.faces].all(1) & (fn @ n > .55) & ((q.mean(1) - J[p + 'hand']) @ u > .012)
            found.update(frozenset(f) for f in self.faces[ok].tolist())
        return found

    # ---- delta mush
    def _around(self, P):
        """Sum over each vertex's neighbours. Sparse product where scipy exists (much faster), else column by column."""
        if not hasattr(self, '_ring'):
            try:
                from scipy.sparse import csr_matrix
                n, k = self.nb.shape
                self._ring = csr_matrix((np.ones(n * k), (np.repeat(np.arange(n), k), self.nb.ravel())), shape=(n, n))
            except ImportError:
                self._ring = None
        if self._ring is not None:
            return self._ring @ P
        out = P[self.nb[:, 0]]
        for j in range(1, self.nb.shape[1]):
            out += P[self.nb[:, j]]
        return out

    def _smooth(self, P, times=8):
        for _ in range(times):
            mean = (self._around(P) - self.pad * P) / self.cnt
            P = P + .55 * (mean - P)
        return P

    @staticmethod
    def _turns(M):
        """Pure rotations of blended bone matrices (per vertex). Follows the bones, so a folded elbow cannot make it flip."""
        a = M[:, :, 0] / (np.linalg.norm(M[:, :, 0], axis=1, keepdims=True) + 1e-9)
        b = M[:, :, 1] - a * (M[:, :, 1] * a).sum(1, keepdims=True)
        b /= np.linalg.norm(b, axis=1, keepdims=True) + 1e-9
        return np.stack([a, b, np.cross(a, b)], 2)

    def _rest_mush(self):
        self.delta = self.rest - self._smooth(self.rest)
        # hands, feet and head keep plain skinning: they are small, detailed and nearly rigid
        keep = np.zeros(len(self.bones))
        for i, b in enumerate(self.bones):
            if b == 'head' or b.startswith(('hand', 'f1', 'f2', 'f3', 'f4', 'f5', 'foot', 'toes')):
                keep[i] = 1
        rigid = (keep[self.wi] * self.ww).sum(1)
        self.mush = np.clip(1 - 1.4 * rigid, 0, 1)[:, None]

    # ---- pose
    def animate(self, frames, finger_segments, boxes=(), grips=None):
        """Vertices of a whole looping clip. Contact fixes (flat hands, bent toes, pressed skin) fade in and out over five
        frames, so nothing pops when a hand or foot reaches or leaves a surface."""
        n = len(frames)
        self.grips = None
        grips = grips or [None] * n
        given = [{} for _ in range(n)]
        # A nearly straight limb has no clear bend direction, so its twist can flip between two frames. Average the
        # bend directions over neighbouring frames (well bent frames weigh more), then ease the twist angles.
        for stage in ('bend', 'twist'):
            seen = []
            for f, h, g, q in zip(frames, finger_segments, given, grips):
                self.trace, self.given, self.grips = {}, g, q
                self.pose(f, h, boxes, contact=False, skin=False)
                seen.append(self.trace)
            for key in sorted({k for t in seen for k in t if k[0] == stage}):
                # a grip direction only exists while the hand is near the thing it holds: average over those frames only
                there = np.array([key in t for t in seen], float)
                blank = np.zeros_like(np.asarray(next(t[key] for t in seen if key in t), float))
                v = np.array([t.get(key, blank) for t in seen], float)
                if stage == 'twist':                             # angles are averaged on the circle
                    v = np.stack([np.cos(v), np.sin(v)], 1) * there[:, None]
                if n > 10:
                    k = np.exp(-.5 * (np.arange(-5, 6) / 2.8) ** 2)
                    k /= k.sum()
                    v = sum(w * np.roll(v, -d, axis=0) for w, d in zip(k, range(-5, 6)))
                    there = sum(w * np.roll(there, -d) for w, d in zip(k, range(-5, 6)))
                if stage == 'twist':
                    v = np.unwrap(np.arctan2(v[:, 1], v[:, 0]))
                    v = v - 2 * math.pi * round(float(v.mean()) / (2 * math.pi))
                    if abs(v[-1] - v[0]) > math.pi:              # a full turn within the loop: ease it out before the seam
                        v = np.array([share(math.remainder(x, 2 * math.pi), 1.) for x in v])
                for g, x, w in zip(given, v, there):
                    if w > 1e-9:
                        g[key] = float(x) if stage == 'twist' else x / w
        free, fix = [], []
        for f, h, g, q in zip(frames, finger_segments, given, grips):
            self.given, self.grips = g, q
            free.append(self.pose(f, h, boxes, contact=False))
            fix.append(self.pose(f, h, boxes) - free[-1])
        self.given, self.grips = {}, None
        out = []
        for i in range(n):
            soft = sum(w * fix[(i + d) % n] for d, w in ((-2, .1), (-1, .22), (0, .36), (1, .22), (2, .1))) if n > 4 else fix[i]
            p = free[i] + soft
            p[:, 2] = np.maximum(p[:, 2], .001)
            out.append(p)
        return out

    def _twist_skin(self, M, T, names, axis, at, angle, r0, r1, t0, t1):
        """Turn a limb's skin about its bone, a little more with every centimetre from r0 to r1. Averaging a few turned
        bones instead pulls the skin through the middle of the limb (a sweet-wrapper pinch)."""
        cols = [self.bones.index(b) if not isinstance(self.bones, dict) else list(self.bones).index(b) for b in names]
        hit, slot = np.nonzero(np.isin(self.wi, cols) & (self.ww > 0))
        L = r1 - r0
        t = ((self.rest[hit] - r0) @ L) / float(L @ L)
        t = np.clip((t - t0) / (t1 - t0), 0, 1)
        th = angle * t
        x = unit(axis)
        K = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]])
        R = np.eye(3) + np.sin(th)[:, None, None] * K + (1 - np.cos(th))[:, None, None] * (K @ K)
        M[hit, slot] = R @ M[hit, slot]
        T[hit, slot] = np.einsum('nij,nj->ni', R, T[hit, slot] - at) + at

    def _keep(self, kind, name, value):
        """Record a bend direction or twist angle, or replace it by the one animate() smoothed over time."""
        key = (kind, name)
        self.trace[key] = value
        return self.given.get(key, value)

    def pose(self, fr, finger_segments, boxes=(), contact=True, skin=True):
        """finger_segments: {'l': (u, n, s, segs), 'r': ...} from render.hand_segments, as plain sequences."""
        J, A = self.J, {}
        self.contact = contact
        self.turned = []
        self.boxes = [(np.asarray(b['center'], float), np.asarray(b['size'], float) / 2) for b in boxes]
        g = {k: np.asarray(v, float) for k, v in fr.items() if isinstance(v, (list, tuple)) and len(v) == 3}
        up1, up2 = unit(g['pelvis_up']), unit(g['chest_up'])
        l1, l2 = unit(perp(g.get('pelvis_left', np.array([0, 1., 0])), up1)), unit(perp(g.get('chest_left', np.array([0, 1., 0])), up2))
        R1, R2 = np.stack([np.cross(l1, up1), l1, up1], 1), np.stack([np.cross(l2, up2), l2, up2], 1)

        def put(name, M, rest_at, at):
            A[name] = (M, at - M @ rest_at)

        # trunk: both halves meet at the spine joint
        height = self.shoulders[2] - self.hips[2]
        waist = self.hips + (self.shoulders - self.hips) * .54
        spine = g['spine']
        low = (np.linalg.norm(g['spine'] - g['pelvis']) + .03) / (.54 * height)
        high = (np.linalg.norm(g['chest'] - g['spine']) - .03) / (.46 * height)
        put('pelvis', R1 @ np.diag([1, .92, low]), waist, spine)
        put('chest', R2 @ np.diag([1, 1, high]), waist, spine)
        up3 = unit(g['head'] - g['neck'])
        l3 = unit(perp(g.get('head_left', l2), up3))
        R3 = np.stack([np.cross(l3, up3), l3, up3], 1)
        skull = J['head'] + np.array([.012, 0, .045])
        put('head', R3, skull, g['head'] + up3 * .018)

        for side in 'lr':
            self._arm(A, g, fr, side, R2, put, finger_segments[side], (self.grips or {}).get(side, ()))
            self._leg(A, g, side, R1, put)

        self._keep('bend', 'together', self._together(g))
        if not skin:
            return None
        M = np.array([A[b][0] for b in self.bones])
        T = np.array([A[b][1] for b in self.bones])
        Mv, Tv = M[self.wi], T[self.wi]
        for names, axis, at, angle, r0, r1, t0, t1 in self.turned:
            self._twist_skin(Mv, Tv, names, axis, at, angle, r0, r1, t0, t1)
        blended = np.einsum('nk,nkij->nij', self.ww, Mv)
        P = np.einsum('nij,nj->ni', blended, self.rest) + np.einsum('nk,nki->ni', self.ww, Tv)
        for side in 'lr':                                       # short-foot drill: the inner arch rises
            lift = fr.get('foot_arch_' + side)
            if lift:
                P += self._arch(side)[:, None] * np.array([0, 0, max(0., min(.025, lift[0]))])
        s = self._smooth(P)
        mushed = s + np.einsum('nij,nj->ni', self._turns(blended), self.delta)
        P = P + self.mush * (mushed - P)
        P = self._seat(P, g, R1)
        return self._press(P) if contact else P

    SEAT = .108                                                 # radius of the seat around the hip joints when sitting back

    def _seat_mask(self):
        """Seat and crotch skin in the rest pose, fading out towards the waist, the flanks and the thighs."""
        if not hasattr(self, '_mask'):
            v = self.rest - self.hips
            ease = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
            ids = [self.bones.index(b) for b in ('pelvis', 'thigh1_l', 'thigh1_r', 'thigh2_l', 'thigh2_r')]
            trunk = (np.isin(self.wi, ids) * self.ww).sum(1)
            low = 1 - ease((v[:, 2] + .06) / .05)                # underside: the skin between the legs belongs to it as well
            inner = 1 - ease((np.abs(v[:, 1]) - .02) / .04)
            back = 1 - ease((v[:, 0] + .045) / .05)
            tall = ease((v[:, 2] + .36) / .15) * (1 - ease((v[:, 2] - .06) / .12))
            self._mask = trunk * tall * np.maximum(back, low * inner) * (1 - ease((np.abs(v[:, 1]) - .11) / .06))
        return self._mask

    def _film(self):
        """The strip between the cheeks and the legs as a taut film held only at its edges: it can neither dent nor stick out."""
        if not hasattr(self, '_film_parts'):
            v = self.rest - self.hips
            wide, n = np.abs(v[:, 1]), len(v)
            ids = [self.bones.index(b) for b in ('pelvis', 'thigh1_l', 'thigh1_r')]
            trunk = (np.isin(self.wi, ids) * self.ww).sum(1) > .5
            rear = (v[:, 0] < 0) & (v[:, 2] < .06)
            inside = trunk & (wide < np.where(rear, .062, .050)) & (v[:, 2] > -.16) & (rear | (v[:, 2] < -.02))
            film = np.nonzero(inside)[0]
            row = np.full(n, -1)
            row[film] = np.arange(len(film))
            A, B = np.eye(len(film)), np.zeros((len(film), n))
            for i, x in enumerate(film):
                near = [k for k in self.nb[x] if k != x]
                for k in near:
                    if row[k] >= 0:
                        A[i, row[k]] -= 1 / len(near)
                    else:
                        B[i, k] += 1 / len(near)
            edge = inside.astype(float)[:, None]
            for _ in range(4):
                edge = np.maximum(edge, .8 * edge[self.nb][:, :, 0].max(1, keepdims=True))
            self._film_parts = film, np.linalg.solve(A, B), .7 * edge
        return self._film_parts

    @staticmethod
    def _together(g):
        """1 with both legs straight and side by side; comes in gradually as the knees straighten."""
        leg = {x: (unit(g['knee_' + x] - g['hip_' + x]), unit(g['ankle_' + x] - g['knee_' + x])) for x in 'lr'}
        return smoothstep(float(leg['l'][0] @ leg['r'][0]), .955, .985) * smoothstep(min(float(t @ s) for t, s in leg.values()), .72, .985)

    def _seat(self, P, g, R1):
        """A bent hip rounds the seat: one smooth roll around both hip joints instead of a fold with a sharp corner."""
        mask = self._seat_mask()
        bent = {}
        for side in 'lr':
            t = unit(g['knee_' + side] - g['hip_' + side])
            # a thigh pointing straight sideways (wide straddle) has no meaningful forward angle: fade out there
            forward = math.hypot(float(t @ R1[:, 0]), float(t @ R1[:, 2]))
            bent[side] = smoothstep(_flex(t, R1), math.radians(10), math.radians(60)) * smoothstep(forward, .15, .5)
        if max(bent.values()) <= 0:
            return P
        mid = (g['hip_l'] + g['hip_r']) / 2
        q = (P - mid) @ R1                                      # pelvis frame: x forward, y left, z up
        t = np.clip(self.rest[:, 1] / .10 * .5 + .5, 0, 1)
        t = t * t * (3 - 2 * t)
        w = mask * (bent['l'] * t + bent['r'] * (1 - t))
        amount = max(bent.values())
        lean = sum(_flex(u, R1) for u in (unit(g['knee_' + x] - g['hip_' + x]) for x in 'lr')) / 2
        # Skin travels around the hip joint with the bending thigh, keeping its distance from it. Plain skinning averages
        # positions instead, which cuts straight across the bend: no flesh under the seat and a sharp corner behind.
        v = self.rest - self.hips
        ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
        each = {x: _flex(u, R1) for x, u in ((x, unit(g['knee_' + x] - g['hip_' + x])) for x in 'lr')}
        bend = np.maximum(each['l'], 0) * t + np.maximum(each['r'], 0) * (1 - t)
        a0 = np.arctan2(-v[:, 2], -v[:, 0])                      # rest: 0 behind the joint, 90 below it
        go = a0 + bend * np.clip((a0 + math.radians(45)) / math.radians(112), 0, 1)
        r0 = np.hypot(v[:, 0], v[:, 2])
        over = np.clip((np.abs(v[:, 1]) - .07) / .15, 0, 1)
        full = self.SEAT * np.sqrt(1 - .75 * over ** 2)
        r0 = r0 + np.maximum(full - r0, 0) * .7 * (bent['l'] * t + bent['r'] * (1 - t))
        round_ = np.stack([-r0 * np.cos(go), q[:, 1], -r0 * np.sin(go)], 1)
        w = w * (v[:, 0] < .01)
        w, soft = w[:, None], np.clip(w * 1.5, 0, 1)[:, None] * .6
        film, H, soft2 = self._film()
        q = q + w * (round_ - q)

        def polar(q):                                            # angle around the hips (continuous), distance, sideways
            a = np.arctan2(-q[:, 2], -q[:, 0])
            return np.stack([a + 2 * math.pi * np.round((np.minimum(go, math.radians(250)) - a) / (2 * math.pi)), np.hypot(q[:, 0], q[:, 2]), q[:, 1]], 1)

        def even(q, amount, times):                              # smoothing along the curve: averaging x and z would pull the skin in
            c = polar(q)
            # points almost opposite their expected angle sit next to the axis and could flip round it: leave those alone
            amount = amount * ((1 - ease((np.abs(c[:, 0] - go) - 1.6) / 1.1)) * ease((c[:, 1] - .022) / .03))[:, None]
            for _ in range(times):
                mean = (self._around(c) - self.pad * c) / self.cnt
                c = c + amount * (mean - c)
            out = np.stack([-c[:, 1] * np.cos(c[:, 0]), c[:, 2], -c[:, 1] * np.sin(c[:, 0])], 1)
            return np.where(amount > 0, out, q)
        q = even(q, soft, 5)
        # the film is stretched around the hip axis (angle, distance, sideways), so it follows the roll instead of cutting across
        ang = polar(q)[:, 0]                                     # 0 behind, 90 below, 180 in front
        turn = sum(_flex(u, R1) for u in (unit(g['knee_' + x] - g['hip_' + x]) for x in 'lr')) / 2
        apart = float(unit(g['knee_l'] - g['hip_l']) @ unit(g['knee_r'] - g['hip_r']))
        straight = min(float(unit(g['knee_' + x] - g['hip_' + x]) @ unit(g['ankle_' + x] - g['knee_' + x])) for x in 'lr')
        together = float(self._keep('bend', 'together', self._together(g)))   # pike and forward bends only
        fa, fy = H @ ang, H @ q[:, 1]
        v = self.rest - self.hips
        beside = np.nonzero((np.abs(v[:, 1]) > .045) & (np.abs(v[:, 1]) < .10) & (v[:, 0] < .0) & (v[:, 2] < .10) & (v[:, 2] > -.30))[0]
        marks = np.radians(np.arange(-60, 181, 5))
        k = np.exp(-.5 * ((marks[:, None] - ang[beside][None]) / math.radians(6)) ** 2) + 1e-9
        level = np.interp(fa, marks, (k * np.hypot(q[beside, 0], q[beside, 2])).sum(1) / k.sum(1))
        across = H @ np.hypot(q[:, 0], q[:, 2])
        fr_ = np.minimum(across, level) * (1 - together) + level * .90 * together      # legs side by side: level, no crease
        roll = np.stack([-fr_ * np.cos(fa), fy, -fr_ * np.sin(fa)], 1) * [.985, 1, .985]
        front = ease((v[film, 0] + .06) / .06)[:, None]          # crotch and front: straight across between the thighs
        front = front * (1 - together)
        q[film] += amount * (roll * (1 - front) + (H @ q) * front - q[film])
        rear = 1 - ease((v[:, 0] + .06) / .06)[:, None]
        q = even(q, amount * soft2 * rear, 8)
        for _ in range(8):
            mean = (self._around(q) - self.pad * q) / self.cnt
            q = q + amount * soft2 * (1 - rear) * (mean - q)
        # between the thighs the skin slopes straight from the seat to the belly: no upright wall that would catch the light
        belly = q[(np.abs(v[:, 1]) < .02) & (v[:, 0] > .09) & (v[:, 2] > -.02) & (v[:, 2] < .02)].mean(0)
        under = np.array([-math.cos(lean - .25), 0, -math.sin(lean - .25)]) * self.SEAT * .95
        line = (belly - under) * [1, 0, 1]
        long = np.linalg.norm(line)
        line = line / long
        off = np.array([-line[2], 0, line[0]])
        off = off if off @ under > 0 else -off                   # away from the hip joint
        along = (q - under) @ line / long
        near = min(bent.values()) * ease((.075 - np.abs(q[:, 1])) / .035) * ease((along - .10) / .18) * ease((1.02 - along) / .12) * (np.abs(v[:, 1]) < .09) * (v[:, 2] < 0) * (v[:, 2] > -.20)
        q = q - off * (amount * (1 - together) * near * np.maximum((q - under) @ off + .006, 0))[:, None]
        for _ in range(4):
            mean = (self._around(q) - self.pad * q) / self.cnt
            q = q + (amount * (1 - together) * .5 * near)[:, None] * (mean - q)
        if together > 0:                                         # legs side by side: the seat is one dome, level right across
            wide = np.abs(q[:, 1])
            ang = np.arctan2(-q[:, 2], -q[:, 0])
            ang = np.where(ang < -math.radians(100), ang + 2 * math.pi, ang)
            r = np.hypot(q[:, 0], q[:, 2])
            rear = (self._mask > .05) | np.isin(np.arange(len(q)), film)
            flank = np.nonzero(rear & (wide > .060) & (wide < .115))[0]
            k = np.exp(-.5 * ((marks[:, None] - ang[flank][None]) / math.radians(7)) ** 2) + 1e-9
            dome = np.interp(ang, marks, (k * r[flank]).sum(1) / k.sum(1)) * 1.02
            ease = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
            fill = rear * (1 - ease((wide - .045) / .05)) * (1 - ease((ang - lean + math.radians(40)) / math.radians(50)))       # fades out where the legs begin
            q += (amount * together * fill * np.maximum(dome / np.maximum(r, .03) - 1, 0))[:, None] * [1, 0, 1] * q
            for _ in range(4):
                mean = (self._around(q) - self.pad * q) / self.cnt
                q = q + (amount * together * .5 * fill)[:, None] * (mean - q)
        moved = mid + q @ R1.T
        return moved

    def _arch(self, side):
        J, p = self.J, side + '-'
        a, b = J[p + 'ankle'], (J[p + 'toe-1-1'] + J[p + 'toe-4-1']) / 2
        t = (self.rest[:, 0] - a[0] + .01) / (b[0] - a[0] + .01)
        inner = np.clip(.5 + (b[1] - self.rest[:, 1]) * (1 if side == 'l' else -1) / .05, 0, 1)
        return self.region('foot_' + side) * np.clip(4 * t * (1 - t), 0, 1) * inner

    # ---- contact
    def _surface(self, at, n):
        """Distance from a point along n to the floor or the first box face, or None."""
        best = at[2] / -n[2] if n[2] < -.3 else None
        for c, h in self.boxes:
            o = (at - c)
            with np.errstate(divide='ignore', invalid='ignore'):
                t1, t2 = (-h - o) / n, (h - o) / n
            near, far = np.nanmax(np.minimum(t1, t2)), np.nanmin(np.maximum(t1, t2))
            if near <= far and near > -.03 and (best is None or near < best):
                best = near
        return best

    def _press(self, P):
        """Skin rests on surfaces: what would sink into the floor or a box is flattened against the face it came from."""
        P = P.copy()
        P[:, 2] = np.maximum(P[:, 2], .001)
        if not self.boxes:
            return P
        owner = self.wi[np.arange(len(P)), np.argmax(self.ww, 1)]
        count = np.bincount(owner, minlength=len(self.bones))
        centre = np.stack([np.bincount(owner, P[:, k], minlength=len(self.bones)) for k in range(3)], 1) / np.maximum(count, 1)[:, None]
        for c, h in self.boxes:
            inside = (np.abs(P - c) < h).all(1)
            if not inside.any():
                continue
            out = np.abs(centre - c) - h
            axis = np.argmax(out, 1)
            sign = np.sign((centre - c)[np.arange(len(axis)), axis])
            free = out[np.arange(len(axis)), axis] > -.01        # the body part itself is outside this box
            i = np.nonzero(inside & free[owner])[0]
            a, sg = axis[owner[i]], sign[owner[i]]
            depth = h[a] - sg * (P[i, a] - c[a])
            t = np.clip((depth - .05) / .05, 0, 1)              # deeper than skin can give: leave it to the pose
            P[i, a] += sg * (depth + .001) * (1 - t * t * (3 - 2 * t))
        return P

    def _hold(self, side, fr, el, wr, u, n, grips):
        """The thing this hand holds, how firmly (0..1), and the hand moved and turned so that its palm touches it."""
        best = []
        for q in grips:
            palm = wr + u * .075
            c, axis = q['at'](palm)
            gap = c - palm
            if q['limb']:
                far = np.linalg.norm(gap) - .10
            else:
                far = max(np.linalg.norm(gap - n * np.dot(gap, n)) - .055, abs(np.dot(gap, n) - .035) - .045)
                far = max(far, .10 - .2 * fr['grip_' + side][0])
            w = float(self._keep('bend', f"hold_{side}_{q['key']}", 1 - smoothstep(far, 0., .05)))
            best.append((w, q['key'], q))
        best.sort(key=lambda t: (-t[0], t[1]))
        if not best or best[0][0] < .01:
            return None, 0., wr, u, n
        w, _, q = best[0]
        w = min(1., max(0., w - (best[1][0] if len(best) > 1 else 0.)))
        palm = wr + u * .075
        c, axis = q['at'](palm)
        if q['limb'] is None:
            r = q['r']
            rel = c - wr
            along = float(np.dot(rel, u))
            move = n * (float(np.dot(rel, n)) - r - PALM) + u * (along - min(.088, max(.066, along)))
            size = np.linalg.norm(move)
            return q, w, wr + w * move * min(1., .06 / max(size, 1e-9)), u, n
        # own body: the palm lies on the outside of the limb, the fingers go round its front
        a, b = (np.asarray(fr[j], float) for j in q['limb'])
        t = float(np.dot(c - a, axis)) / np.linalg.norm(b - a)
        t = min(.80, max(.25, t))
        c = a + (b - a) * t
        r = q['r'][0] + (q['r'][1] - q['r'][0]) * t
        q = dict(q, r=r)
        out = unit(perp(el - c, axis))
        kind = q['key'][:4]
        if kind == 'shin':
            hip = np.asarray(fr['hip_' + q['limb'][0][-1]], float)
            front = unit(perp(a - hip, axis), out)
            out = unit(out + .9 * front, front)
        out = self._keep('bend', f"out_{side}_{q['key']}", out)
        out = unit(perp(out, axis))
        reach = unit(perp(c - el, out))
        round_ = reach - .6 * axis * np.dot(reach, axis)
        u2 = unit(perp(self._keep('bend', f"reach_{side}_{q['key']}", round_), out))
        u2 = unit(u * (1 - w) + u2 * w)
        n2 = unit(perp(n * (1 - w) - out * w, u2))
        goal = c + out * (r + PALM) - u2 * .075
        shift = self._keep('bend', 'shift_' + side, (goal - wr) * w)   # eased over time, so a change of legs is no jump
        return q, w, wr + shift, u2, n2

    def _arm(self, A, g, fr, side, R2, put, fingers, grips=()):
        J, p = self.J, side + '-'
        sh, el, wr = g['shoulder_' + side], g['elbow_' + side], g['wrist_' + side]
        rs, re, rw, rc = J[p + 'shoulder'], J[p + 'elbow'], J[p + 'hand'], J[p + 'clavicle']
        # collar bone: from the sternum to the shoulder, lifted a little with a raised arm
        M2, t2 = A['chest']
        base = M2 @ rc + t2
        put('clav_' + side, swing(M2 @ (rs - rc), sh - base) @ M2, rs, sh)

        u, n, s, segs = (np.asarray(fingers[0], float), np.asarray(fingers[1], float), np.asarray(fingers[2], float), fingers[3])
        thing, firm, wr2, u2, n2 = self._hold(side, fr, el, wr, u, n, grips)
        if firm > 0:
            L1, L2 = np.linalg.norm(el - sh), np.linalg.norm(wr - el)
            pole = el - (sh + wr) / 2
            wr, u, n = wr2, u2, n2
            s = np.cross(n, u) if side == 'l' else np.cross(u, n)
            line = wr - sh                                      # elbow for the moved wrist, same bend direction
            D = np.linalg.norm(line)
            reach = min(D, (L1 + L2) * .999)
            x = (L1 * L1 - L2 * L2 + reach * reach) / (2 * reach)
            ax = line / D
            el = sh + ax * x * D / reach + unit(perp(pole, ax)) * math.sqrt(max(0., L1 * L1 - x * x))
        ra, rf = unit(re - rs), unit(rw - re)
        back_rest = perp((rs + rw) / 2 * 0 + (re - (rs + rw) / 2), unit(rw - rs))
        back_rest = unit(back_rest * 1 + np.array([-.02, 0, 0]))
        a, f = unit(el - sh), unit(wr - el)
        carried = carry(R2, ra, a, back_rest, -1, 1.2 if side == 'l' else -1.2)             # upper arm without twist
        bend = perp(el - (sh + wr) / 2, unit(wr - sh))
        back = self._keep('bend', 'arm_' + side, bend + .025 * (carried @ back_rest))
        ka, kf = np.linalg.norm(el - sh) / np.linalg.norm(re - rs), np.linalg.norm(wr - el) / np.linalg.norm(rw - re)
        full = frame(a, back) @ frame(ra, back_rest).T
        extra = self._keep('twist', 'arm_' + side, twist_angle(a, carried @ back_rest, back))
        girth = 1.04

        def along(rest_axis, k):
            return np.eye(3) * girth + np.outer(rest_axis, rest_axis) * (k - girth)
        put('arm1_' + side, carried @ along(ra, ka), rs, sh)
        put('arm2_' + side, carried @ along(ra, ka), re, el)
        self.turned.append((('arm1_' + side, 'arm2_' + side), a, sh, extra, rs, re, .0, .85))
        fore = frame(f, np.cross(np.cross(a, unit(perp(back, a))), f)) @ frame(rf, back_rest).T   # via the elbow hinge

        # hand axes, rest and posed
        ru = unit(J[p + 'finger-3-1'] - rw)
        rsx = unit(perp(J[p + 'finger-2-1'] - J[p + 'finger-5-1'], ru))
        rn = np.cross(ru, rsx) if side == 'l' else np.cross(rsx, ru)
        H = np.stack([u, n, s], 1) @ np.stack([ru, rn, rsx], 1).T
        turn = self._keep('twist', 'fore_' + side, twist_angle(f, fore @ rsx, H @ rsx))
        put('fore1_' + side, fore @ along(rf, kf), re, el)
        put('fore2_' + side, fore @ along(rf, kf), rw, wr)
        self.turned.append((('fore1_' + side, 'fore2_' + side), f, el, turn, re, rw, .1, .95))
        flat = 0.
        reach = self._surface(wr + u * .05, n) if self.contact else None
        if reach is not None and len(segs) == 9 and firm < .5:
            grip = float(np.dot(unit(np.subtract(segs[0][1], segs[0][0])), n))
            flat = (1 - smoothstep(reach, .055, .085)) * (1 - smoothstep(grip, .25, .5))
        palm = .018                                             # wrist joint to palm skin
        shift = flat * n * max(-.03, min(.03, (reach or 0) - palm)) if flat else 0
        put('hand_' + side, H * HAND, rw, wr + shift)
        self._fingers(A, side, H, segs, u, n, s, put, flat, thing, firm)

    def _fingers(self, A, side, H, segs, u, n, s, put, flat=0., thing=None, firm=0.):
        J, p = self.J, side + '-finger-'
        Mh, th = A['hand_' + side]
        for i in range(5):                                      # 0..3 = index..little, 4 = thumb
            name = 1 if i == 4 else i + 2
            pts = [J[f'{p}{name}-{k}'] for k in (1, 2, 3, 4)]
            rest = [unit(b - a) for a, b in zip(pts, pts[1:])]
            if i < 4:
                own = segs[3*i:3*i+3] if len(segs) >= 14 else segs[2*i:2*i+2]
                d1, d2 = unit(np.subtract(own[-2][1], own[-2][0])), unit(np.subtract(own[-1][1], own[-1][0]))
                if len(own) == 3:
                    d0 = unit(np.subtract(own[0][1], own[0][0]))
                    dirs = [d0, d1, d2]
                else:
                    hinge = np.cross(d1, d2)
                    ang = math.atan2(np.linalg.norm(hinge), np.dot(d1, d2))
                    hinge = unit(hinge, np.cross(u, n))
                    relaxed = math.radians(8)
                    dirs = [d1, rotation(hinge, .8 * ang + relaxed) @ d1 if ang > .02 else rotation(np.cross(u, n), relaxed) @ d1,
                            rotation(hinge, min(1.35 * ang, ang + .6) + 1.6 * relaxed) @ d1 if ang > .02 else rotation(np.cross(u, n), 1.8 * relaxed) @ d1]
                ref_rest, ref = J[p + '2-1'] - J[p + '5-1'], s
            else:
                own = segs[-2:] if len(segs) in (10, 14) else segs[-1:]
                last = unit(np.subtract(own[-1][1], own[-1][0]))
                first = unit(np.subtract(own[0][1], own[0][0]))
                natural = [H @ r for r in rest]
                # keep the thumb's own shape; turn its two outer bones towards the authored direction
                closed = 1 if len(own) == 2 else smoothstep(float(np.dot(last, n)), .2, .7)
                dirs = [unit(natural[0] * (1 - .35 * closed) + first * .35 * closed),
                        unit(natural[1] * (1 - .8 * closed) + first * .8 * closed),
                        unit(natural[2] * (1 - .9 * closed) + last * .9 * closed)]
                ref_rest = np.cross(rest[0], rest[2])
                ref_rest = unit(ref_rest, (0, 0, 1))
                ref = H @ ref_rest
                tuck = .45 * (1 - closed) * (1 - flat)           # a relaxed thumb lies closer to the hand
                dirs = [unit(d * (1 - tuck * k) + unit(u + .35 * n + .12 * s) * tuck * k) for d, k in zip(dirs, (.4, .8, 1.))]
            if flat > 0:                                        # slight arch: knuckle up, fingertip down on the surface
                for k, dip in enumerate((.05, .10, .02) if i < 4 else (.16, .06, 0.)):
                    level = unit(perp(dirs[k], n)) + n * dip
                    dirs[k] = unit(dirs[k] * (1 - flat) + unit(level) * flat)
            at = Mh @ pts[0] + th
            if firm > 0:
                dirs = self._wrap(at, [HAND * np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])], dirs, u, n, s, thing, firm, i == 4)
            if flat <= 0:                                       # fingers open and close over a few frames, seen from the hand
                dirs = [unit(H @ self._keep('bend', f'finger_{side}{i}{k}', H.T @ d), d) for k, d in enumerate(dirs)]
            for k in range(3):
                R = frame(dirs[k], ref) @ frame(rest[k], ref_rest).T * HAND
                put(f'f{name}{k+1}_{side}', R, pts[k], at)
                at = R @ (pts[k + 1] - pts[k]) + at

    @staticmethod
    def _wrap(at, lengths, dirs, u, n, s, thing, firm, thumb):
        """Bones laid one after the other along tangents of the held cylinder, so each finger closes around it."""
        c, axis = thing['at'](at)
        e1 = perp(u, axis)
        cross = np.linalg.norm(e1)                              # 1: hand across the bar, 0: hand along it
        e1 = unit(e1, n)
        e2 = unit(perp(perp(n, axis), e1), n)
        R = thing['r'] + (.0105 if thumb else .0085)
        pos = np.array([np.dot(at - c, e1), np.dot(at - c, e2)])
        turn, last = (-1, .4) if thumb else (1, 0.)
        out = []
        for k, (L, old) in enumerate(zip(lengths, dirs)):
            D = max(np.linalg.norm(pos), 1e-6)
            ang = math.atan2(-pos[1], -pos[0])
            if thumb:                                           # under the bar: the bar stays on the other side
                th = ang + math.asin(min(1., R / D))
                th = (th + math.pi) % (2 * math.pi) - math.pi
                th = max(-1.2, min(1.3, th))
            else:
                th = ang - math.asin(min(1., R / D))
                th += 2 * math.pi * round((last + .9 - th) / (2 * math.pi))
                th = max(last - .25, min(last + 1.75, th))
                last = th
            d2 = np.array([math.cos(th), math.sin(th)])
            pos = pos + d2 * L
            d = e1 * d2[0] + e2 * d2[1]
            if thumb:
                share_ = (.35, .8, .9)[k]
                d = unit(d + .25 * s)
            else:
                share_ = 1.
            w = firm * share_ * smoothstep(cross, .25, .6)
            out.append(unit(old * (1 - w) + d * w, d))
        return out

    def _leg(self, A, g, side, R1, put):
        J, p = self.J, side + '-'
        hip, kn, an, toe = (g[f'{x}_{side}'] for x in ('hip', 'knee', 'ankle', 'toe'))
        rh, rk, ra = J[p + 'upper-leg'], J[p + 'knee'], J[p + 'ankle']
        ball_rest, tip_rest = J[p + 'toe-2-1'], (J[p + 'toe-1-3'] + J[p + 'toe-3-4']) / 2
        ball_rest = (J[p + 'toe-1-1'] + J[p + 'toe-4-1']) / 2
        fwd_rest = unit((ball_rest - ra) * [1, 1, 0])

        # foot first: heel-ball-toes with toes flat on the floor when the heel is up
        fd = unit(toe - an)
        front_rest = np.array([1., 0, 0])
        limb = unit(an - hip)
        t, rt = unit(kn - hip), unit(rk - rh)
        carried = carry(R1, rt, t, front_rest, 1)
        bend = perp(kn - (hip + an) / 2, limb)
        ahead = perp(fd, limb) + 1.1 * perp(carried @ front_rest, limb)
        front = self._keep('bend', 'leg_' + side, bend + .03 * ahead)
        # Front of the shin. With a bent knee it follows from the hinge itself; the hip-ankle line behind `front` swings
        # round when a folded leg brings the ankle past the hip, and would turn the foot with it.
        shin_dir = unit(an - kn)
        hinge = perp(t, shin_dir)
        own = smoothstep(math.acos(max(-1., min(1., float(t @ shin_dir)))), math.radians(40), math.radians(80))
        shin_front = unit(unit(perp(front, shin_dir), front) * (1 - own) + unit(hinge, front) * own, front)
        fd = self._ankle_limit(fd, shin_dir, shin_front, an, toe)
        # sole normal: away from the shin; with pointed toes the sole faces backwards, away from the knee cap
        sole = perp(unit(an - kn), fd) - .3 * float(fd @ shin_dir) * perp(shin_front, fd)   # the factor keeps the sole from flipping over on a folded foot
        n = unit(perp(self._keep('bend', 'sole_' + side, sole), fd), (0, 0, -1))
        an, foot, toes_dir = self._ground(an, fd, n, ra, ball_rest, tip_rest, self.contact)
        fd, n = foot

        s = unit(an - kn)
        rsn = unit(ra - rk)
        kt, ks = np.linalg.norm(kn - hip) / np.linalg.norm(rk - rh), np.linalg.norm(an - kn) / np.linalg.norm(ra - rk)
        full = frame(t, front) @ frame(rt, front_rest).T
        extra = self._keep('twist', 'leg_' + side, twist_angle(t, carried @ front_rest, front))
        half = rotation(t, share(extra, .5)) @ carried

        def along(axis, k):
            return np.eye(3) + np.outer(axis, axis) * (k - 1)
        put('thigh1_' + side, half @ along(rt, kt), rh, hip)
        put('thigh2_' + side, full @ along(rt, kt), rk, kn)
        shin = frame(s, np.cross(np.cross(t, unit(perp(front, t))), s)) @ frame(rsn, front_rest).T   # via the knee hinge
        Rf = np.stack([fd, np.cross(fd, n), n], 1) @ np.stack([fwd_rest, np.cross(fwd_rest, [0, 0, -1]), [0, 0, -1]], 1).T
        turn = max(-.7, min(.7, twist_angle(s, shin @ front_rest, Rf @ fwd_rest))) * (1 - smoothstep(abs(float(np.dot(fd, s))), .6, .92))
        turn = self._keep('twist', 'shin_' + side, turn)
        put('shin1_' + side, rotation(s, .15 * turn) @ shin @ along(rsn, ks), rk, kn)
        put('shin2_' + side, rotation(s, .5 * turn) @ shin @ along(rsn, ks), ra, an)
        put('foot_' + side, Rf, ra, an)
        at = Rf @ (ball_rest - ra) + an
        side_axis = np.cross(fd, n)
        bent = rotation(side_axis, toes_dir) @ Rf
        put('toes_' + side, bent, ball_rest, at)

    def _ankle_limit(self, fd, s, front, an, toe, most=45):
        """A lifted foot cannot fold flat against its own shin: stop at 45 degrees of flexion, on the knee side of the shin.
        Feet standing on the floor or on a box keep the authored direction."""
        e = perp(front, s)
        if np.linalg.norm(e) < 1e-3:
            return fd
        e = unit(e)
        flex = math.atan2(-float(fd @ s), float(fd @ e))         # 0: foot square to the shin, 90: folded against it
        if flex < -.9 * math.pi:
            flex += 2 * math.pi
        least = -96                                              # pointed: at most just past the line of the shin
        if math.radians(least) <= flex <= math.radians(most):
            return fd
        stop = math.radians(most if flex > 0 else least)
        clear = min(an[2] - .077, toe[2])
        for c, h in self.boxes:
            if (np.abs(an - c)[:2] < h[:2] + .05).all() and an[2] > c[2] + h[2]:
                clear = min(clear, an[2] - .077 - c[2] - h[2])
        size = math.hypot(float(fd @ s), float(fd @ e))
        aside = fd - (fd @ s) * s - (fd @ e) * e
        new = flex + (stop - flex) * smoothstep(clear, .02, .09)
        return unit(aside + size * (math.cos(new) * e - math.sin(new) * s))

    @staticmethod
    def _ground(an, fd, n, ra, ball_rest, tip_rest, contact=True):
        """Returns ankle, (foot direction, sole normal) and the toe bend (radians) that rests the toes on the floor."""
        reach = float(np.linalg.norm((ball_rest - ra)[:2]))      # ankle to ball along the foot
        sole = .077
        pitch = math.asin(max(-1., min(1., -fd[2])))              # > 0: toes lower than the heel
        old_tip = an + fd * .19 + n * .071
        near = 1 - smoothstep(old_tip[2], .03, .075)              # the authored toe tip is on the floor
        raised = smoothstep(pitch, math.radians(8), math.radians(25)) * near * (1 if n[2] < .35 else 0)
        if raised <= 0 or not contact:
            return an, (fd, n), 0.
        axis = unit(np.cross(fd, n))                              # + rotation turns fd towards n (down)
        lo, hi = -.35, .5
        ball = lambda q: (an + (rotation(axis, q) @ fd) * reach + (rotation(axis, q) @ n) * (sole - .012))[2]
        want = .014
        best = min(np.linspace(lo, hi, 60), key=lambda q: (abs(ball(q) - want) > .004) * abs(ball(q) - want) * 50 + abs(q))
        q = best * raised
        R = rotation(axis, q)
        fd2, n2 = R @ fd, R @ n
        gap = (an + fd2 * reach + n2 * (sole - .012))[2] - want
        an2 = an - np.array([0, 0, max(-.03, min(.045, gap)) * raised])
        pitch2 = math.asin(max(-1., min(1., -fd2[2])))
        return an2, (fd2, n2), -min(pitch2, math.radians(75)) * raised
