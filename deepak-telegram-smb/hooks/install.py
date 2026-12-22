import hashlib, pathlib, platform, shutil, urllib.request, zipfile
arch, digest = {
    'x86_64': ('amd64','37aae7e377518a2a68e2ccdd67a5d59342b06724e37abb5b4556097a403f28f6'),
    'aarch64': ('arm64','ea3252c341606e0e815e416546918c12d682a9e8d0f66a58b371c943c26320e0')
}[platform.machine()]
name = 'rclone-v1.76.1-linux-' + arch
archive = pathlib.Path('/state/cache') / (name+'.zip')
def valid():
    return archive.exists() and hashlib.sha256(archive.read_bytes()).hexdigest() == digest
if not valid():
    with urllib.request.urlopen('https://github.com/tgdrive/rclone/releases/download/v1.76.1/'+archive.name,timeout=60) as response, archive.open('wb') as output:
        shutil.copyfileobj(response,output)
if not valid():
    raise SystemExit('Rclone checksum mismatch')
exe = pathlib.Path('/usr/local/bin/rclone')
with zipfile.ZipFile(archive) as z, z.open(name+'/rclone') as src, exe.open('wb') as out:
    shutil.copyfileobj(src,out)
exe.chmod(0o755)
