"""Army physical-readiness drill movements, authored from docs/23-new-exercises.json."""
import math

from poses import sample, solve, dense, base_pose, trunk_frame


def _key(pelvis=(0, 0, .955), p1=0, p2=0, hp=0, yaw=0, roll=0,
         feet=None, knees=None, arms=None, wrists=None, elbows=None, hands=None, footdirs=None):
    feet = feet or ([0, .12, .08], [0, -.12, .08])
    knees = knees or ([1, 0, 0], [1, 0, 0])
    arms = arms or ([.02, .04, -.565], [.02, -.04, -.565])
    wrists = wrists or (None, None)
    elbows = elbows or ([-1, .2, 0], [-1, -.2, 0])
    hands = hands or ([0, 0, -1], [0, 0, -1])
    footdirs = footdirs or ([1, 0, 0], [1, 0, 0])
    # Convert arm offsets to world targets so every key uses one wrist field type.
    def shoulder(side):
        u1, _ = trunk_frame(p1, yaw, roll)
        u2, left = trunk_frame(p2, yaw, roll)
        chest=[pelvis[i]+.24*u1[i]+.26*u2[i] for i in range(3)]
        return [chest[i]+side*.18*left[i]-.03*u2[i] for i in range(3)]
    wr_l = list(wrists[0]) if wrists[0] is not None else [shoulder(1)[i]+arms[0][i] for i in range(3)]
    wr_r = list(wrists[1]) if wrists[1] is not None else [shoulder(-1)[i]+arms[1][i] for i in range(3)]
    d = dict(pelvis=list(pelvis), p1=p1, p2=p2, hp=hp, yaw=yaw, roll=roll,
             ankle_l=list(feet[0]), ankle_r=list(feet[1]),
             knee_l=list(knees[0]), knee_r=list(knees[1]),
             foot_l=list(footdirs[0]), foot_r=list(footdirs[1]),
             elbow_l=list(elbows[0]), elbow_r=list(elbows[1]),
             hand_l=list(hands[0]), hand_r=list(hands[1]), wrist_l=wr_l, wrist_r=wr_r)
    return base_pose(**d)


def _keys(seq):
    """Chronological choreographic beats; loop closures use a deliberate recovery step."""
    return [(float(t), p) for t, p in seq]


def bend_and_reach():
    def key(q):
        p=_key((-.18*q,0,.955-.195*q),60*q,90*q,18*q)
        sh=_army_shoulders(p)
        for side,sg in [('l',1),('r',-1)]:
            # Rotate from overhead to a straight backward reach between thighs.
            a=math.radians(233.13*q)
            dx=math.sin(a);dz=math.cos(a)
            dy=-sg*.13*q
            r=math.sqrt(.568**2-dy**2)
            p['wrist_'+side]=[sh[side][0]+r*dx,sh[side][1]+dy,sh[side][2]+r*dz]
            p['hand_'+side]=[dx,0,dz]
            p['elbow_'+side]=[0,sg,0]
        return p
    return dict(seconds=4,keys=dense(key,[(0,{'q':0}),(.12,{'q':0}),(.42,{'q':1}),(.55,{'q':1}),(.94,{'q':0})],steps=64),cam_az=30,cam_el=12,props=[])


def high_jumper():
    # Separate the swing parameter from shoulder position to preserve reach.
    def key(height,ankle,pitch,angle,point):
        a=math.radians(angle)
        arms=tuple([.565*math.sin(a),sign*.055,-.565*math.cos(a)] for sign in (1,-1))
        return _key((-.11*max(0,(.96-height)/.17),0,height),pitch,pitch,
                    feet=([0,.12,ankle],[0,-.12,ankle]),arms=arms,
                    hands=arms,footdirs=([1,0,-point],[1,0,-point]),
                    elbows=([0,1,0],[0,-1,0]))
    beats=[(0,.79,.08,27,-53,0),(.07,.79,.08,27,-53,0),
           (.17,.994,.112,6,78,.18),(.215,1.07,.188,2,96,.28),
           (.26,.994,.112,6,92,.18),(.36,.79,.08,27,-53,0),
           (.50,.997,.116,5,158,.20),(.57,1.19,.31,0,177,.48),
           (.64,.997,.116,5,170,.20),(.74,.78,.08,27,88,0),
           (.86,.96,.08,3,0,0),(.985,.79,.08,27,-53,0)]
    keys=[(t,dict(height=z,ankle=h,pitch=p,angle=a,point=f)) for t,z,h,p,a,f in beats]
    return dict(seconds=3,keys=dense(key,keys,144),interpolation='continuous',
                cam_az=26,cam_el=10,props=[])


def squat_bender():
    def key(q,mode):
        if mode=='squat':p=_key((-.10*q,0,.955-.405*q),30*q,32*q)
        else:p=_key((-.20*q,0,.955-.03*q),75*q,75*q)
        sh=_army_shoulders(p)
        for side,sg in [('l',1),('r',-1)]:
            hiphand=[0,sg*.18,1.04]
            target=[sh[side][0]+(.568 if mode=='squat' else 0),sh[side][1],sh[side][2]-(0 if mode=='squat' else .568)]
            p['wrist_'+side]=[hiphand[i]*(1-q)+target[i]*q for i in range(3)]
            p['hand_'+side]=[q if mode=='squat' else 0,0,-1 if mode!='squat' else -(1-q)]
        return p
    def at(t):
        if t<.10:q=0;mode='squat'
        elif t<.30:q=(t-.10)/.20;mode='squat'
        elif t<.40:q=1;mode='squat'
        elif t<.52:q=1-(t-.40)/.12;mode='squat'
        elif t<.73:q=(t-.52)/.21;mode='hinge'
        elif t<.82:q=1;mode='hinge'
        elif t<.96:q=1-(t-.82)/.14;mode='hinge'
        else:q=0;mode='hinge'
        q=.5-.5*math.cos(math.pi*q)
        p=key(q,mode);sh=_army_shoulders(p)
        for side in ('l','r'):
            d=[p['wrist_'+side][i]-sh[side][i] for i in range(3)]
            norm=math.sqrt(sum(x*x for x in d))
            if norm>.568:p['wrist_'+side]=[sh[side][i]+.568*d[i]/norm for i in range(3)]
        return p
    return dict(seconds=5,keys=[(i/160,at(i/160)) for i in range(160)],cam_az=30,cam_el=10,props=[])


def windmill_army():
    def key(q,s):
        p=_key((-.24*q,0,.925-.29*q),70*q,90*q,0,roll=s*45*q,
            feet=([0,.30,.08],[0,-.30,.08]))
        p['head_turn']=s*55*q
        sh=_army_shoulders(p);low='r' if s>0 else 'l';high='l' if s>0 else 'r'
        # At the end, the low fingertips meet the outside of the opposite foot.
        C=[0,s*.36,.08];v=[C[i]-sh[low][i] for i in range(3)]
        length=math.sqrt(sum(x*x for x in v));v=[x/length for x in v]
        for side,sg in [('l',1),('r',-1)]:
            d=[(v[i] if side==low else -v[i])*q + (sg if i==1 else 0)*(1-q) for i in range(3)]
            norm=math.sqrt(sum(x*x for x in d));d=[x/norm for x in d]
            p['wrist_'+side]=[sh[side][i]+.568*d[i] for i in range(3)]
            p['hand_'+side]=d;p['elbow_'+side]=[-1,0,0]
            p['palm_'+side]=[.6+.4*q,0,-.8*(1-q)]
        return p
    keys=[]
    for i in range(161):
        t=i/160;s=1 if t<.5 else -1;u=(t if t<.5 else t-.5)*2
        q=math.sin(math.pi*u)**2
        keys.append((t,key(q,s)))
    return dict(seconds=6,keys=keys,cam_az=35,cam_el=18,props=[])


def prone_row_army():
    def key(q):
        p=_key((0,0,.12),90,90-11*q,
               feet=([-.8995,.09,.09],[-.8995,-.09,.09]),
               footdirs=([-1,0,-.2],[-1,0,-.2]),knees=([0,1,0],[0,-1,0]))
        for side,sign in [('l',1),('r',-1)]:
            sh=_army_shoulders(p)[side]
            a=math.radians(4+134*q)
            b=math.radians(-4+14*q)
            arm=[.295*math.cos(a),sign*.295*math.sin(a),.054]
            fore=[.27*math.cos(b),sign*.27*math.sin(b),0]
            p['wrist_'+side]=[x+y+z for x,y,z in zip(sh,arm,fore)]
            p['elbow_'+side]=arm
            p['hand_'+side]=fore
            p['grip_'+side]=.1+.85*q
        return p
    return dict(seconds=3.8,keys=dense(key,[(0,{'q':0}),(.1,{'q':0}),(.43,{'q':1}),
                (.55,{'q':1}),(.94,{'q':0})],96),cam_az=31,cam_el=29,props=[])


def turn_and_lunge():
    def ease(u): return .5 - .5 * math.cos(math.pi * max(0, min(1, u)))

    def key(t):
        side = 1 if t < .5 else -1
        u = 2 * (t if t < .5 else t - .5)
        if u < .30:
            # Widen the stance as the hips lower so neither leg has to stretch
            # past its reach during the turn-in transition.
            step = ease(u/.30)
            sink = step
            reach = 0.0
        elif u < .40:
            step, sink, reach = 1.0, 1.0, ease((u-.30)/.10)
        elif u < .82:
            step, sink, reach = 1.0, 1.0, 1.0-ease((u-.70)/.12)
        else:
            step, sink, reach = 1.0-ease((u-.82)/.18), 1.0-ease((u-.82)/.18), 0.0

        # Turn toward the working side, step into a stable split stance, then
        # hinge/reach from that stance. Alternate the lead leg for side two.
        yaw = -side * 90.0 * step
        a = math.radians(yaw)
        d = [math.cos(a), math.sin(a), 0.0]
        left = [-math.sin(a), math.cos(a), 0.0]
        lead_side = 'r' if side > 0 else 'l'
        rear_side = 'l' if lead_side == 'r' else 'r'
        lateral = -1.0 if lead_side == 'r' else 1.0
        front = [.54*d[i] + lateral*.08*left[i] for i in range(3)]
        rear = [-.54*d[i] - lateral*.08*left[i] for i in range(3)]
        neutral = {'l':[0,.12,.08], 'r':[0,-.12,.08]}
        targets = {lead_side:[front[0],front[1],.08], rear_side:[rear[0],rear[1],.08]}
        ankles = {s:[neutral[s][i]*(1-step)+targets[s][i]*step for i in range(3)] for s in ('l','r')}
        flat = [1.0,0.0,0.0]
        turnfoot = [d[0],d[1],0.0]
        footdirs = {s:[flat[i]*(1-step)+turnfoot[i]*step for i in range(3)] for s in ('l','r')}
        # Rotate around the rear forefoot rather than sliding both soles.
        pivot=[.18,neutral[rear_side][1]]
        shift=[pivot[i]-.18*d[i]-ankles[rear_side][i] for i in range(2)]
        for foot in ankles.values():
            foot[0]+=shift[0]
            foot[1]+=shift[1]
        ankles[lead_side][2]+=.12*math.sin(math.pi*step)
        ankles[rear_side][2]+=.075*step
        footdirs[rear_side]=[d[0],d[1],-.56*step]
        knee_dirs = {lead_side:d, rear_side:d}

        # Hinge over a stable one-metre split stance. The torso stays above
        # the hips while the opposite hand reaches down between the feet.
        pz = .955 - .435*sink
        p1 = 90.0*sink
        p2 = 90.0*sink
        pelvis = [.14*d[0]*step+shift[0], .14*d[1]*step+shift[1], pz]
        p = _key(pelvis, p1, p2, 0, yaw=yaw,
                 feet=(ankles['l'],ankles['r']), footdirs=(footdirs['l'],footdirs['r']),
                 knees=(knee_dirs['l'],knee_dirs['r']))
        sh = _army_shoulders(p)
        reach_side = rear_side
        for s in ('l','r'):
            # One arm hangs naturally while the opposite palm moves to the
            # floor in the middle of the front/rear foot span.
            sign = 1 if s=='l' else -1
            rest = [sh[s][0]+.04*d[0], sh[s][1]+.04*d[1], sh[s][2]-.54+.245*sink]
            target = [.38*d[0]+shift[0], .38*d[1]+shift[1], .035]
            p['wrist_'+s] = [rest[i]*(1-reach)+target[i]*reach if s==reach_side else rest[i] for i in range(3)]
            p['hand_'+s] = [d[0]*sink,d[1]*sink,sink-1]
            p['palm_'+s] = [d[0]*(sink-1),d[1]*(sink-1),-sink]   # always square to the hand, so it never turns over
            p['elbow_'+s] = [-d[0]+.45*sign*left[0],-d[1]+.45*sign*left[1],0]
        # The first key remains the clearly readable standing start; there is
        # no kneeling/all-fours transition in either half of the loop.
        return p

    return dict(seconds=8,keys=[(i/256,key(i/256)) for i in range(256)],cam_az=90,cam_el=15,props=[])


def y_squat():
    feet = ([0.0, .20, .08], [0.0, -.20, .08])
    footdirs = ([1, 0, 0], [1, 0, 0])

    def key(pz):
        q=(.9715-pz)/.4015
        pitch=24*q
        pelvis = [-.177*q, 0.0, pz]
        sh_l = _army_ref_shoulder(pelvis,pitch,pitch,1)
        sh_r = _army_ref_shoulder(pelvis,pitch,pitch,-1)
        # Straight arms form a Y, each exactly .568 m from shoulder to wrist.
        angle = math.radians(35)
        dy = .568 * math.sin(angle)
        dz = .568 * math.cos(angle)
        wrists = ([sh_l[0], sh_l[1] + dy, sh_l[2] + dz],
                  [sh_r[0], sh_r[1] - dy, sh_r[2] + dz])
        arms = ([0, math.sin(angle), math.cos(angle)],
                [0, -math.sin(angle), math.cos(angle)])
        return _army_ref_pose(pelvis, pitch, pitch, feet, footdirs, wrists, arms,
                              ([0, 0, 1], [0, 0, 1]),
                              knees=([1, 0, 0], [1, 0, 0]))

    top, bottom = key(.9715), key(.57)
    return dict(seconds=3.6,
                keys=[(0.0, top), (.12, top), (.44, bottom), (.55, bottom), (.90, top)],
                cam_az=30, cam_el=10, props=[])


def front_kick_toe_touch():
    pelvis_x = 0.0
    ankle_radius = .8695
    q_steps = 24

    def key(sign, q):
        # The lower and upper spine segment turns together into a forward hip hinge.
        p1, p2 = 32.0 * q, 32.0 * q
        pelvis = [pelvis_x, 0.0, .973-.004*q]
        up1, left1 = trunk_frame(p1, 0, 0)
        hip_l = [pelvis[i] - .03 * up1[i] + .09 * left1[i] for i in range(3)]
        hip_r = [pelvis[i] - .03 * up1[i] - .09 * left1[i] for i in range(3)]
        theta = math.radians(90.0 * q)
        legvec = [math.sin(theta), 0.0, -math.cos(theta)]
        footdir = [math.cos(theta), 0.0, math.sin(theta)]
        if sign > 0:
            working_hip, working_y = hip_l, .09
            support = [0.0, -.09, .0755]
            ankle = [working_hip[i] + (.8675+.002*q) * legvec[i] for i in range(3)]
            ankle[1] = working_y
            toe = [ankle[i] + .20 * footdir[i] for i in range(3)]
            sh_l = _army_ref_shoulder(pelvis, p1, p2, 1)
            sh_r = _army_ref_shoulder(pelvis, p1, p2, -1)
            contact_wrist = [toe[0] - .17, toe[1], toe[2]]
            free_wrist = [sh_l[0] + .50, sh_l[1], sh_l[2]]
            blend = q ** 3
            start_wrist = [sh_r[0] + .50, sh_r[1], sh_r[2]]
            wrist_r = [(1 - blend) * start_wrist[i] + blend * contact_wrist[i]
                       for i in range(3)]
            ankles = (ankle, support)
            feet = (footdir, [1, 0, 0])
            wrists = (free_wrist, wrist_r)
            knees = ([0, 1, 0], [0, 1, 0])
        else:
            working_hip, working_y = hip_r, -.09
            support = [0.0, .09, .0755]
            ankle = [working_hip[i] + (.8675+.002*q) * legvec[i] for i in range(3)]
            ankle[1] = working_y
            toe = [ankle[i] + .20 * footdir[i] for i in range(3)]
            sh_l = _army_ref_shoulder(pelvis, p1, p2, 1)
            sh_r = _army_ref_shoulder(pelvis, p1, p2, -1)
            contact_wrist = [toe[0] - .17, toe[1], toe[2]]
            free_wrist = [sh_r[0] + .50, sh_r[1], sh_r[2]]
            blend = q ** 3
            start_wrist = [sh_l[0] + .50, sh_l[1], sh_l[2]]
            wrist_l = [(1 - blend) * start_wrist[i] + blend * contact_wrist[i]
                       for i in range(3)]
            ankles = (support, ankle)
            feet = ([1, 0, 0], footdir)
            wrists = (wrist_l, free_wrist)
            knees = ([0, 1, 0], [0, 1, 0])
        # The toe is touched at full kick; the approaching hand stays inside
        # the arm radius while the leg is still rising.
        adjusted=[]
        for wr,sh in zip(wrists,[sh_l,sh_r]):
            v=[wr[i]-sh[i] for i in range(3)];r=math.sqrt(sum(z*z for z in v))
            adjusted.append([sh[i]+min(1,.568/r)*v[i] for i in range(3)])
        wrists=adjusted
        return _army_ref_pose(pelvis, p1, p2, ankles, feet, wrists,
                              ([1, 0, 0], [1, 0, 0]),
                              ([0, 1, 0], [0, -1, 0]), knees=knees,
                              grips=(.15, .15))

    keys=[]
    for i in range(257):
        t=i/256;sign=1 if t<.5 else -1;u=t if t<.5 else t-.5
        if u<.18:q=.5-.5*math.cos(math.pi*u/.18)
        elif u<.25:q=1
        elif u<.43:q=.5+.5*math.cos(math.pi*(u-.25)/.18)
        else:q=0
        keys.append((t,key(sign,q)))
    return dict(seconds=5.2,keys=keys,cam_az=28,cam_el=14,props=[])


def leg_tuck_and_twist():
    def key(t):
        s=1 if t<.5 else -1;u=2*(t if t<.5 else t-.5)
        q=math.sin(math.pi*u)**2
        p=_key((0,0,.11),-38,-46,0,yaw=s*12*q,roll=s*10*q,
            wrists=([-.18,.28,.035],[-.18,-.28,.035]),knees=([0,0,1],[0,0,1]),hands=([1,0,0],[1,0,0]))
        up,left=trunk_frame(-38,s*12*q,s*10*q)
        for side,sg in [('l',1),('r',-1)]:
            hip=[p['pelvis'][i]-.03*up[i]+sg*.09*left[i] for i in range(3)]
            dz=.28-hip[2];start=[hip[0]+math.sqrt(.8695**2-dz**2),hip[1],.28]
            target=[.30,sg*.10+s*.20,.25]
            p['ankle_'+side]=[start[i]*(1-q)+target[i]*q for i in range(3)]
        return p
    return dict(seconds=5,keys=[(i/160,key(i/160)) for i in range(160)],cam_az=28,cam_el=25,props=[])


def side_to_side_knee_lifts():
    def knee_lift(left_active, x):
        raised=([x+.35,.11,.72],[x,-.11,.08]) if left_active else ([x,.11,.08],[x+.35,-.11,.72])
        p=_army_hop((x,0,.95),raised,p1=8,p2=12,
                    arm_dirs=((.025,.055,-.49),(.025,-.055,-.49)),
                    knees=([1,0,0],[1,0,0]))
        # Solve provisional leg, then put the opposite hand midpoint on the actual knee.
        J=solve(p,{})
        K=J['knee_l' if left_active else 'knee_r']
        target=[K[0]+.08,K[1],K[2]+.085]
        # Keep the reaching elbow on its own side until the forearm crosses.
        p['elbow_r' if left_active else 'elbow_l']=[.25,-1 if left_active else 1,-.55]
        if left_active: p['wrist_r']=target; p['hand_r']=[0,0,-1]; p['palm_r']=[-1,0,0]; p['contact_r']=1
        else: p['wrist_l']=target; p['hand_l']=[0,0,-1]; p['palm_l']=[-1,0,0]; p['contact_l']=1
        return p
    beats=[]
    for i in range(4):
        sign=1 if i%2==0 else -1
        tap=knee_lift(sign<0,0)
        flight=_army_hop((0,0,1.01),([0,.17,.17],[0,-.17,.17]),p1=4,p2=4)
        for name in ('pelvis','ankle_l','ankle_r','wrist_l','wrist_r'):
            tap[name][1]+=.065*sign
        load=_army_hop((0,.065*sign,.88),([0,.175,.08],[.16,-.055,.32]) if sign>0 else
                       ([.16,.055,.32],[0,-.175,.08]),p1=9,p2=9)
        beats.extend([(i/4,load),((i+.18)/4,tap),((i+.42)/4,tap),
                      ((i+.53)/4,load),((i+.765)/4,flight)])
    return dict(seconds=2.6,keys=_army_hop_keys(beats),cam_az=48,cam_el=12,props=[])

def _bounds(stops, period, flight, pose):
    """Each cycle begins at compression. Keep travel in flight and load in stance."""
    count=len(stops)-1
    keys=[]
    stance=(period-flight)/2
    for i in range(count*48):
        cycle,step=divmod(i,48)
        t=period*step/48
        u=max(0,min(1,(t-stance)/flight))
        load=max(0,1-min(t,period-t)/stance)
        rise=4.905*flight**2*u*(1-u)
        keys.append((i/(count*48),pose(stops[cycle],stops[cycle+1],u,rise,math.sin(load*math.pi/2))))
    return dict(seconds=period*count,keys=keys,interpolation='continuous',props=[])


def straddle_run():
    # Right support at the start; first landing is on the left.
    def pose(a,b,u,h,load):
        x,y=[a[i]+(b[i]-a[i])*u for i in range(2)]
        s=y/.19
        ankles=tuple([x-.05*(1-side*s),y+.085*side,.08+h+.06*(1-side*s)] for side in (1,-1))
        arms=tuple([.24-.17*side*s,.045*side,-.26] for side in (1,-1))
        return _army_hop((x-.04*load,y,.96+h-.115*load),ankles,
                         p1=7+9*load,p2=7+9*load,arm_dirs=arms)
    stops=[(.24*min(i,8-i),.19 if i%2 else -.19) for i in range(9)]
    return dict(_bounds(stops,.51,.275,pose),cam_az=51,cam_el=20)


def _squat_hops(lateral):
    def pose(a,b,u,h,load):
        d=a+(b-a)*u
        x,y=(0,d) if lateral else (d,0)
        z=.08+h
        pz=(.81-.15*load if lateral else .961-.30*load)+h
        pitch=18+10*load if lateral else 6+22*load
        arms=tuple([.34,side*.03,.015] for side in (1,-1))
        p=_army_hop((x-.135*load,y,pz),([x,y+.14,z],[x,y-.14,z]),
                         p1=pitch,p2=pitch,arm_dirs=arms)
        for side,sign in [("l",1),("r",-1)]:
            p["elbow_"+side]=[-1,.25*sign,-1]
            p["hand_"+side]=[1,0,.8]
        return p
    return dict(_bounds([0,.31,0,-.31,0],.60 if lateral else .78,.225 if lateral else .26,pose),
                cam_az=68 if lateral else 18,cam_el=14)


def half_squat_laterals(): return _squat_hops(True)
def frog_jumps(): return _squat_hops(False)


def quarter_turn_jump():
    def pose(a,b,u,h,load):
        yaw=a+(b-a)*u
        t=math.radians(yaw)
        c,s=math.cos(t),math.sin(t)
        feet=tuple([-.13*side*s,.13*side*c,.08+h] for side in (1,-1))
        d=[c,s,0]
        pitch=5+12*load
        p=_army_hop((-.1*c*load,-.1*s*load,.92+h-.255*load),feet,p1=pitch,p2=pitch,
                    yaw=yaw,knees=(d,d),foot_dirs=(d,d))
        # Counter-rotate the chest; set arm targets in the fixed chest frame.
        p['thoracic_twist']=-yaw
        j=solve(p,{})
        for side,sign in [('l',1),('r',-1)]:
            sh=j['shoulder_'+side]
            p['wrist_'+side]=[sh[0]+.38,sh[1]+sign*.08,sh[2]-.05]
            p['hand_'+side]=[1,0,.55]
            p['elbow_'+side]=[-1,.23*sign,-1]
        return p
    return dict(_bounds([0,-90,0,90,0],.84,.31,pose),cam_az=53,cam_el=18)


def _switch_jump(cross):
    def pose(a,b,u,h,load):
        s=a+(b-a)*u
        y=.13-.19*s*s if cross else .12
        x=(.112 if cross else .185)*s
        feet=([x,y,.08+h],[-x,-y,.08+h])
        return _army_hop((-.045*load,0,.948+h-.097*load),feet,p1=4+7*load,p2=5+7*load,
                         yaw=0 if cross else -19*s,
                         arm_dirs=((.12,.075,-.50),(.12,-.075,-.50)))
    return dict(_bounds([1,-1,1,-1,1],.46 if cross else .54,.23,pose),
                cam_az=59 if cross else 32,cam_el=15)


def criss_cross_jump(): return _switch_jump(True)
def alternate_twist_jump(): return _switch_jump(False)


def _army_shoulders(p):
    u1,_=trunk_frame(p['p1'],p.get('yaw',0),p.get('roll',0))
    u2,l=trunk_frame(p['p2'],p.get('yaw',0),p.get('roll',0))
    return {s:[p['pelvis'][i]+.24*u1[i]+.23*u2[i]+sg*.18*l[i] for i in range(3)] for s,sg in [('l',1),('r',-1)]}

def _army_ref_shoulder(pelvis, p1, p2, side, yaw=0.0, roll=0.0):
    up1, _ = trunk_frame(p1, yaw, roll)
    up2, left2 = trunk_frame(p2, yaw, roll)
    chest = [pelvis[i] + .24 * up1[i] + .26 * up2[i] for i in range(3)]
    return [chest[i] + side * .18 * left2[i] - .03 * up2[i] for i in range(3)]

def _army_ref_pose(pelvis, p1, p2, feet, footdirs, wrists, hands, elbows,
                   knees=None, hp=0.0, grips=(.25, .25)):
    knees = knees or ([1, 0, 0], [1, 0, 0])
    pose = base_pose(pelvis=list(pelvis), p1=p1, p2=p2, hp=hp, yaw=0, roll=0,
                     ankle_l=list(feet[0]), ankle_r=list(feet[1]),
                     foot_l=list(footdirs[0]), foot_r=list(footdirs[1]),
                     knee_l=list(knees[0]), knee_r=list(knees[1]),
                     wrist_l=list(wrists[0]), wrist_r=list(wrists[1]),
                     hand_l=list(hands[0]), hand_r=list(hands[1]),
                     elbow_l=list(elbows[0]), elbow_r=list(elbows[1]))
    pose['grip_l'], pose['grip_r'] = grips
    return pose

def _army_hop(pelvis, ankles, *, p1=2, p2=3, yaw=0, knees=None,
              arm_dirs=None, wrist_targets=None, hands=None, foot_dirs=None):
    """Build an Army hop beat; torso shoulder origins use the solver's trunk frame."""
    knees = knees or ([1, 0, 0], [1, 0, 0])
    arm_dirs = arm_dirs or ((.02, .04, -.565), (.02, -.04, -.565))
    align_hands=hands is None
    hands = hands or ([0, 0, -1], [0, 0, -1])
    foot_dirs = foot_dirs or ([1, 0, 0], [1, 0, 0])
    u1, left1 = trunk_frame(p1, yaw, 0)
    u2, left2 = trunk_frame(p2, yaw, 0)
    spine = [pelvis[i] + .24 * u1[i] for i in range(3)]
    chest = [spine[i] + .26 * u2[i] for i in range(3)]
    shoulders = []
    for sgn in (1, -1):
        shoulders.append([chest[i] + sgn * .18 * left2[i] - .03 * u2[i] for i in range(3)])
    wrists = wrist_targets or tuple([shoulders[s][i] + arm_dirs[s][i] for i in range(3)] for s in (0, 1))
    p=base_pose(pelvis=list(pelvis), p1=p1, p2=p2, yaw=yaw,
        ankle_l=list(ankles[0]), ankle_r=list(ankles[1]),
        knee_l=list(knees[0]), knee_r=list(knees[1]),
        foot_l=list(foot_dirs[0]), foot_r=list(foot_dirs[1]),
        wrist_l=list(wrists[0]), wrist_r=list(wrists[1]),
        elbow_l=[-1, .2, 0], elbow_r=[-1, -.2, 0],
        hand_l=list(hands[0]), hand_r=list(hands[1]))

    p['contact_l']=p['contact_r']=0
    if align_hands:
        joints=solve(p,[])
        for side in ('l','r'):
            d=[joints['wrist_'+side][i]-joints['elbow_'+side][i] for i in range(3)]
            p['hand_'+side]=d
            n=[-d[2],0,d[0]]
            p['palm_'+side]=n if math.hypot(n[0],n[2])>1e-7 else [1,0,0]
    return p

def _army_hop_keys(beats):
    # Sample the support choreography densely, then align the rigid hands to
    # the actual forearms. This avoids a backwards wrist between arm-swing keys.
    keys=[]
    for i in range(257):
        t=i/256;p=sample(beats,t);joints=solve(p,[])
        for side in ('l','r'):
            d=[joints['wrist_'+side][j]-joints['elbow_'+side][j] for j in range(3)]
            norm=math.sqrt(sum(v*v for v in d));d=[v/norm for v in d]
            weight=p['contact_'+side]
            d=[(1-weight)*d[j]+weight*(0 if j<2 else -1) for j in range(3)]
            norm=math.sqrt(sum(v*v for v in d));d=[v/norm for v in d]
            p['hand_'+side]=d
            n=[d[2],0,-d[0]]
            p['palm_'+side]=n if math.hypot(n[0],n[2])>1e-7 else [1,0,0]
        keys.append((t,p))
    return keys

EXERCISES = {
    "bend-and-reach": bend_and_reach,
    "high-jumper": high_jumper,
    "squat-bender": squat_bender,
    "windmill-army": windmill_army,
    "prone-row-army": prone_row_army,
    "turn-and-lunge": turn_and_lunge,
    "y-squat": y_squat,
    "front-kick-toe-touch": front_kick_toe_touch,
    "leg-tuck-and-twist": leg_tuck_and_twist,
    "side-to-side-knee-lifts": side_to_side_knee_lifts,
    "straddle-run": straddle_run,
    "half-squat-laterals": half_squat_laterals,
    "frog-jumps": frog_jumps,
    "quarter-turn-jump": quarter_turn_jump,
    "criss-cross-jump": criss_cross_jump,
    "alternate-twist-jump": alternate_twist_jump,
}
