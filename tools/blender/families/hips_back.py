"""Hip, back and posterior-chain exercises (tools/blender/POSES.md, HAIKU-TASK.md).

Lying face up (bridges, slides): p = -90, head toward -X. Lying face down (superman, arch,
reverse hyperextension): p = +90, head toward +X. Floor contacts: ankle 0.08, wrist 0.035, lying pelvis 0.11.
"""

import math

from poses import base_pose, both, dense, pt, rep

FLOOR_WRIST_Z = 0.035
FLAT_PALM = dict(palm_l=[0, 0, -1], palm_r=[0, 0, -1], grip_l=0.0, grip_r=0.0)


def _sides(x, y=0.25):
    """Both hands flat on the floor beside the body, fingers toward the feet (world targets)."""
    return dict(wrist_l=[x, y, FLOOR_WRIST_Z], wrist_r=[x, -y, FLOOR_WRIST_Z], hand_l=[1, 0, 0], hand_r=[1, 0, 0],
                elbow_l=[0, 1, 0.4], elbow_r=[0, -1, 0.4], **FLAT_PALM)


def _feet(ax, ay=0.10, knee=(1.0, 0.0, 0.3)):
    """Both feet flat on the floor in front of the body (world targets)."""
    return dict(ankle_l=[ax, ay, 0.08], ankle_r=[ax, -ay, 0.08], knee_l=list(knee), knee_r=list(knee),
                foot_l=[1, 0, 0], foot_r=[1, 0, 0])


def _right_foot(ax):
    """Only the right foot on the floor (working side); the left leg is set separately."""
    return dict(ankle_r=[ax, -0.10, 0.08], knee_r=[1, 0, 0.3], foot_r=[1, 0, 0])


def _left_leg_up():
    """Left leg straight up toward the ceiling, relative to the hip."""
    return dict(ankle_l_rel=[0.0, 0.01, 0.84], knee_l=[1, 0, 0], foot_l=[1, 0, 0])


def _prone_legs(z, x=-0.88):
    """Legs straight out behind (toward -X), ankles lifted to height z."""
    return dict(ankle_l=[x, 0.10, z], ankle_r=[x, -0.10, z], knee_l=[0, 0, 1], knee_r=[0, 0, 1],
                foot_l=[-1, 0, 0], foot_r=[-1, 0, 0])


def _overhead(x, y, z):
    """Arms overhead on the floor, palms down, fingers pointing forward (+X)."""
    return dict(wrist_l=[x, y, z], wrist_r=[x, -y, z], palm_l=[0, 0, -1], palm_r=[0, 0, -1],
                hand_l=[1, 0, 0], hand_r=[1, 0, 0], grip_l=0.0, grip_r=0.0,
                elbow_l=[0, 1, 0.3], elbow_r=[0, -1, 0.3])


# --- lying face up: bridges ---------------------------------------------------

def bridge_table():
    # Fixed palms; move the shoulders on a straight-arm arc. The hips
    # travel forward from the seated position until the shins are upright.
    def pose(q):
        a = math.radians(24+66*q)
        sz = .548-.038*q
        sx = -.78+math.sqrt(.569**2-(sz-.035)**2-.02**2)
        return base_pose(pelvis=[sx+.47*math.sin(a), 0, sz-.47*math.cos(a)],
                         p1=-math.degrees(a), p2=-math.degrees(a), hp=18*q,
                         **_sides(-.78, .20), **_feet(.47, knee=(0, 0, 1)))
    return dict(seconds=3.6, keys=dense(pose, rep(dict(q=0), dict(q=1)), 96),
                cam_az=24, cam_el=12, props=[])


def bridge_incline():
    chair = dict(kind='chair', x=-.68, seat=.45)
    arms = both(wrist=[-.50, .185, .485], palm=[0, 0, -1], hand=[1, 0, 0],
                grip=0, elbow=[-1, .32, .34])
    def pose(q):
        return base_pose(pelvis=[-.15+.37*q, 0, .12+.76*q],
                         p1=-12-54*q, p2=-12-78*q, hp=9*q,
                         **arms, **_feet(.51, knee=(.6, 0, 1)))
    return dict(seconds=4., keys=dense(pose, rep(dict(q=0), dict(q=1)), 96),
                cam_az=21, cam_el=12, props=[chair])


def _wheel(head):
    hands = _sides(-.55, .22)
    hands.update(both(elbow=[-1, .36, 1]))
    feet = _feet(.59 if head else .70, knee=(.4, 0, 1))
    def pose(q):
        # Delay neck extension until the shoulders have risen off the mat.
        return base_pose(pelvis=[.10*q, 0, .127+(.447 if head else .588)*q],
                         p1=-90-(25 if head else 10)*q, p2=-90-(40 if head else 30)*q,
                         hp=4*(1-q)-(23 if head else 10)*q*q, **hands, **feet)
    keys = dense(pose, [(0, dict(q=0)), (.32, dict(q=1)), (.49, dict(q=.995)),
                        (.68, dict(q=1)), (.97, dict(q=0))], 120)
    props = [dict(kind='box', center=[-.44, 0, .009], size=[.70, .31, .018])] if head else []
    return dict(seconds=5, keys=keys, cam_az=22, cam_el=10, props=props)


def bridge_head(): return _wheel(True)
def bridge_back(): return _wheel(False)


def bridge_wall_walkdown():
    # Make room for the wheel by stepping out under alternating wall grips.
    wall = dict(kind='box', center=[-.905, 0, 1.2], size=[.05, 1.55, 2.4])
    def pose(x, z, lower, upper, hands, feet, floor=0):
        p = base_pose(pelvis=[x, 0, z], p1=lower, p2=upper, hp=-6 if upper < -94 else 0)
        for i, (side, sign) in enumerate((('r', -1), ('l', 1))):
            hx, hz = hands[i]
            ax, az = feet[i]
            f = 1 if hz == .035 else floor
            p['wrist_'+side] = [hx, sign*.22, hz]
            p['hand_'+side] = [f, 0, (1-f)*(1 if hx > -.8 else -1)]
            p['palm_'+side] = [f-1, 0, -f]
            p['elbow_'+side] = [-f, sign*.7, 1]
            p['grip_'+side] = 0
            p['ankle_'+side] = [ax, sign*.10, az]
            p['knee_'+side] = [1, 0, .65]
        return p
    feet = [(-.48, .08)]*2
    hands = [(-.845, 1.85)]*2
    stages = [pose(-.48, .97, 0, 0, [(-.48, 2.)]*2, feet),
              pose(-.43, .95, -15, -26, hands, feet)]
    # Each row moves one hand or one foot; the other three contacts stay put.
    for x, z, lo, hi, limb, target in [
            (-.39,.93,-19,-32,0,1.49), (-.35,.90,-23,-37,1,1.39),
            (-.32,.88,-25,-40,2,-.02), (-.25,.87,-32,-47,3,.06),
            (-.21,.87,-39,-52,0,1.03), (-.16,.86,-44,-57,1,.92),
            (-.10,.84,-50,-65,2,.37), (-.05,.82,-56,-73,3,.44),
            (.00,.80,-63,-84,0,.58), (.002,.79,-68,-89,1,.48),
            (.05,.76,-76,-96,2,.62), (.07,.73,-84,-104,3,.62),
            (.08,.70,-90,-113,0,.29), (.06,.68,-96,-119,1,.23),
            (.09,.65,-101,-125,0,.035), (.09,.65,-101,-125,1,.035)]:
        if limb < 2:
            hands[limb] = (-.59 if target == .035 else -.845, target)
        else:
            feet[limb-2] = (target, .08)
        stages.append(pose(x, z, lo, hi, hands, feet))
    stages.append(pose(0, .12, -90, -90, hands, feet))
    keys = []
    for a, b in zip(stages, stages[1:]):
        keys.append(a)
        mid = {k: [(x+y)/2 for x,y in zip(v,b[k])] if isinstance(v, list) else (v+b[k])/2
               for k,v in a.items()}
        for side in 'lr':
            if a['ankle_'+side] != b['ankle_'+side]:
                mid['ankle_'+side][2] += .09
            if a['wrist_'+side] != b['wrist_'+side]:
                mid['wrist_'+side][0] += .065
        if a is stages[0]:
            mid.update(both(hand=[0, 1, 0]))
        keys.append(mid)
    cycle = keys+[stages[-1]]+keys[:0:-1]
    return dict(seconds=23., keys=[(i/len(cycle), p) for i,p in enumerate(cycle)],
                cam_az=18, cam_el=10, props=[wall])


# --- lying face down: superman, arch, reverse hyperextension ------------------

def _arch(style):
    # Rotate around the pelvis, not the wrists or feet. Only rocks pitch
    # the whole arc; holds breathe at the top before settling back down.
    def pose(lift, rock):
        k = base_pose(pelvis=[0, 0, .115], p1=90-7*lift-rock,
                      p2=90-14*lift-rock, hp=0, **FLAT_PALM)
        leg = math.radians(8*lift-rock-2)
        for side, sign in (('l', 1), ('r', -1)):
            del k['ankle_'+side]
            k['ankle_'+side+'_rel'] = [-.8699*math.cos(leg), 0, .8699*math.sin(leg)]
            k['foot_'+side] = [-1, 0, math.tan(leg)]
            k['knee_'+side] = [0, 0, -1]
            dy = .32 if style == 'y' else .065
            dz = -.075 + .075*lift + .009*rock
            dx = math.sqrt(.5699**2-dy**2-dz**2)
            if style == 'sides':
                dx = -dx
            k['wrist_'+side+'_rel'] = [dx, sign*dy, dz]
            k['elbow_'+side] = [0, 0, 1]
            k['hand_'+side] = [dx, sign*dy, .015*rock]
        return k

    if style == 'rock':
        phases = [(0, 1, -4), (.5, 1, 4)]
    else:
        phases = [(0, 1, 0), (.18, .96, 0), (.37, 1, 0),
                  (.61, 0, 0), (.73, 0, 0)]
    keys = dense(pose, [(t, dict(lift=l, rock=r)) for t, l, r in phases], 96)
    return dict(seconds=4., keys=keys, cam_az=18, cam_el=16 if style == 'y' else 9, props=[])


def superman_hold():
    return _arch('sides')


def arch_hold_y():
    return _arch('y')


def arch_rocks():
    return _arch('rock')


def reverse_hyperextension():
    bench = dict(kind='box', center=[.48, 0, .475], size=[.90, .50, .95])
    def pose(q):
        a = math.radians(75*(1-q))
        return base_pose(pelvis=[-.04, 0, 1.065], p1=90, p2=90,
                         **both(wrist=[.66, .28, .97], palm=[0, -1, 0], hand=[1, 0, 0],
                                grip=.8, elbow=[-1, .65, .32], knee=[math.sin(a), 0, -math.cos(a)],
                                ankle_rel=[-.8698*math.cos(a), 0, -.8698*math.sin(a)],
                                foot=[-math.cos(a), 0, -math.sin(a)]))
    return dict(seconds=3.6, keys=dense(pose, rep(dict(q=0), dict(q=1)), 96),
                cam_az=-14, cam_el=12, props=[bench])


# --- hinges: deadlift, swing, RDL ---------------------------------------------

def _hinge_legs(right_ax=0.0):
    """Both feet flat under the hips; knees soft (about 160 at the top)."""
    return dict(ankle_l=[right_ax, 0.10, 0.08], ankle_r=[right_ax, -0.10, 0.08],
                knee_l=[1, 0, 0], knee_r=[1, 0, 0], foot_l=[1, 0, 0], foot_r=[1, 0, 0])


def _bell_lift(swing=False, single=False):
    # Renderer places the bell centre 13 cm below the hand midpoint.
    weight = dict(kind='weight', type='kettlebell', joint='wrist_r',
                  off=[0, 0 if single else .045, .02])

    def pose(q):
        pitch = 62*q*q if swing else 70*q
        a = math.radians(pitch)
        x = -.30*math.sin(a)
        z = (.970 if swing else .977) - (.208 if swing else .317)*q*q
        p = base_pose(pelvis=[x, 0, z], p1=pitch, p2=pitch,
                      **_feet(0, .215 if swing else .15, (1, .0, 0)))
        for side, sign in (('l', 1), ('r', -1)):
            p['knee_'+side] = [1, sign*.38, 0]
            # Delay the hinge until the returning bell is near the thighs.
            angle = math.radians(95-137*q if swing else 18*(1-q))
            dy = -.18 if single else -.135
            length = math.sqrt(.5698**2-dy**2)
            p['wrist_'+side+'_rel'] = [length*math.sin(angle), sign*dy, -length*math.cos(angle)]
            p['elbow_'+side] = [-1, sign*.4, .1]
            p['hand_'+side] = [math.sin(angle), 0, -math.cos(angle)]
            p['palm_'+side] = [-math.cos(angle), 0, -math.sin(angle)]
            p['grip_'+side] = .93
        if single:
            p.update(wrist_l_rel=[.34-.67*q, .13, -.38], hand_l=[.34-.67*q, 0, -.38],
                     palm_l=[0, -1, 0], grip_l=.1)
        return p

    keys = dense(pose, rep(dict(q=0), dict(q=1), hold_top=.025, down_end=.55,
                           hold_bottom=.015 if swing else .07), 96)
    return dict(seconds=1.65 if swing else 3.5, keys=keys, cam_az=22, cam_el=9, props=[weight])


def kettlebell_deadlift():
    return _bell_lift()


def kettlebell_swing():
    return _bell_lift(True)


def kettlebell_swing_one_arm():
    return _bell_lift(True, True)


def _unloaded_hinge(single):
    # Fix knee flexion by moving the hip on a circle about the ankle.
    def pose(q):
        pitch = (85 if single else 77) * q
        a = math.radians(pitch)
        x = -(.115 if single else .215) * math.sin(a)
        z = .076 + math.sqrt(.855 ** 2 - x ** 2)
        pelvis = [x + .03 * math.sin(a), -.075 if single else 0, z + .03 * math.cos(a)]
        legs = _feet(0, .09, (1, 0, 0))
        legs.update(ankle_r=[0, -.165 if single else -.09, .076], ankle_l=[0, .09, .076])
        if single:
            # Start just off the floor; finish in line with the trunk.
            b = math.radians(16 + 69 * q)
            del legs['ankle_l']
            legs.update(ankle_l_rel=[-.8699 * math.sin(b), 0, -.8699 * math.cos(b)],
                        foot_l=[math.cos(a), 0, -math.sin(a)])
        return base_pose(pelvis=pelvis, p1=pitch, p2=pitch, hp=0, **legs,
                         wrist_l_rel=[0, .02, -.569], wrist_r_rel=[0, -.02, -.569],
                         elbow_l=[-1, 0, 0], elbow_r=[-1, 0, 0],
                         hand_l=[0, 0, -1], hand_r=[0, 0, -1])
    keys = dense(pose, rep(dict(q=0), dict(q=1), down_end=.54), steps=96)
    return dict(seconds=4, keys=keys, cam_az=13, cam_el=5, props=[])


def rdl_bodyweight():
    return _unloaded_hinge(False)


def jefferson_curl():
    # Unloaded standing roll-down: the head tucks first, then the trunk folds, knees stay soft.
    def key(p1, p2, hp):
        a = math.radians(p1)
        x = -.14*math.sin(a)
        z = .08+math.sqrt(.852**2-x**2)
        return base_pose(pelvis=[x+.03*math.sin(a), 0, z+.03*math.cos(a)], p1=p1, p2=p2, hp=hp,
                         wrist_l_rel=[0.02, 0.10, -0.56], wrist_r_rel=[0.02, -0.10, -0.56],
                         elbow_l=[-1, 0.4, 0], elbow_r=[-1, -0.4, 0],
                         palm_l=[0, 0, -1], palm_r=[0, 0, -1], grip_l=0.0, grip_r=0.0,
                         ankle_l=[0.0, 0.10, 0.08], ankle_r=[0.0, -0.10, 0.08],
                         knee_l=[1, 0, 0.3], knee_r=[1, 0, 0.3], foot_l=[1, 0, 0], foot_r=[1, 0, 0])
    upright = key(0, 0, 0)
    chin_tuck = key(0, 8, 22)
    roll = key(37, 63, 24)
    bottom = key(81, 137, 22)
    return dict(seconds=6., keys=[(0, upright), (.09, chin_tuck), (.27, roll),
                                 (.46, bottom), (.54, bottom), (.73, roll), (.91, chin_tuck)],
                interpolation='continuous', cam_az=18, cam_el=10, props=[])


def kettlebell_single_leg_rdl():
    spec = _unloaded_hinge(True)
    for _, p in spec['keys']:
        p.update(grip_l=.93, palm_l=[0, -1, 0], wrist_l_rel=[0, -.08, -.564])
    spec.update(cam_az=30, props=[dict(kind='weight', type='kettlebell', joint='wrist_l', off=[0, 0, .02])])
    return spec


def single_leg_deadlift():
    return _unloaded_hinge(True)



# --- nordic curls (kneeling, heels anchored) ----------------------------------

def _nordic(banded=False, catch=False):
    # Padded knee pivot and a low hold-down roller above both ankles.
    props = [dict(kind="box", center=[-.22, 0, .012], size=[.90, .69, .024]),
             dict(kind="rod", a=[-.40, -.25, .161], b=[-.40, .25, .161], r=.04)]
    for sign in (-1, 1):
        props.append(dict(kind="box", center=[-.40, sign * .25, .081], size=[.09, .04, .162]))
    if banded:
        props.append(dict(kind="bar", x=.49, z=1.68, half=.54, r=.018))
        for sign, side in ((1, 'l'), (-1, 'r')):
            props.append(dict(kind="rod", a=[.49, sign * .34, 1.68], b=pt('wrist_' + side), r=.008))

    def pose(q):
        pitch = (82 if catch else 73) * q
        s, c = math.sin(math.radians(pitch)), math.cos(math.radians(pitch))
        # Hold the band loops at the heel of each hand so palms can open to catch.
        reach = max(0, (q - .6) / .4) if catch else 0
        reach = reach ** 2 * (3 - 2 * reach)
        dx = .24 * c - .095 * s + .34 * reach
        dz = -.24 * s - .095 * c
        if catch:
            dz += reach * (.035 - (.08 + .94 * c) - dz)
        return base_pose(pelvis=[.47 * s, 0, .08 + .47 * c], p1=pitch, p2=pitch, hp=0,
                         **both(ankle=[-.4295, .09, .102], foot=[-1, 0, 0], knee=[1, 0, -1],
                                wrist_rel=[dx, .035, dz], elbow=[-1, .65, .25],
                                hand=[.4 + .6 * q, 0, 1 - q], palm=[1 - q, 0, -.4 - .6 * q],
                                grip=(.80 if banded else .35) * (1 - reach)))
    seconds = 5.5 if catch else 4.5
    keys = dense(pose, rep(dict(q=0), dict(q=1), hold_top=.05,
                           down_end=.67 if catch else .56, hold_bottom=.06), int(24 * seconds))
    return dict(seconds=seconds, keys=keys, cam_az=16, cam_el=9, props=props)


def nordic_curl():
    return _nordic()


def nordic_banded():
    return _nordic(banded=True)


def nordic_negative_banded():
    return _nordic(banded=True, catch=True)



# --- hamstring slides (bridge, heels on towels) -------------------------------

def _heel_slide(single=False, negative=False):
    # Pivot around fixed shoulder blades. Keep the heels down and toes up;
    # the eccentric-only version unloads before bringing the heels back.
    def pose(out, reset):
        a = math.radians(25-10*out-13*reset)
        px, pz = -.44+.47*math.cos(a), .12+.47*math.sin(a)
        hx, hz = px+.03*math.cos(a), pz+.03*math.sin(a)
        end = hx+math.sqrt(.86995**2-(hz-.08)**2-.02**2)
        x = .47+(end-.47)*out
        legs = dict(ankle_r=[x, -.11, .08], foot_r=[.28, 0, 1], knee_r=[0, 0, 1])
        if single:
            legs.update(ankle_l_rel=[.30, .02, .816], foot_l=[-1, 0, .2], knee_l=[1, 0, 0])
        else:
            legs.update(ankle_l=[x, .11, .08], foot_l=[.28, 0, 1], knee_l=[0, 0, 1])
        pitch = -90-math.degrees(a)
        return base_pose(pelvis=[px, 0, pz], p1=pitch, p2=pitch, hp=-pitch-86,
                         **_sides(.10, .30), **legs)

    if negative:
        phases = [(0, 0, 0), (.06, 0, 0), (.55, 1, 0), (.61, 1, 0),
                  (.72, 1, 1), (.87, 0, 1), (.99, 0, 0)]
    else:
        phases = [(0, 0, 0), (.06, 0, 0), (.49, 1, 0), (.56, 1, 0), (.96, 0, 0)]
    pads = [dict(kind='rod', a=pt('ankle_'+s, (-.07, dy, -.065)),
                 b=pt('ankle_'+s, (.095, dy, -.065)), r=.015)
            for s in ('r' if single else 'rl') for dy in (-.052, -.026, 0, .026, .052)]
    keys = dense(pose, [(t, dict(out=q, reset=b)) for t, q, b in phases], 120)
    return dict(seconds=5. if negative else 3.8, keys=keys, cam_az=23, cam_el=12, props=pads)


def slide_hamstring():
    return _heel_slide()


def slide_negative():
    return _heel_slide(negative=True)


def slide_single_leg():
    return _heel_slide(single=True)


def slide_negative_single():
    return _heel_slide(single=True, negative=True)


EXERCISES = {
    "superman-hold": superman_hold,
    "kettlebell-deadlift": kettlebell_deadlift,
    "bridge-table": bridge_table,
    "bridge-incline": bridge_incline,
    "bridge-head": bridge_head,
    "bridge-wall-walkdown": bridge_wall_walkdown,
    "bridge-back": bridge_back,
    "arch-hold-y": arch_hold_y,
    "arch-rocks": arch_rocks,
    "kettlebell-single-leg-rdl": kettlebell_single_leg_rdl,
    "kettlebell-swing": kettlebell_swing,
    "kettlebell-swing-one-arm": kettlebell_swing_one_arm,
    "rdl-bodyweight": rdl_bodyweight,
    "jefferson-curl": jefferson_curl,
    "single-leg-deadlift": single_leg_deadlift,
    "nordic-negative-banded": nordic_negative_banded,
    "nordic-banded": nordic_banded,
    "nordic-curl": nordic_curl,
    "slide-negative": slide_negative,
    "slide-hamstring": slide_hamstring,
    "slide-negative-single": slide_negative_single,
    "slide-single-leg": slide_single_leg,
    "reverse-hyperextension": reverse_hyperextension,
}