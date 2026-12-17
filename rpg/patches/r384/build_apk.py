"""Repack original NOVA wrapper without changing DEX or Android package; APK v2 signing."""
import glob,io,zipfile,struct,hashlib,sys,os
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.serialization.pkcs12 import load_key_and_certificates
from cryptography.hazmat.primitives.asymmetric import padding
u32=lambda x:struct.pack('<I',x)
u64=lambda x:struct.pack('<Q',x)
def lp(x):return u32(len(x))+x
def unpack_lp(x,i=0):
 n=struct.unpack_from('<I',x,i)[0];end=i+4+n;assert end<=len(x);return x[i+4:end],end
def eocd(b):
 e=b.rfind(b'PK\x05\x06');assert e>=0
 assert e+22+struct.unpack_from('<H',b,e+20)[0]==len(b)
 return e,struct.unpack_from('<I',b,e+16)[0]
def digest(parts):
 chunks=[]
 for part in parts:
  for offset in range(0,len(part),1024*1024):
   chunk=part[offset:offset+1024*1024]
   chunks.append(hashlib.sha256(b'\xa5'+u32(len(chunk))+chunk).digest())
 return hashlib.sha256(b'\x5a'+u32(len(chunks))+b''.join(chunks)).digest()
def verify(b):
 e,c=eocd(b)
 assert b[c-16:c]==b'APK Sig Block 42'
 sz=struct.unpack_from('<Q',b,c-24)[0];start=c-sz-8
 assert struct.unpack_from('<Q',b,start)[0]==sz
 i=start+8;v=None
 while i<c-24:
  l,id=struct.unpack_from('<QI',b,i)
  if id==0x7109871a:v=b[i+12:i+8+l]
  i+=8+l
 assert v and i==c-24
 signers,_=unpack_lp(v);signer,_=unpack_lp(signers);sd,j=unpack_lp(signer);sigs,j=unpack_lp(signer,j);pub,j=unpack_lp(signer,j)
 ds,k=unpack_lp(sd);cs,k=unpack_lp(sd,k);attrs,k=unpack_lp(sd,k)
 dr,_=unpack_lp(ds);alg=struct.unpack_from('<I',dr)[0];d,_=unpack_lp(dr,4)
 sr,_=unpack_lp(sigs);sigalg=struct.unpack_from('<I',sr)[0];sig,_=unpack_lp(sr,4)
 assert alg==sigalg==0x0103,(hex(alg),hex(sigalg))
 cert,_=unpack_lp(cs);cert=x509.load_der_x509_certificate(cert)
 assert pub==cert.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)
 cert.public_key().verify(sig,sd,padding.PKCS1v15(),hashes.SHA256())
 z=bytearray(b[e:]);struct.pack_into('<I',z,16,start)
 assert d==digest([b[:start],b[c:e],z]),'digest mismatch'
 return cert.fingerprint(hashes.SHA256()).hex()
def patch_manifest(b):
 assert b.count(b'r383')==1
 b=bytearray(b.replace(b'r383',b'r384'))
 p=8;matches=0
 while p<len(b):
  t,h,size=struct.unpack_from('<HHI',b,p)
  if t==0x102:
   ns,name,st,sz,ct,_,_,_=struct.unpack_from('<IIHHHHHH',b,p+16)
   if name==10:
    for n in range(ct):
     k=p+16+st+sz*n
     _,name,raw,vs,res,dtype,data=struct.unpack_from('<IIIHBBI',b,k)
     if name==3:
      assert data==383 and dtype==0x10;struct.pack_into('<I',b,k+16,384);matches+=1
  p+=size
 assert matches==1
 return bytes(b)
def build(orig,html,keyfile,password_file,out):
 b=Path(orig).read_bytes()
 oldfp=verify(b)
 key,cert,_=load_key_and_certificates(Path(keyfile).read_bytes(),Path(password_file).read_bytes().strip())
 assert cert.fingerprint(hashes.SHA256()).hex()==oldfp
 raw=io.BytesIO()
 with zipfile.ZipFile(io.BytesIO(b)) as z,zipfile.ZipFile(raw,'w',allowZip64=False) as new:
  for item in z.infolist():
   data=z.read(item.filename)
   if item.filename=='assets/index.html':data=Path(html).read_bytes()
   elif item.filename=='AndroidManifest.xml':data=patch_manifest(data)
   new.writestr(item,data)
 u=raw.getvalue();e,c=eocd(u)
 d=digest([u[:c],u[c:e],u[e:]])
 alg=u32(0x0103)
 sd=lp(lp(alg+lp(d)))+lp(lp(cert.public_bytes(serialization.Encoding.DER)))+lp(b'')
 sig=key.sign(sd,padding.PKCS1v15(),hashes.SHA256())
 pub=key.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)
 signer=lp(sd)+lp(lp(alg+lp(sig)))+lp(pub)
 v=lp(lp(signer));pair=u64(4+len(v))+u32(0x7109871a)+v
 sz=len(pair)+24
 block=u64(sz)+pair+u64(sz)+b'APK Sig Block 42'
 z=bytearray(u[e:]);struct.pack_into('<I',z,16,c+len(block))
 result=u[:c]+block+u[c:e]+z
 assert verify(result)==oldfp
 with zipfile.ZipFile(io.BytesIO(result)) as new,zipfile.ZipFile(io.BytesIO(b)) as old:
  assert new.testzip() is None
  assert new.read('classes.dex')==old.read('classes.dex')
  assert new.read('assets/index.html')==Path(html).read_bytes()
  assert new.read('AndroidManifest.xml')==patch_manifest(old.read('AndroidManifest.xml'))
 Path(out).write_bytes(result)
 print('Verified APK v2 content digest, RSA signature and matching old certificate:',oldfp)
 print('SHA256:',hashlib.sha256(result).hexdigest(),'size:',len(result))
if __name__=='__main__':build(*sys.argv[1:])
