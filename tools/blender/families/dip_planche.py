"""Dip and planche progressions for the R8 pose set."""
import math
from poses import base_pose, both, rep, dense, add, mul


def _bars(z=1.0):
    return [dict(kind='rod', a=[-.25,.25,z], b=[.25,.25,z], r=.017),
            dict(kind='rod', a=[-.25,-.25,z], b=[.25,-.25,z], r=.017)]


def _bar_dip(pz, px=0.0, p1=5, p2=5, wx=-.12, wz=1.05,
             ankle_rel=(.10,.02,-.80), knee=(1,0,0), elbow=(-1,.2,0)):
    return base_pose(pelvis=[px,0,pz],p1=p1,p2=p2,hp=0,
        **both(wrist=[wx,.25,wz],elbow=list(elbow),hand=[1,0,0],palm=[0,0,-1],grip=.9,
               knee=list(knee),ankle_rel=list(ankle_rel),foot=[1,0,0]))


def _bench_pose(pz, ankle_x, knee=(1,0,0), foot=(1,0,0), ankle_z=.08, px=-.08, wx=-.36):
    # Torso and hips stay just in front of the chair's front edge; both hands stay on its seat.
    return base_pose(pelvis=[px,0,pz],p1=0,p2=0,hp=0,
        **both(wrist=[wx,.18,.485],elbow=[-1,.2,0],hand=[1,0,0],palm=[0,0,-1],grip=0,
               ankle=[ankle_x,.12,ankle_z],knee=list(knee),foot=list(foot)))


def _bench_dip(bent=False, elevated=False):
    chair=[dict(kind='chair',x=-.50,seat=.45)]
    props=list(chair)
    if elevated:
        # Backless seat: the standard chair back would pass through both heels.
        props.append(dict(kind='box',center=[.81,0,.26],size=[.46,.48,.52]))
    if bent:
        top=_bench_pose(.50,.22,knee=(1,0,0))
        bottom=_bench_pose(.32,.22,knee=(1,0,0))
    elif elevated:
        # Arc the pelvis around fixed elevated heels to maintain straight legs.
        def key(t):
            pz=.50-.23*t
            pitch=20-16*t
            a=math.radians(pitch)
            px=.64+.03*math.sin(a)-math.sqrt(.8695**2-(pz-.03*math.cos(a)-.60)**2-.03**2)
            p=base_pose(pelvis=[px,0,pz],p1=pitch,p2=pitch,hp=0,
                **both(wrist=[-.385,.18,.485],elbow=[-1,.2,0],hand=[1,0,0],palm=[0,0,-1],grip=0,
                       ankle=[.64,.12,.60],knee=[0,0,1],foot=[1,0,0]))
            return p
        return dict(seconds=3,keys=dense(key,rep({'t':0},{'t':1}),48),cam_az=28,cam_el=12,props=props)
    else:
        # The pelvis follows an arc around planted heels to keep straight knees.
        def key(t):
            pz=.48-.21*t
            px=.72-math.sqrt(.8698**2-(pz-.03-.08)**2-.03**2)
            return _bench_pose(pz,.72,knee=(0,0,1),foot=[1,0,0],px=px,wx=-.40)
        top=key(0);bottom=key(1)
        return dict(seconds=3,keys=dense(key,rep({'t':0},{'t':1}),48),cam_az=28,cam_el=12,props=props)
    return dict(seconds=3,keys=rep(top,bottom),cam_az=28,cam_el=12,props=props)


def dip_bench_bent_knee(): return _bench_dip(bent=True)
def dip_bench_straight_leg(): return _bench_dip()
def dip_bench_feet_elevated(): return _bench_dip(elevated=True)


def _parallel_variant(mode):
    # The same upper-arm depth cap for support, assisted reps and eccentric work.
    z = .92 if mode in ('jump','negative') else 1.
    props = _bars(z)
    if mode == 'feet':
        props.append(dict(kind='box',center=[.69,0,.22],size=[.48,.65,.44]))

    def key(d):
        lean = 9+15*d
        t = math.radians(lean)
        sx = .04+.248*d
        sz = z+.05+math.sqrt((.565-.165*d)**2-sx*sx)
        px, pz = sx-.47*math.sin(t), sz-.47*math.cos(t)
        k = _bar_dip(pz,px,lean,lean,wx=0,wz=z+.05,ankle_rel=[.03,.02,-.866])
        if mode != 'hold':
            # Legs finish extending before the toes leave the floor.
            ankle = [.55,.1,.52] if mode == 'feet' else [.015,.1,max(.08,pz-.887)]
            for side in 'lr':
                del k['ankle_'+side+'_rel']
            k.update(**both(ankle=ankle))
        return k

    if mode == 'negative':
        phases = [(0,0),(.05,0),(.85,1),(.91,1),(.99,0)]
    elif mode == 'jump':
        phases = [(0,1),(.09,1),(.23,0),(.38,0),(.94,1)]
    elif mode == 'hold':
        phases = [(0,0),(.5,.004)]
    else:
        phases = [(0,0),(.09,0),(.48,1),(.57,1),(.96,0)]
    seconds = dict(negative=6.25,jump=3.6,hold=3,feet=3.2)[mode]
    return dict(seconds=seconds, keys=dense(key,[(t,dict(d=d)) for t,d in phases],round(seconds*24)),
                cam_az=26,cam_el=8,props=props)


def dip_feet_supported():
    return _parallel_variant('feet')


def dip_jumping():
    return _parallel_variant('jump')


def dip_straight_bar():
    def key(lean,x,z):
        t = math.radians(lean)
        return base_pose(pelvis=[x-.47*math.sin(t),0,z-.47*math.cos(t)],p1=lean,p2=lean,hp=-10,
            **both(wrist=[-.045,.26,1.10],elbow=[-1,.32,.1],hand=[1,0,0],palm=[0,0,-1],grip=.95,
                   ankle_rel=[-.34,.02,-.59],knee=[1,0,0],foot=[.5,0,-1]))
    keys = dense(key,rep(dict(lean=24,x=.045,z=1.656),dict(lean=40,x=.07,z=1.305)),72)
    return dict(seconds=3,keys=keys,cam_az=22,cam_el=9,props=[dict(kind='bar',z=1.05,half=.65,r=.017)])


def dip_l_sit():
    def k(t):
        p=_bar_dip(1.142-.34*t,px=-.04+.185*t,p1=0,p2=0,wx=0,
                   ankle_rel=[.8695,0,0],knee=(0,0,1))
        p.update(both(foot=[1,0,0]))
        return p
    return dict(seconds=3,keys=dense(k,rep({'t':0},{'t':1}),72),cam_az=21,cam_el=8,props=_bars())


def dip_forward_lean():
    def k(t):
        # Keep the shoulders forward and heels behind, knees flexing forward.
        p=_bar_dip(1.2-.229*t,px=-.052,p1=42,p2=42,wx=0,
                   ankle_rel=[-.55,.015,-.565],knee=(1,0,-1))
        p.update(both(foot=[-.35,0,-1]))
        return p
    return dict(seconds=3,keys=dense(k,rep({'t':0},{'t':1}),72),cam_az=24,cam_el=9,props=_bars())


def dip_russian():
    bars=_bars()
    # The elbows settle onto the bars, then the athlete rolls forward and presses back to straight-arm support.
    def k(t):
        def blend(a,b,u): return a+(b-a)*u
        def smooth(u): return u*u*(3-2*u)
        top=(1.136,14,-.025,[-1,.2,0],[.03,.07,-.84])
        forearm=(.65,45,-.20,[.5,.2,0],[.20,.02,-.40])
        press=(.94,55,.01,[-1,.2,0],[.10,.02,-.60])
        if t<.18: vals=top
        elif t<.48:
            u=smooth((t-.18)/.30)
            vals=(blend(top[0],forearm[0],u),blend(top[1],forearm[1],u),blend(top[2],forearm[2],u),
                  [blend(top[3][i],forearm[3][i],u) for i in range(3)],
                  [blend(top[4][i],forearm[4][i],u) for i in range(3)])
        elif t<.56: vals=forearm
        elif t<.82:
            u=smooth((t-.56)/.26)
            vals=(blend(forearm[0],press[0],u),blend(forearm[1],press[1],u),blend(forearm[2],press[2],u),
                  [blend(forearm[3][i],press[3][i],u) for i in range(3)],
                  [blend(forearm[4][i],press[4][i],u) for i in range(3)])
        else:
            u=smooth((t-.82)/.18)
            vals=(blend(press[0],top[0],u),blend(press[1],top[1],u),blend(press[2],top[2],u),
                  [blend(press[3][i],top[3][i],u) for i in range(3)],
                  [blend(press[4][i],top[4][i],u) for i in range(3)])
        pz,pitch,wx,ep,legs=vals
        return _bar_dip(pz,p1=pitch,p2=pitch,wx=wx,wz=1.04,ankle_rel=legs,elbow=ep)
    return dict(seconds=4,keys=dense(k,[(0,{'t':0}),(1,{'t':1})],64),
                interpolation='continuous',cam_az=28,cam_el=12,props=bars)


def dip_korean():
    bar=[dict(kind='bar',z=1.02,half=.65,r=.017,x=-.12)]
    def k(pz,pitch):
        return base_pose(pelvis=[.04,0,pz],p1=pitch,p2=pitch,hp=0,
            **both(wrist=[-.16,.25,1.067],elbow=[-1,.2,0],hand=[0,0,-1],palm=[1,0,0],grip=.95,
                   ankle_rel=[.40,.02,-.58],knee=[1,0,0],foot=[1,0,0]))
    return dict(seconds=3.5,keys=rep(k(1.118,2),k(.93,8)),cam_az=18,cam_el=10,props=bar)


def _folded(pelvis, pitch, knee_dir, shin_y, shin_z, elbow):
    # Place the knee first, then solve the folded shin back toward the feet.
    thigh = [v*.44/math.hypot(*knee_dir) for v in knee_dir]
    shin = [-math.sqrt(.43**2-shin_y**2-shin_z**2), shin_y, shin_z]
    return base_pose(pelvis=pelvis,p1=pitch,p2=pitch,hp=-10,
        **both(wrist=[0,.20,.035], elbow=elbow, hand=[1,0,0], palm=[0,0,-1],grip=0,
               ankle_rel=add(thigh,shin), knee=thigh, foot=[-1,0,-.32]))


def _frog(locked):
    def key(lift):
        if locked:
            return _folded([-.17,0,.648+lift],105,[.29,.16,-.28],-.14,-.12,[-1,.2,0])
        return _folded([-.19,0,.54+lift],105,[.24,.23,-.29],-.21,-.08,[-1,.35,0])
    return dict(seconds=3,keys=rep(key(0),key(.001)),cam_az=37,cam_el=14,props=[])


def planche_frog_stand(): return _frog(False)
def planche_frog_stand_straight_arm(): return _frog(True)


def planche_tuck_pushup():
    def k(t):
        return _folded([-.17+.025*t,0,.603-.075*t],100,[.28,.01,-.34],-.01,.015,[-1,.15,0])
    return dict(seconds=3,keys=dense(k,rep({'t':0},{'t':1}),48),cam_az=25,cam_el=12,props=[])


def _planche_hold(straddle):
    def k(breath):
        return base_pose(pelvis=[-.035,0,.40+breath],p1=90,p2=90,hp=0,
            **both(wrist=[0,.20,.035],elbow=[-.2,.7,1],hand=[1,0,0],palm=[0,0,-1],grip=0,
                   ankle_rel=[-.781 if straddle else -.868,.38 if straddle else -.045,0],
                   knee=[0,0,-1],foot=[-1,.49 if straddle else 0,0]))
    return dict(seconds=3,keys=rep(k(0),k(.002)),cam_az=28,cam_el=18,props=[])


def planche_straddle(): return _planche_hold(True)
def planche_full(): return _planche_hold(False)


EXERCISES={
 'dip-bench-bent-knee':dip_bench_bent_knee,
 'dip-bench-straight-leg':dip_bench_straight_leg,
 'dip-bench-feet-elevated':dip_bench_feet_elevated,
 'dip-feet-supported':dip_feet_supported,
 'dip-jumping':dip_jumping,
 'dip-straight-bar':dip_straight_bar,
 'dip-l-sit':dip_l_sit,
 'dip-forward-lean':dip_forward_lean,
 'dip-russian':dip_russian,
 'dip-korean':dip_korean,
 'planche-frog-stand':planche_frog_stand,
 'planche-frog-stand-straight-arm':planche_frog_stand_straight_arm,
 'planche-tuck-pushup':planche_tuck_pushup,
 'planche-straddle':planche_straddle,
 'planche-full':planche_full,
}