"""New push-up progressions, using the proven body-line construction."""
import math
from poses import base_pose, both, rep, add, mul, dense, sample


def line(a, ankle_x=-1.1, ankle_y=0.08, ankle_z=0.08, wrist_x=-0.14, wrist_z=0.035,
         wy=0.27, knee=(0,0,-1), foot=(0.95,0,-0.3), elbows=(-0.6,0.7,1)):
    ar=math.radians(a); d=[math.cos(ar),0,math.sin(ar)]
    pelvis=add([ankle_x,0,ankle_z],mul(d,0.8998)); pitch=90-a
    return base_pose(pelvis=pelvis,p1=pitch,p2=pitch,hp=-8,
        **both(ankle=[ankle_x,ankle_y,ankle_z],foot=list(foot),knee=list(knee),
               wrist=[wrist_x,wy,wrist_z],elbow=list(elbows),hand=[1,0,0],palm=[0,0,-1],grip=0))

def line_rep(top, bottom, **opts):
    return dense(lambda a: line(a, **opts), rep({'a': top}, {'a': bottom}), 48)

def one_arm(a, wx=-.03, ankle_x=-.99, wide=True):
    ar=math.radians(a); d=[math.cos(ar),0,math.sin(ar)]; pitch=90-a
    pelvis=add([ankle_x,0,.08],mul(d,.8998)); yf=.11 if wide else .035
    return base_pose(pelvis=pelvis,p1=pitch,p2=pitch,hp=-8,
      ankle_l=[ankle_x,yf,.08],ankle_r=[ankle_x,-yf,.08],foot_l=[.95,0,-.3],foot_r=[.95,0,-.3],
      knee_l=[0,0,-1],knee_r=[0,0,-1],wrist_r=[wx,-.10,.035],elbow_r=[-.6,-.7,1],
      hand_r=[1,0,0],palm_r=[0,0,-1],wrist_l_rel=[-.25,.08,.04],elbow_l=[-.6,.7,1],
      hand_l=[0,0,-1],palm_l=[0,0,1],grip_l=0,grip_r=0)

def pushup_uneven():
    box = dict(kind='box',center=[-.06,.31,.06],size=[.32,.24,.12])
    def key(a):
        k = line(a,wrist_x=-.13)
        k['pelvis'][2] += .03
        k['ankle_l'][2] = k['ankle_r'][2] = .11
        k['wrist_l'] = [-.14,.31,.155]
        return k
    keys = dense(key,rep(dict(a=15.2),dict(a=2)),72)
    return dict(seconds=3,keys=keys,cam_az=72,cam_el=14,props=[box])


def pushup_half_one_arm():
    keys = dense(_supported_plank, rep({'a':20},{'a':11}), 72)
    return dict(seconds=3, keys=keys, cam_az=32, cam_el=19, props=[])


def _supported_plank(a, elevated=False):
    # Wide stance, fixed toes. Rotate the free hand and its elbow pole with the trunk.
    t = math.radians(a)
    c, s = math.cos(t), math.sin(t)
    return base_pose(pelvis=[.885*c, 0, .11+.885*s], p1=90-a, p2=90-a, hp=-5,
        **both(ankle=[0,.245,.11], knee=[0,0,-1], foot=[.95,0,-.30], grip=0),
        wrist_r=[1.19,-.1,.555] if elevated else [1.11,-.1,.035],
        elbow_r=[-1,-.42,.3], hand_r=[1,0,0], palm_r=[0,0,-1],
        wrist_l_rel=[-.41*c-.145*s,-.10,-.41*s+.145*c],
        elbow_l=[-c,.95,-s], hand_l=[.2*c,-1,.2*s], palm_l=[s,0,-c])


def pushup_one_arm_elevated():
    counter = dict(kind='box', center=[1.36,0,.26], size=[.40,.72,.52])
    keys = dense(lambda a: _supported_plank(a, True), rep({'a':45},{'a':24}), 72)
    return dict(seconds=3, keys=keys, cam_az=-22, cam_el=22, props=[counter])


def pushup_one_arm_straight_body():
    def key(a):
        k=_supported_plank(a)
        d=math.radians(a)
        k['pelvis']=[.898*math.cos(d),0,.225+.898*math.sin(d)]
        k.update(both(ankle=[0,.055,.225],foot=[0,0,-1]))
        k['wrist_r']=[1.235,-.09,.035]
        return k
    keys=dense(key,rep(dict(a=15.5),dict(a=-1)),96)
    return dict(seconds=3,keys=keys,cam_az=32,cam_el=17,props=[])


def pushup_pseudo_planche():
    box=dict(kind='box',center=[-.10,0,.265],size=[.50,.66,.53])
    def key(a):
        k=line(a,ankle_x=0,ankle_z=.755,foot=(0,0,-1),wrist_x=1.04,wy=.225,elbows=(-1,.4,.5))
        k.update(both(hand=[.18,1,0]))
        return k
    keys=dense(key,rep(dict(a=-10.4),dict(a=-22)),96)
    return dict(seconds=3.3,keys=keys,cam_az=26,cam_el=14,props=[box])


def pushup_single_leg():
    def key(a,side):
        k=line(a,ankle_x=0,ankle_y=.06,ankle_z=.225,foot=(0,0,-1),
               wrist_x=1.26,wy=.23,elbows=(-1,.55,.55))
        # Swing around the hip, not straight up through a fixed ankle X.
        d=math.radians(a)
        for name,sg in [('l',1),('r',-1)]:
            b=d-.234*max(0,sg*side)
            k['ankle_'+name]=[.8698*(math.cos(d)-math.cos(b)),sg*.06,.225+.8698*(math.sin(d)-math.sin(b))]
        return k
    path=[(0,15.8,0),(.22,-1,-1),(.46,15.8,0),(.5,15.8,0),(.72,-1,1),(.96,15.8,0)]
    keys=dense(key,[(t,dict(a=a,side=s)) for t,a,s in path],144)
    return dict(seconds=5,keys=keys,interpolation='continuous',cam_az=23,cam_el=13,props=[])


def pushup_hindu():
    def key(z,lower,upper):
        # Solve hip position from the planted toes, keeping both knees extended.
        a = math.radians(lower)
        x = math.sqrt(.8696**2-(z-.03*math.cos(a)-.225)**2)+.03*math.sin(a)
        return base_pose(pelvis=[x,0,z],p1=lower,p2=upper,hp=-12,
            **both(ankle=[0,.09,.225],foot=[0,0,-1],knee=[0,0,-1],
                   wrist=[1.29,.23,.035],elbow=[-1,.48,.5],hand=[1,0,0],palm=[0,0,-1],grip=0))
    path=[(0,.826,135,135),(.27,.53,130,126),(.42,.235,104,85),
          (.62,.275,60,30),(.69,.275,60,30),(.82,.55,94,95),(.98,.826,135,135)]
    keys=dense(key,[(t,dict(z=z,lower=l,upper=u)) for t,z,l,u in path],144)
    return dict(seconds=4,keys=keys,interpolation='continuous',cam_az=19,cam_el=14,props=[])


def pushup_pop_up_incline():
    box=dict(kind='box',center=[1.38,0,.45],size=[.5,.84,.90])
    def k(a,lift):
        return line(a,ankle_x=0,ankle_z=.225,foot=(0,0,-1),wrist_x=1.20-.1*lift,
                    wrist_z=.935+.13*lift,wy=.23,elbows=(-1,.6,.2))
    path=[(0,50,0),(.34,36,0),(.53,54,0),(.69,59,1),(.85,54,0),(.97,50,0)]
    keys=dense(k,[(t,dict(a=a,lift=l)) for t,a,l in path],96)
    return dict(seconds=1.6,keys=keys,cam_az=-20,cam_el=14,props=[box])


def pushup_kneeling_push_off():
    mat=dict(kind='box',center=[.18,0,.005],size=[1.82,.8,.01])
    def pose(a):
        ar=math.radians(a)
        pelvis=[.47*math.cos(ar),0,.065+.47*math.sin(ar)]
        # Plant before absorbing the fall; the shins never move.
        u=max(0,(a-34)/56)
        return base_pose(pelvis=pelvis,p1=90-a,p2=90-a,hp=-5,
          **both(ankle=[-.4295,.09,.085],foot=[-1,0,0],knee=[0,0,-1],
                 wrist=[.76-.38*u,.235,.045+.73*u],elbow=[-1,.5,.3],
                 hand=[1,0,0],palm=[0,0,-1],grip=0))
    path=[(0,90),(.12,90),(.45,34),(.55,13),(.68,34),(.91,90)]
    return dict(seconds=2.4,keys=dense(pose,[(t,dict(a=a)) for t,a in path],120),
                interpolation='continuous',cam_az=24,cam_el=12,props=[mat])


def _explosive(kind):
    # Fixed toes. Only change the support width while the hands are clear.
    def key(t):
        second = t >= .5
        u = (2*t) % 1
        wide = kind == 'wideclose'
        start, end = (.21,.32) if wide else (.235,.235)
        if second:
            start, end = end, start
        def lock(width):
            return math.degrees(math.asin((math.sqrt(.568**2-(width-.18)**2-.045**2)-.19)/1.3698))
        dip = 10 if kind in ('pop','wideclose') else 4
        apex = {'chest':25,'clap':23}.get(kind,20)
        angles = [(0,lock(start)-2),(.32,dip),(.49,lock(start)),(.65,apex),
                    (.81,lock(end)),(.92,lock(end)-3),(1,lock(end)-2)]
        a = sample([(t0,dict(a=v)) for t0,v in angles],u)['a']
        lift = math.sin(math.pi*(u-.49)/(1/3+.02))**2 if .49<u<.843333 else 0
        width = start+(end-start)*(.5-.5*math.cos(math.pi*max(0,min(1,(u-.52)/.26))))
        wx = 1.28
        p = line(a,ankle_x=0,ankle_z=.225,foot=(0,0,-1),wrist_x=wx,wy=width,elbows=(-1,.5,.4))
        for side,sg in (('l',1),('r',-1)):
            x,y,z = wx,width,.17
            if kind=='clap':
                x,y,z = 1.27,.026,.44
                p['palm_'+side] = [0,-sg*lift,lift-1]
            elif kind=='chest':
                x,y,z = 1.145,.105,.611
                p['elbow_'+side] = [-1,sg*(.5+lift),.4-1.35*lift]
                p['palm_'+side] = [-.42*lift,-sg*math.sin(math.pi*lift),1.91*lift-1]
                p['hand_'+side] = [1,-sg*.28*lift,.46*lift]
            p['wrist_'+side] = [wx+(x-wx)*lift,sg*(width+(y-width)*lift),.035+(z-.035)*lift]
        return p
    return dict(seconds=2.5,keys=[(i/240,key(i/240)) for i in range(241)],
                interpolation='continuous',cam_az=62 if kind!='pop' else 21,cam_el=10,props=[])


def pushup_pop_up(): return _explosive('pop')
def pushup_pop_up_wide_close(): return _explosive('wideclose')
def pushup_clap(): return _explosive('clap')
def pushup_chest_strike(): return _explosive('chest')

def pushup_wall_push_away():
    wall=dict(kind='box',center=[.665,0,1.2],size=[.05,1.3,2.4])
    def k(p):
        a=math.radians(p)
        return base_pose(pelvis=[.899*math.sin(a),0,.08+.899*math.cos(a)],p1=p,p2=p,
            **both(ankle=[0,.09,.08],foot=[1,0,0],knee=[1,0,0],grip=0),
            wrist_r=[.605-.20*max(0,1-p/2),-.21,1.405],elbow_r=[-.2,-.6,-1],
            hand_r=[0,0,1],palm_r=[1,0,0],wrist_l_rel=[-.16,.04,-.49],
            elbow_l=[-1,.2,0],hand_l=[0,0,-1],palm_l=[0,-1,0])
    keys=dense(k,[(t,dict(p=p)) for t,p in [(0,0),(.22,2),(.53,17),(.72,2),(.86,0)]],96)
    return dict(seconds=2.4,keys=keys,cam_az=-18,cam_el=9,props=[wall])


EXERCISES={
 'pushup-uneven':pushup_uneven,'pushup-half-one-arm':pushup_half_one_arm,
 'pushup-one-arm-elevated':pushup_one_arm_elevated,'pushup-one-arm-straight-body':pushup_one_arm_straight_body,
 'pushup-pseudo-planche':pushup_pseudo_planche,'pushup-single-leg':pushup_single_leg,'pushup-hindu':pushup_hindu,
 'pushup-pop-up-incline':pushup_pop_up_incline,'pushup-kneeling-push-off':pushup_kneeling_push_off,
 'pushup-pop-up':pushup_pop_up,'pushup-pop-up-wide-close':pushup_pop_up_wide_close,
 'pushup-clap':pushup_clap,'pushup-chest-strike':pushup_chest_strike,'pushup-wall-push-away':pushup_wall_push_away,
}