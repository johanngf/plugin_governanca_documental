"""Focal regressions of the literal auxiliary validation snippet; host discovery is not simulated."""
import hashlib, json, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from test_cover_gate_evidence import make_docx
ROOT=Path(__file__).resolve().parents[1]
M=json.loads((ROOT/'manifest.json').read_text())
D=(ROOT/'docs/EXECUCAO_PORTATIL.md').read_text()+'\n'+(ROOT/'docs/RECUPERACAO_TEXTUAL.md').read_text()
B=M['runtime_bootstrap']; OFFICIAL=ROOT/B['path']
def snippet(tag):
    return re.search(r'<!-- '+tag+r'_BEGIN -->\n```python\n(.*?)\n```\n<!-- '+tag+r'_END -->',D,re.S).group(1)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
class TestAuxiliaryRoute(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name)
        self.aux=self.p/M['runtime_auxiliary']['filename'];self.check=self.p/'check_auxiliary.py';self.check.write_text(snippet('AUXILIARY'))
    def call(self,script,*args):
        return subprocess.run([sys.executable,str(script),*map(str,args)],capture_output=True,text=True,cwd=self.p)
    def validate(self,core=None,target='private'):
        return self.call(self.check,self.aux,B['sha256'],json.dumps(B['core_files_sha256'] if core is None else core),self.p/target)
    def test_missing(self):
        r=self.validate();self.assertEqual(r.returncode,3);self.assertEqual(json.loads(r.stdout)['reason'],'candidate_missing');self.assertFalse((self.p/'private').exists())
    def test_corrupt_never_executes(self):
        self.aux.write_text("from pathlib import Path\nPath('unexpected').touch()\n");r=self.validate();self.assertEqual(r.returncode,3);self.assertEqual(json.loads(r.stdout)['reason'],'bootstrap_hash_mismatch');self.assertFalse((self.p/'unexpected').exists());self.assertFalse((self.p/'private').exists())
    def test_stale_never_executes(self):
        self.aux.write_bytes(OFFICIAL.read_bytes()+b'\n# stale revision\n');r=self.validate();self.assertEqual(r.returncode,3);self.assertFalse((self.p/'private').exists())
    def test_wrong_core(self):
        shutil.copyfile(OFFICIAL,self.aux);r=self.validate(core={});self.assertEqual(r.returncode,3);self.assertEqual(json.loads(r.stdout)['reason'],'payload_mismatch')
    def test_no_overwrite(self):
        shutil.copyfile(OFFICIAL,self.aux);target=self.p/'private';target.mkdir();keep=target/'portable_gate.py';keep.write_text('keep');r=self.validate();self.assertEqual(r.returncode,3);self.assertEqual(keep.read_text(),'keep')
    def test_valid_candidate_and_new_gate(self):
        shutil.copyfile(OFFICIAL,self.aux);r=self.validate();self.assertEqual(r.returncode,0,r.stderr+r.stdout);j=json.loads(r.stdout);self.assertEqual(j['status'],'verified');boot=Path(j['bootstrap']);self.assertEqual(sha(boot),B['sha256']);self.assertEqual(sha(self.aux),B['sha256'])
        doc=self.p/'test.docx';make_docx(doc,[('Finalidade','Minuta'),('Versão','0.1'),('Responsável pelo documento','Não informado'),('Autoria','Não atribuída')]);before=sha(doc)
        for n in (1,2):
            out=self.p/f'gate{n}';r=self.call(boot,doc,'--output-dir',out,'--profile','none');self.assertEqual(r.returncode,0,r.stderr+r.stdout);e=json.loads((out/'execution.json').read_text());self.assertEqual(e['structural_gate'],'passed_partial_scope');self.assertEqual(e['institutional_release'],'not_authorized');self.assertTrue((out/'verification.json').is_file());self.assertEqual(sha(doc),before)
    def test_rejected_or_missing_then_segmented_fallback(self):
        for present in (False,True):
            if present:self.aux.write_text('invalid')
            self.assertEqual(self.validate().returncode,3)
        fallback=self.p/'fallback';fallback.mkdir()
        for f in (ROOT/'references/runtime').iterdir():shutil.copyfile(f,fallback/f.name)
        script=fallback/'assemble.py';script.write_text(snippet('SEGMENT_ASSEMBLY'))
        r=subprocess.run([sys.executable,str(script),M['runtime_segments']['index_sha256'],B['sha256']],cwd=fallback,capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr+r.stdout);self.assertEqual(sha(fallback/'portable_gate.py'),B['sha256'])
        r=self.call(fallback/'portable_gate.py','--verify-payload');self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)['script_sha256'],B['core_files_sha256'])
if __name__=='__main__':unittest.main()
