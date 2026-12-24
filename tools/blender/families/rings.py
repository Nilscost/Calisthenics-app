"""Ring support, dip, push-up and muscle-up poses for the R8 set."""
import math
from poses import base_pose, pt, dense, rep, solve

BAR_Z = 2.30


def _legs(tuck=0.0, lift=0.0):
    # Free legs hang from the pelvis; tuck bends the knees forward.
    return dict(ankle_l_rel=[0, .02, -.869 + lift + tuck],
                ankle_r_rel=[0, -.02, -.869 + lift + tuck],
                knee_l=[1, 0, .45 if tuck else 0], knee_r=[1, 0, -.45 if tuck else 0],
                foot_l=[1, 0, 0], foot_r=[1, 0, 0])


def _hoops(anchor_z, x=0):
    return [dict(kind='ring', joint='wrist_'+side, radius=.105, tube=.014,
                 anchor=[x,sign*.30,anchor_z], color=[.55,.29,.10],
                 frame_center='ring_center_'+side, frame_normal='ring_plane_'+side+'_up',
                 frame_radial='ring_radial_'+side+'_up', articulated_contact=True)
            for side,sign in [('l',1), ('r',-1)]]


def _grasp(k, turn):
    # The bottom tangent rotates with the hand. The wrist stays on the
    # knuckle side of the wood and the fingers curl underneath it.
    a = math.radians(75*turn)
    for side, sign in [('l',1),('r',-1)]:
        normal = [math.sin(a),-sign*math.cos(a),0]
        k['hand_'+side] = [0,0,-1]
        k['palm_'+side] = normal
        k['grip_'+side] = .95
        k['ring_plane_'+side+'_up'] = normal
        k['ring_radial_'+side+'_up'] = [0,0,1]
        k['ring_center_'+side] = [v+.037*n+d for v,n,d in
                                  zip(k['wrist_'+side],normal,[0,0,.035])]
    return k


def _support(pz=1.25, rto=False, l_sit=False):
    legs = (_legs() if not l_sit else
            dict(ankle_l_rel=[.869,.02,0], ankle_r_rel=[.869,-.02,0],
                 knee_l=[0,0,1], knee_r=[0,0,1]))
    k = base_pose(pelvis=[-.04,0,pz], p1=5,p2=5,
                  wrist_l=[-.04,.285,1.164], wrist_r=[-.04,-.285,1.164],
                  elbow_l=[-1,.3,0], elbow_r=[-1,-.3,0], **legs)
    return _grasp(k,rto)


def _hold(rto=False, l_sit=False):
    keys = rep(_support(1.25,rto,l_sit),_support(1.252,rto,l_sit))
    return dict(seconds=3,keys=keys,cam_az=48 if rto else 28,cam_el=10,
                props=_hoops(2.30,-.04),ring_grip=True)


def ring_support_hold(): return _hold()
def ring_support_rto(): return _hold(rto=True)
def ring_l_sit(): return _hold(l_sit=True)


def _dip(seconds, *, negative=False, l_sit=False, rto=False):
    def pose(q, assist):
        k = _support(1.25-.28*q, l_sit=l_sit)
        k.update(pelvis=[-.04-.045*q,0,1.25-.28*q],p1=5+22*q,p2=5+22*q)
        if negative:
            # Catch with flat feet, flex the knees, then extend to assist the reset.
            for side in 'lr':
                k['ankle_'+side+'_rel'] = [.006*assist,0,-.867+.028*assist]
        else:
            # Keep the full-depth dip clear of the floor.
            k['pelvis'][2] += .12
            for side in 'lr':
                k['wrist_'+side][2] += .12
        return _grasp(k, (1-q) if rto else 0)
    events = ([(0,0,0),(.06,0,0),(.68,1,0),(.73,1,0),(.80,1.10,1),
               (.89,.95,0),(.98,0,0)] if negative else
              [(0,0,0),(.06,0,0),(.48,1,0),(.56,1,0),(.96,0,0)])
    keys = dense(pose,[(t,dict(q=q,assist=a)) for t,q,a in events],144)
    return dict(seconds=seconds,keys=keys,cam_az=36 if rto else 21,cam_el=9,
                props=_hoops(2.3,-.04),ring_grip=True)


def ring_dip_negative(): return _dip(6.5,negative=True)
def ring_dip(): return _dip(3.2)
def ring_dip_l(): return _dip(3.4,l_sit=True)
def ring_dip_rto(): return _dip(3.3,rto=True)


def _push(a, wide=0, rto=False, archer=0, lean=0):
    # Maintain a straight plank around planted toes. Ring wrist targets are fixed in height.
    ar=math.radians(a); d=[math.cos(ar),0,math.sin(ar)]
    ankle_x=-1.08; pelvis=[ankle_x+d[0]*.90,0,.08+d[2]*.90]
    wy=.25+wide
    # Both wrist contacts are exact. Archer's left arm opens straight while right side works.
    wx=-.08-.115*max(0,min(1,(a-4)/13))
    wl=[wx,wy,.11]; wr=[wx,-wy,.11]
    el_l=[-.6,.7,1];el_r=[-.6,-.7,1]
    if archer:
        wl=[wx,.25+archer,.11]; wr=[wx,-.25,.11]
        el_l=[-1,.2,0]
    palm=[rto,0,-(1-rto)] if isinstance(rto,(int,float)) else [0,0,-1]
    p=base_pose(pelvis=pelvis,p1=90-a+lean,p2=90-a+lean,hp=-8,
        ankle_l=[ankle_x,.08,.08],ankle_r=[ankle_x,-.08,.08],
        foot_l=[.95,0,-.3],foot_r=[.95,0,-.3],knee_l=[0,0,-1],knee_r=[0,0,-1],
        wrist_l=wl,wrist_r=wr,elbow_l=el_l,elbow_r=el_r,
        hand_l=[1,0,0],hand_r=[1,0,0],palm_l=palm,palm_r=palm,grip_l=.8,grip_r=.8)
    if archer:
        shoulder=solve(p,{})['shoulder_l']
        dx=shoulder[0]-wl[0]; dz=shoulder[2]-wl[2]
        lateral=math.sqrt(max(0,.569**2-dx*dx-dz*dz))
        p['wrist_l']=[wl[0],shoulder[1]+lateral,wl[2]]
    return p


def _push_props():
    return [dict(kind="rod",a=[0,.25,BAR_Z],b=pt("wrist_l"),r=.015),dict(kind="rod",a=[0,-.25,BAR_Z],b=pt("wrist_r"),r=.015)]


def _plank(q, turn=0, width=0, side=0, lean=0):
    # Rotate the entire plank around planted toes. Use the arm projection
    # for the lockout angle rather than pitching the spine forward.
    span = math.sqrt(.567**2-.105**2)
    radians = math.radians(lean)
    high = .17 + span*math.cos(radians)
    low = .213
    z = high+(low-high)*q
    a = math.asin((z-.20)/1.369)
    yaw = math.radians(6*side)
    x = 1.369*math.cos(a)*math.cos(yaw)
    y = 1.369*math.cos(a)*math.sin(yaw)
    back = span*math.sin(radians)*(1-.18*q)+(.115*q if not lean else 0)
    k = base_pose(pelvis=[-1.36+x*.899/1.369,y*.899/1.369,.20+.899*math.sin(a)],
                  yaw=6*side,p1=90-math.degrees(a),p2=90-math.degrees(a),hp=-3,
                  ankle_l=[-1.36,.09,.20], ankle_r=[-1.36,-.09,.20],
                  knee_l=[0,0,-1], knee_r=[0,0,-1],
                  foot_l=[-.4,0,-.92], foot_r=[-.4,0,-.92],
                  elbow_l=[-1,.6,1], elbow_r=[-1,-.6,1])
    for name, sign in [('l',1), ('r',-1)]:
        sx = x-1.36-sign*.18*math.sin(yaw)
        sy = y+sign*.18*math.cos(yaw)
        wy = sign*(.285+width)
        if sign*side < 0:
            # Keep the opposite elbow extended all the way down.
            wy = sy+sign*math.sqrt(.567**2-back**2-(z-.17)**2)
        k['wrist_'+name] = [sx-back,wy,.17]
    return _grasp(k,turn)


def _press(pose, az=28, anchor=-.1):
    return dict(seconds=3.4, keys=dense(pose,rep(dict(q=0),dict(q=1)),96),
                cam_az=az, cam_el=17, props=_hoops(1.42,anchor), ring_grip=True)


def ring_pushup_wide(): return _press(lambda q:_plank(q,width=.17*q),56)
def ring_pushup(): return _press(_plank)
def ring_pushup_rto(): return _press(lambda q:_plank(q,turn=1-q),42)


def ring_pushup_rto_archer():
    def pose(a,s): return _push(a,rto=True,archer=s*.16)
    events=[(0,{'a':17,'s':0}),(.20,{'a':17,'s':0}),(.46,{'a':5,'s':1}),(.58,{'a':5,'s':1}),(.82,{'a':17,'s':0}),(1,{'a':17,'s':0})]
    return dict(seconds=3.4,keys=dense(pose,events,48),cam_az=28,cam_el=18,props=_push_props())


def _pppu(a,lean):
    # Place the rings behind each shoulder by the angle-specific horizontal arm projection.
    # The hands drift slightly forward during the deepest part to preserve elbow bend.
    fraction=max(0,min(1,(a-4)/11))
    body_angle=max(4,a+(4.6 if lean==40 else -2))
    p=_push(body_angle,rto=True)
    shoulder=solve(p,{})['shoulder_r']
    dx=(.30+.066*fraction) if lean==40 else (.32+.167*fraction)
    z=.11
    p['wrist_l']=[shoulder[0]-dx,.25,z]
    p['wrist_r']=[shoulder[0]-dx,-.25,z]
    return p


def ring_pppu_40():
    return dict(seconds=3.4,keys=dense(lambda a:_pppu(a,40),rep({'a':15},{'a':5}),48),cam_az=28,cam_el=18,props=_push_props())


def ring_pppu_60():
    return dict(seconds=3.4,keys=dense(lambda a:_pppu(a,60),rep({'a':15},{'a':5}),48),cam_az=28,cam_el=18,props=_push_props())


def ring_false_grip_hang():
    # Reuse the loaded start of the full skill, including grip close-up.
    spec = ring_muscle_up()
    start = spec['keys'][0][1]
    breath = dict(start, hp=start['hp']+1.5)
    spec.update(seconds=3,keys=rep(start,breath))
    spec.pop('motion_profile',None)
    return spec


def ring_muscle_up_negative():
    # Start at support; stretch the existing controlled return to six seconds.
    spec = ring_muscle_up()
    keys = spec['keys']
    spec['keys'] = [((t-.5)*1.5,k) for t,k in keys if t>=.5] + [
                    (.75+t*.5,k) for t,k in keys if 0<t<.5]
    spec.update(seconds=10)
    spec.pop('motion_profile',None)
    return spec


def ring_muscle_up():
    from ring_muscleup import specification
    return specification()


EXERCISES={
 'ring-support-hold':ring_support_hold,'ring-support-rto':ring_support_rto,'ring-l-sit':ring_l_sit,
 'ring-dip-negative':ring_dip_negative,'ring-dip':ring_dip,'ring-dip-l':ring_dip_l,'ring-dip-rto':ring_dip_rto,
 'ring-pushup-wide':ring_pushup_wide,'ring-pushup':ring_pushup,'ring-pushup-rto':ring_pushup_rto,
 'ring-pushup-rto-archer':ring_pushup_rto_archer,'ring-pppu-40':ring_pppu_40,'ring-pppu-60':ring_pppu_60,
 'ring-false-grip-hang':ring_false_grip_hang,'ring-muscle-up-negative':ring_muscle_up_negative,'ring-muscle-up':ring_muscle_up,
}