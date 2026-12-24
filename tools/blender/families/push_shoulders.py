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
    top = _stand_line(-1.15, 60, 0.10, 1.25)
    bottom = _stand_line(-1.15, 44, 0.10, 1.25)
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
        props.append(dict(kind='box',center=[-.14,0,.02],size=[.32,.28,.04]))

    def pose(d):
        pz = 1.073-.234*d
        px = -.06*d
        p = 180+6*d
        hip_x = px+.03*math.sin(math.radians(6*d))
        az = pz+.03+math.sqrt(.869**2-(hip_x+.12)**2)
        return base_pose(pelvis=[px,0,pz],p1=p,p2=p,
            **both(ankle=[-.12,.08,az],foot=[-1,0,0],knee=[-.28,.8,0],
                   wrist=[0,.21,.035],elbow=[1,.42,0],hand=[-1,0,0],palm=[0,0,-1],grip=0))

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
    from poses import ease, lerp

    # A vertical neck puts the crown .138 below the head centre in render.py.
    # Pivot around it during the dismount. Only lift off once both feet land.
    def pose(f):
        def phase(start, end):
            return ease(max(0, min(1, (f-start)/(end-start))))

        down = phase(0, 96)
        fold = phase(108, 150)
        unload = phase(151, 169)
        climb = phase(174, 211)
        p1 = 164 - 56*fold - 3*unload + 59*climb
        p2 = 164 - 19*fold - 23*unload + 42*climb
        a, b = math.radians(p1), math.radians(p2)
        # The neck stays upright over the pad; once unloaded it follows the chest.
        sx = -.10*down - .03*fold + .13*unload
        sz = lerp(.602, .178+.199+.03*math.cos(b)*-1, down)
        sz = lerp(sz, .602, unload)
        px = sx - .23*math.sin(b) - .24*math.sin(a)
        pz = sz - .23*math.cos(b) - .24*math.cos(a)
        k = base_pose(pelvis=[px, 0, pz], p1=p1, p2=p2, hp=(180-p2)*down*(1-unload),
            **both(wrist=[0, .23, .035], elbow=[1, .54, 0], hand=[-1, 0, 0],
                   palm=[0, 0, -1], grip=0))
        for side, delay in [('r', 0), ('l', 9)]:
            sign = 1 if side == 'l' else -1
            # Alternate toe plants. Lift the moving foot off the wall between
            # rungs; reverse the foot angle around the corner onto the floor.
            z = 1.945
            lift = 0
            for start, end, target in [(0, 24, 1.887), (48, 72, 1.744),
                                       (96, 105, 1.22), (114, 123, .70), (132, 141, .21),
                                       (169, 178, .82), (187, 196, 1.48), (205, 214, 1.945)]:
                offset = (0 if side == 'r' else 24) if start < 96 else delay
                if start >= 169:
                    offset = 9-delay
                t = phase(start+offset, end+offset)
                z = lerp(z, target, t)
                lift += math.sin(math.pi*t)
            ground = phase(132+delay, 141+delay) - phase(178-delay, 187-delay)
            angle = math.acos(-.31225)*ground
            k['ankle_'+side] = [-.39 + .07*lift - .09*ground, sign*(.09+.08*fold*(1-climb)), z]
            k['foot_'+side] = [-math.cos(angle), 0, -math.sin(angle)]
            k['knee_'+side] = [-.63 + 1.6*fold*(1-climb), sign, -.15]
        return k

    props = [dict(kind='box', center=[-.615, 0, 1.07], size=[.05, .80, 2.14]),
             dict(kind='box', center=[-.09, 0, .02], size=[.30, .27, .04])]
    return dict(seconds=9, keys=[(f/216, pose(f)) for f in range(216)],
                cam_az=18, cam_el=7, props=props)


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