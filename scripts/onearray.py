import subprocess,re,sys
sys.setrecursionlimit(5000)
def load(folder):
    fs=subprocess.run(['git','grep','-lE','^func must_run_after','--','compiler/compiler/'+folder],capture_output=True,text=True).stdout.split(); R={}
    def lst(s,n):
        m=re.search(r'^func %s\(\): List<Class> \{(.*?)^\}'%n,s,re.M|re.S); return re.findall(r'[A-Z]\w+(?:\.[A-Z]\w+)+',m[1]) if m else []
    for f in fs:
        s=open(f,encoding='utf-8').read(); parts=f[:-6].split('/')[2:]
        cam=[''.join(w[:1].upper()+w[1:] for w in p.split('_')) for p in parts]
        if len(cam)>1 and cam[-1]==cam[-2]: cam.pop()
        R['.'.join(cam)]=(lst(s,'must_run_after'),lst(s,'runs_again_after'))
    return R
class Ring(Exception): pass
def order(R):
    names=sorted(R); 
    for n in names:
        for x in R[n][0]+R[n][1]:
            if x not in R: raise SystemExit(n+' names '+x)
    fol={n:[m for m in names if n in R[m][1]] for n in names}; ran=set(); out=[]; stack=[]
    def ready(n): return all(x in ran for x in R[n][0])
    def run(n):
        if n in stack: raise Ring(' -> '.join(s.split('.',1)[1] for s in stack[stack.index(n):]+[n]))
        stack.append(n); ran.add(n); out.append(n); left=list(fol[n])
        while left:
            c=next((f for f in left if ready(f) and not any(x in left for x in R[f][0])),None) or next((f for f in left if ready(f)),None)
            if c is None: break
            left.remove(c); run(c)
            if len(out)>3000: raise Ring('endless')
        stack.pop()
    while len(ran)<len(names):
        n=next((n for n in names if n not in ran and ready(n)),None)
        if n is None: raise Ring('waits')
        run(n)
    return out
R=load('low_optimization_passes')
def res(n,x):
    c=[y for y in R if y==x or y.endswith('.'+x)]
    if x in R: return x
    near=[y for y in c if y.startswith('.'.join(n.split('.')[:2]))] or c
    if not near: print('unknown',n,x); return None
    return min(near,key=len)
R={n:tuple([y for y in (res(n,x) for x in l) if y] for l in v) for n,v in R.items()}
o=order(R)
t=open('tests/programs/program_tests.spite',encoding='utf-8').read(); m=re.search(r'func test_the_passes_run_in_one_order.*?\n\}',t,re.S)[0]; real=re.search(r'"low ([^"]*)"',m)[1].split(); sim=[x.split('.',1)[1] for x in o]
print('real runs',len(real),'same as simulated:',real==sim,[(i,a,b) for i,(a,b) in enumerate(zip(real,sim)) if a!=b][:2]); print('today: passes',len(R),'runs',len(o))
# one array: first entry is the first run, each further one another run
def one(R,everything):
    U={}
    for n,(w,a) in R.items():
        if everything: u=list(dict.fromkeys(w+a)); U[n]=([],u) if len(u)>1 else (w,[])
        else: U[n]=(w,a)
        if everything and len(u)>1: U[n]=(w[-1:],u)
    return U
try: o2=order(one(R,True)); print('one array: runs',len(o2)); import collections; a,b=collections.Counter(o),collections.Counter(o2); print({k.split('.',1)[1]:(a[k],b[k]) for k in b if a[k]!=b[k]})
except Ring as r: print('one array: a ring:',str(r)[:400])
open(__import__('os').environ['TEMP']+'/order_sim.txt','w').write('\n'.join(x.split('.',1)[1] for x in o))
