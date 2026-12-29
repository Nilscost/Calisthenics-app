"""Push and shoulder exercises (tools/blender/POSES.md, HAIKU-TASK.md).

Floor push-ups use a body line from the toes (or knees) to the hands; _line() builds one key of it."""
import math
from poses import base_pose, both, rep, add, mul


def _line(ankle_x, a, wrist_x, wy=0.27, wz=0.035, elbow=(-0.6, 0.7, 1.0), knee=(0, 0, -1), foot=(0.95, 0, -0.3)):
    """Straight body at angle a above the floor (deg), toes at ankle_x, hands at (wrist_x, +-wy, wz)."""
    ar = math.radians(a)
    d = [math.cos(ar), 0.0, math.sin(ar)]
    pelvis = add([ankle_x, 0.0, 0.08], mul(d, 0.898))
    pitch = 90 - a
    return base_pose(pelvis=pelvis, p1=pitch, p2=pitch, hp=-8,
                     **both(ankle=[ankle_x, 0.08, 0.08], foot=list(foot), knee=list(knee),
                            wrist=[wrist_x, wy, wz], elbow=list(elbow), hand=[1, 0, 0],
                            palm=[0, 0, -1], grip=0.0))


def _knee_line(kx, a, wrist_x, wy=0.27):
    """Knee push-up: knees on the floor at x=kx, shins flat behind, body line at angle a."""
    ar = math.radians(a)
    d = [math.cos(ar), 0.0, math.sin(ar)]
    pelvis = add([kx, 0.0, 0.06], mul(d, 0.47))
    pitch = 90 - a
    return base_pose(pelvis=pelvis, p1=pitch, p2=pitch, hp=-8,
                     **both(ankle=[kx - 0.43, 0.08, 0.07], foot=[-1, 0, 0], knee=[0, 0, -1],
                            wrist=[wrist_x, wy, 0.035], elbow=[-0.6, 0.7, 1.0], hand=[1, 0, 0],
                            palm=[0, 0, -1], grip=0.0))


def _stand_line(ankle_x, a, wrist_x, wz, wy=0.27):
    """Standing push against a raised surface at height wz (wall, box or counter top)."""
    ar = math.radians(a)
    d = [math.cos(ar), 0.0, math.sin(ar)]
    pelvis = add([ankle_x, 0.0, 0.08], mul(d, 0.898))
    pitch = 90 - a
    return base_pose(pelvis=pelvis, p1=pitch, p2=pitch, hp=-8,
                     **both(ankle=[ankle_x, 0.08, 0.08], foot=[0.95, 0, -0.3], knee=[0, 0, -1],
                            wrist=[wrist_x, wy, wz], elbow=[-0.6, 0.7, 1.0], hand=[1, 0, 0],
                            palm=[0, 0, -1], grip=0.0))


def pushup_standard():
    # Plank on the toes, hands on the floor under the shoulders; the chest drops to just above the floor.
    top = _line(-1.1, 17, -0.14)
    bottom = _line(-1.1, 4, -0.12)
    return dict(seconds=2.5, keys=rep(top, bottom), cam_az=30, cam_el=10, props=[])


def pushup_knee():
    # Knees on the mat; hips and shoulders in one line, the chest drops toward the floor.
    top = _knee_line(-0.75, 30, -0.20)
    bottom = _knee_line(-0.75, 6, -0.20)
    return dict(seconds=2.5, keys=rep(top, bottom), cam_az=30, cam_el=10, props=[])


def _bench_press(height, angle, low, width):
    from poses import dense
    t = math.radians(angle)
    dz = .075 + 1.368*math.sin(t) - height
    wx = 1.368*math.cos(t) - math.sqrt(.569**2 - dz**2 - (width-.18)**2)
    def key(a):
        k = _line(0,a,wx,wy=width,wz=.035+height,elbow=(-1,.48,.35))
        k['pelvis'][2] += .03
        for side,sign in [('l',1),('r',-1)]:
            k['ankle_'+side][2] += .03
            if not height:
                k['hand_'+side] = [1,-.38*sign,0]
        return k
    keys = dense(key,rep(dict(a=angle),dict(a=low)),72)
    bench = dict(kind='box',center=[wx+.16,0,height/2],size=[.4,.8,height])
    return dict(seconds=3,keys=keys,cam_az=17 if height else 78,cam_el=16 if height else 10,
                props=[bench] if height else [])


def pushup_incline():
    return _bench_press(.34,37,15,.26)


def pushup_incline_high():
    # Hands on a sturdy table or counter top at 0.62 m.
    counter = [dict(kind="box", center=[0.45, 0, 0.31], size=[0.30, 1.2, 0.62])]
    top = _stand_line(-1.1, 42, 0.33, 0.62 + 0.0)
    bottom = _stand_line(-1.1, 30, 0.33, 0.62 + 0.0)
    return dict(seconds=2.5, keys=rep(top, bottom), cam_az=30, cam_el=10, props=counter)


def pushup_wall():
    # Standing, hands on a wall at shoulder height (wall face at x=0.10), feet about an arm's length away.
    wall = [dict(kind="box", center=[0.125, 0, 1.2], size=[0.05, 1.6, 2.4])]
    top = _stand_line(-1.15, 60.65, .082, 1.25)
    bottom = _stand_line(-1.15, 47, .082, 1.25)
    for pose in (top, bottom):
        pose.update(both(hand=[0, 0, 1], palm=[1, 0, 0], elbow=[-.6, .65, -1]))
    return dict(seconds=2.5, keys=rep(top, bottom), cam_az=-30, cam_el=10, props=wall)


def pushup_diamond():
    return _bench_press(0,20,2,.063)


def pushup_archer():
    # Fixed wide palms. Rotate the whole plank about the feet, keeping the
    # assisting elbow extended through descent; mirror for the second rep.
    from motion_constraints import bisect_target, planted_ankle
    from poses import norm, sub, sample, trunk_frame
    half_width, wrist_x, ankle_x = 0.47, 0.0, -1.1
    # Ankle height: the rendered forefoot hangs ~3 cm below the toe joint, so lift the
    # planted feet 3.1 cm to keep the sole on, not in, the floor (native geometry gate).
    az=0.08+0.031
    reach = 0.568  # 2 mm short of arm length: straight, without IK clamping.

    def key(a, yaw):
        ar, yr = math.radians(a), math.radians(yaw)
        k = _line(ankle_x, a, wrist_x)
        k.update(yaw=yaw, wrist_l=[wrist_x, half_width, .035],
                 wrist_r=[wrist_x, -half_width, .035],
                 hand_l=[.7,.7,0], hand_r=[.7,-.7,0], head_detail=1)
        k['pelvis'] = [ankle_x + math.cos(ar)*math.cos(yr)*.898,
                       math.cos(ar)*math.sin(yr)*.898, az + math.sin(ar)*.898]
        for side, sign in (('l',1),('r',-1)):
            # Feet pivot a few mm at the ankles; the toe tips stay planted.
            ankle=[ankle_x-math.sin(yr)*sign*.08, math.cos(yr)*sign*.08, az]
            toe=[ankle_x+.18,sign*.08,az-.06]
            # Hip positions follow the same rotated rigid plank as the torso.
            up,left=trunk_frame(90-a,yaw,0)
            hip=add(add(k['pelvis'],mul(left,sign*.09)),mul(up,-.03))
            ankle=planted_ankle(hip,toe,ankle,side=sign)
            k['ankle_'+side]=ankle
            k['foot_'+side]=sub(toe,ankle)
        return k

    def support_distance(a, yaw):
        up,left=trunk_frame(90-a,yaw,0)
        pelvis=add([ankle_x,0,az],mul(up,.898))
        shoulder=add(add(pelvis,mul(up,.47)),mul(left,.18))
        return norm(sub(shoulder,[wrist_x,half_width,.035]))

    top=bisect_target(lambda a:support_distance(a,0), 12,18,reach)
    def pose(a, side):
        yaw=bisect_target(lambda y:support_distance(a,y),-15,0,reach) if a<top-1e-7 else 0
        return key(a,yaw*side)
    # One right and one left repetition; reset at the centre between sides.
    phases=[(0,dict(a=top,side=1)),(.07,dict(a=top,side=1)),
            (.21,dict(a=4,side=1)),(.27,dict(a=4,side=1)),
            (.43,dict(a=top,side=1)),(.5,dict(a=top,side=-1)),
            (.57,dict(a=top,side=-1)),(.71,dict(a=4,side=-1)),
            (.77,dict(a=4,side=-1)),(.93,dict(a=top,side=-1)),
            (1,dict(a=top,side=-1))]
    # Explicit half-cycle side avoids interpolating a sign through zero.
    def frame(t):
        values=sample(phases,t)
        return pose(values['a'],1 if t<.5 else -1)
    return dict(seconds=6, keys=[(i/144,frame(i/144)) for i in range(145)],
                cam_az=84,cam_el=37,props=[],motion_profile='archer-alternating',
                anatomy_detail=True)


def _one_arm(a, wx, wy_r=-0.14, elbow_r=(-0.6, -0.7, 1.0), ankle_x=-0.99):
    """One hand under the chest (right, near side), left hand behind the back (not on the floor), feet wide."""
    ar = math.radians(a)
    d = [math.cos(ar), 0.0, math.sin(ar)]
    pelvis = add([ankle_x, 0.0, 0.08], mul(d, 0.898))
    pitch = 90 - a
    return base_pose(pelvis=pelvis, p1=pitch, p2=pitch, hp=-8,
                     ankle_l=[ankle_x, 0.18, 0.08], ankle_r=[ankle_x, -0.18, 0.08],
                     foot_l=[0.95, 0, -0.3], foot_r=[0.95, 0, -0.3], knee_l=[0, 0, -1], knee_r=[0, 0, -1],
                     wrist_r=[wx, wy_r, 0.035], elbow_r=list(elbow_r), hand_r=[1, 0, 0], palm_r=[0, 0, -1],
                     grip_r=0.0,
                     wrist_l_rel=[-0.25, 0.08, 0.04], elbow_l=[-0.6, 0.7, 1.0], hand_l=[0, 0, -1],
                     palm_l=[0, 0, 1], grip_l=0.0)


def pushup_one_arm_negative():
    from poses import ease, lerp

    def pose(f):
        def phase(start, duration):
            return ease(max(0, min(1, (f-start)/duration)))

        depth = phase(0, 96) - phase(113, 32)
        reach = phase(96, 16) - phase(146, 16)
        a = math.radians(22.35 - 20.35*depth)
        axis = [math.cos(a), 0, math.sin(a)]
        back = [-axis[2], 0, axis[0]]
        pelvis = add([-.99, 0, .08], mul(axis, .87412))
        pitch = 90 - math.degrees(a)
        # Sweep outside the ribs, not through them. The two control points
        # move with the trunk, so the same curve works at both heights.
        rest = add(add(pelvis, mul(axis, .12)), mul(back, .135))
        rest[1] = .083
        outer = add(rest, [0, .55, 0])
        forward = add(pelvis, [.40, .52, -.07])
        floor = [.253, .30, .035]
        curve = [rest, outer, forward, floor]
        while len(curve) > 1:
            curve = [lerp(x, y, reach) for x, y in zip(curve, curve[1:])]
        angle = -1.6*(1-reach)
        tilt = a*(1-reach)
        return base_pose(pelvis=pelvis, p1=pitch, p2=pitch, hp=-5,
            **both(ankle=[-.99, .30, .08], foot=[.95, 0, -.30], knee=[0, 0, -1], grip=0),
            wrist_r=[.253, -.06, .035], elbow_r=[-.85, -.95, 1.2],
            hand_r=[1, 0, 0], palm_r=[0, 0, -1],
            wrist_l=curve[0], elbow_l=[-.85, .58, 1.2],
            hand_l=[math.cos(angle)*math.cos(tilt), math.sin(angle), math.cos(angle)*math.sin(tilt)],
            palm_l=[math.sin(tilt), 0, -math.cos(tilt)])

    return dict(seconds=7, keys=[(f/168, pose(f)) for f in range(168)],
                cam_az=34, cam_el=26, props=[])


def pushup_one_arm():
    from families.pushup_new import _supported_plank
    from poses import dense
    return dict(seconds=3, keys=dense(_supported_plank,rep(dict(a=20),dict(a=2)),72),
                cam_az=32, cam_el=19, props=[])


def _planche(pelvis, p, ankle, knee_pole=(0, 0, 1), foot=(1, 0, -0.3), wrist_x=-0.30):
    """Arms on the floor (wrists fixed at wrist_x), shoulders about 0.5 m up; legs per ankle target."""
    return base_pose(pelvis=list(pelvis), p1=p, p2=p, hp=-8,
                     **both(wrist=[wrist_x, 0.20, 0.035], elbow=[-0.2, 0.8, 0.5], hand=[1, 0, 0],
                            palm=[0, 0, -1], grip=0.0, knee=list(knee_pole), ankle=list(ankle), foot=list(foot)))


def planche_lean():
    def key(lean):
        z=.035+math.sqrt(.569**2-.02**2-lean**2)
        a=math.asin((z-.22)/1.369)
        x=-.30+lean
        k=_planche([x-.47*math.cos(a),0,z-.47*math.sin(a)],90-math.degrees(a),
                   [x-1.369*math.cos(a),.08,.22],knee_pole=(0,0,-1),foot=(0,0,-1))
        toe_dx=(-1.42421-k["ankle_r"][0])/.20
        k.update(hand_r=[1,-.35,0],hand_l=[1,.35,0],
                 foot_r=[toe_dx,0,-1],foot_l=[toe_dx,0,-1])
        return k
    return dict(seconds=3,keys=rep(key(.20),key(.215)),cam_az=16,cam_el=10,props=[])


def planche_tuck():
    def key(drop):
        return _planche([-.525,0,.548],90,[-.68,.08,.29+drop],
                        knee_pole=(1,0,-1),foot=(-1,0,.12))
    return dict(seconds=3,keys=rep(key(0),key(.012)),cam_az=17,cam_el=12,props=[])


def planche_adv_tuck():
    # Flat back; hips open (about 125) so the thighs point back and the feet sit behind and above the knees.
    # Knees about 65, off the floor. Arms straight. The hold is static (a 1 cm breath moved the arms out of reach).
    a = _planche([-0.42, 0.0, 0.52], 94, [-0.92, 0.08, 0.54], knee_pole=(0.3, 0, -1), foot=(-1, 0, 0))
    b = a
    return dict(seconds=3.0, keys=rep(a, b), cam_az=30, cam_el=10, props=[])


def dip_support_hold():
    from families.dip_planche import _parallel_variant
    return _parallel_variant('hold')


def dip_negative():
    from families.dip_planche import _parallel_variant
    return _parallel_variant('negative')


def _pike(px, pz, p, ankle=(-0.9, 0.10, 0.08), wx=0.05, wy=0.20):
    """Hips high, trunk folded forward; the feet and hands are the fixed contacts."""
    return base_pose(pelvis=[px, 0.0, pz], p1=p, p2=p, hp=0,
                     **both(ankle=list(ankle), foot=[1, 0, -0.3], knee=[0, 0, 1], wrist=[wx, wy, 0.035],
                            elbow=[-0.3, 0.5, 1.0], hand=[1, 0, 0], palm=[0, 0, -1], grip=0.0))


def _pike_rep(elevated):
    from poses import dense
    lift = .36 if elevated else 0
    start, end = ((39, 21), (151, 155)) if elevated else ((66, 44), (140, 145))
    def pose(a, p):
        # Pivot the straight legs on the ankles, then add the hip-pelvis offset.
        t, u = math.radians(a), math.radians(p)
        x = .869*math.cos(t) + .03*math.sin(u)
        z = .11 + lift + .869*math.sin(t) + .03*math.cos(u)
        k = _pike(x, z, p, ankle=(0,.10,.11+lift), wx=wx)
        k.update(**both(elbow=[-.85,.4,.3], foot=[.95,0,-.3]))
        return k
    a, p = math.radians(start[0]), math.radians(end[0])
    dz = .075 + lift + .869*math.sin(a) + .5*math.cos(p)
    wx = .869*math.cos(a) + .5*math.sin(p) + math.sqrt(.569**2 - dz**2 - .02**2)
    phases = rep(dict(a=start[0],p=end[0]), dict(a=start[1],p=end[1]))
    props = [dict(kind='box',center=[.05,0,.18],size=[.48,.55,.36])] if elevated else []
    return dict(seconds=3, keys=dense(pose,phases,72), cam_az=22, cam_el=12, props=props)


def pike_pushup():
    return _pike_rep(False)


def pike_pushup_elevated():
    return _pike_rep(True)


def _wall_press(mode):
    from poses import dense
    # At 180 degrees the chest faces -X. Keep toes against that face, not the back wall.
    props = [dict(kind='box',center=[-.365,0,1.12],size=[.05,.74,2.24])]
    if mode != 'hold':
        props.append(dict(kind='box',center=[.14,0,.02],size=[.32,.28,.04]))

    def pose(d):
        pz = 1.073-.234*d
        px = .02*d
        p = 180-9*d
        hip_x = px-.03*math.sin(math.radians(9*d))
        az = pz+.03+math.sqrt(.869**2-(hip_x+.12)**2)
        return base_pose(pelvis=[px,0,pz],p1=p,p2=p,
            **both(ankle=[-.12,.08,az],foot=[-1,0,0],knee=[-.28,.8,0],
                   wrist=[0,.21,.035],elbow=[-1,.42,0],hand=[1,0,0],palm=[0,0,-1],grip=0))

    amplitude = .009 if mode == 'hold' else 1
    seconds = 3
    keys = dense(pose, rep(dict(d=0),dict(d=amplitude)),seconds*24)
    return dict(seconds=seconds,keys=keys,cam_az=16,cam_el=6,props=props)


def wall_handstand_hold():
    return _wall_press('hold')


def _inv(px, pz, p, ax=-0.20, az=1.97, wx=-0.20, wy=0.20):
    """Inverted body: hands on the floor, feet on the wall, belly to the wall (wall face at x = 0)."""
    return base_pose(pelvis=[px, 0.0, pz], p1=p, p2=p, hp=0,
                     **both(ankle=[ax, 0.08, az], foot=[1, 0, 0], knee=[1, 0, 0], wrist=[wx, wy, 0.035],
                            elbow=[0, 1, 0], hand=[1, 0, 0], palm=[0, 0, -1], grip=0.0))


def _wall_props():
    return [dict(kind="box", center=[0.025, 0, 1.2], size=[0.05, 1.6, 2.4])]


def hspu_wall_negative():
    """Chest-to-wall negative: 4 s down to the mat, tuck the feet down to the floor while the
    weight stays on head and hands, straighten the arms with the feet loaded, hop back up."""
    from poses import ease, lerp, solve
    face, ankle_x, n = -.56, -.34, 216
    props = [dict(kind='box', center=[face-.025, 0, 1.12], size=[.05, .74, 2.24]),
             dict(kind='box', center=[.16, 0, .02], size=[.30, .27, .04])]

    def track(f, points):
        for (a, x), (b, y) in zip(points, points[1:]):
            if f <= b:
                return lerp(x, y, ease((f-a)/(b-a)))
        return points[-1][1]

    def trunk(sx, sz, p):
        a = math.radians(p)
        u = [math.sin(a), 0, math.cos(a)]
        return [sx-.47*u[0], 0, sz-.47*u[2]], u

    def crown_height(sx, p):
        # Shoulder height that puts the crown on the mat with an upright neck.
        P, _ = trunk(sx, 0, p)
        k = base_pose(pelvis=P, p1=p, p2=p, hp=180-p)
        return .04+.118-solve(k, {})['head'][2]

    def pose(f):
        down = track(f, [(0, 0), (4, 0), (100, 1), (156, 1), (172, 0), (n, 0)])
        p = track(f, [(0, 166), (4, 166), (100, 161), (108, 161), (140, 148), (156, 129), (172, 130), (176, 131), (211, 166), (n, 166)])
        sx = track(f, [(0, 0), (4, 0), (100, .13), (156, .13), (172, .10), (180, .10), (211, 0), (n, 0)])
        sz = lerp(.035+math.sqrt(.568**2-.03**2-sx**2), crown_height(.13, p), down)
        P, u = trunk(sx, sz, p)
        k = base_pose(pelvis=P, p1=p, p2=p, hp=(180-p)*down,
                      **both(wrist=[0, .21, .035], elbow=[-1, .42, .2], hand=[1, 0, 0], palm=[0, 0, -1], grip=0))
        for side, sg, lag in (('r', -1, 0), ('l', 1, 5)):
            q = track(f, [(0, 0), (108+lag, 0), (144+lag, 1), (172+lag, 1), (210+lag, 0), (n, 0)])
            hip = [P[0]-.03*u[0], sg*.09, P[2]-.03*u[2]]
            wall_z = math.sqrt(.8685**2-(ankle_x-hip[0])**2)
            ax, az, ay = ankle_x-hip[0], wall_z, 0
            bx, bz, by = -.27-hip[0], .08-hip[2], .05
            # Swing the folded leg past the trunk on the belly side: polar path round the hip.
            t0, t1 = math.atan2(ax, az), math.atan2(bx, bz)
            if t1 > 0:
                t1 -= 2*math.pi
            t = lerp(t0, t1, q)
            r = lerp(math.hypot(ax, az), math.hypot(bx, bz), q) - .42*math.sin(math.pi*q)
            # The folded shin passes in front of the wall, never through it.
            room = hip[0]-(face+.06)
            if r*math.sin(-t) > room and 0 < q < 1:
                r = room/math.sin(-t)
            dx, dz = r*math.sin(t), r*math.cos(t)
            k['ankle_'+side] = [hip[0]+dx, hip[1]+sg*lerp(ay, by, q), hip[2]+dz]
            k['knee_'+side] = [-dz, sg*(1.5*math.sin(math.pi*q)+.25*q)*math.hypot(dx, dz), dx]
            # Toes on the wall / flat on the floor at the ends, pointed along the shin in between.
            a = lerp(-math.pi*(1-q), -1.5*math.pi-t+.2, min(1, 1.6*math.sin(math.pi*q)))
            fx, fz = math.cos(a), math.sin(a)
            limit = (face+.015-k['ankle_'+side][0])/.20
            fy = 0
            if fx < limit:
                # Turn the toes outward while they pass close to the wall.
                fx, fz = limit, fz*min(1, math.sqrt(1-limit**2))
                fy = sg*math.sqrt(max(0, 1-fx*fx-fz*fz))
            k['foot_'+side] = [fx, fy, fz]
        return k

    return dict(seconds=n/24, keys=[(f/n, pose(f)) for f in range(n)], interpolation='continuous',
                cam_az=20, cam_el=8, props=props)


def hspu_wall():
    return _wall_press('full')


EXERCISES = {
    "pushup-standard": pushup_standard,
    "pushup-knee": pushup_knee,
    "pushup-incline": pushup_incline,
    "pushup-incline-high": pushup_incline_high,
    "pushup-wall": pushup_wall,
    "pushup-diamond": pushup_diamond,
    "pushup-archer": pushup_archer,
    "pushup-one-arm-negative": pushup_one_arm_negative,
    "pushup-one-arm": pushup_one_arm,
    "planche-lean": planche_lean,
    "planche-tuck": planche_tuck,
    "planche-adv-tuck": planche_adv_tuck,
    "dip-support-hold": dip_support_hold,
    "dip-negative": dip_negative,
    "pike-pushup": pike_pushup,
    "pike-pushup-elevated": pike_pushup_elevated,
    "wall-handstand-hold": wall_handstand_hold,
    "hspu-wall-negative": hspu_wall_negative,
    "hspu-wall": hspu_wall,
}