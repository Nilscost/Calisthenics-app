"""Handstand, headstand, and elbow-lever progressions for R8."""
import math
from poses import base_pose, both, rep, dense

MAT = [dict(kind="box", center=[-0.30, 0, 0.02], size=[0.75, 0.85, 0.04])]
WALL = [dict(kind="box", center=[0.025, 0, 1.2], size=[0.05, 1.6, 2.4])]


def _arms(wx=-0.25, wy=0.24, wz=0.035, elbow=(0, 1, 0), hand=(1, 0, 0), palm=(0, 0, -1)):
    return both(wrist=[wx, wy, wz], elbow=list(elbow), hand=list(hand), palm=list(palm), grip=0.0)


def _inv(pz=1.05, px=-0.22, p=180, ankles=None, wx=-0.22, wy=0.24, elbow=(0, 1, 0), wz=0.035):
    if ankles is None:
        ankles = [[px, 0.02, pz + 0.895], [px, -0.02, pz + 0.895]]
    return base_pose(pelvis=[px, 0, pz], p1=p, p2=p, hp=0,
        ankle_l=ankles[0], ankle_r=ankles[1], knee_l=[1,0,0], knee_r=[1,0,0],
        foot_l=[1,0,0], foot_r=[1,0,0], **_arms(wx, wy, wz, elbow))


def _pike(pelvis, p, wristx, wristz, anklex=-0.95, anklez=0.08, elbow=(-0.5,0.7,1)):
    return base_pose(pelvis=[pelvis,0,p],p1=140,p2=140,hp=0,
      **both(ankle=[anklex,0.10,anklez],foot=[1,0,-0.3],knee=[0,0,1],
             wrist=[wristx,0.22,wristz],elbow=list(elbow),hand=[1,0,0],palm=[0,0,-1],grip=0))


def pike_pushup_hands_elevated():
    seat=.48
    chair=[dict(kind="chair",x=.28,seat=seat)]
    def k(pz,p2,wx):
        return base_pose(pelvis=[-.35,0,pz],p1=18,p2=p2,hp=0,
          **both(ankle=[-.82,.10,.08],foot=[1,0,-.3],knee=[0,0,1],wrist=[wx,.22,seat+.04],elbow=[-.4,.6,1],hand=[1,0,0],palm=[0,0,-1],grip=0))
    a=k(.84,125,.28); b=k(.75,135,.28)
    return dict(seconds=3,keys=rep(a,b),cam_az=30,cam_el=18,props=chair)


def _vertical_press(wall=False, mat=False):
    height = 0 if mat else .40
    props = []
    if mat:
        props.append(dict(kind='box',center=[-.15,0,.02],size=[.34,.28,.04]))
    else:
        for y in (-.22,.22):
            props.append(dict(kind='rod',a=[-.18,y,height],b=[.18,y,height],r=.02))
            for x in (-.15,.15):
                props.append(dict(kind='rod',a=[x,y,0],b=[x,y,height],r=.018))
                props.append(dict(kind='rod',a=[x,y-.10,.018],b=[x,y+.10,.018],r=.018))
    if wall:
        props.append(dict(kind='box',center=[-.485,0,1.3],size=[.05,.72,2.6]))

    def key(d):
        tilt = -10+25*d if wall else (12 if mat else 33)*d
        t = math.radians(tilt)
        sx = (-.105 if mat else -.275)*d
        sz = height + (.035 if mat else .05) + .567*(1-d) + (.333 if mat else .02)*d
        px, pz = sx+.47*math.sin(t), sz+.47*math.cos(t)
        ax = -.24 if wall else .13*d
        az = pz+.03*math.cos(t)+math.sqrt(.869**2-(ax-px-.03*math.sin(t))**2-.04**2)
        return base_pose(pelvis=[px,0,pz],p1=180+tilt,p2=180+tilt,
            **both(ankle=[ax,.05,az],knee=[-1,0,0],foot=[-1,0,0] if wall else [-.25,0,1],
                   wrist=[0,.22,height+(.035 if mat else .05)],elbow=[1,.3,.65],hand=[-1,0,0],
                   palm=[0,0,-1],grip=0 if mat else .94))
    return dict(seconds=3.6,keys=dense(key,rep(dict(d=0),dict(d=1)),86),cam_az=18,cam_el=7,props=props)


def hspu_wall_deficit():
    return _vertical_press(wall=True)


def hspu_free_head():
    return _vertical_press(mat=True)


def hspu_free():
    return _vertical_press()


def handstand_wall_plank():
    # Straight body line from feet at hip-height on the wall to hands on the floor.
    p=-120; ux=math.sin(math.radians(p)); uz=math.cos(math.radians(p))
    pelvis=[.90*ux,0,1.02+.90*uz]
    shoulder_x=pelvis[0]+.47*ux; shoulder_z=pelvis[2]+.47*uz
    wx=shoulder_x-math.sqrt(.565**2-(shoulder_z-.035)**2)
    def key(dz):
        return base_pose(pelvis=[pelvis[0],0,pelvis[2]+dz],p1=p,p2=p,hp=0,
          ankle_l=[0,.09,1.02],ankle_r=[0,-.09,1.02],knee_l=[0,1,0],knee_r=[0,-1,0],foot_l=[1,0,0],foot_r=[1,0,0],
          wrist_l=[wx,.18,.035],wrist_r=[wx,-.18,.035],elbow_l=[0,1,0],elbow_r=[0,-1,0],hand_l=[-1,0,0],hand_r=[-1,0,0],palm_l=[0,0,-1],palm_r=[0,0,-1],grip_l=0,grip_r=0)
    wall=[dict(kind="box",center=[.04,0,1.2],size=[.05,1.6,2.4])]
    return dict(seconds=3,keys=rep(key(0),key(.005)),cam_az=-30,cam_el=12,props=wall)


def handstand_wall_walk_up():
    """Plank at the wall base, feet climb, then three alternating planted hand
    steps per side bring the hands in to a near-vertical toe-anchored handstand.

    The body is one straight line (ankle-to-shoulder 1.37 m). Feet stay on the
    wall face (toe x = 0) and climb first; the shoulders then travel in while
    the hands alternate: each hand is planted (zero slide, floor height) except
    during its own short swing, and its planted spot is chosen so the arm never
    needs more than its reach over the whole planted period.
    """
    from poses import steady_progress
    wall=[dict(kind="box",center=[.025,0,1.2],size=[.05,1.6,2.4])]
    LEN=1.37; U_A=.20; EVENTS=6; U0=.21; U1=.96; SWING=.96; MARGIN=.03; LIFT=.07
    def smooth(x):
        x=max(0.,min(1.,x)); return x*x*(3-2*x)
    def geom(u):
        if u<=U_A:
            az=.082+(1.0-.082)*smooth(u/U_A); sz=.45
            sx=-.2-math.sqrt(LEN*LEN-(az-sz)**2); return az,sx,sz
        b=steady_progress((u-U_A)/(1-U_A),.18)
        sz=.45+.145*b**1.5
        sx0=-.2-math.sqrt(LEN*LEN-(1.0-.45)**2)
        sx=sx0+(-.2-sx0)*b
        return sz+math.sqrt(max(LEN*LEN-(sx+.2)**2,0)),sx,sz
    def window(u):
        sx,sz=geom(u)[1:]
        return sx,math.sqrt(max(.565**2-(sz-.035)**2,0))
    sp=(U1-U0)/EVENTS
    events=[(U0+e*sp+sp*(1-SWING)/2,U0+e*sp+sp*(1+SWING)/2) for e in range(EVENTS)]
    def stances(hand):
        mine=[e for e in range(EVENTS) if e%2==hand]
        periods=[]; prev=0.
        for e in mine:
            periods.append((prev,events[e][0])); prev=events[e][1]
        periods.append((prev,1.))
        out=[]
        for a,b in periods:
            lo,hi=-9.,9.
            for i in range(61):
                sx,d=window(a+(b-a)*i/60); lo=max(lo,sx-d+MARGIN); hi=min(hi,sx+d-MARGIN)
            out.append(lo+min(.01,(hi-lo)/2))  # straightest arm that never overreaches
        out[-1]=max(lo,min(hi,-.2))
        return mine,out
    plan=[stances(0),stances(1)]
    def hand(u,side):
        mine,xs=plan[side]
        for k,e in enumerate(mine):
            a,b=events[e]
            if u<a: return xs[k],0.
            if u<=b:
                f=(u-a)/(b-a); g=smooth((f-.12)/.76)  # lift first, travel while clear, then plant
                return xs[k]+(xs[k+1]-xs[k])*g,LIFT*math.sin(math.pi*f)**2
        return xs[-1],0.
    def k(u):
        az,sx,sz=geom(u)
        ux=(sx+.2)/LEN; uz=(sz-az)/LEN
        p=-math.degrees(math.acos(max(-1,min(1,uz))))
        px=-.2+.9*ux; pz=az+.9*uz
        (xl,zl),(xr,zr)=hand(u,0),hand(u,1)
        return base_pose(pelvis=[px,0,pz],p1=p,p2=p,hp=0,
          ankle_l=[-.20,.09,az],ankle_r=[-.20,-.09,az],knee_l=[0,1,0],knee_r=[0,-1,0],foot_l=[1,0,0],foot_r=[1,0,0],
          wrist_l=[xl,.18,.035+zl],wrist_r=[xr,-.18,.035+zr],elbow_l=[0,1,0],elbow_r=[0,-1,0],hand_l=[-1,0,0],hand_r=[-1,0,0],palm_l=[0,0,-1],palm_r=[0,0,-1],grip_l=0,grip_r=0)
    keys=[]
    n=216
    for i in range(n+1):
        phase=i/n
        if phase<.02: u=0.
        elif phase<.48: u=(phase-.02)/.46
        elif phase<.52: u=1.
        elif phase<.98: u=1-(phase-.52)/.46
        else: u=0.
        keys.append((phase,k(u)))
    return dict(seconds=9,keys=keys,interpolation='continuous',cam_az=-30,cam_el=12,props=wall)


def handstand_toe_pulls():
    a=_inv(1.07,-.22,180,[[-.22,.095,1.965],[-.22,-.095,1.965]],-.22,.18)
    b=_inv(1.07,-.22,180,[[-.33,.005,1.94],[-.33,-.005,1.94]],-.22,.18)
    c=_inv(1.07,-.22,180,[[-.22,.095,1.965],[-.22,-.095,1.965]],-.22,.18)
    return dict(seconds=3,keys=[(0,a),(.4,b),(.55,b),(.95,c)],cam_az=-30,cam_el=12,props=WALL)


def handstand_wall_one_foot():
    a=_inv(1.07,-.22,180,[[-.22,.095,1.965],[-.22,-.095,1.965]],-.22,.18)
    b=_inv(1.07,-.22,180,[[-.22,.095,1.97],[-.245,-.095,1.965]],-.22,.18)
    c=_inv(1.07,-.22,180,[[-.27,.095,1.965],[-.22,-.095,1.965]],-.22,.18)
    d=_inv(1.07,-.22,180,[[-.22,.095,1.965],[-.22,-.095,1.965]],-.22,.18)
    return dict(seconds=3,keys=[(0,a),(.25,b),(.5,c),(.75,d)],cam_az=-30,cam_el=12,props=WALL)


def handstand_kick_up():
    from poses import L, trunk_frame
    mat=MAT
    def k(pel,pitch,ankles,wx=-.20):
        pelvis=list(pel)
        up,left=trunk_frame(pitch)
        def knee_pole(ankle,side):
            hip=[pelvis[i]+left[i]*(side*L["hip_w"])-.03*up[i] for i in range(3)]
            # A fixed +X pole becomes parallel to the leg as it sweeps
            # through horizontal, which flips the solved knee. Keep the pole
            # in the sagittal plane and perpendicular to the actual leg axis.
            v=[ankle[i]-hip[i] for i in range(3)]
            return [v[2],0,-v[0]]
        return base_pose(pelvis=list(pel),p1=pitch,p2=pitch,hp=0,
          ankle_l=list(ankles[0]),ankle_r=list(ankles[1]),knee_l=knee_pole(ankles[0],1),knee_r=knee_pole(ankles[1],-1),foot_l=[1,0,0],foot_r=[1,0,0],**_arms(wx,.18,.035,(0,1,0)))
    start=k([-.42,0,.70],130,[[-.86,.08,.08],[-.16,-.08,.08]])
    rise=k([-.34,0,.82],150,[[-.52,.08,.60],[-.18,-.08,1.10]])
    top=k([-.22,0,1.07],180,[[-.22,.095,1.965],[-.22,-.095,1.965]])
    keys=[(0,start),(.02,start),(.16,rise),(.46,top),(.55,top),(.85,rise),(.98,start)]
    return dict(seconds=8,keys=keys,interpolation="continuous",cam_az=30,cam_el=16,props=mat)


def handstand_free():
    def key(pz):
        return base_pose(pelvis=[0,0,pz],p1=180,p2=180,hp=0,
          ankle_l_rel=[0,.005,.8697],ankle_r_rel=[0,-.005,.8697],knee_l=[1,0,0],knee_r=[1,0,0],foot_l=[1,0,0],foot_r=[1,0,0],
          wrist_l=[0,.18,.035],wrist_r=[0,-.18,.035],elbow_l=[0,1,0],elbow_r=[0,-1,0],hand_l=[1,0,0],hand_r=[1,0,0],palm_l=[0,0,-1],palm_r=[0,0,-1],grip_l=0,grip_r=0)
    a=key(1.07); b=key(1.075); c=key(1.07)
    return dict(seconds=3,keys=[(0,a),(.45,b),(.55,b),(.95,c)],cam_az=30,cam_el=18,props=MAT)


def _wide_press(wall):
    # Rotate straight legs out in the frontal plane. The shoulders move first;
    # the feet stay put until the lean has loaded the hands.
    surface=0 if wall else .28
    props=([dict(kind='box',center=[.335,0,1.16],size=[.05,1.05,2.32])] if wall else
           [dict(kind='box',center=[.32,0,.14],size=[.50,1.85,.28])])
    def key(q):
        tilt=math.radians((52 if wall else 36)*(1-q))
        dx=(.31 if wall else .24)*(1-q)
        px=.47*math.sin(tilt)-dx
        pz=.035+math.sqrt(.569**2-dx**2)+.47*math.cos(tilt)
        hx=px+.03*math.sin(tilt)
        hz=pz+.03*math.cos(tilt)
        ax=.222 if wall else .31*(1-q)
        radius=math.sqrt(.8696**2-(ax-hx)**2)
        start=math.radians(52 if wall else 36)
        h0=.035+math.sqrt(.569**2-(.31 if wall else .24)**2)+.50*math.cos(start)
        x0=.50*math.sin(start)-(.31 if wall else .24)
        radius0=math.sqrt(.8696**2-((.222 if wall else .31)-x0)**2)
        angle=math.acos((surface+.08-h0)/radius0)*(1-q)-.042*q
        y=.09+radius*math.sin(angle)
        z=hz+radius*math.cos(angle)
        return base_pose(pelvis=[px,0,pz],p1=180+math.degrees(tilt),p2=180+math.degrees(tilt),
            **both(ankle=[ax,y,z],foot=[-1,0,.7*q],knee=[-1,0,0]),
            **_arms(0,.18,hand=(-1,0,0)))
    path=[(0,1),(.07,1),(.62,0),(.70,0),(.98,1)] if wall else [(0,0),(.06,0),(.45,1),(.54,1),(.95,0)]
    return dict(seconds=8 if wall else 6,keys=dense(key,[(t,dict(q=q)) for t,q in path],240),
                interpolation='continuous',cam_az=-49,cam_el=10,props=props)


def handstand_press_wall_negative():
    return _wide_press(True)


def handstand_press_elevated():
    return _wide_press(False)


def handstand_press_straddle():
    from poses import steady_progress
    wrist_x=-.55
    def k(t):
        p2=180
        spread=.45*(1-t)+.005*t
        leg_xz=math.sqrt(.899*.899-spread*spread)
        dz=.53+.035*t; reach=.565
        p0=math.degrees(math.acos(max(-1,min(1,(.565-.08+.23)/(math.sqrt(.899*.899-.45*.45)+.24)))))
        p1=p0+(180-p0)*t
        dx=math.sqrt(max(reach*reach-dz*dz,0))
        shoulder=[wrist_x+dx,0,.035+dz]
        u1=[math.sin(math.radians(p1)),0,math.cos(math.radians(p1))]
        u2=[0,0,-1]
        pelvis=[shoulder[0]-.24*u1[0]-.23*u2[0],0,shoulder[2]-.24*u1[2]-.23*u2[2]]
        ax=pelvis[0]-leg_xz*u1[0]; az=pelvis[2]-leg_xz*u1[2]
        # Flat in the initial floor contact; rotate with the legs into a
        # pointed handstand foot. Keep a nonzero shin/toe angle so the heel
        # frame cannot flip through its collinear fallback.
        foot_angle=math.radians(-250*t)
        foot=[math.cos(foot_angle),0,math.sin(foot_angle)]
        return base_pose(pelvis=pelvis,p1=p1,p2=p2,hp=0,
          ankle_l=[ax,.09+spread,az],ankle_r=[ax,-.09-spread,az],
          knee_l=[0,0,1],knee_r=[0,0,1],foot_l=foot,foot_r=foot,
          wrist_l=[wrist_x,.18,.035],wrist_r=[wrist_x,-.18,.035],elbow_l=[0,1,0],elbow_r=[0,-1,0],hand_l=[1,0,0],hand_r=[1,0,0],palm_l=[0,0,-1],palm_r=[0,0,-1],grip_l=0,grip_r=0)
    keys=[]
    for i in range(193):
        phase=i/192
        if phase<.06:progress=0
        elif phase<.46:progress=steady_progress((phase-.06)/.40)
        elif phase<.54:progress=1
        elif phase<.94:progress=1-steady_progress((phase-.54)/.40)
        else:progress=0
        keys.append((phase,k(progress)))
    return dict(seconds=8,keys=keys,interpolation='continuous',
                cam_az=30,cam_el=18,props=[],motion_profile='straddle-press-foot-frame')


def handstand_press_bent_arm():
    def key(q):
        tilt=math.radians(54*(1-q))
        sx=-.22*(1-q)
        sz=.305+.299*q
        px=sx+.47*math.sin(tilt)
        pz=sz+.47*math.cos(tilt)
        extend=q*q
        return base_pose(pelvis=[px,0,pz],p1=180+math.degrees(tilt),p2=180+math.degrees(tilt),
            **both(ankle_rel=[.23*(1-q),.115-.15*q,-.20+1.068*extend],
                   knee=[-1,.52*(1-q),-.8*(1-q)],foot=[-1,0,q]),
            **_arms(0,.20,elbow=(1,.4,.6),hand=(-1,0,0)))
    return dict(seconds=5,keys=dense(key,rep(dict(q=0),dict(q=1)),144),
                interpolation='continuous',cam_az=-25,cam_el=12,props=[])


def _head_balance(kind):
    # Keep the crown fixed while folding the lower spine and hips. Build
    # the knee explicitly so it rests just above the tripod elbow in tuck.
    props=[dict(kind='box',center=[-.08,0,.003],size=[.96,.88,.006])]
    if kind=='wall':
        props.append(dict(kind='box',center=[.255,0,1.09],size=[.05,.85,2.18]))
    def key(q):
        tuck=1-q
        a=math.radians(36*tuck)
        px=-.24*math.sin(a)
        pz=.58+.24*math.cos(a)
        hip=[px-.03*math.sin(a),.09,pz+.03*math.cos(a)]
        thigh=math.radians(158*tuck)
        shin=math.radians(-15*tuck+32*math.sin(math.pi*q))
        dy=.135*tuck-.018*q
        length=math.sqrt(.44**2-dy**2)
        delta=[-length*math.sin(thigh),dy,length*math.cos(thigh)]
        ankle=[hip[0]+delta[0]+math.sqrt(.43**2-(.07*tuck+.018*q)**2)*math.sin(shin),hip[1]+dy-.07*tuck-.018*q,
               hip[2]+delta[2]+math.sqrt(.43**2-(.07*tuck+.018*q)**2)*math.cos(shin)]
        if kind=='wall':
            ankle=[.15,.055,.85+math.sqrt(.8696**2-(.15-hip[0])**2-.035**2)]
            delta=[-1,0,0]
        if kind=='forearm':
            arms=_arms(.14,.052,.054,(-.07,.05,-.294),(.3,-1,0),(-1,-.3,0))
        else:
            arms=_arms(-.295,.224,.041,(-.295,.044,-.045),(-1,0,0))
        return base_pose(pelvis=[px,0,pz],p1=180-math.degrees(a),p2=180,
            **both(ankle=ankle,knee=delta,foot=[-1,0,.35*q]),**arms)
    start,end={'wall':(1,.987),'tuck':(0,.012)}.get(kind,(0,1))
    return dict(seconds=3 if kind in ('wall','tuck') else 5,
                keys=dense(key,rep(dict(q=start),dict(q=end)),144),interpolation='continuous',
                cam_az=-29 if kind!='forearm' else 38,cam_el=12,props=props)


def headstand_tripod_tuck():
    return _head_balance('tuck')


def headstand_wall():
    return _head_balance('wall')


def headstand_tripod():
    return _head_balance('tripod')


def headstand_forearm():
    return _head_balance('forearm')


def elbow_lever_umbrella():
    def k(pz):
        return base_pose(pelvis=[-.02,0,pz],p1=65,p2=65,hp=0,
          ankle_l=[-.48,.08,.08],ankle_r=[-.48,-.08,.08],knee_l=[0,0,1],knee_r=[0,0,1],foot_l=[1,0,0],foot_r=[1,0,0],
          wrist_l=[.40,.10,.035],wrist_r=[.40,-.10,.035],elbow_l=[0,.4,1],elbow_r=[0,-.4,1],hand_l=[-1,0,0],hand_r=[-1,0,0],palm_l=[0,0,-1],palm_r=[0,0,-1],grip_l=0,grip_r=0)
    return dict(seconds=3,keys=rep(k(.28),k(.30)),cam_az=30,cam_el=18,props=[])


def _lever(pz,ankles,hippitch=90,wrx=.23,wy=.18):
    return base_pose(pelvis=[0,0,pz-.12],p1=hippitch,p2=hippitch,hp=0,
      ankle_l_rel=list(ankles[0]),ankle_r_rel=list(ankles[1]),knee_l=[0,0,1],knee_r=[0,0,1],foot_l=[1,0,0],foot_r=[1,0,0],
      wrist_l=[wrx,wy,.035],wrist_r=[wrx,-wy,.035],elbow_l=[-1,0,0],elbow_r=[-1,0,0],hand_l=[1,0,0],hand_r=[1,0,0],palm_l=[0,0,-1],palm_r=[0,0,-1],grip_l=0,grip_r=0)


def elbow_lever_straddle():
    legx=math.sqrt(.8697*.8697-.30*.30)
    a=_lever(.42,[[-legx,.30,0],[-legx,-.30,0]],90)
    b=_lever(.43,[[-legx,.30,0],[-legx,-.30,0]],90)
    return dict(seconds=3,keys=rep(a,b),cam_az=30,cam_el=18,props=[])


def elbow_lever():
    a=_lever(.42,[[-.8697,.005,0],[-.8697,-.005,0]],90)
    b=_lever(.43,[[-.8697,.005,0],[-.8697,-.005,0]],90)
    return dict(seconds=3,keys=rep(a,b),cam_az=30,cam_el=18,props=[])


EXERCISES={
 'pike-pushup-hands-elevated':pike_pushup_hands_elevated,'hspu-wall-deficit':hspu_wall_deficit,'hspu-free-head':hspu_free_head,'hspu-free':hspu_free,
 'handstand-wall-plank':handstand_wall_plank,'handstand-wall-walk-up':handstand_wall_walk_up,'handstand-toe-pulls':handstand_toe_pulls,'handstand-wall-one-foot':handstand_wall_one_foot,
 'handstand-kick-up':handstand_kick_up,'handstand-free':handstand_free,'handstand-press-wall-negative':handstand_press_wall_negative,'handstand-press-elevated':handstand_press_elevated,'handstand-press-straddle':handstand_press_straddle,'handstand-press-bent-arm':handstand_press_bent_arm,
 'headstand-tripod-tuck':headstand_tripod_tuck,'headstand-wall':headstand_wall,'headstand-tripod':headstand_tripod,'headstand-forearm':headstand_forearm,
 'elbow-lever-umbrella':elbow_lever_umbrella,'elbow-lever-straddle':elbow_lever_straddle,'elbow-lever':elbow_lever}