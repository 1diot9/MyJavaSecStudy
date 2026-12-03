import argparse, hashlib, json, os, re, shutil, sys, tarfile, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description='Download and verify official Tomcat release artifacts')
parser.add_argument('cve')
parser.add_argument('mode', choices=['vulnerable','fixed'])
parser.add_argument('--proxy', default='', help='Host HTTP proxy, e.g. http://127.0.0.1:10808')
args = parser.parse_args()
case_path = ROOT / 'cases' / args.cve.upper() / 'case.json'
if not case_path.is_file():
    sys.exit('Unknown CVE')
version = json.loads(case_path.read_text(encoding='utf-8'))[args.mode]
major = version.split('.')[0]
base = f'https://archive.apache.org/dist/tomcat/tomcat-{major}/v{version}'
opener = urllib.request.build_opener(urllib.request.ProxyHandler({'http':args.proxy,'https':args.proxy}) if args.proxy else urllib.request.ProxyHandler({}))
def get(url):
    with opener.open(url, timeout=60) as response:
        return response.read()
def ensure(kind):
    suffix = '-src' if kind == 'src' else ''
    filename = f'apache-tomcat-{version}{suffix}.tar.gz'
    path = ROOT / 'artifacts' / filename
    path.parent.mkdir(exist_ok=True)
    url = f'{base}/{kind}/{filename}'
    match = re.match(rb'([0-9a-fA-F]{128})\b', get(url+'.sha512'))
    if not match:
        raise ValueError('Invalid SHA-512 file: '+url)
    expected = match.group(1).decode().lower()
    def valid(p):
        if not p.exists(): return False
        h=hashlib.sha512()
        with p.open('rb') as stream:
            for block in iter(lambda: stream.read(1024*1024),b''): h.update(block)
        return h.hexdigest() == expected
    if not valid(path):
        tmp=path.with_suffix(path.suffix+'.part')
        try:
            print('Downloading',url,flush=True)
            with opener.open(url, timeout=60) as source, tmp.open('wb') as dest:
                shutil.copyfileobj(source,dest,1024*1024)
            if not valid(tmp): raise ValueError('SHA-512 mismatch: '+filename)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
    print('SHA-512 OK:', filename,flush=True)
    return path, expected
binary,_=ensure('bin')
source,digest=ensure('src')
target=ROOT/'sources'/f'apache-tomcat-{version}-src'
marker=target/'.lab-sha512'
if not marker.exists() or marker.read_text().strip()!=digest:
    if target.exists():
        raise SystemExit(f'{target} already exists but has no matching marker; inspect it manually')
    with tarfile.open(source,'r:gz') as archive:
        members=archive.getmembers()
        prefix=f'apache-tomcat-{version}-src/'
        if any(not m.name.startswith(prefix) and m.name != prefix[:-1] for m in members):
            raise ValueError('Unexpected source archive layout')
        archive.extractall(ROOT/'sources',filter='data')
    marker.write_text(digest+'\n')
print('Source:',target)
