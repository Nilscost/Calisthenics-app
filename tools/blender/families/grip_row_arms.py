"""R8 grip, arm strength and unilateral low-row poses."""
import math

from poses import base_pose, both, pt, rep

BAR_Z = 2.30
BAR_W = BAR_Z - 0.065
LOW_Z = 1.00
LOW_W = LOW_Z - 0.065
HIGH_BAR = dict(kind="bar", z=BAR_Z, half=0.72, r=0.017)
LOW_BAR = dict(kind="bar", z=LOW_Z, half=0.72, r=0.017)


def _hands(z=BAR_W, left_y=0.24, right_y=-0.24, left_x=-0.045, right_x=-0.045,
           grip=(0.95,0.95), palms=(1,0,0), elbows=None, hand=(0,0,1)):
    e=elbows or ((0.25,1,-0.2),(0.25,-1,-0.2))
    return dict(wrist_l=[left_x,left_y,z if isinstance(z,(int,float)) else z[0]],
                wrist_r=[right_x,right_y,z if isinstance(z,(int,float)) else z[1]],
                palm_l=list(palms),palm_r=list(palms),hand_l=list(hand),hand_r=list(hand),
                grip_l=grip[0],grip_r=grip[1],elbow_l=list(e[0]),elbow_r=list(e[1]))


def _hang_legs(fwd=0.04, wide=0.01):
    return dict(ankle_l_rel=[fwd,wide,-0.8695],ankle_r_rel=[fwd,-wide,-0.8695],
                knee_l=[1,0,0],knee_r=[1,0,0],foot_l=[0.4,0,-1],foot_r=[0.4,0,-1])


def _hang_pose(hands=None, legs=None, pelvis=( -0.04,0,1.205), p1=-3,p2=-6, **kw):
    return base_pose(pelvis=list(pelvis),p1=p1,p2=p2,hp=-4,
                     **(hands or _hands()),**(legs or _hang_legs()),**kw)


def _lowrow(ankles, angle, wrists=None, sy=0.0, elbows=None, legs_overrides=None):
    """Inverted-row geometry with exact heel and bar contacts."""
    ax,az=ankles
    rad=math.radians(angle)
    # Body line from ankle to shoulder; angle is measured down from the -X axis.
    sx=ax-1.365*math.cos(rad)
    sz=az-1.365*math.sin(rad)
    pitch=-90.0-angle
    ux=math.sin(math.radians(pitch)); uz=math.cos(math.radians(pitch))
    pelvis=[sx-0.47*ux,sy,sz-0.47*uz]
    w=wrists or ([[-0.045,0.22,LOW_W],[-0.045,-0.22,LOW_W]])
    e=elbows or ((0,1,-0.6),(0,-1,-0.6))
    legs=dict(ankle_l=[ax,0.10,az],ankle_r=[ax,-0.10,az],
              knee_l=[0,0,1],knee_r=[0,0,1],foot_l=[1,0,0],foot_r=[1,0,0])
    if legs_overrides: legs.update(legs_overrides)
    return base_pose(pelvis=pelvis,p1=pitch,p2=pitch,hp=0,
                     wrist_l=w[0],wrist_r=w[1],palm_l=[1,0,0],palm_r=[1,0,0],
                     hand_l=[0,0,1],hand_r=[0,0,1],grip_l=.95,grip_r=.95,
                     elbow_l=list(e[0]),elbow_r=list(e[1]),**legs)


def _cyclic_pose(pose_at, steps=96):
    """Cosine-paced full rep with a freshly solved body line at every sample."""
    return [(i/steps, pose_at(0.5-0.5*math.cos(2*math.pi*i/steps))) for i in range(steps)]


def _row(style):
    wide = style == 'wide'
    width = .38 if wide else .065
    length = math.sqrt(.8698**2-(width-.09)**2)
    ax = .944 if wide else .993

    def pose(q):
        angle = (16.7 if wide else 16.2)+(18.3 if wide else 17.8)*q
        a = math.radians(angle)
        p = _lowrow((ax, .08), -angle)
        p['pelvis'] = [ax-(length+.03)*math.cos(a), 0, .08+(length+.03)*math.sin(a)]
        p.update(wrist_r=[-.045, -.04, LOW_W], ankle_r=[ax, -width, .08], ankle_l=[ax, width, .08],
                 foot_r=[.45, 0, 1], foot_l=[.45, 0, 1], elbow_r=[1, -.36, -1])
        del p['wrist_l']
        # Free arm opens beside the body on the pull, not on the descent.
        b = math.radians(14+76*q if style == 'archer' else 22)
        reach = [math.cos(b)*math.cos(a), math.sin(b), -math.cos(b)*math.sin(a)]
        p.update(wrist_l_rel=[.5698*v for v in reach], hand_l=reach,
                 grip_l=.08, palm_l=[math.sin(a), 0, math.cos(a)])
        return p
    return dict(seconds=3.8, keys=_cyclic_pose(pose), cam_az=42, cam_el=18, props=[dict(LOW_BAR, half=.98)])


def row_archer_arm_in(): return _row('archer')
def row_one_arm_straddle(): return _row('wide')
def row_one_arm(): return _row('close')


def _bar_extension(curl):
    ax = 1.53 if curl else -1.435
    def pose(q):
        pitch = -36.8-17.2*q if curl else 44.7+23*q
        a = math.radians(pitch)
        height = .08 if curl else .164
        sx = ax+1.367*math.sin(a)
        sz = height+1.367*math.cos(a)
        if curl:
            # Solve to the bar with the grip as an extension of the forearm.
            dx,dz = .10-sx,1.-sz
            reach = math.hypot(dx,dz)
            length = math.hypot(.27+.065,.045)
            bend = math.acos(max(-1,min(1,(reach**2+length**2-.30**2)/(2*reach*length))))
            angle = math.atan2(dz,dx)+bend-math.atan2(.045,.335)
            c,s = math.cos(angle),math.sin(angle)
            hand,palm = [c,0,s],[-s,0,c]
            x,z = .10-.065*c+.045*s,1.-.065*s-.045*c
            elbow = [dz,0,-dx]
        else:
            x,z = .055,.935
            hand,palm = [0,0,1],[1,0,0]
            elbow = [z-sz,.04,sx-x]
        return base_pose(pelvis=[ax+.897*math.sin(a), 0, height+.897*math.cos(a)],
                         p1=pitch, p2=pitch,
                         **both(ankle=[ax, .10, height], knee=[1, 0, 0],
                                foot=[.45, 0, 1] if curl else [1, 0, -.86],
                                wrist=[x, .20, z], hand=hand, grip=.95,
                                palm=palm, elbow=elbow))
    return dict(seconds=3.8, keys=_cyclic_pose(pose), cam_az=17, cam_el=10,
                props=[dict(kind='bar', x=.10, z=1., half=.65, r=.017)])


def arms_biceps_curl(): return _bar_extension(True)
def arms_triceps_extension(): return _bar_extension(False)


def grip_eagle_claw():
    def key(grip):
        return base_pose(pelvis=[0,0,0.977],p1=0,p2=0,hp=0,
                         wrist_l_rel=[.565,.06,0],wrist_r_rel=[.565,-.06,0],
                         palm_l=[0,0,-1],palm_r=[0,0,-1],hand_l=[1,0,0],hand_r=[1,0,0],
                         grip_l=grip,grip_r=grip,elbow_l=[0,1,0],elbow_r=[0,-1,0],
                         ankle_l=[0,0.1,0.08],ankle_r=[0,-0.1,0.08],
                         knee_l=[1,0,0],knee_r=[1,0,0],foot_l=[1,0,0],foot_r=[1,0,0])
    return dict(seconds=4.0,keys=rep(key(0.0),key(1.0)),cam_az=52,cam_el=21,props=[])


def grip_horizontal_hang():
    # Straight body beneath a low bar, with heels planted and arms fully extended.
    bottom=_lowrow((1.287,0.08),-12.1)
    return dict(seconds=3.0,keys=rep(bottom,bottom),cam_az=30,cam_el=15,props=[LOW_BAR])


def grip_uneven_hang():
    # Right hand grips the bar; left hand grips a lower towel end, unloading that side.
    hands=_hands(z=BAR_W,left_y=0.39,right_y=-0.24,left_x=-0.045,right_x=-0.045,
                 elbows=((0.1,1,-0.2),(0.25,-1,-0.2)))
    hands["wrist_l"][2]=2.00
    towel=dict(kind="rod",a=[0,0.39,BAR_Z],b=pt("wrist_l"),r=0.02)
    a=_hang_pose(hands,_hang_legs(),pelvis=(-0.04,0,1.205),p1=-4,p2=-8)
    b=_hang_pose(hands,_hang_legs(fwd=0.06),pelvis=(-0.03,0,1.215),p1=-5,p2=-9)
    return dict(seconds=3.0,keys=rep(a,b),cam_az=30,cam_el=12,props=[HIGH_BAR,towel])


def grip_one_arm_hang():
    def pose(x, y, z, grip, shift):
        h = _hands(right_y=-.18, grip=(grip, .95))
        h.update(wrist_l=[x, y, z], elbow_l=[-.3, 1, -.4])
        return _hang_pose(h, _hang_legs(), pelvis=(-.035, -shift, 1.202+shift*.135))
    both_hands = pose(-.045, .24, BAR_W, .95, 0)
    release = pose(-.045, .24, BAR_W, .05, .04)
    free = pose(.19, .34, 1.86, .12, .14)
    return dict(seconds=4, keys=[(0, both_hands), (.12, release), (.29, free),
                (.72, free), (.89, release), (.97, both_hands)], cam_az=64, cam_el=9, props=[HIGH_BAR])


def grip_towel_hang():
    z=2.13; y=0.22
    h=_hands(z=z,left_y=y,right_y=-y)
    # One narrow shared towel loop: two strands descend from the same anchor.
    anchor=[0,0,BAR_Z]
    towel=[dict(kind="rod",a=anchor,b=pt("wrist_l"),r=0.02),
           dict(kind="rod",a=anchor,b=pt("wrist_r"),r=0.02)]
    tucked=dict(ankle_l_rel=[0.08,0.02,-0.55],ankle_r_rel=[0.08,-0.02,-0.55],
                knee_l=[1,0,1],knee_r=[1,0,1],foot_l=[0.4,0,-1],foot_r=[0.4,0,-1])
    p1=_hang_pose(h,tucked,pelvis=(-0.04,0,1.10),p1=-4,p2=-8)
    p2=_hang_pose(h,tucked,pelvis=(-0.03,0,1.11),p1=-5,p2=-9)
    return dict(seconds=3.0,keys=rep(p1,p2),cam_az=30,cam_el=12,props=[HIGH_BAR]+towel)


def grip_twin_towel_hang():
    # Each doubled towel supports one hand at shoulder width; both hands share load.
    z=2.13;y=0.24
    h=_hands(z=z,left_y=y,right_y=-y)
    # Two separated doubled loops, each represented by a paired strand.
    props=[HIGH_BAR]
    for side, hand in ((1,"wrist_l"),(-1,"wrist_r")):
        for offset in (-0.035,0.035):
            props.append(dict(kind="rod",a=[-0.045+offset,side*y,BAR_Z],
                              b=pt(hand),r=0.012))
    tucked=dict(ankle_l_rel=[0.08,0.02,-0.55],ankle_r_rel=[0.08,-0.02,-0.55],
                knee_l=[1,0,1],knee_r=[1,0,1],foot_l=[0.4,0,-1],foot_r=[0.4,0,-1])
    a=_hang_pose(h,tucked,pelvis=(-0.04,0,1.10),p1=-4,p2=-8)
    b=_hang_pose(h,tucked,pelvis=(-0.03,0,1.11),p1=-5,p2=-9)
    return dict(seconds=3.0,keys=rep(a,b),cam_az=30,cam_el=12,props=props)


def grip_uneven_towel_hang():
    # The same doubled strand runs through both grips and below the low hand.
    hands = _hands(z=[1.91, 2.13], left_y=.052, right_y=-.052, left_x=-.05, right_x=-.05,
                   hand=(1, 0, 0), elbows=((.3, 1, -.2), (.25, -1, -.2)))
    hands.update(palm_l=[0, -1, 0], palm_r=[0, 1, 0])
    legs = both(ankle_rel=[.08, .02, -.55], knee=[1, 0, 1], foot=[.4, 0, -1])
    props = [HIGH_BAR]+[dict(kind='rod', a=[x, 0, BAR_Z], b=[x, 0, 1.79], r=.015)
                        for x in (-.026, .026)]
    a = _hang_pose(hands, legs, pelvis=(-.08, 0, 1.114))
    b = _hang_pose(hands, legs, pelvis=(-.08, 0, 1.12))
    return dict(seconds=3., keys=rep(a, b), cam_az=58, cam_el=9, props=props)


def grip_one_arm_towel_hang():
    # Right hand alone grips one doubled towel; the left hand is released.
    h=_hands(z=2.13,left_y=0.32,right_y=-0.20,grip=(0.0,0.95))
    h["wrist_l"]=[-0.16,0.32,1.48];h["elbow_l"]=[-0.2,1,0]
    towel=dict(kind="rod",a=[0,-0.20,BAR_Z],b=pt("wrist_r"),r=0.02)
    tucked=dict(ankle_l_rel=[0.08,0.02,-0.55],ankle_r_rel=[0.08,-0.02,-0.55],
                knee_l=[1,0,1],knee_r=[1,0,1],foot_l=[0.4,0,-1],foot_r=[0.4,0,-1])
    a=_hang_pose(h,tucked,pelvis=(-0.04,0,1.10),p1=-4,p2=-8)
    b=_hang_pose(h,tucked,pelvis=(-0.03,0,1.11),p1=-5,p2=-9)
    return dict(seconds=3.0,keys=rep(a,b),cam_az=30,cam_el=12,props=[HIGH_BAR,towel])


EXERCISES={
    "row-archer-arm-in":row_archer_arm_in,
    "row-one-arm-straddle":row_one_arm_straddle,
    "row-one-arm":row_one_arm,
    "arms-biceps-curl":arms_biceps_curl,
    "arms-triceps-extension":arms_triceps_extension,
    "grip-eagle-claw":grip_eagle_claw,
    "grip-horizontal-hang":grip_horizontal_hang,
    "grip-uneven-hang":grip_uneven_hang,
    "grip-one-arm-hang":grip_one_arm_hang,
    "grip-towel-hang":grip_towel_hang,
    "grip-twin-towel-hang":grip_twin_towel_hang,
    "grip-uneven-towel-hang":grip_uneven_towel_hang,
    "grip-one-arm-towel-hang":grip_one_arm_towel_hang,
}