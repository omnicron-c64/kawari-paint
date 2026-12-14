"""Small D64 fixture builder/extractor, including closed SEQ files."""
SECTORS=[0]+[21]*17+[19]*7+[18]*6+[17]*5
def offset(t,s):
    if not (1<=t<=35 and 0<=s<SECTORS[t]):raise ValueError('Invalid sector')
    return (sum(SECTORS[1:t])+s)*256

def make_disk(files,full=False):
    files=list(files);data=bytearray(174848)
    free=[(t,s) for t in range(1,36) if t!=18 for s in range(SECTORS[t])]
    if full:
        used=sum(max(1,(len(payload)+253)//254) for name,kind,payload in files)
        files.append(('FILLER',0x81,bytes((len(free)-used)*254)))
    dirs=[(18,1+i) for i in range(max(1,(len(files)+7)//8))]
    used={(18,0),*dirs};cursor=0
    for n,(name,kind,payload) in enumerate(files):
        count=max(1,(len(payload)+253)//254);chain=free[cursor:cursor+count];cursor+=count
        if len(chain)!=count:raise ValueError('Disk full')
        for i,(t,s) in enumerate(chain):
            used.add((t,s));p=offset(t,s);chunk=payload[i*254:i*254+254]
            data[p:p+2]=bytes(chain[i+1]) if i+1<count else bytes([0,len(chunk)+1])
            data[p+2:p+2+len(chunk)]=chunk
        p=offset(*dirs[n//8])+32*(n%8)
        data[p+2:p+5]=bytes([kind,*chain[0]]);data[p+5:p+21]=name.encode('ascii').ljust(16,b'\xa0')
        data[p+30:p+32]=count.to_bytes(2,'little')
    for i,ds in enumerate(dirs):
        p=offset(*ds);data[p:p+2]=bytes(dirs[i+1]) if i+1<len(dirs) else bytes([0,255])
    p=offset(18,0);data[p:p+4]=bytes([18,1,0x41,0])
    for t in range(1,36):
        available=[s for s in range(SECTORS[t]) if (t,s) not in used];q=p+4*t;data[q]=len(available)
        for s in available:data[q+1+s//8]|=1<<(s%8)
    data[p+0x90:p+0xa0]=b'KAWARI FILE TEST'.ljust(16,b'\xa0')
    data[p+0xa0:p+0xab]=b'\xa0\xa0KP\xa02A\xa0\xa0\xa0\xa0'
    return data

def extract(data):
    if len(data)!=174848:raise ValueError('Wrong D64 length')
    files={};t,s=18,1;directory=set()
    while t:
        if (t,s) in directory:raise ValueError('Directory cycle')
        directory.add((t,s));p=offset(t,s)
        for slot in range(8):
            q=p+32*slot;kind=data[q+2]
            if not kind:continue
            name=bytes(data[q+5:q+21]).rstrip(b'\xa0').decode('ascii')
            ft,fs=data[q+3:q+5];payload=bytearray();seen=set()
            while ft:
                if (ft,fs) in seen:raise ValueError('File chain cycle')
                seen.add((ft,fs));r=offset(ft,fs);nt,ns=data[r:r+2]
                payload+=data[r+2:r+256] if nt else data[r+2:r+1+ns]
                ft,fs=nt,ns
            files[name]={'type':kind,'data':bytes(payload),'blocks':len(seen)}
        t,s=data[p:p+2]
    return files
