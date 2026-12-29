"""Stretches, group A (tools/blender/POSES.md, HAIKU-TASK.md). Structure follows families/squat_lowerlegs.py.

Stretches: key a = start position, key b = deeper into the stretch, seconds=4. Per-side stretches stretch the
right side (camera side). Lying face up p = -90; face down (cobra, frog) p = +90.
Seated: pelvis z 0.11 on the floor (hip 0.08 with the trunk upright; straight leg ankle 0.868 ahead of the hip).
Kneeling: knee on the floor under the hip (hip z 0.50), shin on the floor (ankle 0.43 behind the knee).
Feet planted stay at ankle z 0.08 in every key; hands on a wall are world targets on the wall face.
"""
import math

from poses import base_pose, both, dense, rep

FLOOR_WRIST_Z = 0.035
WALL_CENTER_X = 0.60  # wall in front of the figure: thin box, face at x = 0.575
WALL = dict(kind="box", center=[WALL_CENTER_X, 0.0, 1.2], size=[0.05, 1.6, 2.4])


# --- seated -----------------------------------------------------------------

def _seat_feet_forward(ax, ay=0.10, foot=(0.3, 0, 1)):
    """Both legs straight forward on the floor, ankles world targets (reach 0.868 keeps the knees >= 165)."""
    return dict(ankle_l=[ax, ay, 0.08], ankle_r=[ax, -ay, 0.08], knee_l=[1, 0, 0], knee_r=[1, 0, 0],
                foot_l=list(foot), foot_r=list(foot))


def stretch_90_90():
    # Front thigh runs diagonally out; the shin folds across, not away from the torso.
    def key(q):
        a = math.radians(37*q)
        return base_pose(pelvis=[.03*math.sin(a), 0, .074+.03*math.cos(a)], p1=37*q, p2=37*q,
                         ankle_r=[.615, -.087, .074], knee_r=[.72, -.694, 0], foot_r=[.7, .7, 0],
                         ankle_l=[-.501, .454, .074], knee_l=[-.17, .985, 0], foot_l=[-1, -.2, 0],
                         **both(wrist_rel=[.18, .085, -.309], elbow=[-1, .6, 0],
                                hand=[1, 0, 0], palm=[0, 0, -1], grip=0))
    return dict(seconds=4.5, keys=dense(key, rep(dict(q=0), dict(q=1)), 108),
                cam_az=55, cam_el=43, props=[])


def stretch_butterfly():
    # Seated, soles together (feet in front of the pelvis), knees dropped out to the sides, hands hold the feet.
    feet = dict(ankle_r=[.31,-.073,.062], ankle_l=[.31,.073,.062], knee_r=[0,-1,.32], knee_l=[0,1,.32],
                foot_r=[1,0,0], foot_l=[1,0,0])
    hold = dict(wrist_r=[.35,-.106,.141], wrist_l=[.35,.106,.141],
                hand_r=[1,.45,-.35], hand_l=[1,-.45,-.35], palm_r=[0,.35,-1], palm_l=[0,-.35,-1],
                grip_l=.53, grip_r=.53, elbow_r=[-.5,-1,0], elbow_l=[-.5,1,0])
    # The knees are not on the floor; the pelvis is.
    a = base_pose(pelvis=[0.0, 0.0, 0.11], p1=0, p2=0, hp=0, **feet, **hold)
    b = base_pose(pelvis=[0.0, 0.0, 0.11], p1=45, p2=50, hp=0, **feet, **hold)
    return dict(seconds=4.0, keys=rep(a, b), cam_az=35, cam_el=15, props=[])


def stretch_hamstring():
    # Seated, both legs straight forward (knees >= 165). Key a: sit tall, hands hanging near the thighs.
    # Key b: hinge forward from the hips with a long back; hands reach toward the shins.
    feet = _seat_feet_forward(0.868, foot=(0.3, 0, 1))
    arms = both(wrist_rel=[0.30, 0.10, -0.30])
    arms.update(hand_l=[1, 0, 0], hand_r=[1, 0, 0])
    a = base_pose(pelvis=[0.0, 0.0, 0.11], p1=0, p2=0, hp=0, **feet, **arms)
    b = base_pose(pelvis=[0.025, 0.0, 0.097], p1=55, p2=55, hp=0, **feet, **arms)
    return dict(seconds=4.0, keys=rep(a, b), cam_az=35, cam_el=15, props=[])


def stretch_pancake():
    # Seated straddle, both legs straight out to the sides (ankles 0.868 from the hips, knees >= 165).
    # Key a: sit tall, hands on the floor in front. Key b: hinge from the hips and walk the hands forward.
    ax, ay = 0.367, 0.877
    legs = dict(ankle_r=[ax, -ay, 0.08], ankle_l=[ax, ay, 0.08], knee_r=[0, 0, 1], knee_l=[0, 0, 1],
                foot_r=[0, 0, 1], foot_l=[0, 0, 1])
    a = base_pose(pelvis=[0.0, 0.0, 0.11], p1=0, p2=0, hp=0, **legs,
                  wrist_l=[0.20, 0.20, 0.20], wrist_r=[0.20, -0.20, 0.20],
                  hand_l=[1, 0, 0], hand_r=[1, 0, 0], palm_l=[0, 0, -1], palm_r=[0, 0, -1],
                  grip_l=0.0, grip_r=0.0, elbow_l=[-0.5, 0.3, 1], elbow_r=[-0.5, -0.3, 1])
    b = base_pose(pelvis=[0.027, 0.0, 0.093], p1=65, p2=65, hp=0, **legs,
                  wrist_l=[0.80, 0.08, FLOOR_WRIST_Z], wrist_r=[0.80, -0.08, FLOOR_WRIST_Z],
                  hand_l=[1, 0, 0], hand_r=[1, 0, 0], palm_l=[0, 0, -1], palm_r=[0, 0, -1],
                  grip_l=0.0, grip_r=0.0, elbow_l=[-0.5, 0.3, 1], elbow_r=[-0.5, -0.3, 1])
    return dict(seconds=4.0, keys=rep(a, b), cam_az=35, cam_el=20, props=[])


# --- kneeling ---------------------------------------------------------------

def stretch_back():
    # Keep the knees fixed and lower the shoulders as the hips settle onto the heels.
    def key(q):
        a = math.radians(69*q)
        x, z = -.44*math.sin(a), .055+.44*math.cos(a)
        pitch = 81 + 16*q
        b = math.radians(pitch)
        sx, sz = x+.5*math.sin(b), z+.5*math.cos(b)
        wx = sx + math.sqrt(.569**2 - (sz-FLOOR_WRIST_Z)**2)
        return base_pose(pelvis=[x+.03*math.sin(b), 0, z+.03*math.cos(b)],
                         p1=pitch, p2=pitch, hp=-5,
                         **both(ankle=[-.43, .09, .055], foot=[-1, 0, 0], knee=[0, 0, -1],
                                wrist=[wx, .18, FLOOR_WRIST_Z], elbow=[-1, .2, 0],
                                hand=[1, 0, 0], palm=[0, 0, -1], grip=0))
    return dict(seconds=5, keys=dense(key, rep(dict(q=0), dict(q=1), hold_bottom=.2), 120),
                cam_az=28, cam_el=18, props=[])


def stretch_hip_flexor():
    # Right knee on the floor (mat under the knee), right shin flat behind; left foot flat in front, knee bent.
    # Key a: upright, pelvis under the hip. Key b: pelvis tucked and shifted forward, back hip opens.
    back = dict(ankle_r=[-0.55, -0.10, 0.08], foot_r=[-0.95, 0, -0.3], knee_r=[1, 0, -0.5])
    front = dict(ankle_l=[0.40, 0.10, 0.08], foot_l=[1, 0, 0], knee_l=[1, 0, 0])
    # hands on the hips: hanging, the far fingers show under the front thigh
    arms = dict(wrist_l_rel=[.025, .005, -.423], wrist_r_rel=[.025, -.005, -.423], elbow_l=[-1, .35, 0], elbow_r=[-1, -.35, 0], hand_l=[.5, -.3, -1], hand_r=[.5, .3, -1])
    a = base_pose(pelvis=[-0.12, 0.0, 0.53], p1=0, p2=0, hp=0, **back, **front, **arms)
    b = base_pose(pelvis=[-0.06, 0.0, 0.52], p1=-5, p2=-5, hp=0, **back, **front, **arms)
    return dict(seconds=4.0, keys=rep(a, b), cam_az=35, cam_el=15, props=[])


# --- face down (cobra) and the frog ----------------------------------------

def stretch_cobra():
    # Face down: pelvis and legs on the floor, hands under the shoulders. Key a: lying flat.
    # Key b: chest pressed up with the hips down, long neck (head pitch -10 relative to the upper trunk).
    legs = dict(ankle_l=[-0.90, 0.10, 0.08], ankle_r=[-0.90, -0.10, 0.08], knee_l=[0, 0, 1], knee_r=[0, 0, 1],
                foot_l=[-1, 0, 0], foot_r=[-1, 0, 0])
    hands = dict(wrist_l=[0.515, 0.245, FLOOR_WRIST_Z], wrist_r=[0.515, -0.245, FLOOR_WRIST_Z],
                 hand_l=[1, 0, 0], hand_r=[1, 0, 0], palm_l=[0, 0, -1], palm_r=[0, 0, -1], grip_l=0.0, grip_r=0.0,
                 elbow_l=[-1, .36, .35], elbow_r=[-1, -.36, .35])
    a = base_pose(pelvis=[0.0, 0.0, 0.11], p1=90, p2=90, hp=0, **legs, **hands)
    # A clear lumbar and upper-back extension lifts the chest while the fixed pelvis and legs stay grounded.
    b = base_pose(pelvis=[0.0, 0.0, 0.11], p1=74, p2=32, hp=-8, **legs, **hands)
    return dict(seconds=4.0, keys=rep(a, b), cam_az=35, cam_el=20, props=[])


def stretch_frog():
    # Rock about wide, planted knees. Solve the shoulder arc around the grounded elbows.
    def key(q):
        x = -.025 - .145*q
        z = .055 + math.sqrt(.44**2 - .35**2 - x*x)
        dx, dz = .375-x, .04-z
        d = math.hypot(dx, dz)
        a = math.atan2(dz, dx) + math.acos((d*d + .5**2 - .30**2)/d)
        p = 90-math.degrees(a)
        return base_pose(pelvis=[x+.03*math.cos(a), 0, z+.03*math.sin(a)], p1=p, p2=p,
                         **both(ankle=[-.43, .44, .055], knee=[-x, .35, .055-z], foot=[-.25, 1, 0],
                                wrist=[.645, .18, .04], elbow=[dx-.5*math.cos(a), 0, dz-.5*math.sin(a)],
                                hand=[1, 0, 0], palm=[0, 0, -1], grip=0))
    return dict(seconds=4.5, keys=dense(key, rep(dict(q=0), dict(q=1)), 108),
                cam_az=42, cam_el=36, props=[])


def stretch_ankle_mobility():
    # Right foot a hand-width (toes 0.085 m) from the wall, right knee drives forward toward the wall.
    # Key a: knee short of the wall. Key b: knee over the toes, touching the wall. Left foot stays planted behind.
    feet = dict(ankle_r=[0.31, -0.10, 0.08], foot_r=[1, 0, 0], ankle_l=[-0.20, 0.10, 0.08], foot_l=[1, 0, 0],
                knee_r=[1, 0, 0], knee_l=[1, 0, 0])
    a = base_pose(pelvis=[-0.05, 0.0, 0.86], p1=0, p2=0, hp=0, **feet)
    b = base_pose(pelvis=[0.20, 0.0, 0.80], p1=0, p2=0, hp=0, **feet)
    return dict(seconds=4.0, keys=rep(a, b), cam_az=-30, cam_el=10, props=[WALL])


def stretch_calf_wall():
    # Hands on the wall at chest height (arms nearly straight). Right leg back, heel flat, straight.
    # Key a: upright. Key b: hips move forward toward the wall, right calf stretched (heel stays down).
    hands = dict(wrist_l=[0.545, 0.20, 1.30], wrist_r=[0.545, -0.20, 1.30], hand_l=[0, 0, 1], hand_r=[0, 0, 1],
                 palm_l=[1, 0, 0], palm_r=[1, 0, 0], grip_l=0.0, grip_r=0.0)
    feet = dict(ankle_r=[-0.41, -0.10, 0.08], foot_r=[1, 0, 0], knee_r=[1, 0, 0],
                ankle_l=[0.30, 0.10, 0.08], foot_l=[1, 0, 0], knee_l=[1, 0, 0])
    a = base_pose(pelvis=[-0.03, 0.0, 0.89], p1=2, p2=2, hp=0, **feet, **hands)
    b = base_pose(pelvis=[0.08, 0.0, 0.82], p1=10, p2=10, hp=0, **feet, **hands)
    return dict(seconds=4.0, keys=rep(a, b), cam_az=-30, cam_el=10, props=[WALL])


def stretch_chest_door():
    # Keep the vertical forearm on the near face of the right jamb throughout the turn.
    frame = [dict(kind="box", center=[.073, y, 1.05], size=[.074, .115, 2.1])
             for y in (-.48, .52)]
    frame.append(dict(kind="box", center=[.073, .02, 2.10], size=[.074, 1.115, .07]))

    def key(q):
        a = math.radians(24*q)
        sx = .18*math.sin(a)
        y = -.48 + math.sqrt(.30**2 - sx*sx) + .18*math.cos(a)
        return base_pose(pelvis=[0, y, .974], p1=0, p2=0, yaw=24*q,
                         wrist_r=[0, -.48, 1.714], palm_r=[1, 0, 0], hand_r=[0, 0, 1],
                         elbow_r=[-sx, -.48-y+.18*math.cos(a), 0], grip_r=0)
    return dict(seconds=4.5, keys=dense(key, rep(dict(q=0), dict(q=1)), 108),
                cam_az=-57, cam_el=18, props=frame)


def stretch_hamstring_standing():
    # Keep the heels and front hip fixed; both hands settle over the forward thigh.
    def key(q):
        a = math.radians(19 + 28*q)
        return base_pose(pelvis=[.04+.03*math.sin(a), 0, .845+.03*math.cos(a)],
                         p1=19+28*q, p2=19+28*q,
                         ankle_r=[.45, -.10, .08], foot_r=[.3, 0, 1],
                         wrist_r=[.17, -.152, .79], wrist_l=[.17, -.026, .79],
                         hand_r=[.6, 0, -.8], hand_l=[.6, 0, -.8],
                         palm_r=[-.8, .4, -.6], palm_l=[-.8, -.4, -.6],
                         grip_l=0, grip_r=0)
    return dict(seconds=4.5, keys=dense(key, rep(dict(q=0), dict(q=1)), 108),
                cam_az=22, cam_el=12, props=[])


def stretch_lat_wall():
    def key(q):
        a = math.radians(74 + 15*q)
        z = .94 + .002*q
        dz = 1 - z - .47*math.cos(a)
        x = .545 - math.sqrt(.5698**2 - dz**2) - .47*math.sin(a)
        return base_pose(pelvis=[x, 0, z], p1=74+15*q, p2=74+15*q,
                         **both(ankle=[-.424, .11, .08], foot=[1, 0, 0], knee=[1, 0, 0],
                                wrist=[.545, .18, 1], palm=[1, 0, 0], hand=[0, 0, 1],
                                elbow=[0, .3, -1], grip=0))
    return dict(seconds=4.5, keys=dense(key, rep(dict(q=0), dict(q=1)), 108),
                cam_az=-15, cam_el=13, props=[WALL])


EXERCISES = {
    "stretch-90-90": stretch_90_90,
    "stretch-ankle-mobility": stretch_ankle_mobility,
    "stretch-back": stretch_back,
    "stretch-butterfly": stretch_butterfly,
    "stretch-calf-wall": stretch_calf_wall,
    "stretch-chest-door": stretch_chest_door,
    "stretch-cobra": stretch_cobra,
    "stretch-frog": stretch_frog,
    "stretch-hamstring": stretch_hamstring,
    "stretch-hamstring-standing": stretch_hamstring_standing,
    "stretch-hip-flexor": stretch_hip_flexor,
    "stretch-lat-wall": stretch_lat_wall,
    "stretch-pancake": stretch_pancake,
}