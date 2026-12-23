"""Calf strengthening and one-leg balance poses."""
import math

from poses import base_pose, dense, rep


def _toe_pivot(x, y, z, theta):
    """Ankle/orientation that keeps the rendered foot-tip cap on its surface."""
    a = math.radians(theta)
    foot = [math.cos(a), 0, math.sin(a)]
    ankle = [x - .165 * math.cos(a) + .045 * math.sin(a), y,
             z + .026 - .165 * math.sin(a) + .045 * math.cos(a)]
    return ankle, foot


def calf_motion(single=False, loaded=False, bent=False, step=False):
    level = .2 if step else 0
    props = [dict(kind="box", center=[.545, .20, .86 + level / 2], size=[.05, .55, 1.72 + level])]
    if loaded:
        props.append(dict(kind="weight", type="dumbbell", joint="wrist_r", off=[0, 0, 0]))
    if step:
        props.append(dict(kind="box", center=[.30, 0, .10], size=[.23, .60, .20]))

    def key(q):
        # The low heel pivots about the step lip. On the rise fix the toe cap.
        angle = (19 if step else -2) * (1 - q) - 43 * q
        ankle, foot = _toe_pivot(.19, -.02 if single else -.09, level, angle)
        if angle > 0:
            ankle[2] += .026 * (1 / math.cos(math.radians(angle)) - 1) + .005 * math.tan(math.radians(angle))
        dx = .04 + .09 * q
        reach = .839 if bent else .86985
        pelvis = [ankle[0] + dx, 0, ankle[2] + .03 + math.sqrt(reach ** 2 - dx ** 2 - (.07 if single else 0) ** 2)]
        other = dict(ankle_l=[ankle[0], .09, ankle[2]], foot_l=foot, knee_l=[1, 0, 0])
        if single:
            other = dict(ankle_l_rel=[-.34, 0, -.60], foot_l=[.7, 0, -.7], knee_l=[1, 0, 0])
        return base_pose(pelvis=pelvis, p1=0, p2=0, ankle_r=ankle, foot_r=foot, knee_r=[1, 0, 0],
                         wrist_l=[.49, .18, 1.34 + level], hand_l=[0, 0, 1], palm_l=[1, 0, 0],
                         elbow_l=[0, 1, -1], grip_r=.93 if loaded else 0,
                         wrist_r_rel=[0, -.10, -.56], hand_r=[0, 0, -1], **other)
    keys = dense(key, rep(dict(q=0), dict(q=1), hold_top=.06, down_end=.42, hold_bottom=.16), 96)
    return dict(seconds=4, keys=keys, cam_az=-12, cam_el=4, props=props)


def calf_raise_bent_knee():
    return calf_motion(bent=True)


def calf_raise_single_bent_knee():
    return calf_motion(bent=True, single=True)


def calf_raise_step_bent_knee():
    return calf_motion(bent=True, step=True)


def calf_raise_step():
    return calf_motion(step=True)


def calf_raise_step_single_bent_knee():
    return calf_motion(bent=True, single=True, step=True)


def calf_raise_step_single():
    return calf_motion(single=True, step=True)


def _balance(eyes_closed=False, cushion=False):
    pz = .89 if not cushion else .97
    support_z = .08 if not cushion else .16
    # Right leg is the stance leg; left foot is lifted with a comfortable bend.
    dx = -.20
    reach = .85
    pz = support_z + math.sqrt(reach * reach - dx * dx - .01 ** 2) + .03
    arm_span = .43 if not eyes_closed else .52
    def pose(s):
        return base_pose(pelvis=[.01 * math.sin(s * math.pi), 0, pz + .008 * math.sin(s * math.pi)],
                         p1=0, p2=0,
                         ankle_r=[0, -.10, support_z], foot_r=[1, 0, 0], knee_r=[1, 0, 0],
                         ankle_l_rel=[.25, 0, .55], foot_l=[1, 0, -.15], knee_l=[1, 0, 0],
                         wrist_l_rel=[0, arm_span, -.04], wrist_r_rel=[0, -arm_span, -.04],
                         elbow_l=[-1, 0, 0], elbow_r=[-1, 0, 0],
                         hand_l=[0, 1, 0], hand_r=[0, -1, 0], grip_l=0, grip_r=0)
    keys=[(0,pose(0)),(.12,pose(0)),(.5,pose(1)),(.62,pose(1)),(.94,pose(0))]
    props=[]
    if cushion:
        props=[dict(kind="box",center=[0,-.10,.04],size=[.46,.46,.08])]
    return dict(seconds=3.5,keys=keys,cam_az=28,cam_el=12,props=props)


def balance_single_leg(): return _balance()
def balance_single_leg_eyes_closed(): return _balance(eyes_closed=True)
def balance_single_leg_cushion(): return _balance(cushion=True)


def short_foot():
    def pose(q):
        return base_pose(pelvis=[0,0,.53],p1=0,p2=0,
            ankle_r=[.34,-.10,.08],ankle_l=[.34,.10,.08],foot_r=[1,0,0],foot_l=[1,0,0],
            knee_r=[1,0,0],knee_l=[1,0,0],wrist_r=[.27,-.18,.64],wrist_l=[.27,.18,.64],
            elbow_r=[1,-1,-1],elbow_l=[1,1,-1],hand_r=[1,0,0],hand_l=[1,0,0],grip_r=0,grip_l=0,
            foot_arch_r=.018*q,foot_arch_l=0)
    return dict(seconds=6,keys=[(0,pose(0)),(.12,pose(0)),(.35,pose(1)),(.72,pose(1)),(.92,pose(0))],
                cam_az=6,cam_el=10,props=[dict(kind='chair',x=0,seat=.45)],
                camera_focus=['ankle_r','toe_r'])


EXERCISES={
    "calf-raise-bent-knee":calf_raise_bent_knee,
    "calf-raise-single-bent-knee":calf_raise_single_bent_knee,
    "calf-raise-step-bent-knee":calf_raise_step_bent_knee,
    "calf-raise-step":calf_raise_step,
    "calf-raise-step-single-bent-knee":calf_raise_step_single_bent_knee,
    "calf-raise-step-single":calf_raise_step_single,
    "balance-single-leg":balance_single_leg,
    "balance-single-leg-eyes-closed":balance_single_leg_eyes_closed,
    "balance-single-leg-cushion":balance_single_leg_cushion,
    "short-foot":short_foot,
}
