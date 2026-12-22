import os,re,sys,collections
OUT='out/X2ui'
def files():
    for r,d,fs in os.walk(OUT):
        for f in fs:
            if f.endswith(('.ini','.inc')):
                p=os.path.join(r,f); b=open(p,'rb').read()
                t=b[2:].decode('utf-16-le') if b[:2]==b'\xff\xfe' else b.decode('utf-8','replace')
                yield p[len(OUT)+1:], t
if __name__=='__main__':
    c=collections.Counter(); up={}
    for p,t in files():
        for m in re.findall(r'^Plugin=(\w+)',t,re.M): c[m]+=1
        m=re.search(r'^Update=(.*)$',t,re.M)
        if m and p.endswith('.ini'): up[p]=m.group(1).strip()
    print(c); 
    for p,u in sorted(up.items()): print(u.ljust(14),p)
