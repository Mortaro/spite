import re,os,collections
src=open(os.environ['TEMP']+'/onearray.py').read().split("o=order(R)")[0]
t=open('tests/programs/program_tests.spite',encoding='utf-8').read(); m=re.search(r'func test_the_passes_run_in_one_order.*?\n\}',t,re.S)[0]
def study(folder,tag):
    g={}; exec(src.replace("load('low_optimization_passes')","load('%s')"%folder),g); R=g['R']
    short=lambda n:n.split('.',1)[1]
    def name(x): return x[:-5] if x.endswith('.Pass') else x
    real=re.search(r'"%s ([^"]*)"'%tag,m)[1].split()
    D={name(short(n)):([name(short(x)) for x in w],[name(short(x)) for x in a]) for n,(w,a) in R.items()}
    miss=[x for x in set(real) if x not in D]; 
    if miss: print(tag,'unknown',miss[:5])
    L=collections.defaultdict(list); last={}; cnt=collections.Counter(); free=0
    for i,p in enumerate(real):
        w,a=D.get(p,([],[])); named=(w if cnt[p]==0 else a)
        c=[x for x in named if x in last]
        if c: x=max(c,key=lambda x:last[x]); L[p].append((x,cnt[x]))
        else: free+=1; L[p].append(None)
        cnt[p]+=1; last[p]=i
    # the new scheduler: each entry is one run, right after the k-th run of the class it names
    out=[]; n=collections.Counter(); fol=collections.defaultdict(list)
    for p,e in L.items():
        for j,x in enumerate(e):
            if x: fol[x].append((p,j))
    first={p:i for i,p in reversed(list(enumerate(real)))}
    done=set()
    def run(p,j):
        out.append(p); done.add((p,j)); n[p]+=1; k=n[p]
        todo=sorted(fol[(p,k)])
        while todo:
            c=next((q for q in todo if all((q[0],i) in done for i in range(q[1])) and not any(y[0] in D[q[0]][0]+D[q[0]][1] for y in todo if y!=q)),todo[0]); todo.remove(c); run(*c)
    for p in sorted(x for x in L if L[x][0] is None): run(p,0)
    c=collections.Counter(len(e) for e in L.values())
    print(tag,'runs today',len(real),'new',len(out),'same order:',out==real,'| entries per pass:',dict(sorted(c.items())))
    for i,(x,y) in enumerate(zip(real,out)):
        if x!=y: print('   first difference at',i,real[max(0,i-2):i+4],out[max(0,i-2):i+4]); break
    for p,e in sorted(L.items(),key=lambda x:-len(x[1]))[:7]: print('   ',p,[x and x[0]+('' if x[1]==1 else '*%d'%x[1]) for x in e])
study('low_optimization_passes','low'); study('high_optimization_passes','high')
