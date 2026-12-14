"""LZ chrome over UI bytes only; canvas pixels are never sources or targets."""
from bisect import bisect_left
from collections import defaultdict
POSITIONS=[y*160+x for y in range(200) for x in range(160) if not(14<=y<182 and 2<=x<137)]
def encode(packed):
    data=bytes(packed[i] for i in POSITIONS);index=defaultdict(list)
    for i in range(len(data)-2):index[data[i:i+3]].append(i)
    options=[]
    for i in range(len(data)):
        best=[(0,0),(0,0)];candidates=index[data[i:i+3]];stop=bisect_left(candidates,i)
        for j in candidates[max(0,stop-128):stop]:
            n=0
            while i+n<len(data) and data[j+n]==data[i+n]:n+=1
            category=int(POSITIONS[i]-POSITIONS[j]>254)
            if n>best[category][0]:best[category]=(n,j)
        options.append(best)
    cost=[10**9]*(len(data)+1);cost[-1]=1;choice={}
    for i in range(len(data)-1,-1,-1):
        for n in range(1,min(127,len(data)-i)+1):
            value=n+1+cost[i+n]
            if value<cost[i]:cost[i]=value;choice[i]=(False,n,0)
        for category,(n,j) in enumerate(options[i]):
            for size in range(3,n+1):
                value=(2 if category==0 else 4)+(2 if size>129 else 0)+cost[i+size]
                if value<cost[i]:cost[i]=value;choice[i]=(True,size,j)
    out=bytearray();i=0
    while i<len(data):
        match,n,j=choice[i]
        if not match:out.append(n);out+=data[i:i+n]
        else:
            if n>129:out+=bytes([128,n&255,n>>8])
            else:out.append(n+126)
            distance=POSITIONS[i]-POSITIONS[j]
            if distance<=254:out.append(distance)
            else:out+=bytes([0,POSITIONS[j]//160,POSITIONS[j]%160])
        i+=n
    out.append(0);assert len(out)==cost[0]
    return bytes(out)

def decode(stream,document):
    out=bytearray(document);p=0;dest=0
    def step(a):
        a+=1;y,x=divmod(a,160)
        if 14<=y<182 and x==2:a+=135
        return a
    while True:
        op=stream[p];p+=1
        if op==0:break
        if op<128:
            for _ in range(op):out[dest]=stream[p];p+=1;dest=step(dest)
        else:
            if op==128:n=stream[p]+256*stream[p+1];p+=2
            else:n=op-126
            descriptor=stream[p];p+=1
            if descriptor:source=dest-descriptor
            else:source=stream[p]*160+stream[p+1];p+=2
            for _ in range(n):
                assert source<dest and not(14<=source//160<182 and 2<=source%160<137)
                out[dest]=out[source];dest=step(dest);source=step(source)
    assert p==len(stream) and dest==32000
    return bytes(out)
