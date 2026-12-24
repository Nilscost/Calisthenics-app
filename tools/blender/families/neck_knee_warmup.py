"""Neck, knee and general warm-up motions for the R8 catalog."""
import math

from poses import dense, pt, base_pose, both, rep

FLOOR = 0.035


def _hands_floor(x=0.40, y=0.22):
    return dict(wrist_l=[x, y, FLOOR], wrist_r=[x, -y, FLOOR],
                elbow_l=[0, 0, -1], elbow_r=[0, 0, -1],
                hand_l=[1, 0, 0], hand_r=[1, 0, 0],
                palm_l=[0, 0, -1], palm_r=[0, 0, -1], grip_l=0, grip_r=0)


def _feet_forward(x=0.69, y=0.18):
    # Real thigh support: seated pelvis on floor, knees raised, feet planted.
    return dict(ankle_l=[x, y, 0.08], ankle_r=[x, -y, 0.08],
                knee_l=[0.3, 0, 1], knee_r=[0.3, 0, 1],
                foot_l=[1, 0, 0], foot_r=[1, 0, 0])


def _seated(pelvis=(0.0, 0.0, 0.11), p1=0, p2=0, **over):
    fields = dict(pelvis=list(pelvis), p1=p1, p2=p2, hp=0,
                  **_feet_forward(),
                  wrist_l_rel=[-0.05, 0.24, 0.16], wrist_r_rel=[-0.05, -0.24, 0.16],
                  hand_l=[0, 0, 1], hand_r=[0, 0, 1],
                  elbow_l=[-1, 0.2, 0], elbow_r=[-1, -0.2, 0],
                  palm_l=[0, -1, 0], palm_r=[0, 1, 0], grip_l=0, grip_r=0)
    fields.update(over)
    return base_pose(**fields)


def _standing_arms(wrist_l_rel=(0, 0.35, 0.0), wrist_r_rel=(0, -0.35, 0.0)):
    return dict(wrist_l_rel=list(wrist_l_rel), wrist_r_rel=list(wrist_r_rel),
                elbow_l=[1, 1, 0], elbow_r=[1, -1, 0],
                hand_l=[0, 0, 1], hand_r=[0, 0, 1],
                palm_l=[0, -1, 0], palm_r=[0, 1, 0], grip_l=0, grip_r=0)


def spanish_squat():
    # Fixed, vertical shins; band passes behind both knees to the front anchor.
    dx=math.sqrt(.44**2-.04**2)
    p=base_pose(pelvis=[-dx,0,.54],p1=0,p2=0,hp=0,
        ankle_l=[0,.13,.08],ankle_r=[0,-.13,.08],
        knee_l=[dx,.04,0],knee_r=[dx,-.04,0],foot_l=[1,0,0],foot_r=[1,0,0],
        wrist_l_rel=[.50,.04,-.10],wrist_r_rel=[.50,-.04,-.10],
        elbow_l=[0,1,-1],elbow_r=[0,-1,-1],hand_l=[1,0,0],hand_r=[1,0,0])
    props=[dict(kind='rod',a=[.95,0,.05],b=[.95,0,1],r=.025),
        dict(kind='rod',a=[.95,0,.51],b=[-.025,.13,.51],r=.008),
        dict(kind='rod',a=[.95,0,.51],b=[-.025,-.13,.51],r=.008),
        dict(kind='rod',a=[-.025,-.17,.51],b=[-.025,.17,.51],r=.008)]
    return dict(seconds=3,keys=[(0,p),(.99,p)],cam_az=28,cam_el=10,props=props)


def _balance():
    return both(wrist_rel=[.40,.03,-.30],elbow=[-1,.35,-1],hand=[1,0,0],palm=[0,0,-1])


def terminal_knee_extension():
    def key(q):
        return base_pose(pelvis=[-.075*(1-q),0,.935+.0444*q],p1=0,p2=0,hp=0,
            ankle_l=[-.20,.12,.08+.026*q],ankle_r=[0,-.12,.08],
            knee_l=[1,0,0],knee_r=[1,0,0],foot_l=[1,0,-.15*q],foot_r=[1,0,0],
            **_balance())
    props=[dict(kind='rod',a=[.8,-.12,0],b=[.8,-.12,.85],r=.024)]
    for y in (-.064,.064):
        props.append(dict(kind='rod',a=[.8,-.12,.52],b=pt('knee_r',[-.057,y,0]),r=.008))
    props.append(dict(kind='rod',a=pt('knee_r',[-.057,-.064,0]),b=pt('knee_r',[-.057,.064,0]),r=.008))
    return dict(seconds=3.2,keys=dense(key,[(0,{'q':0}),(.12,{'q':0}),(.45,{'q':1}),(.60,{'q':1}),(.96,{'q':0})],steps=48),cam_az=25,cam_el=8,props=props)


def petersen_step_up():
    def key(q):
        return base_pose(pelvis=[.10,-.09,.956+.272*q],p1=0,p2=0,hp=0,
            ankle_r=[0,-.16,.34],foot_r=[.8,0,-.60],knee_r=[1,0,0],
            ankle_l=[.255,.09,.08+.274*q],foot_l=[1,0,.24],knee_l=[1,0,0],
            **_balance())
    step=dict(kind='box',center=[.05,-.16,.10],size=[.60,.30,.20])
    return dict(seconds=3.6,keys=dense(key,[(0,{'q':1}),(.15,{'q':1}),(.48,{'q':0}),(.60,{'q':0}),(.96,{'q':1})],steps=56),cam_az=199,cam_el=12,props=[step])


def stair_descent_slow():
    def key(q):
        return base_pose(pelvis=[.055*q,-.085,1.1765-.2265*q],p1=0,p2=0,hp=0,
            ankle_r=[0,-.16,.28],foot_r=[1,0,0],knee_r=[1,0,0],
            ankle_l=[.18+.05*q,.10,.31-.23*q],foot_l=[.96,0,.28*q],knee_l=[1,0,0],
            **_balance())
    step=dict(kind='box',center=[.05,-.16,.10],size=[.60,.30,.20])
    # .10→.6833 of a six-second cycle = 3.5 seconds lowering.
    return dict(seconds=6,keys=dense(key,[(0,{'q':0}),(.10,{'q':0}),(.683333,{'q':1}),(.75,{'q':1}),(.96,{'q':0})],steps=96),cam_az=200,cam_el=12,props=[step])


def _supine_head_pose(hp, hands=None):
    """Supine with knees bent and the lower spine/head supported on the floor."""
    fields = dict(pelvis=[0,0,.11],p1=-90,p2=-90,hp=hp,
        ankle_l=[.42,.18,.08],ankle_r=[.42,-.18,.08],
        knee_l=[0,0,1],knee_r=[0,0,1],foot_l=[1,0,0],foot_r=[1,0,0],
        wrist_l=[.09165,.18,.035],wrist_r=[.09165,-.18,.035],
        elbow_l=[math.sqrt(.30**2-.07**2),0,-.07],elbow_r=[math.sqrt(.30**2-.07**2),0,-.07],
        hand_l=[1,0,0],hand_r=[1,0,0],palm_l=[0,0,1],palm_r=[0,0,1],grip_l=0,grip_r=0)
    if hands:
        fields.update(hands)
    return base_pose(**fields)


def chin_nod_supine():
    def key(q):
        hp=5*q
        radius=math.sqrt(.098**2*math.cos(math.radians(hp))**2+.118**2*math.sin(math.radians(hp))**2)
        p=_supine_head_pose(hp)
        p.update(head_retract=.219*math.sin(math.radians(hp))-(radius-.098),head_detail=1)
        return p
    return dict(seconds=8,keys=rep(key(0),key(1),hold_top=.06,down_end=.22,hold_bottom=.63),
                cam_az=4,cam_el=24,props=[],camera_focus=['head','neck'],camera_padding=.12)


def chin_tuck_seated():
    def key(q):
        return base_pose(pelvis=[0,0,.53],p1=0,p2=0,hp=0,head_retract=-.020+.035*q,head_detail=1,
            ankle_r=[.34,-.10,.08],ankle_l=[.34,.10,.08],foot_r=[1,0,0],foot_l=[1,0,0],
            knee_r=[1,0,0],knee_l=[1,0,0],wrist_r=[.27,-.18,.64],wrist_l=[.27,.18,.64],
            elbow_r=[1,-1,-1],elbow_l=[1,1,-1],hand_r=[1,0,0],hand_l=[1,0,0],grip_r=0,grip_l=0)
    return dict(seconds=8,keys=rep(key(0),key(1),hold_top=.06,down_end=.22,hold_bottom=.63),
                cam_az=0,cam_el=5,props=[dict(kind='chair',x=0,seat=.45)],
                camera_focus=['head','neck','chest','shoulder_r','shoulder_l'])


def chin_tuck_head_lift():
    def key(q):
        hp=6
        radius=math.sqrt(.098**2*math.cos(math.radians(hp))**2+.118**2*math.sin(math.radians(hp))**2)
        p=_supine_head_pose(hp)
        p.update(head_retract=.219*math.sin(math.radians(hp))-(radius-.098)-.025*q,head_detail=1)
        return p
    return dict(seconds=6,keys=rep(key(0),key(1),hold_top=.15,down_end=.38,hold_bottom=.30),
                cam_az=3,cam_el=20,props=[],camera_focus=['head','neck','chest','shoulder_r','shoulder_l'])


def _head_center_seated():
    # p1=p2=0: seated pelvis plus the lumbar, thoracic and neck/head segments.
    return [0.0,0.0,.11+.24+.26+.199]


def _isometric_pose(target_contact=None, working="l", palm=None, overhead=False):
    H=_head_center_seated()
    # The touching hand is vertical (+Z), so its midpoint lands on the surface with this wrist offset.
    chest_l=[.30,.22,.70]; chest_r=[.30,-.22,.70]
    overhead_l=[0,.06,H[2]+.30]; overhead_r=[0,-.06,H[2]+.30]
    wrist_l=list(overhead_l if overhead else chest_l)
    wrist_r=list(overhead_r if overhead else chest_r)
    hand_l=[0,0,1]; hand_r=[0,0,1]
    palm_l=[0,-1,0]; palm_r=[0,1,0]
    if target_contact is not None:
        target=[target_contact[i] for i in range(3)]
        target[2]-=.085
        if working=="l":
            wrist_l=target; palm_l=list(palm)
        else:
            wrist_r=target; palm_r=list(palm)
    return _seated(p1=0,p2=0,hp=0,
        wrist_l=wrist_l,wrist_r=wrist_r,
        hand_l=hand_l,hand_r=hand_r,palm_l=palm_l,palm_r=palm_r,
        elbow_l=[1,1,0],elbow_r=[1,-1,0],grip_l=.2,grip_r=.2)


def neck_isometric_4_way():
    # Approach each contact from outside the skull, resting between presses.
    H=_head_center_seated()
    # Surface centers; palms face inward toward the skull while hand direction stays vertical +Z.
    contacts=[([H[0]+.10,H[1],H[2]+.02],"l",[-1,0,0]),
              ([H[0]-.10,H[1],H[2]+.02],"l",[1,0,0]),
              ([H[0],H[1]+.10,H[2]+.02],"l",[0,-1,0]),
              ([H[0],H[1]-.10,H[2]+.02],"r",[0,1,0])]
    keys=[]
    t=0.0
    rest=_isometric_pose()
    keys.append((0,rest))
    for contact,working,palm in contacts:
        # Route the rear hand around the ear, not through the face.
        approach=[contact[i]-.14*palm[i] for i in range(3)]
        approach[1]+=.19 if working=='l' else -.19
        approach[2]-=.05
        ready=_isometric_pose(approach,working,palm)
        touch=_isometric_pose(contact,working,palm)
        keys.extend([(t+.045,ready),(t+.075,touch),(t+.175,touch),(t+.205,ready)])
        t+=.25
        if t<1: keys.append((t,rest))
    return dict(seconds=12,keys=keys,cam_az=60,cam_el=13,props=[],
                camera_focus=['head','hand_l','hand_r','shoulder_l','shoulder_r','elbow_l','elbow_r'])


def neck_head_raise_manual():
    from poses import solve,unit,sub,cross,add,mul
    def key(q):
        p=_supine_head_pose(3+22*q);p.update(head_retract=0,head_detail=1)
        j=solve(p,{});up=unit(sub(j['head'],j['neck']));forward=unit(cross(j['head_left'],up))
        forehead=add(add(j['head'],mul(forward,.091)),mul(up,.065))
        p.update(wrist_r=add(add(forehead,mul(up,-.04675)),mul(forward,.004)),
                 hand_r=up,palm_r=mul(forward,-1),grip_r=0,elbow_r=[0,-1,1])
        return p
    return dict(seconds=5,keys=rep(key(0),key(1),hold_top=.12,down_end=.48,hold_bottom=.10),
                cam_az=12,cam_el=24,props=[],camera_focus=['head','neck','chest','shoulder_r','wrist_r','elbow_r'])


def joint_circles():
    # One comfortable revolution each way per joint, easing through the
    # reversal and returning to the same stance before changing regions.
    def key(t):
        segment=int(7*t)
        u=7*t-segment
        blend=.5-.5*math.cos(math.pi*min(1,u/.15,(1-u)/.15))
        phase=min(1,max(0,(u-.15)/.7))
        angle=math.pi*(1-math.cos(2*math.pi*phase))
        c,s=math.cos(angle)*blend,math.sin(angle)*blend
        k=base_pose(pelvis=[0,0,.975],p1=0,p2=0,hp=0,head_side_tilt=0,
            **both(ankle=[0,.12,.08],knee=[1,0,0],foot=[1,0,0],
                   wrist_rel=[.06,.09,-.535],elbow=[-1,.25,-.3],hand=[0,0,-1],palm=[0,-1,0]))
        if segment==0:
            k.update(hp=5*blend+10*c,head_side_tilt=14*s)
        elif segment==1:
            for side,sign in [('l',1),('r',-1)]:
                k['wrist_'+side+'_rel']=[.06+.18*c,sign*(.09+.34*blend),-.535+.33*blend+.165*s]
        elif segment in (2,3):
            for side,sign in [('l',1),('r',-1)]:
                r=.15 if segment==2 else 0
                k['wrist_'+side+'_rel']=[.06+.24*blend,sign*(.09+.075*blend+r*c),-.535+.275*blend+r*s]
                k['hand_'+side]=[blend,sign*.5*c if segment==3 else 0,-1+blend+(.5*s if segment==3 else 0)]
        elif segment==4:
            k['pelvis']=[.085*c,.09*s,.975-.055*blend]
        elif segment==5:
            k['pelvis']=[.04*c,.045*s,.975-.10*blend+.025*c]
            for side in ('l','r'):
                k['knee_'+side]=[1,.4*s,0]
        else:
            k['pelvis']=[0,.07*blend,.975]
            k['ankle_r']=[.25*blend,-.12,.08+.18*blend]
            k['foot_r']=[1,.47*c,.47*s]
        return k
    return dict(seconds=28,keys=[(i/672,key(i/672)) for i in range(672)],cam_az=49,cam_el=10,props=[])


def deep_squat_hold():
    def key(t):
        shift=.02*math.sin(2*math.pi*t)
        return base_pose(pelvis=[-.18,shift,.34],p1=35,p2=25,hp=-5,
            ankle_l=[0,.20,.08],ankle_r=[0,-.20,.08],
            knee_l=[1,.15,0],knee_r=[1,-.15,0],foot_l=[1,0,0],foot_r=[1,0,0],
            wrist_l_rel=[.48,.04,-.03],wrist_r_rel=[.48,-.04,-.03],
            elbow_l=[0,1,-1],elbow_r=[0,-1,-1],hand_l=[1,0,0],hand_r=[1,0,0])
    return dict(seconds=4,keys=[(i/64,key(i/64)) for i in range(64)],cam_az=30,cam_el=10,props=[])


def hip_raise_pushup():
    def key(t):
        sag=math.sin(math.pi*(t-.12)/.28)**2 if .12<t<.40 else 0
        pike=math.sin(math.pi*(t-.40)/.54)**2 if .40<t<.94 else 0
        return _hip_raise_supported(15-4*sag+31*pike)
    return dict(seconds=5,keys=[(i/160,key(i/160)) for i in range(160)],cam_az=30,cam_el=20,props=[])


def leg_swings():
    # The free leg passes in front of the stance shin on the inward swing.
    def key(t):
        stage=int(2*t)
        u=2*t-stage
        ramp=math.sin(math.pi*min(.5,4*u,4*(1-u)))**2
        a=math.radians(22+26*u)*math.sin(4*math.pi*u)*ramp
        forward=.30*math.sin(math.pi*min(.5,6*u,6*(1-u)))**2 if stage else 0
        r=math.sqrt(.854**2-forward**2)
        ankle=[forward if stage else r*math.sin(a),
               -.055-r*math.sin(a) if stage else -.055,.945-r*math.cos(a)]
        return base_pose(pelvis=[0,.035,.975],p1=0,p2=0,hp=0,
            ankle_l=[0,.12,.08],ankle_r=ankle,knee_l=[1,0,0],knee_r=[1,0,0],
            foot_l=[1,0,0],foot_r=[1,0,.45*math.sin(a) if not stage else .1*ramp],
            wrist_l=[.16,.665,1.40],elbow_l=[-1,1,-1],hand_l=[0,0,1],palm_l=[0,1,0],
            wrist_r_rel=[.08,-.18,-.48],elbow_r=[-1,-1,0],hand_r=[0,0,-1])
    wall=dict(kind='box',center=[0,.715,1],size=[1.25,.05,2])
    return dict(seconds=9,keys=[(i/216,key(i/216)) for i in range(216)],cam_az=49,cam_el=10,props=[wall])


def _hip_raise_supported(a):
    # Pivot about fixed toe tips. Lower the heels as the hips fold, then
    # intersect the straight trunk and arm circles about the hip and palm.
    phi=math.radians(72*max(0,(a-15)/31))
    foot=[math.sin(phi),0,-math.cos(phi)]
    ax=-.67-.20*foot[0]
    az=.020-.20*foot[2]
    rad=math.radians(a)
    leg=math.sqrt(.8695**2-.01**2)
    x=ax+leg*math.cos(rad)
    z=az+leg*math.sin(rad)
    dx,dz=.55-x,.035-z
    dist=math.hypot(dx,dz)
    angle=math.atan2(dx,dz)-math.acos((dist**2+.50**2+.05**2-.569**2)/dist)
    pitch=math.degrees(angle)
    return base_pose(pelvis=[x+.03*math.sin(angle),0,z+.03*math.cos(angle)],
        p1=pitch,p2=pitch,hp=0,**both(ankle=[ax,.10,az],knee=[0,0,-1],foot=foot,
        wrist=[.55,.23,.035],elbow=[-1,.2,0],hand=[1,0,0],palm=[0,0,-1],grip=0))

EXERCISES = {
    "spanish-squat": spanish_squat,
    "terminal-knee-extension": terminal_knee_extension,
    "petersen-step-up": petersen_step_up,
    "stair-descent-slow": stair_descent_slow,
    "chin-nod-supine": chin_nod_supine,
    "chin-tuck-seated": chin_tuck_seated,
    "chin-tuck-head-lift": chin_tuck_head_lift,
    "neck-isometric-4-way": neck_isometric_4_way,
    "neck-head-raise-manual": neck_head_raise_manual,
    "joint-circles": joint_circles,
    "leg-swings": leg_swings,
    "deep-squat-hold": deep_squat_hold,
    "hip-raise-pushup": hip_raise_pushup,
}