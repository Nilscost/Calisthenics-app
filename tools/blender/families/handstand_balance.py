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
    bench=dict(kind='box',center=[1.21,0,.17],size=[.52,.80,.34])
    def key(q):
        z=1.034-.134*q
        a=math.radians(114+15*q)
        x=math.sqrt(.8696**2-(z-.03*math.cos(a)-.225)**2)+.03*math.sin(a)
        return base_pose(pelvis=[x,0,z],p1=114+15*q,p2=114+15*q,
            **both(ankle=[0,.09,.225],knee=[0,0,-1],foot=[0,0,-1]),
            **_arms(1.065,.22,.375,(-1,.45,.35)))
    return dict(seconds=3,keys=dense(key,rep(dict(q=0),dict(q=1)),96),
                cam_az=20,cam_el=16,props=[bench])


def _vertical_press(wall=False, mat=False):
    height = 0 if mat else .40
    props = []
    if mat:
        props.append(dict(kind='box',center=[.15,0,.02],size=[.34,.28,.04]))
    else:
        for y in (-.22,.22):
            props.append(dict(kind='rod',a=[-.18,y,height],b=[.18,y,height],r=.02))
            for x in (-.15,.15):
                props.append(dict(kind='rod',a=[x,y,0],b=[x,y,height],r=.018))
                props.append(dict(kind='rod',a=[x,y-.10,.018],b=[x,y+.10,.018],r=.018))
    if wall:
        props.append(dict(kind='box',center=[-.485,0,1.3],size=[.05,.72,2.6]))

    def key(d):
        tilt = -10-13*d if wall else -(12 if mat else 33)*d
        t = math.radians(tilt)
        sx = (.105 if mat else .275)*d
        sz = height + (.035 if mat else .05) + .567*(1-d) + (.333 if mat else .02)*d
        px, pz = sx+.47*math.sin(t), sz+.47*math.cos(t)
        ax = -.24 if wall else -.13*d
        az = pz+.03*math.cos(t)+math.sqrt(.869**2-(ax-px-.03*math.sin(t))**2-.04**2)
        return base_pose(pelvis=[px,0,pz],p1=180+tilt,p2=180+tilt,
            **both(ankle=[ax,.05,az],knee=[-1,0,0],foot=[-1,0,0] if wall else [-.25,0,1],
                   wrist=[0,.22,height+(.035 if mat else .05)],elbow=[-1,.3,.65],hand=[1,0,0],
                   palm=[0,0,-1],grip=0 if mat else .94))
    return dict(seconds=3.6,keys=dense(key,rep(dict(d=0),dict(d=1)),86),cam_az=18,cam_el=7,props=props)


def hspu_wall_deficit():
    return _vertical_press(wall=True)


def hspu_free_head():
    return _vertical_press(mat=True)


def hspu_free():
    return _vertical_press()


def handstand_wall_plank():
    wall=[dict(kind='box',center=[-.025,0,1.10],size=[.05,1.2,2.20])]
    def key(q):
        a=math.radians(17+q*.16)
        return base_pose(pelvis=[.20+.899*math.cos(a),0,1-.899*math.sin(a)],
            p1=107+.16*q,p2=107+.16*q,hp=-17,
            **both(ankle=[.20,.09,1],knee=[0,0,-1],foot=[-1,0,0]),**_arms(1.51,.18))
    return dict(seconds=3,keys=rep(key(0),key(1)),cam_az=20,cam_el=12,props=wall)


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
        p=math.degrees(math.acos(max(-1,min(1,uz))))  # yaw 180: head away from the wall, chest down
        px=-.2+.9*ux; pz=az+.9*uz
        (xl,zl),(xr,zr)=hand(u,0),hand(u,1)
        return base_pose(pelvis=[px,0,pz],p1=p,p2=p,hp=0,yaw=180,
          ankle_l=[-.20,-.09,az],ankle_r=[-.20,.09,az],knee_l=[0,-1,0],knee_r=[0,1,0],foot_l=[1,0,0],foot_r=[1,0,0],
          wrist_l=[xl,-.18,.035+zl],wrist_r=[xr,.18,.035+zr],elbow_l=[0,-1,0],elbow_r=[0,1,0],hand_l=[-1,0,0],hand_r=[-1,0,0],palm_l=[0,0,-1],palm_r=[0,0,-1],grip_l=0,grip_r=0)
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


def _stack(kind):
    props=[] if kind=='free' else [dict(kind='box',center=[-.025,0,1.15],size=[.05,.68,2.30])]
    def key(left,right):
        px=.248 if kind!='free' else 0
        tilt=math.radians(2*(left+right-1)) if kind=='pull' else 0
        k=base_pose(pelvis=[px+.47*math.sin(tilt),0,1.074-.47*(1-math.cos(tilt))],
            p1=180+math.degrees(tilt),p2=180+math.degrees(tilt),
            **_arms(px,.18))
        for name,sg,q in [('l',1,left),('r',-1,right)]:
            x=.20+.125*q if kind!='free' else .012*q
            dx=x-px-.5*math.sin(tilt)
            z=.604+.50*math.cos(tilt)+math.sqrt(.8697**2-dx**2-.035**2)
            k['ankle_'+name]=[x,sg*.055,z]
            k['knee_'+name]=[-1,0,0]
            k['foot_'+name]=[-1,0,1.5 if kind=='free' else 0]
        return k
    path={'pull':[(0,0,0),(.37,1,1),(.58,1,1),(.93,0,0)],
          'switch':[(0,0,0),(.15,0,1),(.34,0,1),(.48,0,0),(.64,1,0),(.83,1,0),(.98,0,0)],
          'free':[(0,-1,-1),(.5,1,1)]}[kind]
    keys=dense(key,[(t,dict(left=l,right=r)) for t,l,r in path],120)
    return dict(seconds=4 if kind=='switch' else 3,keys=keys,cam_az=17,cam_el=6,props=props)


def handstand_toe_pulls():
    return _stack('pull')


def handstand_wall_one_foot():
    return _stack('switch')


def handstand_kick_up():
    def smooth(t):
        t=max(0,min(1,t))
        return t*t*(3-2*t)
    def key(t):
        u=min(t,1-t)
        rise=smooth((u-.025)/.36)
        angle=math.radians(116+64*rise)
        sx=.105*(1-rise)
        sz=.035+math.sqrt(.568**2-sx**2)-.006*rise
        px=sx-.47*math.sin(angle)
        pz=sz-.47*math.cos(angle)
        k=base_pose(pelvis=[px,0,pz],p1=math.degrees(angle),p2=math.degrees(angle),**_arms(0,.18))
        for side,sg,start,delay in [('r',-1,-137,.025),('l',1,-79,.115)]:
            q=smooth((u-delay)/.34)
            a=math.radians(start+(-270-start)*q)
            length=.869 if side=='r' else .748+.121*q
            x,z=length*math.cos(a),length*math.sin(a)
            k['ankle_'+side]=[px-.03*math.sin(angle)+x,sg*.09,pz-.03*math.cos(angle)+z]
            if side=='l':
                plant=1-smooth(q*5)
                for i,v in enumerate([-.202,.09,.079]):
                    k['ankle_l'][i]+=plant*(v-k['ankle_l'][i])
            k['knee_'+side]=[-z,0,x]
            foot=math.radians((-76 if side=='r' else 0)*(1-q)-240*q)
            k['foot_'+side]=[math.cos(foot),0,math.sin(foot)]
        return k
    return dict(seconds=9,keys=[(i/216,key(i/216)) for i in range(217)],
                interpolation='continuous',cam_az=26,cam_el=11,props=[])


def handstand_free():
    return _stack('free')


def _wide_press(wall):
    # Rotate straight legs out in the frontal plane. The shoulders move first, over
    # the fingertips (+X); the feet come down on the belly side (-X). With a wall,
    # the back faces it and only the heels rest there at the top.
    surface=0 if wall else .28
    lean,start=(.18,52) if wall else (.24,36)
    foot_x=-.31
    props=([dict(kind='box',center=[.395,0,1.16],size=[.05,1.05,2.32])] if wall else
           [dict(kind='box',center=[-.32,0,.14],size=[.50,1.85,.28])])

    def trunk(q):
        tilt=math.radians(start*(1-q)-(12 if wall else 0)*q)
        sx=lean*(1-q)
        px=sx-.47*math.sin(tilt)
        pz=.035+math.sqrt(.569**2-sx**2)+.47*math.cos(tilt)
        return tilt,px,pz,px-.03*math.sin(tilt),pz+.03*math.cos(tilt)

    _,_,_,x0,h0=trunk(0)
    open_angle=math.acos((surface+.08-h0)/math.sqrt(.8696**2-(foot_x-x0)**2))

    def key(q):
        tilt,px,pz,hx,hz=trunk(q)
        ax=foot_x*(1-q)+(.30 if wall else 0)*q
        radius=math.sqrt(.8696**2-(ax-hx)**2)
        angle=open_angle*(1-q)-.042*q
        foot=math.radians(-(195 if wall else 250)*q)
        knee=math.pi*q
        p=180-math.degrees(tilt)
        return base_pose(pelvis=[px,0,pz],p1=p,p2=p,hp=(180-p) if wall else 0,
            **both(ankle=[ax,.09+radius*math.sin(angle),hz+radius*math.cos(angle)],
                   foot=[math.cos(foot),0,math.sin(foot)],knee=[math.cos(knee),0,-math.sin(knee)]),
            **_arms(0,.18))
    path=[(0,1),(.07,1),(.62,0),(.70,0),(.98,1)] if wall else [(0,0),(.06,0),(.45,1),(.54,1),(.95,0)]
    return dict(seconds=8 if wall else 6,keys=dense(key,[(t,dict(q=q)) for t,q in path],240),
                interpolation='continuous',cam_az=-55 if wall else 49,cam_el=12,props=props)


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
        sx=.22*(1-q)
        sz=.305+.299*q
        px=sx-.47*math.sin(tilt)
        pz=sz+.47*math.cos(tilt)
        # Rotate the folded leg instead of pulling the ankle through the hip;
        # the latter makes the knee pole singular halfway up.
        # The thighs unfold on the belly side (-X): from under the trunk, past horizontal, to straight up.
        a=math.radians(154+206*q**1.15)
        # The heels fold towards the seat: the shin always stays at least about 25 degrees off the thigh on that side,
        # so the knee never bends through itself.
        lean=-12*(1-q)-16*math.sin(math.pi*q)
        closed=180-math.degrees(a)+25
        b=math.radians((lean+closed+math.sqrt((lean-closed)**2+64))/2)
        y=.226*(1-q)-.018*q
        thigh=math.sqrt(.44**2-y*y)
        pole=[thigh*math.sin(a),y,thigh*math.cos(a)]
        dy=-.085*(1-q)-.018*q
        shin=math.sqrt(.4297**2-dy*dy)
        ankle=[pole[0]-shin*math.sin(b),y+dy,pole[2]+shin*math.cos(b)]
        # Pointed feet follow the shins.
        foot=[-math.sin(b)-.35*math.cos(b),0,math.cos(b)-.35*math.sin(b)]
        return base_pose(pelvis=[px,0,pz],p1=180-math.degrees(tilt),p2=180-math.degrees(tilt),
            **both(ankle_rel=ankle,knee=pole,foot=foot),
            **_arms(0,.20,elbow=(-1,.4,.6)))

    return dict(seconds=5,keys=dense(key,rep(dict(q=0),dict(q=1)),144),
                interpolation='continuous',cam_az=25,cam_el=12,props=[])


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
            arms=_arms(-.295,.224,.041,(-.295,.044,-.045))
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


def _lever(spread, supported=False):
    def key(q):
        z=.359+.008*q
        dz=.225-z if supported else 0
        dx=math.sqrt(.8697**2-dz**2-spread**2)
        return base_pose(pelvis=[0,0,z],p1=90,p2=90,hp=-15,
            **both(ankle_rel=[-dx,spread,dz],knee=[0,0,-1],
                   foot=[0,0,-1] if supported else [-1,.5*spread,-.35]),
            **_arms(.155,.122,elbow=(-1,-.18,-.2),hand=(-.65,.76,0)))
    return dict(seconds=3,keys=rep(key(0),key(1)),cam_az=-32 if spread>0 else 21,
                cam_el=26 if spread>0 else 16,props=[])


def elbow_lever_umbrella():
    return _lever(0,True)


def elbow_lever_straddle():
    return _lever(.41)


def elbow_lever():
    return _lever(-.035)


EXERCISES={
 'pike-pushup-hands-elevated':pike_pushup_hands_elevated,'hspu-wall-deficit':hspu_wall_deficit,'hspu-free-head':hspu_free_head,'hspu-free':hspu_free,
 'handstand-wall-plank':handstand_wall_plank,'handstand-wall-walk-up':handstand_wall_walk_up,'handstand-toe-pulls':handstand_toe_pulls,'handstand-wall-one-foot':handstand_wall_one_foot,
 'handstand-kick-up':handstand_kick_up,'handstand-free':handstand_free,'handstand-press-wall-negative':handstand_press_wall_negative,'handstand-press-elevated':handstand_press_elevated,'handstand-press-straddle':handstand_press_straddle,'handstand-press-bent-arm':handstand_press_bent_arm,
 'headstand-tripod-tuck':headstand_tripod_tuck,'headstand-wall':headstand_wall,'headstand-tripod':headstand_tripod,'headstand-forearm':headstand_forearm,
 'elbow-lever-umbrella':elbow_lever_umbrella,'elbow-lever-straddle':elbow_lever_straddle,'elbow-lever':elbow_lever}