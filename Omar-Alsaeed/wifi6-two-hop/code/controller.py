"""Independent endpoint implementation and replay. No event or profile access."""
from statistics import median
LIMIT=1.4032578298773737
class Endpoint:
    def __init__(self,policy):
        if policy not in ('fixed','d100','deep','simple','track','hard','fast','relaxed'): raise ValueError(policy)
        self.policy=policy
        self.budget={'fast':50,'relaxed':200}.get(policy,100)
        self.samples=[]
        self.window=-1
        self.rate=50.
        self.alarm=-1
        self.active=False
        self.flags=[]
        self.quiet=self.gap=self.streak=0
        self.pulse=50.
        self.ratio=-1
    def update(self,ms,count,sent):
        self.window+=1
        i=self.window
        if i<3:self.samples.extend(ms)
        valid=i>=3 and len(ms)>=3 and len(self.samples)>=9 and median(self.samples)>0
        self.ratio=median(ms)/median(self.samples) if valid else -1
        self.flags.append(self.ratio>LIMIT)
        first=len(self.flags)>=2 and all(self.flags[-2:]) and self.alarm<0
        if first:self.alarm=i
        good=sent>0 and 0<=count<=sent
        deficit=good and 20*count<19*sent
        if self.policy in ('fixed','d100','deep'):
            if first:
                if self.policy=='deep':self.pulse=25
                if self.policy=='d100':
                    self.pulse=50-12.5*((median(ms)>100)+deficit) if good else 37.5
            self.rate=self.pulse if self.alarm>=0 and i-self.alarm in (0,1) else 50.
            return 'base' if self.rate==50 else 'pulse'
        if i<3:return 'baseline'
        self.streak=self.streak+1 if self.flags[-1] else 0
        if not valid or not good:
            self.gap+=1; self.quiet=0
            if self.gap==1:return 'wait'
            self.rate=min(37.5,self.rate); self.active=True
            return 'fallback'
        self.gap=0
        if not self.active and self.streak<2:return 'watch'
        high=self.flags[-1] if self.policy=='simple' else median(ms)>self.budget
        entering=not self.active
        self.active=True
        if self.policy=='hard':
            severity=2 if high or deficit or entering else 0
        elif self.policy=='simple':
            severity=2 if deficit else int(high)
        else:severity=int(high)+int(deficit)
        if severity:
            self.rate=min(self.rate,50-12.5*severity)
            self.quiet=0
            state='cap50' if severity==2 else 'cap75'
        else:
            self.quiet+=1; state='settle'
            if self.quiet>1 and self.rate<50:
                self.rate+=6.25;state='raise'
        if self.rate==50:
            self.active=False;self.streak=self.quiet=0
        return state
