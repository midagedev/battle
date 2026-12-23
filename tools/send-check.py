"""send-check.py HOME BYTES PROGRAM: types BYTES at a session of PROGRAM (out/battle) and says whether all arrived.

HOME is a short directory for TARAE_HOME, such as /tmp/b1: a socket path has to stay under 104 bytes.
"""
import socket,sys,json,struct,subprocess,time
home,n=sys.argv[1],int(sys.argv[2]); b=sys.argv[3]
import os; env=dict(os.environ,TARAE_HOME=home,BATTLE_HOME=home+"/settings")
i=subprocess.run([b,'run','--','/bin/sh','-c',f'stty raw -echo; echo ready; head -c {n} | shasum; sleep 60'],env=env,capture_output=True,text=True,timeout=10).stdout.strip()
time.sleep(.3)
import hashlib; data=(b'0123456789abcde\n'*(n//16+1))[:n]
s=socket.socket(socket.AF_UNIX); s.connect(home+'/daemon.sock'); s.settimeout(10)
s.sendall((json.dumps({"id":1,"method":"attach","params":{"session":i,"cols":80,"rows":24}})+"\n").encode())
for a in range(0,n,60000):
    c=data[a:a+60000]; s.sendall(bytes([1])+struct.pack('<I',len(c))+c)
want=hashlib.sha1(data).hexdigest(); t=time.time()
while time.time()-t<4:
    out=subprocess.run([b,'read',i],env=env,capture_output=True,text=True,timeout=10).stdout
    if want in out: print(n,'arrived',round(time.time()-t,2)); break
    time.sleep(.1)
else: print(n,'NOT arrived; screen:',repr(out[-80:]))
subprocess.run([b,'kill',i],env=env,capture_output=True,timeout=10)
