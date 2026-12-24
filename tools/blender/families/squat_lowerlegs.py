"""Squat and lower-leg exercises (tools/blender/POSES.md, HAIKU-TASK.md). squat-air is the worked example."""
import math

from poses import base_pose, both, dense, rep
from families.calf_balance import calf_motion


def squat_air():
    # Feet flat shoulder-width, arms forward for balance; full depth with heels down.
    top = base_pose(pelvis=[0.0, 0.0, 0.975], **both(ankle=[0.0, 0.14, 0.08], foot=[1, 0.25, 0], knee=[1, 0.25, 0],
                           wrist_rel=[0.15, 0.0, -0.53], elbow=[-1, 0.2, 0], hand=[0, 0, -1]))
    bottom = base_pose(pelvis=[-0.24, 0.0, 0.40], p1=35, p2=40, hp=-15,
                       **both(ankle=[0.0, 0.14, 0.08], foot=[1, 0.25, 0], knee=[1, 0.25, 0],
                              wrist_rel=[0.56, 0.0, -0.05], elbow=[0, 0.3, -1], hand=[1, 0, 0]))
    return dict(seconds=3.0, keys=rep(top, bottom), cam_az=35, cam_el=8, props=[])


def split_squat_bulgarian():
    chair = dict(kind="chair", x=-.68, seat=.45)

    def pose(x, z, pitch):
        # Vertical rear foot: the toe cap rests on the seat, not the ankle.
        return base_pose(pelvis=[x, -.045, z], p1=pitch, p2=pitch, hp=-5,
                         ankle_r=[.28, -.135, .076], foot_r=[1, 0, 0], knee_r=[1, 0, 0],
                         ankle_l=[-.51, .045, .641], foot_l=[0, 0, -1], knee_l=[0, 0, -1],
                         **both(wrist_rel=[.39, .02, -.16], elbow=[-1, .2, -1], hand=[1, 0, .5]))
    return dict(seconds=3.6, keys=rep(pose(.095, .95, 9), pose(-.035, .519, 24)),
                cam_az=16, cam_el=6, props=[chair])


def _shrimp(lean, right_arm):
    # Construct the folded leg from the rear knee, then cup the ankle from above.
    def key(q):
        pitch = math.radians(lean * q)
        back = .025 + .065 * q
        drop = math.sqrt(.44**2 - back**2)
        x = .025 - .12 * q
        z = .944 - (.944 - drop - .052) * q
        shin = .18 - .035 * q
        ax, az = x - back - shin, z - drop + math.sqrt(.43**2 - shin**2)
        return base_pose(pelvis=[x + .03 * math.sin(pitch), 0, z + .03 * math.cos(pitch)],
                         p1=lean*q, p2=lean*q, hp=-lean*q/2,
                         ankle_r=[0, -.045, .078], knee_r=[1, 0, 0], foot_r=[1, 0, 0],
                         ankle_l=[ax, .09, az], knee_l=[-back, 0, -drop], foot_l=[-1, 0, -.4],
                         wrist_l=[ax + .025, .128, az + .085], hand_l=[-.4, 0, -1],
                         palm_l=[0, -1, 0], grip_l=.72, elbow_l=[-1, .3, 0], **right_arm)
    return dict(seconds=4, keys=dense(key, rep(dict(q=0), dict(q=1), down_end=.54), 96),
                cam_az=-22, cam_el=9, props=[])


def squat_shrimp():
    return _shrimp(9, dict(wrist_r_rel=[.565, -.05, 0], hand_r=[1, 0, 0]))


def squat_shrimp_intermediate():
    return _shrimp(5, dict(wrist_r_rel=[.18, -.06, -.535], hand_r=[.3, 0, -1]))


def squat_shrimp_advanced():
    # Upright, knee-down option with the free arm out for lateral balance.
    return _shrimp(1, dict(wrist_r_rel=[.08, -.56, 0], hand_r=[0, -1, 0]))


def _forward_pistol(variant):
    assisted, seat = variant == 'post', variant == 'seat'
    if assisted:
        props = [dict(kind="box", center=[.44, -.30, .59], size=[.045, .045, 1.18])]
    elif seat:
        props = [dict(kind="chair", x=-.32, seat=.45)]
    else:
        props = [dict(kind="weight", type="dumbbell", joint="wrist_" + side, off=[0, 0, 0])
                 for side in 'lr']

    def key(q):
        pitch = 3 + (29 if seat else 42) * q
        # Rotate the free leg about the hip rather than tweening ankle targets.
        a = math.radians(56 + (14 if seat else 25) * q)
        z = .973 - (.44 if seat else .64) * q
        arms = both(wrist_rel=[.569, 0, 0], hand=[1, 0, 0], elbow=[0, .1, -1],
                    grip=.9 if variant == 'weight' else 0)
        if assisted:
            del arms['wrist_r_rel']
            arms.update(wrist_r=[.37, -.30, 1.05], palm_r=[0, 1, 0], grip_r=.86)
        return base_pose(pelvis=[-.235 * q, 0, z], p1=pitch, p2=pitch, hp=-pitch / 3,
                         ankle_r=[0, -.045, .076], knee_r=[1, 0, 0], foot_r=[1, 0, 0],
                         ankle_l_rel=[.8699 * math.sin(a), 0, -.8699 * math.cos(a)],
                         knee_l=[0, 0, 1], foot_l=[math.cos(a), 0, math.sin(a)], **arms)
    keys = dense(key, rep(dict(q=0), dict(q=1), down_end=.55), 96)
    return dict(seconds=4, keys=keys, cam_az=-19 if assisted else 20, cam_el=9, props=props)


def squat_pistol_assisted():
    return _forward_pistol('post')


def squat_pistol_box():
    return _forward_pistol('seat')


def squat_pistol_counterbalance():
    return _forward_pistol('weight')


def calf_raise():
    return calf_motion()


def calf_raise_single():
    return calf_motion(single=True)


def calf_raise_single_loaded():
    return calf_motion(single=True, loaded=True)


def _tibialis(single):
    # Back against a wall (wall face at x = -0.325), feet about a foot in front; toes lift toward the shins.
    wall = dict(kind="box", center=[-0.35, 0.0, 1.2], size=[0.05, 1.6, 2.4])

    def key(toes_up):
        r_ankle = [0.0, -0.10, 0.075 if toes_up else 0.08]
        r_foot = [0.9, 0, 0.45] if toes_up else [1, 0, 0]
        extra = dict(ankle_l=[0.05, 0.10, 0.25], foot_l=[1, 0, -0.3], knee_l=[1, 0, 0]) if single else \
            dict(ankle_l=[0.0, 0.10, 0.08], foot_l=[0.9, 0, 0.45] if toes_up else [1, 0, 0], knee_l=[1, 0, 0])
        return base_pose(pelvis=[-0.23, 0.0, 0.94], p1=0, p2=0, hp=0,
                         ankle_r=r_ankle, foot_r=r_foot, knee_r=[1, 0, 0], **extra)
    return dict(seconds=3.0, keys=rep(key(True), key(False)), cam_az=35, cam_el=8, props=[wall])


def tibialis_raise():
    return _tibialis(single=False)


def tibialis_raise_single():
    return _tibialis(single=True)


EXERCISES = {
    "squat-air": squat_air,
    "split-squat-bulgarian": split_squat_bulgarian,
    "squat-shrimp": squat_shrimp,
    "squat-shrimp-intermediate": squat_shrimp_intermediate,
    "squat-shrimp-advanced": squat_shrimp_advanced,
    "squat-pistol-assisted": squat_pistol_assisted,
    "squat-pistol-box": squat_pistol_box,
    "squat-pistol-counterbalance": squat_pistol_counterbalance,
    "calf-raise": calf_raise,
    "calf-raise-single": calf_raise_single,
    "calf-raise-single-loaded": calf_raise_single_loaded,
    "tibialis-raise": tibialis_raise,
    "tibialis-raise-single": tibialis_raise_single,
}