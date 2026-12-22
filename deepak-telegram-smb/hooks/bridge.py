import os, sys, subprocess as sp, pathlib, json, secrets, time, socket, signal, html
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs
P = pathlib.Path
state = P(os.getenv('STATE','/state/private'))
credentials = state/'credentials.json'
status = P('/run/bridge-status')
csrf = secrets.token_urlsafe(32)
rc = os.getenv('RCLONE','/usr/local/bin/rclone')
def env(key):
    return dict(os.environ,RCLONE_CONFIG='/dev/null',RCLONE_CONFIG_TG_TYPE='teldrive',
                RCLONE_CONFIG_TG_API_HOST=os.getenv('TDHOST','http://deepak-teldrive_web_1:8080'),
                RCLONE_CONFIG_TG_API_KEY=key)
def reachable(key):
    try:
        return sp.run([rc,'lsf','tg:','--max-depth','1','--retries','1','--low-level-retries','1'],
                      env=env(key),stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=25).returncode==0
    except (OSError,sp.TimeoutExpired): return False
class Setup(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def page(self,text,code=200):
        form='' if credentials.exists() else f"""<p>In Telegram Drive, open Settings → API keys and create a key for Umbrel. Enter it here on a trusted network. Never share it in chat.</p>
        <form method=post action=/><input type=hidden name="csrf" value="{csrf}">
        <label>TelDrive API key<input type=password name=key required autocomplete=off></label>
        <label>New SMB password · 16–64 printable characters, no spaces<input type=password name=password minlength=16 maxlength=64 required autocomplete=new-password></label>
        <p>Save this new password in your password manager. The share allows writes and deletions in Telegram Drive.</p><button>Check key and connect</button></form>"""
        data=f"""<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Telegram SMB</title><style>body{{background:#101b29;color:#f4f8ff;font:17px/1.55 system-ui;max-width:32rem;margin:8vh auto;padding:1.5rem}}input,button{{display:block;font:inherit;padding:.7rem;border:none;border-radius:.6rem;width:100%;box-sizing:border-box;margin:.4rem 0 1.5rem}}button{{background:#83dcff;color:#081726;font-weight:650}}aside{{background:#203346;padding:1rem;border-radius:.6rem;white-space:pre-line}}</style><h1>Telegram SMB</h1><aside>{html.escape(text)}</aside>{form}<a style='color:#83dcff' href='/'>Refresh status</a>""".encode()
        self.send_response(code);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'self'");self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def do_GET(self):
        self.page(status.read_text() if status.exists() else 'Waiting for setup')
    def do_POST(self):
        if self.path!='/' or credentials.exists(): return self.page('Already configured or invalid path.',409)
        if self.headers.get('Sec-Fetch-Site','same-origin') not in ('same-origin','none'):return self.page('Open this page directly.',403)
        n=int(self.headers.get('Content-Length','0'))
        if not 1<=n<=8192:return self.page('Invalid request.',400)
        data=parse_qs(self.rfile.read(n).decode());get=lambda k:data.get(k,[''])[0]
        if get('csrf')!=csrf:return self.page('Refresh and try again.',403)
        key=get('key').strip();pw=get('password')
        if not key or not 16<=len(pw)<=64 or any(not 33<=ord(c)<=126 for c in pw+key):return self.page('Check key and password format.',400)
        if not reachable(key):return self.page('Cannot list Telegram Drive. Check the key and that TelDrive is running.',422)
        tmp=state/'credentials.tmp';tmp.write_text(json.dumps([key,pw]));tmp.replace(credentials)
        self.page('Key verified. Refresh in a few seconds for the server address.')
if __name__=='__main__' and '--setup' in sys.argv:
    os.umask(0o077)
    HTTPServer((os.getenv('LISTEN','0.0.0.0'),int(os.getenv('PORT','8080'))),Setup).serve_forever()
def smbconfig(gateway,live):
    allowed='127.0.0.1 '+gateway if live else '127.0.0.1'
    path='/mnt/drive' if live else '/run/probe'
    return f"""[global]
server role = standalone server
netbios name = TGDRIVE
server min protocol = SMB2_10
server signing = mandatory
smb ports = 445
hosts allow = {allowed}
hosts deny = ALL
map to guest = Never
load printers = no
disable spoolss = yes
printing = bsd
printcap name = /dev/null
log file = /var/log/samba/log.smbd
[Telegram]
path = {path}
valid users = telegram
read only = no
guest ok = no
follow symlinks = no
store dos attributes = no
map archive = no
"""
def note(msg):
    status.write_text(msg);print(msg,flush=True)
def stop(p):
    if p and p.poll() is None:
        p.terminate()
        try:p.wait(timeout=25)
        except sp.TimeoutExpired:p.kill();p.wait()
def samba(gateway,pw,live):
    P('/etc/samba/smb.conf').write_text(smbconfig(gateway,live))
    sp.run(['testparm','-s'],check=True,stdout=sp.DEVNULL)
    sp.run(['smbpasswd','-a','-s','telegram'],input=(pw+'\n'+pw+'\n').encode(),check=True,stdout=sp.DEVNULL)
    p=sp.Popen(['smbd','-F','--no-process-group'],start_new_session=True)
    try:
        for i in range(30):
            time.sleep(.35)
            if p.poll()!=None:raise RuntimeError('smbd exited')
            if sp.run(['smbclient','//127.0.0.1/Telegram','-U','telegram','-c','pwd'],env=dict(os.environ,PASSWD=pw),capture_output=True,timeout=10).returncode==0:break
        else:raise RuntimeError('SMB login failed')
        if not live:
            a=P('/run/upload.txt');a.write_bytes(os.urandom(4096))
            sp.run(['smbclient','//127.0.0.1/Telegram','-U','telegram','-c','put /run/upload.txt check.txt; get check.txt /run/download.txt; del check.txt'],env=dict(os.environ,PASSWD=pw),check=True,timeout=15)
            if a.read_bytes()!=P('/run/download.txt').read_bytes():raise RuntimeError('SMB readback mismatch')
            note('Local SMB read/write test passed. Enter a TelDrive API key to connect.')
        return p
    except BaseException:stop(p);raise

def main():
    gateway=next(socket.inet_ntoa(bytes.fromhex(l.split()[2])[::-1]) for l in P('/proc/net/route').read_text().splitlines()[1:] if l.split()[1]=='00000000')
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.connect((gateway,445));address=s.getsockname()[0]
    P('/run/probe').mkdir(exist_ok=True);os.chown('/run/probe',1500,1500)
    P('/var/log/samba').mkdir(exist_ok=True,parents=True)
    web=mount=server=None
    def terminate(*args):raise SystemExit(0)
    signal.signal(signal.SIGTERM,terminate)
    try:
        note('Checking Samba and FUSE…')
        web=sp.Popen([sys.executable,__file__,'--setup'],user=1501,group=1501,extra_groups=[])
        P('/run/empty').mkdir(exist_ok=True)
        mount=sp.Popen([rc,'mount','/run/empty','/mnt/drive','--allow-other','--config','/dev/null'])
        for i in range(40):
            if mount.poll()!=None: raise RuntimeError('Local FUSE probe failed')
            if os.path.ismount('/mnt/drive'):break
            time.sleep(.25)
        else:raise RuntimeError('Local FUSE timeout')
        stop(mount)
        if os.path.ismount('/mnt/drive'):raise RuntimeError('Probe mount still active')
        print('Local FUSE mount and unmount passed',flush=True)
        stop(samba(gateway,secrets.token_hex(16),False))
        while not credentials.exists():
            if web.poll()!=None:raise RuntimeError('Setup server stopped')
            time.sleep(1)
        key,password=json.loads(credentials.read_text())
        while not reachable(key):
            note('Cannot reach Telegram Drive. Check that it is running and the API key is still active.');time.sleep(30)
        note('Connecting to Telegram Drive…')
        mount=sp.Popen([rc,'mount','tg:','/mnt/drive','--allow-other','--uid','1500','--gid','1500','--umask','077','--vfs-cache-mode','writes','--cache-dir','/state/cache','--vfs-cache-max-size','2G','--vfs-cache-min-free-space','1G','--vfs-write-back','2s','--dir-cache-time','30s','--log-level','ERROR'],env=env(key),stderr=sp.DEVNULL)
        for i in range(60):
            if mount.poll()!=None:raise RuntimeError('FUSE mount failed')
            if os.path.ismount('/mnt/drive'):break
            time.sleep(.5)
        else:raise RuntimeError('Mount timeout')
        server=samba(gateway,password,True)
        note(f'Connected. Files → Network devices → + → Manual\nServer: {address}\nUser: telegram\nPassword: the SMB password you chose\nShare: Telegram')
        while all(p.poll() is None for p in (mount,server,web)) and os.path.ismount('/mnt/drive'):time.sleep(2)
        raise RuntimeError('Bridge service disconnected')
    finally:
        stop(server);stop(mount);stop(web)
if __name__=='__main__':main()
