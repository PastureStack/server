"""Execute the real download owner with fake transport, never qualify packages here."""
from pathlib import Path
import hashlib,json,os,re,shutil,subprocess,sys,tempfile,unittest

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'server/scripts/download-ubuntu-security-updates.sh'
BODY=b'approved fixture package bytes\n'
SHA=hashlib.sha256(BODY).hexdigest()

FAKE=r'''
import sys,os,pathlib,shutil,hashlib,json,re
sys.stdout.reconfigure(newline='\n')
name=sys.argv[1];args=sys.argv[2:]
def path(value):
 if os.name=='nt' and re.match(r'^/[a-z]/',value):value=value[1]+':'+value[2:]
 return pathlib.Path(value)
if name=='sha256sum':
 if args==['-c','-']:
  for line in sys.stdin:
   expected,file=line.strip().split(None,1)
   if hashlib.sha256(path(file).read_bytes()).hexdigest()!=expected:sys.exit(1)
  sys.exit(0)
 for file in args:print(hashlib.sha256(path(file).read_bytes()).hexdigest()+'  '+file)
 sys.exit(0)
if name=='dpkg':print('amd64');sys.exit(0)
if name=='dpkg-deb':
 print({'Package':'fixture','Version':'2.0','Architecture':'amd64'}[args[-1]]);sys.exit(0)
required=['Acquire::https::Verify-Peer=true','Acquire::https::Verify-Host=true',
          'Acquire::AllowInsecureRepositories=false','APT::Get::AllowUnauthenticated=false','Acquire::ForceHash=sha256']
assert all(value in args for value in required)
mode=os.environ['FIXTURE_MODE']
if name=='apt-helper':
 with path(os.environ['FIXTURE_CALLS']).open('a') as f:f.write(json.dumps({'args':args,'mirror':True,'tool':'apt-helper'})+'\n')
 position=args.index('download-file');url,target,expected=args[position+1:]
 assert url in ['https://archive.ubuntu.com/ubuntu/pool/main/f/fixture/fixture_2.0_amd64.deb',
                'https://security.ubuntu.com/ubuntu/pool/main/f/fixture/fixture_2.0_amd64.deb']
 body=path(os.environ['FIXTURE_BODY'])
 assert expected=='SHA256:'+hashlib.sha256(body.read_bytes()).hexdigest()
 if mode=='download-pools-fail' or mode=='download-second-pool' and 'archive.ubuntu.com' in url:
  print('503 Service Unavailable');sys.exit(100)
 if mode=='download-helper-hash':print('503 Hash Sum mismatch');sys.exit(100)
 path(target).write_bytes(b'corrupt' if mode=='download-corrupt' else body.read_bytes());sys.exit(0)
config=path(next(a.split('=',1)[1] for a in args if a.startswith('Dir::Etc::sourcelist='))).read_text()
mirror='snapshot.ubuntu.com' not in config
with path(os.environ['FIXTURE_CALLS']).open('a') as f:f.write(json.dumps({'args':args,'mirror':mirror})+'\n')
if 'update' in args:
 if not mirror and mode!='normal' and not mode.startswith('download-'):
  print('NO_PUBKEY invalid signature' if mode=='signature' else '503 Service Unavailable');sys.exit(100)
 if mirror and mode=='mirror-fails':print('503 Service Unavailable');sys.exit(100)
 sys.exit(0)
body=path(os.environ['FIXTURE_BODY'])
if '--print-uris' in args:
 origin='https://security.ubuntu.com/ubuntu/' if mirror else 'https://snapshot.ubuntu.com/ubuntu/20261123T000000Z/'
 if mode=='origin':origin='https://untrusted.invalid/'
 digest='d'*64 if mode=='index-digest' else hashlib.sha256(body.read_bytes()).hexdigest()
 print("'"+origin+"pool/main/f/fixture/fixture_2.0_amd64.deb' fixture.deb "+str(body.stat().st_size)+' SHA256:'+digest)
else:
 if mode.startswith('download-'):
  message={'download-404':'404 Not Found','download-hash':'503 Hash Sum mismatch',
           'download-certificate':'503 Certificate verification failed',
           'download-signature':'503 BADSIG invalid signature',
           'download-version':'Version not found'}.get(mode,'503 Service Unavailable')
  (pathlib.Path.cwd()/'partial.deb').write_bytes(b'incomplete')
  print(message);sys.exit(100)
 shutil.copyfile(body,pathlib.Path.cwd()/'fixture.deb')
 if mode=='changed-bytes':(pathlib.Path.cwd()/'fixture.deb').write_bytes(b'changed')
'''

def shell_path(path):
    value=Path(path).resolve().as_posix()
    return '/'+value[0].lower()+value[2:] if os.name=='nt' else value

class SignedMirrorRecovery(unittest.TestCase):
    def run_owner(self,mode='transport',record='valid',approved=True):
        shell=shutil.which('sh' if os.name=='nt' else 'bash')
        self.assertIsNotNone(shell,'Native shell required; never invoke WSL')
        with tempfile.TemporaryDirectory(prefix='security-mirror-owner-') as folder:
            root=Path(folder);bin=root/'bin';bin.mkdir()
            (root/'body').write_bytes(BODY);(root/'ca').write_text('fixture CA')
            (root/'os-release').write_text('ID=ubuntu\nVERSION_ID=26.04\n',newline='\n')
            source=SOURCE.read_text(encoding='utf-8');self.assertEqual(1,source.count('. /etc/os-release'))
            self.assertEqual(1,source.count('/usr/lib/apt/apt-helper'))
            source=source.replace('/usr/lib/apt/apt-helper','"$FIXTURE_APT_HELPER"')
            (root/'actual-owner.sh').write_text(source.replace('. /etc/os-release','. "'+shell_path(root/'os-release')+'"'),encoding='utf-8',newline='\n')
            (root/'shim.py').write_text(FAKE,encoding='utf-8',newline='\n')
            commands=['apt-get','apt-helper','dpkg','dpkg-deb']
            # The bundled Windows POSIX shell has no sha256sum executable.
            # Compute actual bytes with hashlib, never return a fixture digest.
            if os.name=='nt' and not shutil.which('sha256sum'):commands.append('sha256sum')
            for command in commands:
                file=bin/command;file.write_text('#!/bin/sh\nexec "$FIXTURE_PYTHON" "$FIXTURE_SHIM" '+command+' "$@"\n',newline='\n');file.chmod(0o755)
            (root/'versions.lock').write_text('fixture=2.0\n',newline='\n')
            row='fixture\t2.0\tamd64\t'+str(len(BODY))+'\t'+SHA+'\n'
            if record=='missing':row='other'+row[len('fixture'):]
            if record=='size':row=row.replace(str(len(BODY)),str(len(BODY)+1),1)
            if record=='arch':row=row.replace('amd64','all')
            if record=='digest':row=row.replace(SHA,'e'*64)
            if record=='duplicate':row+=row
            header='# snapshot=20261123T000000Z\n'
            if record=='snapshot':header='# snapshot=20261203T200000Z\n'
            (root/'approved.tsv').write_text(header+row,newline='\n')
            env={k:v for k,v in os.environ.items() if k.casefold()!='path'}
            env.update(PATH=shell_path(bin)+':'+shell_path(Path(shell).parent)+':/usr/bin:/bin',TMPDIR=shell_path(root),
                       FIXTURE_PYTHON=sys.executable,FIXTURE_SHIM=str(root/'shim.py'),FIXTURE_BODY=str(root/'body'),
                       FIXTURE_CALLS=str(root/'calls.jsonl'),FIXTURE_MODE=mode,
                       FIXTURE_APT_HELPER=shell_path(bin/'apt-helper'),
                       PASTURESTACK_APPROVED_SECURITY_RECORDS=shell_path(root/'approved.tsv') if approved else '')
            result=subprocess.run([shell,shell_path(root/'actual-owner.sh'),shell_path(root/'versions.lock'),
                                   shell_path(root/'ca'),shell_path(root/'out')],env=env,capture_output=True,timeout=20)
            calls=[json.loads(l) for l in (root/'calls.jsonl').read_text().splitlines()] if (root/'calls.jsonl').exists() else []
            return result.returncode,calls,result.stderr.decode(errors='replace')

    def test_snapshot_and_approved_official_recovery_execute_the_same_owner(self):
        for mode,approved in (('normal',False),('normal',True),('transport',True)):
            code,calls,error=self.run_owner(mode,approved=approved)
            self.assertEqual(0,code,error)
            self.assertEqual(mode=='transport',any(c['mirror'] for c in calls))

    def test_transport_without_approved_records_and_signature_errors_cannot_recover(self):
        for mode,approved in (('transport',False),('signature',True),('mirror-fails',True)):
            code,calls,error=self.run_owner(mode,approved=approved)
            self.assertNotEqual(0,code)
            self.assertFalse(any('download' in c['args'] for c in calls))
            if mode=='signature':self.assertFalse(any(c['mirror'] for c in calls))

    def test_unreviewed_duplicate_or_changed_record_fails_before_download(self):
        for record in ('missing','duplicate','size','digest','snapshot'):
            code,calls,error=self.run_owner(record=record)
            self.assertNotEqual(0,code,record)
            self.assertFalse(any('download' in c['args'] and '--print-uris' not in c['args'] for c in calls),record)

    def test_untrusted_origin_changed_index_architecture_and_bytes_are_rejected(self):
        for mode,record in (('origin','valid'),('index-digest','valid'),('changed-bytes','valid'),('transport','arch')):
            code,calls,error=self.run_owner(mode,record)
            self.assertNotEqual(0,code,(mode,record))
            if mode=='changed-bytes' or record=='arch':
                self.assertTrue(any('download' in c['args'] and '--print-uris' not in c['args'] for c in calls))

    def test_current_approved_records_exactly_match_the_version_lock(self):
        lock=ROOT/'server/security/ubuntu-security-packages.lock'
        versions=dict(l.split('=',1) for l in lock.read_text().splitlines() if l and not l.startswith('#'))
        path=ROOT/'server/security/ubuntu-security-approved-records.tsv';rows=[l.split('\t') for l in path.read_text().splitlines() if l and not l.startswith('#')]
        self.assertEqual(28,len(rows));self.assertEqual(len(rows),len({r[0] for r in rows}))
        self.assertEqual(versions,{r[0]:r[1] for r in rows})
        for row in rows:
            self.assertEqual(5,len(row));self.assertIn(row[2],('amd64','all'))
            self.assertGreater(int(row[3]),0);self.assertRegex(row[4],r'^[a-f0-9]{64}$')
        recipe=(ROOT/'server/Dockerfile.web-compose-release').read_text(encoding='utf-8')
        self.assertIn('COPY security/ubuntu-security-approved-records.tsv /build/ubuntu-security-approved-records.tsv',recipe)
        self.assertIn('PASTURESTACK_APPROVED_SECURITY_RECORDS=/build/ubuntu-security-approved-records.tsv',recipe)

    def test_signed_index_success_payload_transport_failure_recovers_exact_bytes(self):
        for mode in ('download-transport','download-404','download-second-pool'):
            code,calls,error=self.run_owner(mode)
            self.assertEqual(0,code,error)
            helpers=[c for c in calls if c.get('tool')=='apt-helper']
            self.assertEqual(2 if mode=='download-second-pool' else 1,len(helpers))
            self.assertFalse(any(c['mirror'] for c in calls if c.get('tool')!='apt-helper'))

    def test_payload_signature_tls_hash_or_version_errors_never_use_another_origin(self):
        for mode in ('download-signature','download-certificate','download-hash','download-version'):
            code,calls,error=self.run_owner(mode)
            self.assertNotEqual(0,code,(mode,error))
            self.assertFalse(any(c.get('tool')=='apt-helper' for c in calls))
        code,calls,error=self.run_owner('download-transport',approved=False)
        self.assertNotEqual(0,code);self.assertFalse(any(c.get('tool')=='apt-helper' for c in calls))

    def test_payload_changed_bytes_and_exhausted_official_pools_fail_closed(self):
        for mode,count in (('download-corrupt',1),('download-helper-hash',1),('download-pools-fail',2)):
            code,calls,error=self.run_owner(mode)
            self.assertNotEqual(0,code,(mode,error))
            self.assertEqual(count,len([c for c in calls if c.get('tool')=='apt-helper']))

if __name__=='__main__':unittest.main(verbosity=2)
