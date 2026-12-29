"""R8 stretch poses: grounded holds and clearly differentiated seated twists."""
from poses import base_pose, pt, rep, solve


def _standing(**kw):
    fields=dict(pelvis=[0, 0, .975], p1=0, p2=0, hp=0,
        ankle_l=[0,.10,.08], ankle_r=[0,-.10,.08], foot_l=[1,0,0], foot_r=[1,0,0])
    fields.update(kw)
    return base_pose(**fields)


def overhead_arm_pull():
    def key(lean):
        # Pitch in the lateral plane, counter-rotate the frame to face forward.
        k=_standing(yaw=90,roll=-90,p1=lean*.4,p2=lean,
            wrist_r_rel=[-.225,.075,.08],elbow_r=[-.25,0,1],hand_r=[0,.4,-1],
            palm_r=[1,0,0],elbow_l=[-1,1,1],hand_l=[.38,-1,0],palm_l=[0,0,-1],grip_l=.35)
        j=solve(k,{})
        e=j['elbow_r']
        k['wrist_l']=[e[0]-.034,e[1]+.082,e[2]+.038]
        return k
    return dict(seconds=4,keys=rep(key(0),key(14)),cam_az=-74,cam_el=8,props=[],
                camera_focus=['pelvis','head','elbow_r','elbow_l','wrist_l','wrist_r'])


def downward_dog():
    from families.neck_knee_warmup import _hip_raise_supported
    k=_hip_raise_supported(46)
    return dict(seconds=4,keys=rep(k,_hip_raise_supported(45.8)),cam_az=20,cam_el=20,props=[])


def groin():
    # Lateral lunge: pelvis shifts toward the camera-side/right foot while the left leg stays long.
    def k(py,pz,left_y):
        return base_pose(pelvis=[0,py,pz],p1=0,p2=0,hp=0,
          ankle_r=[0,-.50,.08],ankle_l=[0,left_y,.08], foot_r=[1,0,0],foot_l=[1,0,0],
          knee_r=[1,0,0],knee_l=[1,0,0], wrist_r_rel=[.18,-.18,-.40],wrist_l_rel=[.18,.18,-.40],
          elbow_r=[0,0,-1],elbow_l=[0,0,-1])
    return dict(seconds=3,keys=rep(k(-.375,.665,.38),k(-.38,.66,.38)),cam_az=68,cam_el=12,props=[])


def shoulder_er():
    frame=dict(kind="box",center=[.34,-.405,1.02],size=[.22,.06,2.04])
    def key(turn):
        return _standing(thoracic_twist=turn,wrist_r=[.26,-.35,1.15],
            elbow_r=[0,0,-1],hand_r=[.8,0,.6],palm_r=[0,-1,0],
            wrist_l_rel=[.11,.04,-.54],elbow_l=[-1,1,0],hand_l=[0,0,-1])
    return dict(seconds=4,keys=rep(key(0),key(21)),cam_az=109,cam_el=19,props=[frame],
                camera_focus=['head','pelvis','wrist_r','elbow_r','shoulder_l','hand_r'])


def wrist_prayer():
    def k(z):
        y=-.018
        return _standing(wrist_r=[.19,y,z],wrist_l=[.19,-y,z],hand_r=[0,0,1],hand_l=[0,0,1],
          palm_r=[0,1,0],palm_l=[0,-1,0],elbow_r=[0,-1,0],elbow_l=[0,1,0])
    return dict(seconds=3,keys=rep(k(1.34),k(1.20)),cam_az=35,cam_el=12,props=[])


def wrist_reverse_prayer():
    def k(z):
        y=-.018
        return _standing(wrist_r=[.19,y,z],wrist_l=[.19,-y,z],hand_r=[0,0,-1],hand_l=[0,0,-1],
          palm_r=[0,-1,0],palm_l=[0,1,0],elbow_r=[0,-1,0],elbow_l=[0,1,0])
    return dict(seconds=3,keys=rep(k(1.20),k(1.37)),cam_az=74,cam_el=7,props=[],
                camera_focus=["head","elbow_l","elbow_r","hand_r","pelvis"])


def spiderman():
    import math
    def k(z):
        # Long rear leg; lead foot lies outside the same-side palm.
        rearx=-.955
        px=rearx+.03+math.sqrt(.8695**2-(z-.218)**2-.01**2)
        return base_pose(pelvis=[px,0,z],p1=78,p2=78,hp=0,
          ankle_r=[.30,-.38,.08],ankle_l=[rearx,.10,.218],foot_r=[1,0,0],foot_l=[0,0,-1],
          knee_r=[.6,-.45,1],knee_l=[0,0,-1],wrist_r=[.42,-.20,.035],wrist_l=[.42,.22,.035],
          hand_r=[1,0,0],hand_l=[1,0,0],palm_r=[0,0,-1],palm_l=[0,0,-1],elbow_r=[-1,0,0],elbow_l=[-1,0,0])
    return dict(seconds=3,keys=rep(k(.39),k(.36)),cam_az=13,cam_el=22,props=[])


def neck_side():
    chair=dict(kind="chair",x=0,seat=.45)
    # Hold the right side of the seat so that shoulder stays low; tilt the
    # head toward the free shoulder, with a small nose turn and chin pitch.
    def k(tilt, turn, pitch):
        return base_pose(pelvis=[0,0,.53],p1=0,p2=0,hp=pitch,
          ankle_l=[.35,.10,.08],ankle_r=[.35,-.10,.08],foot_l=[1,0,0],foot_r=[1,0,0],
          knee_l=[1,0,0],knee_r=[1,0,0],
          wrist_r=[-.18,-.25,.55],hand_r=[0,0,-1],palm_r=[0,1,0],grip_r=.8,elbow_r=[1,-1,0],
          wrist_l=[.14,.10,.56],hand_l=[0,0,-1],elbow_l=[1,1,0],
          head_side_tilt=tilt,head_turn=turn)
    a=k(0,0,0); b=k(-18,-6,5)
    return dict(seconds=4,keys=rep(a,b,hold_top=.12,down_end=.50,hold_bottom=.12),
                cam_az=77,cam_el=8,props=[chair],
                camera_focus=["head","neck","shoulder_l","shoulder_r","wrist_r","chest"])


def sphinx():
    import math
    def key(pitch):
        k=base_pose(pelvis=[0,0,.11],p1=76,p2=pitch,hp=-9,
          ankle_l=[-.897,.10,.08],ankle_r=[-.897,-.10,.08],knee_l=[0,0,-1],knee_r=[0,0,-1],foot_l=[-1,0,0],foot_r=[-1,0,0])
        for s,sg in [('r',-1),('l',1)]:
            k['wrist_'+s]=[.662,sg*.18,.04]
            k['elbow_'+s]=[0,0,-1]
            k['hand_'+s]=[1,0,0];k['palm_'+s]=[0,0,-1]
        return k
    return dict(seconds=4,keys=rep(key(42),key(40)),cam_az=20,cam_el=12,props=[])


def knee_to_chest():
    from poses import solve
    def k(ax):
        k=base_pose(pelvis=[0,0,.11],p1=-90,p2=-90,hp=0,
          ankle_l=[.899,.10,.08],ankle_r=[ax,-.10,.42],knee_l=[0,0,1],knee_r=[-1,0,1],foot_l=[1,0,0],foot_r=[1,0,0])
        j=solve(k,[]);q=j['knee_r']
        for s,sg in [('r',-1),('l',1)]:
            k['wrist_'+s]=[q[0]-.06,q[1]+sg*.035,q[2]-.085]
            k['hand_'+s]=[0,0,1];k['palm_'+s]=[1,0,0];k['elbow_'+s]=[0,sg,0];k['grip_'+s]=.6
        return k
    return dict(seconds=3,keys=rep(k(.12),k(.08)),cam_az=25,cam_el=24,props=[])


def figure_four():
    from poses import solve
    def k(pull):
        k=base_pose(pelvis=[0,0,.11],p1=-90,p2=-90,hp=0,
          ankle_l=[.33-pull,.10,.29+pull],ankle_r=[.25,.18,.47],knee_l=[0,0,1],knee_r=[0,-1,0],foot_l=[1,0,0],foot_r=[0,1,0])
        j=solve(k,[]);q=j['knee_l'];k['ankle_r']=[q[0]+.03,q[1]-.06,q[2]+.045]
        q=[(q[i]+j['hip_l'][i])*.5 for i in range(3)]
        for s,sg in [('r',-1),('l',1)]:
            k['wrist_'+s]=[q[0]-.07,q[1]+sg*.045,q[2]-.085]
            k['hand_'+s]=[0,0,1];k['palm_'+s]=[1,0,0];k['elbow_'+s]=[0,sg,0];k['grip_'+s]=.6
        return k
    return dict(seconds=3,keys=rep(k(0),k(.075)),cam_az=-20,cam_el=44,props=[])


def split_front():
    import math
    blocks=[dict(kind='box',center=[.10,y,.06],size=[.24,.20,.12]) for y in (-.20,.20)]
    def k(z):
        x=math.sqrt(.8695**2-(z-.03-.08)**2)
        return base_pose(pelvis=[0,0,z],p1=0,p2=0,hp=0,
          ankle_r=[x,-.10,.08],ankle_l=[-x,.10,.08],foot_r=[1,0,0],foot_l=[-1,0,0],knee_r=[0,0,1],knee_l=[0,0,1],
          wrist_r=[.02,-.20,.155],wrist_l=[.02,.20,.155],hand_r=[1,0,0],hand_l=[1,0,0],palm_r=[0,0,-1],palm_l=[0,0,-1],elbow_r=[-1,0,0],elbow_l=[-1,0,0])
    return dict(seconds=3,keys=rep(k(.20),k(.18)),cam_az=30,cam_el=18,props=blocks)


def split_middle():
    import math
    def k(z):
        p=55;hipz=z-.03*math.cos(math.radians(p));hy=math.sqrt(.8695**2-(hipz-.068)**2)+.09
        return base_pose(pelvis=[0,0,z],p1=p,p2=p,hp=-15,
          ankle_r=[-.03*math.sin(math.radians(p)),-hy,.068],ankle_l=[-.03*math.sin(math.radians(p)),hy,.068],foot_r=[0,-.25,1],foot_l=[0,.25,1],knee_r=[0,0,1],knee_l=[0,0,1],
          wrist_r=[.63,-.20,.035],wrist_l=[.63,.20,.035],hand_r=[1,0,0],hand_l=[1,0,0],palm_r=[0,0,-1],palm_l=[0,0,-1],elbow_r=[-1,0,0],elbow_l=[-1,0,0])
    return dict(seconds=3,keys=rep(k(.20),k(.18)),cam_az=80,cam_el=20,props=[])


def _twist(variant):
    # The shoulder girdle turns over a still pelvis. The angle increases with
    # each named level; arm positions then distinguish elbow anchor, calf reach,
    # towel bind, and full clasp. All feet and knees remain in their authored
    # support positions while the twist returns to neutral on each loop.
    import math

    # Show a right-knee cross-leg twist. In this rig positive thoracic_twist
    # turns the chest toward figure-left, so the rightward twist is negative.
    angles = {"straight": -48, "easy": -50, "half": -52, "threequarter": -54, "full": -56}
    def key(twist):
        if variant == "straight":
            # One leg long; the other foot is planted beside the opposite knee.
            ankle_l=[.86,.10,.08]; ankle_r=[.38,.38,.08]
            knee_l=[0,0,1]; knee_r=[-1,1,2]
        else:
            # Fold the left foot beside the opposite buttock, knee on the mat,
            # then cross the right foot beyond that leg.
            ankle_l=[.18,-.18,.08]; ankle_r=[.38,.38,.08]
            knee_l=[2,.5,0]; knee_r=[-1,1,2]
        k=base_pose(pelvis=[0,0,.083],p1=0,p2=0,yaw=0,hp=0,
          ankle_l=ankle_l,ankle_r=ankle_r,knee_l=knee_l,knee_r=knee_r,
          foot_l=[1,0,0],foot_r=[1,0,0],thoracic_twist=twist,head_turn=twist*.35)
        j=solve(k,{})
        props=[]
        # The opposite elbow braces outside the bent knee; half twist slides
        # that hand down the outside of the crossed calf toward the instep.
        if variant in ("straight", "easy", "half"):
            kn=j["knee_r"]
            if variant == "half":
                ank=j["ankle_r"]
                target=[kn[i]*.34+ank[i]*.66 for i in range(3)]
                target[1]+=.033
                k["wrist_l"]=target
                k["hand_l"]=[.15,.35,-.92]; k["palm_l"]=[1,0,0]
            else:
                # Keep the hand just beyond the knee so the solved elbow,
                # rather than the wrist, lands against its outside edge.
                target=[kn[0]+.20,kn[1]+.20,kn[2]]
                k["wrist_l"]=[target[i] for i in range(3)]
                k["hand_l"]=[0,0,1]; k["palm_l"]=[1,0,0]
                k["elbow_l"]=[-1,-1,0]
            k["wrist_r"]=[-.04,-.20,.035]
            k["hand_r"]=[-1,0,0]; k["palm_r"]=[0,0,-1]
            k["elbow_r"]=[-1,-1,0]
        else:
            # The left arm wraps around the outside of the bent right knee;
            # the right arm reaches behind to meet it. The towel bridges the
            # gap at 3/4 level, then the wrists clasp at the full level.
            k["wrist_l"]=[-.20,.23,.22]; k["hand_l"]=[0,-1,0]; k["palm_l"]=[1,0,0]
            k["wrist_r"]=[-.20,-.17,.22]; k["hand_r"]=[0,1,0]; k["palm_r"]=[-1,0,0]
            k["elbow_l"]=[1,0,.5]; k["elbow_r"]=[-1,-1,0]
            k["grip_l"]=k["grip_r"]=.7
            if variant == "threequarter":
                props=[dict(kind="rod",a=pt("wrist_r"),b=pt("wrist_l"),r=.012)]
            else:
                # Close the wrapped front arm to the back arm for a visible clasp.
                k["wrist_r"]=[-.20,.17,.22]
        return k,props

    neutral, _ = key(0)
    turned, props = key(angles[variant])
    return dict(seconds=4,keys=rep(neutral,turned,hold_top=.12,down_end=.50,hold_bottom=.12),
                cam_az=118 if variant == "half" else (140 if variant in ("straight","easy") else -140),cam_el=22,props=props)


def twist_straight(): return _twist("straight")
def twist_easy(): return _twist("easy")
def twist_half(): return _twist("half")
def twist_threequarter(): return _twist("threequarter")
def twist_full(): return _twist("full")


EXERCISES = {
 "stretch-overhead-arm-pull":overhead_arm_pull,"stretch-downward-dog":downward_dog,
 "stretch-groin":groin,"stretch-shoulder-er":shoulder_er,"stretch-wrist-prayer":wrist_prayer,
 "stretch-wrist-reverse-prayer":wrist_reverse_prayer,"stretch-spiderman":spiderman,
 "stretch-neck-side":neck_side,"stretch-sphinx":sphinx,"stretch-knee-to-chest":knee_to_chest,
 "stretch-figure-four":figure_four,"stretch-split-front":split_front,"stretch-split-middle":split_middle,
 "stretch-twist-straight-leg":twist_straight,"stretch-twist-easy":twist_easy,
 "stretch-twist-half":twist_half,"stretch-twist-three-quarter":twist_threequarter,"stretch-twist-full":twist_full,
}