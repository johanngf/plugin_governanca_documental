"""Teste do procedimento literal de recomposição publicado na documentação."""
import base64
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from test_cover_gate_evidence import make_docx

ROOT = Path(__file__).resolve().parents[1]
SEG = ROOT / 'references/runtime'
MANIFEST = json.loads((ROOT / 'manifest.json').read_text())
EXPECTED = MANIFEST['runtime_segments']['index_sha256']
BOOT = MANIFEST['runtime_bootstrap']['sha256']
CODE = re.search(r'<!-- SEGMENT_ASSEMBLY_BEGIN -->\n```python\n(.*?)\n```\n<!-- SEGMENT_ASSEMBLY_END -->', (ROOT / 'docs/RECUPERACAO_TEXTUAL.md').read_text(), re.S).group(1)

def sha(b):
    return hashlib.sha256(b).hexdigest()

class TestSegmentedGate(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.folder = Path(t.name)
        for p in SEG.iterdir():
            shutil.copyfile(p, self.folder / p.name)
        (self.folder / 'assemble.py').write_text(CODE, encoding='utf-8')
    def run_assembly(self, idx=EXPECTED, boot=BOOT):
        return subprocess.run([sys.executable, 'assemble.py', idx, boot], cwd=self.folder, capture_output=True, text=True)
    def failure(self):
        r = self.run_assembly()
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertFalse((self.folder / 'portable_gate.py').exists())
        self.assertFalse((self.folder / 'fragment_recovery.json').exists())
    def test_recomposition_exact_and_payload(self):
        r = self.run_assembly()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.folder / 'portable_gate.py').read_bytes(), (ROOT / 'scripts/portable_gate.py').read_bytes())
        j = json.loads((self.folder / 'fragment_recovery.json').read_text())
        self.assertEqual(len(j['fragments']), MANIFEST['runtime_segments']['count'])
        self.assertFalse(j['host_attestation'])
        r = subprocess.run([sys.executable, 'portable_gate.py', '--verify-payload'], cwd=self.folder, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)['script_sha256'], MANIFEST['runtime_bootstrap']['core_files_sha256'])
    def test_missing(self):
        (self.folder / 'fragment_03.md').unlink()
        self.failure()
    def test_extra(self):
        (self.folder / 'fragment_99.md').write_text('AAAA')
        self.failure()
    def test_corrupt_valid_base64(self):
        p = self.folder / 'fragment_03.md'
        b = bytearray(base64.b64decode(p.read_bytes())); b[0] ^= 1
        p.write_bytes(base64.b64encode(b)); self.failure()
    def test_truncated(self):
        p = self.folder / 'fragment_04.md'
        p.write_bytes(p.read_bytes()[:-4]); self.failure()
    def test_invalid_base64(self):
        p = self.folder / 'fragment_04.md'
        p.write_bytes(b'!'+p.read_bytes()[1:]); self.failure()
    def test_swapped(self):
        a, b = [self.folder / f'fragment_{i:02d}.md' for i in (1,2)]
        x, y = a.read_bytes(), b.read_bytes(); a.write_bytes(y); b.write_bytes(x)
        self.failure()
    def test_index_changed(self):
        p = self.folder / 'fragments.json'
        p.write_bytes(p.read_bytes()+b' '); self.failure()
    def test_wrong_bootstrap_hash(self):
        r = self.run_assembly(boot='0'*64)
        self.assertNotEqual(r.returncode,0)
        self.assertFalse((self.folder/'portable_gate.py').exists())
    def test_retry_only_failed_fragment(self):
        p = self.folder / 'fragment_05.md'; original = p.read_bytes(); p.write_bytes(b'AAAA')
        self.failure()
        kept = {f.name: sha(f.read_bytes()) for f in self.folder.glob('fragment_*.md') if f!=p}
        p.write_bytes(original)
        self.assertEqual(self.run_assembly().returncode,0)
        self.assertEqual(kept,{f.name: sha(f.read_bytes()) for f in self.folder.glob('fragment_*.md') if f!=p})
    def test_existing_bootstrap_not_overwritten(self):
        p = self.folder/'portable_gate.py'; p.write_bytes(b'keep')
        self.assertNotEqual(self.run_assembly().returncode,0)
        self.assertEqual(p.read_bytes(),b'keep')
    def test_packaged_fragments_match_generator(self):
        r=subprocess.run([sys.executable,str(ROOT/'scripts/rebuild_segmented_gate.py'),'--check'],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
    def test_isolated_gate_positive_and_negative(self):
        self.assertEqual(self.run_assembly().returncode,0)
        for name,roles,status in [('good',[('Responsável pelo documento','Não informado'),('Autoria','Não atribuída')],'passed_partial_scope'),('bad',[],'blocked')]:
            doc=self.folder/(name+'.docx');out=self.folder/name
            make_docx(doc,[('Finalidade','Minuta'),('Versão','0.1')]+roles)
            before=sha(doc.read_bytes())
            r=subprocess.run([sys.executable,'portable_gate.py',str(doc),'--output-dir',str(out),'--profile','none'],cwd=self.folder,capture_output=True,text=True)
            self.assertEqual(r.returncode,0 if name=='good' else 1,r.stderr+r.stdout)
            j=json.loads((out/'execution.json').read_text())
            self.assertEqual(j['structural_gate'],status)
            self.assertEqual(j['institutional_release'],'not_authorized')
            self.assertEqual(sha(doc.read_bytes()),before)
            self.assertTrue((out/'audit.json').is_file())
            self.assertTrue((out/'bootstrap.json').is_file())

if __name__=='__main__': unittest.main()
