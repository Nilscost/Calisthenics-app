"""Warm-up and weighted exercises (tools/blender/POSES.md, HAIKU-TASK.md).

Structure follows families/squat_lowerlegs.py (squat-air). Numbers are copied from the finished exercises:
squats from squat_lowerlegs.py, hinges and bridges from hips_back.py, push-ups and dips from push_shoulders.py,
hangs and rows from pull_row.py, dead bug from core.py.

Facing: lying face up p = -90 (head toward -X); face down p = +90 (head toward +X).
Weighted vests use a rod-built padded back panel and shoulder straps.
"""
import math

from poses import base_pose, both, dense, pt, rep

FLOOR_WRIST_Z = 0.035
BAR_Z = 2.30
WRIST_BAR = BAR_Z - 0.065
HANG = (1.205, -0.04, -3.0, -6.0)  # pelvis z, pelvis x, p1, p2
TOP = (1.74, -0.10, 2.0, -6.0)
FLAT_PALM = dict(palm_l=[0, 0, -1], palm_r=[0, 0, -1], grip_l=0.0, grip_r=0.0)


def _feet_flat(ax=0.0):
    """Both feet flat, shoulder width (as squat-air)."""
    return both(ankle=[ax, 0.14, 0.08], foot=[1, 0.25, 0], knee=[1, 0.25, 0])


def _hinge_legs():
    """Both feet flat under the hips; knees straight at the top (pelvis 0.975)."""
    return dict(ankle_l=[0.0, 0.10, 0.08], ankle_r=[0.0, -0.10, 0.08],
                knee_l=[1, 0, 0], knee_r=[1, 0, 0], foot_l=[1, 0, 0], foot_r=[1, 0, 0])


def _feet(ax, ay=0.10, knee=(1.0, 0.0, 0.3)):
    """Both feet flat on the floor in front of the body (world targets)."""
    return dict(ankle_l=[ax, ay, 0.08], ankle_r=[ax, -ay, 0.08], knee_l=list(knee), knee_r=list(knee),
                foot_l=[1, 0, 0], foot_r=[1, 0, 0])


def _lie(pz=0.11, **over):
    """Lying face up, pelvis on the floor (lying pelvis z 0.11)."""
    k = dict(p1=-90, p2=-90, hp=0, hand_l=[-1, 0, 0], hand_r=[-1, 0, 0])
    k.update(over)
    return base_pose(pelvis=[0.0, 0.0, pz], **k)


def _hands(x=-0.045, grip=0.25, wz=WRIST_BAR, palm=(1, 0, 0), hand=(0, 0, 1), elbow=(0.35, 1.0, -0.2)):
    """Both hands on the bar as world targets (same fields in every key)."""
    return dict(wrist_l=[x, grip, wz], wrist_r=[x, -grip, wz],
                palm_l=list(palm), palm_r=list(palm), hand_l=list(hand), hand_r=list(hand),
                grip_l=0.95, grip_r=0.95,
                elbow_l=list(elbow), elbow_r=[elbow[0], -elbow[1], elbow[2]])


def _hang_legs(fwd=0.06):
    """Feet hang free, toes down, legs nearly straight (knee about 170): nothing touches the floor."""
    return dict(ankle_l_rel=[fwd, -0.01, -0.865], ankle_r_rel=[fwd, 0.01, -0.865],
                knee_l=[1, 0, 0], knee_r=[1, 0, 0], foot_l=[0.45, 0, -1], foot_r=[0.45, 0, -1])


def _pose(pz, px, p1, p2, *parts, **extra):
    fields = {}
    for part in parts:
        fields.update(part)
    fields.update(extra)
    return base_pose(pelvis=[px, 0.0, pz], p1=p1, p2=p2, **fields)


def _bar():
    return dict(kind="bar", z=BAR_Z, half=0.65, r=0.017)


def _rails():
    rails = []
    for y in (-.25, .25):
        rails.append(dict(kind="rod", a=[-.38, y, 1], b=[.38, y, 1], r=.022))
        for x in (-.35, .35):
            rails.append(dict(kind="rod", a=[x, y, 0], b=[x, y, 1], r=.02))
    return rails


def _support(q):
    # Near vertical forearms at depth, shoulder still slightly above elbow.
    return _pose(1.144 - .242*q, -.02 + .164*q, 2 + 18*q, 2 + 18*q,
                 both(wrist=[0, .25, 1.05], elbow=[-1, .24, 0], hand=[1, 0, 0],
                      palm=[0, 0, -1], grip=.94, knee=[1, 0, 0],
                      ankle_rel=[-.32, 0, -.61], foot=[.4, 0, -1]))


def _vest(prone=False):
    # Quilted back panel and shoulder straps made of joint-following rods.
    dx, dz = (0, .114) if prone else (-.107, .038)
    panel = [dict(kind="rod", a=pt("spine", (dx, y, dz)),
                  b=pt("chest", (dx, y, dz)), r=.034) for y in (-.09, -.03, .03, .09)]
    for y in (-.11, .11):
        panel.append(dict(kind="rod", a=pt("chest", (dx, y, dz)),
                          b=pt("chest", (.08, y, -.085) if prone else (.085, y, .038)), r=.026))
    return panel


def _pass_through(half, radius):
    # Hold a constant span. The first 20 degrees clear the hips on the return.
    dy = half - .18
    span = math.sqrt(.5698**2 - dy**2)

    def key(angle):
        a = math.radians(angle)
        s, c = math.sin(a), math.cos(a)
        # Rotate the pinch points with the palms, keeping the hand spacing fixed.
        depth = .017 + radius
        grip_point = [(span + .076)*s - depth*c, half, 1.448 - (span + .076)*c - depth*s]
        return base_pose(pelvis=[0, 0, .978], p1=0, p2=0,
                         **both(wrist_rel=[span*s, dy, -span*c], hand=[s, 0, -c],
                                palm=[-c, 0, -s], grip=1., grip_offset=grip_point, elbow=[c, .2, s]))
    rod = dict(kind="rod", a=pt("grip_offset_l", (0,.045,0)), b=pt("grip_offset_r", (0,-.045,0)), r=radius)
    return dict(seconds=5, keys=dense(key, rep(dict(angle=20), dict(angle=314)), 120),
                cam_az=29, cam_el=9, props=[rod])


def shoulder_band():
    return _pass_through(.51, .012)


def shoulder_towel():
    return _pass_through(.54, .022)


def squat_sky_reach():
    # Clear the face on the way up and extend only as the hips finish rising.
    def key(q):
        a = math.radians(76 - 76*q)
        length = .546 - .194*q
        return _pose(.975 - .575*q, -.24*q, 34*q, 34*q, _feet_flat(),
                     both(wrist_rel=[length*math.cos(a), -.16, length*math.sin(a)],
                          hand=[math.cos(a), 0, math.sin(a)], palm=[0, -1, 0],
                          elbow=[-.6, .65, -1], grip=0), hp=-34 + 18*q)
    return dict(seconds=3.6, keys=dense(key, rep(dict(q=0), dict(q=1)), 86),
                cam_az=32, cam_el=8, props=[])


def wrist_prep():
    # Rotate the thigh about the kneeling contact, solving torso pitch to preserve arm reach.
    def key(q):
        hx = -.10 + .14*q
        hz = .055 + math.sqrt(.44**2 - hx**2)
        dx, dz = .47 - hx, FLOOR_WRIST_Z - hz
        d = math.hypot(dx, dz)
        a = math.atan2(dz, dx) + math.acos((d*d + .5**2 - .569**2)/d)
        p = 90 - math.degrees(a)
        return _pose(hz + .03*math.sin(a), hx + .03*math.cos(a), p, p,
                     both(ankle=[-.43, .09, .055], foot=[-1, 0, 0], knee=[0, 0, -1],
                          wrist=[.47, .18, FLOOR_WRIST_Z], hand=[1, 0, 0], elbow=[-1, .2, 0]),
                     FLAT_PALM, hp=-6)
    return dict(seconds=4, keys=dense(key, rep(dict(q=0), dict(q=1)), 96),
                cam_az=27, cam_el=17, props=[])


def hinge_easier():
    # Bodyweight hinge, smaller range than rdl_bodyweight: hands slide to mid-thigh, trunk about 40 at the bottom.
    top = base_pose(pelvis=[0.0, 0.0, 0.975], p1=0, p2=5, hp=0, **_hinge_legs(),
                    **both(wrist_rel=[0.03, -0.08, -0.56], palm=[0, -1, 0], hand=[0, 0, -1], grip=0.0,
                           elbow=[0, 1, -0.2]))
    bottom = base_pose(pelvis=[-0.10, 0.0, 0.93], p1=40, p2=45, hp=0, **_hinge_legs(),
                       **both(wrist_rel=[-0.08, -0.08, -0.55], palm=[0, -1, 0], hand=[0, 0, -1], grip=0.0,
                              elbow=[0, 1, -0.2]))
    return dict(seconds=3.5, keys=rep(top, bottom), cam_az=35, cam_el=12, props=[])


def squat_chair():
    # Easier squat: sit back onto a chair seat (45 cm), heels down; top standing with knees straight.
    chair = dict(kind="chair", x=-0.25, seat=0.45)
    top = base_pose(pelvis=[0.07, 0.0, 0.975], **_feet_flat(0.15),
                    **both(wrist_rel=[0.05, 0, -0.565], elbow=[-0.5, 0.5, 0], hand=[0, 0, -1]))
    bottom = base_pose(pelvis=[-0.25, 0.0, 0.56], p1=25, p2=30, hp=-5, **_feet_flat(0.15),
                       **both(wrist_rel=[0.50, 0, -0.05], elbow=[0, 1, -1], hand=[1, 0, 0]))
    return dict(seconds=3.0, keys=rep(top, bottom), cam_az=35, cam_el=10, props=[chair])


# --- warm-up: core, pulls, support ----------------------------------------------

def dead_bug_easy():
    # Alternate sides via a true tabletop reset; extend the shin as the thigh lowers.
    def key(right, left):
        pose = _lie()
        for side, reach, leg in (("r", right, left), ("l", left, right)):
            a = math.radians(82*reach)
            b = math.radians(82*leg)
            pose["wrist_" + side + "_rel"] = [-.569*math.sin(a), 0, .569*math.cos(a)]
            pose["hand_" + side] = [-math.sin(a), 0, math.cos(a)]
            pose["elbow_" + side] = [math.cos(a), 0, math.sin(a)]
            pose.pop("ankle_" + side)
            pose["ankle_" + side + "_rel"] = [.44*math.sin(b) + .43, 0, .44*math.cos(b)]
            pose["knee_" + side] = [0, 0, 1]
            pose["foot_" + side] = [.5, 0, 1]
        return pose
    rest = dict(right=0, left=0)
    keys = [(0, rest), (.24, dict(right=1, left=0)), (.5, rest), (.74, dict(right=0, left=1))]
    return dict(seconds=7, keys=dense(key, keys, 168), cam_az=26, cam_el=18, props=[])


def arch_hang_feet_up():
    # Fix the wrists and solve pelvis height from locked arms and scapular depression.
    def key(q):
        a, b = math.radians(10*q), math.radians(-13*q)
        length = .25 - .045*q
        x = -.045 + .135*q
        z = WRIST_BAR - math.sqrt(.5698**2 - .07**2 - (.135*q)**2)
        return _pose(z - .24*math.cos(a) - length*math.cos(b),
                     x - .24*math.sin(a) - length*math.sin(b), 10*q, -13*q,
                     _hands(), _hang_legs(.02 - .08*q),
                     both(shoulder_offset=[0, 0, length-.23]), hp=-4)
    return dict(seconds=3.2, keys=dense(key, rep(dict(q=0), dict(q=1)), 80),
                cam_az=18, cam_el=6, props=[_bar()])


def support_hold_legs_back():
    return dict(seconds=3, keys=rep(_support(0), _support(.009)),
                cam_az=26, cam_el=8, props=_rails())


def goblet_squat():
    # Build an upright dumbbell: the stock weight prop always lies along Y.
    def section(z1, z2, radius):
        return dict(kind="rod", a=pt("wrist_r", (.052, .065, z1)),
                    b=pt("wrist_r", (.052, .065, z2)), r=radius)
    props = [section(-.139, .055, .017), section(.04, .085, .062), section(-.16, -.115, .062)]

    def key(q):
        return _pose(.972 - .509*q, -.205*q, 21*q, 21*q,
                     both(ankle=[0, .19, .078], knee=[1, .42, 0], foot=[1, .42, 0],
                          wrist_rel=[.14, -.115, -.072], hand=[.8, -.55, .3], palm=[0, -1, .45],
                          grip=.7, elbow=[.25, .1, -1]), hp=-6*q)
    return dict(seconds=3.5, keys=rep(key(0), key(1)), cam_az=39, cam_el=9, props=props)


def _barbell(x, z):
    # Offset from each wrist to the grip centre. Short thick cylinders read as plates.
    def point(y):
        return pt("wrist_l" if y > 0 else "wrist_r", (x, y, z))
    return [dict(kind="rod", a=point(-.49), b=point(.49), r=.016)] + [
        dict(kind="rod", a=point(s*.34), b=point(s*.405), r=.125) for s in (-1, 1)]


def _loaded_hinge(single=False, bar=False):
    def key(q):
        pitch = (72 if single else 68) * q
        a = math.radians(pitch)
        # The bar tracks just in front of the shin; dumbbells straddle the knees.
        x = -(.145 if single else .225)*q
        z = .971 - (.057 if single else .09)*q
        dx = (.132 if bar else .09) - x - .47*math.sin(a)
        dy = .063 if bar else .075
        dz = -math.sqrt(.5698**2 - dx**2 - dy**2)
        arms = both(wrist_rel=[dx, dy, dz], elbow=[-1, .2, 0],
                    palm=[-1, 0, 0], hand=[0, 0, -1], grip=.92)
        legs = _hinge_legs()
        if single:
            b = math.radians(23 + 53*q)
            del legs["ankle_l"]
            legs.update(ankle_r=[0, -.04, .08], ankle_l_rel=[-.8698*math.sin(b), 0, -.8698*math.cos(b)],
                        knee_l=[math.cos(b), 0, -math.sin(b)], foot_l=[math.cos(b), 0, -math.sin(b)])
        return _pose(z, x, pitch, pitch, arms, legs)
    props = _barbell(0, -.076) if bar else [
        dict(kind="weight", type="dumbbell", joint="wrist_" + side) for side in "lr"]
    return dict(seconds=3.8, keys=dense(key, rep(dict(q=0), dict(q=1)), 96),
                cam_az=26, cam_el=9, props=props)


def dumbbell_rdl():
    return _loaded_hinge()


def dumbbell_single_leg_rdl():
    return _loaded_hinge(single=True)


def weighted_glute_bridge():
    # Shoulder pivot stays on the mat. The horizontal dumbbell follows both hands.
    def key(angle):
        a = math.radians(angle)
        x = -.41 + .47*math.cos(a)
        z = .115 + .47*math.sin(a)
        return _pose(z, x, -90-angle, -90-angle, _feet(.46),
                     both(wrist=[x-.061, .064, z+.158], hand=[1, 0, -.3], palm=[0, 0, -1],
                          grip=.75, elbow=[0, 1, -.25]), hp=angle)
    db = dict(kind="weight", type="dumbbell", joint="pelvis", off=[0, 0, .209])
    return dict(seconds=3.6, keys=dense(key, rep(dict(angle=0), dict(angle=24)), 88),
                cam_az=22, cam_el=12, props=[db])


def dumbbell_row():
    # Hand-only bench support with a staggered stance. Draw the near elbow up and back.
    bench = dict(kind="box", center=[.61, .26, .225], size=[.48, .32, .45])
    db = dict(kind="weight", type="dumbbell", joint="wrist_r")

    def key(q):
        a = math.radians(111*q)
        return base_pose(pelvis=[-.17, 0, .838], p1=73, p2=73,
                         ankle_l=[.11, .14, .08], ankle_r=[-.38, -.15, .08],
                         wrist_l=[.53, .25, .485], palm_l=[0, 0, -1], hand_l=[1, 0, 0], grip_l=0,
                         wrist_r_rel=[-.30*math.sin(a), -.048, -.30*math.cos(a)-.267],
                         elbow_r=[-1, -.26, .12], palm_r=[-1, 0, 0], hand_r=[0, 0, -1], grip_r=.92)
    return dict(seconds=3.5, keys=dense(key, rep(dict(q=0), dict(q=1)), 84),
                cam_az=17, cam_el=14, props=[bench, db])


def barbell_squat():
    def key(q):
        a = math.radians(35*q)
        # Bar sits on the upper traps rather than passing through the neck.
        return _pose(.975 - .471*q, .063 - .27*q, 35*q, 35*q, _feet_flat(),
                     both(wrist_rel=[-.105*math.cos(a)+.06, .178, .105*math.sin(a)-.052],
                          hand=[-.06, 0, .052], palm=[-1, 0, 0], grip=.93, elbow=[-.35, 1, -1]),
                     hp=-12*q)
    return dict(seconds=3.5, keys=dense(key, rep(dict(q=0), dict(q=1)), 84),
                cam_az=32, cam_el=10, props=_barbell(-.06, .052))


def barbell_rdl():
    return _loaded_hinge(bar=True)


def weighted_pushup():
    # Pivot a rigid plank about planted toes, with the shoulders slightly ahead of the wrists.
    def key(a):
        rad = math.radians(a)
        return base_pose(pelvis=[-1.10 + .8998*math.cos(rad), 0, .189 + .8998*math.sin(rad)],
                         p1=90-a, p2=90-a, hp=-6,
                         **both(ankle=[-1.1, .09, .189], foot=[.55, 0, -.835], knee=[0, 0, -1],
                                wrist=[.115, .28, .035], elbow=[-1, .72, .2],
                                hand=[1, 0, 0], palm=[0, 0, -1], grip=0))
    return dict(seconds=3, keys=dense(key, rep(dict(a=16.85), dict(a=-2.7)), 72),
                cam_az=24, cam_el=12, props=_vest(prone=True))


def weighted_pullup():
    # Keep the face behind the bar as the chin rises above it.
    legs = _hang_legs()
    hang = _pose(1.206, -.04, -3, -6, _hands(), legs)
    top = _pose(1.735, -.095, -3, -7, _hands(), legs, hp=-8)
    return dict(seconds=3.6, keys=rep(hang, top), cam_az=27, cam_el=7,
                props=[_bar()] + _vest())


def weighted_dip():
    return dict(seconds=3.2, keys=rep(_support(0), _support(1)), cam_az=24, cam_el=7,
                props=_rails() + _vest())


def weighted_squat():
    # Squat as squat-air with a load on the chest (vest approximation); thighs about parallel at the bottom.
    top = base_pose(pelvis=[0.0, 0.0, 0.975], **_feet_flat(0.0),
                    **both(wrist_rel=[0.05, 0.0, -0.565], hand=[0, 0, -1]))
    bottom = base_pose(pelvis=[-0.25, 0.0, 0.50], p1=35, p2=40, hp=-15, **_feet_flat(0.0),
                       **both(wrist_rel=[0.56, 0.0, -0.05], elbow=[0, 0.3, -1], hand=[1, 0, 0]))
    return dict(seconds=3.0, keys=rep(top, bottom), cam_az=35, cam_el=8, props=_vest())


EXERCISES = {
    "warmup-shoulder-band": shoulder_band,
    "warmup-shoulder-towel": shoulder_towel,
    "warmup-squat-sky-reach": squat_sky_reach,
    "warmup-wrist-prep": wrist_prep,
    "warmup-dead-bug": dead_bug_easy,
    "warmup-arch-hang": arch_hang_feet_up,
    "warmup-support-hold": support_hold_legs_back,
    "warmup-squat-easier": squat_chair,
    "warmup-hinge-easier": hinge_easier,
    "goblet-squat": goblet_squat,
    "dumbbell-rdl": dumbbell_rdl,
    "dumbbell-single-leg-rdl": dumbbell_single_leg_rdl,
    "weighted-glute-bridge": weighted_glute_bridge,
    "dumbbell-row": dumbbell_row,
    "barbell-squat": barbell_squat,
    "barbell-rdl": barbell_rdl,
    "weighted-pushup": weighted_pushup,
    "weighted-pullup": weighted_pullup,
    "weighted-dip": weighted_dip,
    "weighted-squat": weighted_squat,
}