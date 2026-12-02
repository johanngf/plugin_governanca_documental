"""0.4.3 — regressão de contrato, consolidação e entrega sem promoção de gate."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from test_cover_gate_evidence import make_docx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import run_gate as runner
import verify_gate_evidence as verifier


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


class EvidenceConsolidation(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.doc = self.root/'sample.docx'
        self.good = [('Finalidade','Minuta'),('Versão','0.1'),('Responsável pelo documento','Não informado'),('Autoria','Não atribuída')]
        make_docx(self.doc,self.good)
        self.out = self.root/'evidence'

    def call(self, script='run_gate.py', *args):
        return subprocess.run([sys.executable,str(ROOT/'scripts'/script),str(self.doc),'--output-dir',str(self.out),'--profile','none',*args],capture_output=True,text=True)

    def read(self, name):
        return json.loads((self.out/name).read_text())

    def check_package(self):
        receipt=json.loads(self.out.with_suffix('.delivery.json').read_text())
        archive=self.out.with_suffix('.zip')
        self.assertEqual(receipt['archive_sha256'],sha(archive))
        with zipfile.ZipFile(archive) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(len(z.namelist()),receipt['file_count'])
            lines=z.read('evidence_sha256.txt').decode().splitlines()
            inventory=dict((name,digest) for digest,name in (line.split('  ',1) for line in lines))
            self.assertEqual(set(inventory),set(z.namelist())-{'evidence_sha256.txt'})
            for name,digest in inventory.items():
                self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(),digest)
        self.assertEqual(sha(self.out/'evidence_sha256.txt'),receipt['inventory_sha256'])

    def test_valid_direct_and_schema(self):
        before=sha(self.doc)
        p=self.call();self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        v=self.read('verification.json');s=self.read('summary.json');e=self.read('execution.json')
        self.assertEqual(v['schema'],'gd-gate-verification-2.0')
        self.assertEqual(v['report_sha256'],sha(self.out/'audit.json'))
        self.assertEqual(v['reported_artifact_sha256'],before)
        self.assertEqual(e['verification_sha256'],sha(self.out/'verification.json'))
        self.assertEqual(s['structural_gate'],'passed_partial_scope');self.assertEqual(s['consistency_errors'],[])
        self.assertTrue(s['recheck_performed']);self.assertTrue(s['artifact_unchanged']);self.assertEqual(sha(self.doc),before)
        self.assertEqual(s['institutional_release'],'not_authorized');self.check_package()

    def test_valid_portable_and_context(self):
        ctx=self.root/'context.json';ctx.write_text(json.dumps({'fragments_recovered':0,'textual_transfers':0,'reused':False}))
        timing=self.root/'timing.json';timing.write_text(json.dumps({'events':[]}))
        p=self.call('portable_gate.py','--route','project_auxiliary','--context-record',str(ctx),'--transport-timing',str(timing))
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        s=self.read('summary.json');self.assertEqual(s['route'],'project_auxiliary');self.assertEqual(s['transport_metadata']['fragments_recovered'],0)
        self.assertEqual(s['bootstrap_sha256'],sha(ROOT/'scripts/portable_gate.py'))
        self.assertEqual(s['consistency_errors'],[]);self.assertEqual((self.out/'context_record.json').read_bytes(),ctx.read_bytes());self.check_package()

    def simulate_verifier(self, payload, returncode=0):
        real=subprocess.run
        def fake(cmd,**kwargs):
            if Path(cmd[1]).name=='verify_gate_evidence.py':
                text=payload(cmd) if callable(payload) else payload
                return subprocess.CompletedProcess(cmd,returncode,text,'')
            return real(cmd,**kwargs)
        with patch.object(runner.subprocess,'run',side_effect=fake):
            result=runner.run(self.doc,self.out,'none')
        runner.finalize(self.doc,self.out,'native_direct')
        self.check_package()
        return result

    def test_empty_zero_return_fails_closed(self):
        self.assertEqual(self.simulate_verifier('')['structural_gate'],'not_verifiable')
        self.assertFalse((self.out/'verification.json').exists());self.assertFalse(self.read('summary.json')['recheck_performed'])

    def test_invalid_json_zero_return_fails_closed(self):
        self.assertEqual(self.simulate_verifier('not JSON')['structural_gate'],'not_verifiable')
        self.assertEqual((self.out/'verify.stdout.txt').read_text(),'not JSON')

    def test_nonobject_json_zero_return_fails_closed(self):
        self.assertEqual(self.simulate_verifier('[]')['structural_gate'],'not_verifiable')

    def test_false_ok_zero_return_blocks(self):
        self.assertEqual(self.simulate_verifier('{"ok": false}')['structural_gate'],'blocked')

    def test_incomplete_positive_fails_closed(self):
        self.assertEqual(self.simulate_verifier('{"ok": true}')['structural_gate'],'not_verifiable')

    def test_hash_mismatch_fails_closed(self):
        def payload(cmd):
            v=verifier.inspect(self.doc,self.out/'audit.json',True,'none');v['report_sha256']='0'*64
            return json.dumps(v)
        self.assertEqual(self.simulate_verifier(payload)['structural_gate'],'not_verifiable')
        self.assertIn('verification_report_sha256_mismatch',self.read('summary.json')['consistency_errors'])

    def test_missing_recheck_fails_closed(self):
        def payload(cmd):
            v=verifier.inspect(self.doc,self.out/'audit.json',True,'none');v['recheck_performed']=False
            return json.dumps(v)
        self.assertEqual(self.simulate_verifier(payload)['structural_gate'],'not_verifiable')

    def test_changed_report_after_gate_downgrades_summary(self):
        e=runner.run(self.doc,self.out,'none');self.assertEqual(e['structural_gate'],'passed_partial_scope')
        p=self.out/'audit.json';p.write_bytes(p.read_bytes()+b'\n')
        result=runner.finalize(self.doc,self.out,'native_direct');self.assertEqual(result['structural_gate'],'not_verifiable')
        self.assertIn('audit_file_hash_mismatch',result['consistency_errors'])

    def test_changed_verification_after_gate_downgrades_summary(self):
        runner.run(self.doc,self.out,'none');p=self.out/'verification.json';p.write_bytes(p.read_bytes()+b'\n')
        self.assertEqual(runner.finalize(self.doc,self.out,'native_direct')['structural_gate'],'not_verifiable')

    def test_missing_verification_after_gate_downgrades_summary(self):
        runner.run(self.doc,self.out,'none');(self.out/'verification.json').unlink()
        self.assertEqual(runner.finalize(self.doc,self.out,'native_direct')['structural_gate'],'not_verifiable')

    def test_real_structural_failure_exports_evidence(self):
        make_docx(self.doc,[('Finalidade','Minuta'),('Versão','0.1')])
        p=self.call();self.assertEqual(p.returncode,1,p.stdout+p.stderr);s=self.read('summary.json')
        self.assertEqual(s['structural_gate'],'blocked');self.assertGreater(s['counts']['error'],0);self.assertFalse(s['recheck_performed']);self.check_package()

    def test_cover_exception_remains_pending_and_exports(self):
        p=self.call('portable_gate.py','--no-standard-cover','--cover-exception-reason','Teste de template distinto')
        self.assertEqual(p.returncode,1,p.stdout+p.stderr);self.assertEqual(self.read('summary.json')['structural_gate'],'pending_cover_exception_review');self.check_package()

    def test_missing_input_does_not_invent_evidence(self):
        self.doc.unlink();p=self.call();self.assertEqual(p.returncode,1,p.stdout+p.stderr)
        s=self.read('summary.json');self.assertEqual(s['structural_gate'],'not_verifiable');self.assertIsNone(s['counts']);self.assertIsNone(s['artifact_unchanged']);self.check_package()

    def test_historical_audit_still_reauditable(self):
        # O formato do audit.json é preservado, inclusive perfis históricos.
        subprocess.run([sys.executable,str(ROOT/'scripts/audit_docx.py'),str(self.doc),'--profile','none','--check-cover-identification','--report',str(self.root/'historical.json'),'--json'],capture_output=True,check=True)
        result=verifier.inspect(self.doc,self.root/'historical.json',True,'none');self.assertTrue(result['ok']);self.assertEqual(result['report_sha256'],sha(self.root/'historical.json'))

    def test_no_overwrite(self):
        self.assertEqual(self.call().returncode,0);before=sha(self.out.with_suffix('.zip'));self.assertNotEqual(self.call().returncode,0);self.assertEqual(sha(self.out.with_suffix('.zip')),before)

if __name__=='__main__': unittest.main()
