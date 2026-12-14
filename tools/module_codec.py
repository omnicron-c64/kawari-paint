"""Bounded LZ bootstrap images; runtime REU caches always hold raw code."""
from collections import defaultdict

def encode(data):
 out=bytearray();seen=defaultdict(list);i=0;literal=bytearray()
 def flush():
  if literal:out.append(len(literal)-1);out.extend(literal);literal.clear()
 while i<len(data):
  best=0;distance=0
  for j in seen[data[i:i+3]][-96:]:
   n=0
   while n<130 and i+n<len(data) and data[j+n]==data[i+n]:n+=1
   if n>best:best=n;distance=i-j
  n=best if best>=4 else 1
  if n>1:flush();out.extend((128+n-3,distance&255,distance>>8))
  else:
   literal.append(data[i])
   if len(literal)==128:flush()
  for j in range(i,i+n):seen[data[j:j+3]].append(j)
  i+=n
 flush();assert decode(out,len(data))==data
 return bytes(out)

def decode(data,size):
 out=bytearray();i=0
 while len(out)<size:
  if i>=len(data):raise ValueError('truncated token')
  token=data[i];i+=1
  if token<128:
   n=token+1
   if i+n>len(data):raise ValueError('truncated literal')
   out.extend(data[i:i+n]);i+=n
  else:
   if i+2>len(data):raise ValueError('truncated distance')
   n=(token&127)+3;d=data[i]+256*data[i+1];i+=2
   if not 0<d<=len(out):raise ValueError('distance')
   for _ in range(n):out.append(out[-d])
  if len(out)>size:raise ValueError('output overflow')
 if i!=len(data):raise ValueError('trailing bytes')
 return bytes(out)
