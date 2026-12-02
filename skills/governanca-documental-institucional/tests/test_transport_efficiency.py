"""Exercita literalmente os novos trechos operacionais e a recomposição comprimida."""
import hashlib,json,re,subprocess,sys,tempfile,unittest,shutil,zlib,base64
from pathlib import Path
from test_cover_gate_evidence import make_docx
ROOT=Path(__file__).resolve().parents[1]
M=json.loads((ROOT/'manifest.json').read_text())
DOC=(ROOT/'docs/EXECUCAO_PORTATIL.md').read_text()+'\n'+(ROOT/'docs/RECUPERACAO_TEXTUAL.md').read_text()
BOOT=M['runtime_bootstrap']['sha256'];CORE=M['runtime_bootstrap']['core_files_sha256']
def snippet(tag):return re.search(r'<!-- '+tag+r'_BEGIN -->\n```python\n(.*?)\n```\n<!-- '+tag+r'_END -->',DOC,re.S).group(1)
class TestTransportEfficiency(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name)
  for tag,name in [('REUSE','reuse.py'),('TIMING','timing.py'),('SEGMENT_ASSEMBLY','assemble.py')]: (self.p/name).write_text(snippet(tag))
  self.boot=self.p/'portable_gate.py'
 def runpy(self,script,*args):return subprocess.run([sys.executable,script,*map(str,args)],cwd=self.p,capture_output=True,text=True)
 def reuse(self):return self.runpy('reuse.py',self.boot,BOOT,json.dumps(CORE))
 def test_compact_transport(self):
  s=ROOT/'references/runtime'; i=json.loads((s/'fragments.json').read_text()); packed=b''.join(base64.b64decode((s/p['file']).read_bytes()) for p in i['parts']); self.assertEqual(zlib.decompress(packed),(ROOT/'scripts/portable_gate.py').read_bytes()); self.assertEqual(len(i['parts']),M['runtime_segments']['count']); self.assertEqual(sum((s/p['file']).stat().st_size for p in i['parts']),M['runtime_segments']['encoded_chars']); self.assertTrue(all(p['size'] <= 3072 for p in i['parts']))
 def test_reuse_missing(self): self.assertNotEqual(self.reuse().returncode,0)
 def test_reuse_corrupt_never_executes(self):
  self.boot.write_text("from pathlib import Path\nPath('unexpected').touch()\n");self.assertNotEqual(self.reuse().returncode,0);self.assertFalse((self.p/'unexpected').exists())
 def test_reuse_wrong_core_hash(self):
  shutil.copyfile(ROOT/'scripts/portable_gate.py',self.boot);self.assertNotEqual(self.runpy('reuse.py',self.boot,BOOT,'{}').returncode,0)
 def test_two_gates_reuse(self):
  for f in (ROOT/'references/runtime').iterdir(): shutil.copyfile(f,self.p/f.name)
  r=self.runpy('assemble.py',M['runtime_segments']['index_sha256'],BOOT);self.assertEqual(r.returncode,0,r.stderr)
  for f in self.p.glob('fragment_*.md'):f.unlink()
  for n in [1,2]:
   self.assertEqual(self.reuse().returncode,0); doc=self.p/f'{n}.docx';make_docx(doc,[('Finalidade','Minuta'),('Versão','0.1'),('Responsável pelo documento','Não informado'),('Autoria','Não atribuída')]);sha=hashlib.sha256(doc.read_bytes()).hexdigest();r=self.runpy('portable_gate.py',doc,'--output-dir',self.p/f'out{n}','--profile','none');self.assertEqual(r.returncode,0,r.stderr+r.stdout);self.assertEqual(hashlib.sha256(doc.read_bytes()).hexdigest(),sha);self.assertEqual(json.loads((self.p/f'out{n}/execution.json').read_text())['structural_gate'],'passed_partial_scope')
 def test_timing_real_events(self):
  p=self.p/'timing.json'
  for phase,state,n in [('diagnose','start',1),('diagnose','end',1),('integral','skipped',0),('reuse','start',1),('reuse','end',1),('gate','start',1),('gate','end',1),('complete','end',0)]:self.assertEqual(self.runpy('timing.py',p,phase,state,n,'test').returncode,0)
  j=json.loads(p.read_text());self.assertFalse(j['host_attestation']); times=[e['monotonic_ns'] for e in j['events']];self.assertEqual(times,sorted(times));self.assertEqual(len(times),8)
 def test_invalid_timing_state(self): self.assertNotEqual(self.runpy('timing.py',self.p/'x.json','gate','invented',0,'test').returncode,0)
if __name__=='__main__':unittest.main()
