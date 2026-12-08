"""Perfis técnicos independentes da revisão documental; compatibilidade sem promoção de cobertura."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import audit_docx as aud
import run_gate as runner
from verify_gate_evidence import inspect


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


class ProfileIdentity(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.manifest = json.loads((ROOT/'manifest.json').read_text())
        self.std = next(x for x in self.manifest['sources'] if x['role']=='padronizacao')
        self.doc = ROOT/self.std['canonical']['path']
        self.report = self.folder/'audit.json'
        self.context = {'manifest_sha256':sha(ROOT/'manifest.json'),
                        'sources':[{'role':x['role'],'version':x['version'],'path':x['canonical']['path'],'sha256':x['canonical']['sha256']} for x in self.manifest['sources']],
                        'audit_profile_mapping':copy.deepcopy(self.manifest['audit_profile_mapping'])}

    def report_for(self, profile):
        result = aud.audit(self.doc, profile, check_cover_identification=True)
        result.update(artifact_sha256=sha(self.doc), auditor_version='1.5.1', gate_limits=['escopo parcial'])
        self.report.write_text(json.dumps(result))
        return result

    def test_all_aliases_equivalent(self):
        self.assertEqual(set(aud.PROFILE_ALIASES.values()),set(aud.TECHNICAL_PROFILES[1:]))
        for alias, profile in aud.PROFILE_ALIASES.items():
            with self.subTest(alias=alias):
                old=aud.audit(self.doc,alias); new=aud.audit(self.doc,profile)
                self.assertEqual(old.pop('profile'),alias)
                self.assertEqual(new.pop('profile'),profile)
                self.assertEqual(old,new)

    def test_api_rejects_unknown_profile(self):
        for profile in (None,'current','institutional-v3.9','institutional-r999',[]):
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                aud.audit(self.doc,profile)
        with self.assertRaises(ValueError): runner.run(self.doc,self.folder/'no-output','current')
        self.assertFalse((self.folder/'no-output').exists())

    def test_runner_requires_explicit_profile(self):
        for script in ('run_gate.py','portable_gate.py'):
            with self.subTest(script=script):
                out=self.folder/script
                p=subprocess.run([sys.executable,str(ROOT/'scripts'/script),str(self.doc),'--output-dir',str(out)],capture_output=True,text=True)
                self.assertEqual(p.returncode,2,p.stdout+p.stderr)
                self.assertFalse(out.exists())

    def test_portable_rejects_unsupported_profile(self):
        out=self.folder/'unknown'
        p=subprocess.run([sys.executable,str(ROOT/'scripts/portable_gate.py'),str(self.doc),'--output-dir',str(out),'--profile','current'],capture_output=True,text=True)
        self.assertEqual(p.returncode,2,p.stdout+p.stderr)
        self.assertFalse(out.exists())

    def test_historical_report_reaudited_with_technical_identity(self):
        result=self.report_for('institutional-v3.8');self.assertTrue(result['ok'])
        result.pop('technical_profile');result['auditor_version']='1.5.0';self.report.write_text(json.dumps(result))
        evidence=inspect(self.doc,self.report,True,'institutional-r5')
        self.assertTrue(evidence['ok'],evidence)
        self.assertEqual(evidence['technical_profile'],'institutional-r5')
        self.assertEqual(evidence['profile'],'institutional-v3.8')

    def test_technical_report_reaudited_with_alias(self):
        self.report_for('institutional-r5')
        result=inspect(self.doc,self.report,True,'institutional-v3.8')
        self.assertTrue(result['ok'],result)

    def test_different_profiles_not_equivalent(self):
        self.report_for('institutional-r4')
        result=inspect(self.doc,self.report,True,'institutional-r5')
        self.assertFalse(result['ok']);self.assertFalse(result['recheck_performed'])

    def test_wrong_technical_identity_rejected(self):
        result=self.report_for('institutional-r5');result['technical_profile']='institutional-r4';self.report.write_text(json.dumps(result))
        self.assertFalse(inspect(self.doc,self.report,True,'institutional-r5')['ok'])

    def test_missing_technical_identity_in_new_report_rejected(self):
        result=self.report_for('institutional-r5');result.pop('technical_profile');self.report.write_text(json.dumps(result))
        self.assertFalse(inspect(self.doc,self.report,True,'institutional-r5')['ok'])

    def test_old_report_without_prose_not_promoted(self):
        result=self.report_for('institutional-v3.8');result.pop('technical_profile');result.pop('prose_typography');result['auditor_version']='1.4.0';self.report.write_text(json.dumps(result))
        self.assertFalse(inspect(self.doc,self.report,True,'institutional-r5')['ok'])

    def test_normative_context_accepts_valid_binding(self):
        self.assertTrue(runner.valid_normative_context(self.context,'institutional-r5'))
        self.assertFalse(runner.valid_normative_context(self.context,'institutional-r4'))
        self.assertFalse(runner.valid_normative_context(self.context,'none'))

    def test_normative_context_rejects_unreviewed_source_change(self):
        changed=copy.deepcopy(self.context)
        next(x for x in changed['sources'] if x['role']=='padronizacao')['version']='999.0'
        self.assertFalse(runner.valid_normative_context(changed,'institutional-r5'))
        changed['audit_profile_mapping']['source_version']='999.0'
        self.assertTrue(runner.valid_normative_context(changed,'institutional-r5'))
        # only internal consistency, not authority or semantic compatibility proof

    def test_normative_context_rejects_bad_hash_or_duplicate_role(self):
        changed=copy.deepcopy(self.context);changed['manifest_sha256']='abc'
        self.assertFalse(runner.valid_normative_context(changed,'institutional-r5'))
        changed=copy.deepcopy(self.context);changed['sources'][0]['role']=changed['sources'][1]['role']
        self.assertFalse(runner.valid_normative_context(changed,'institutional-r5'))

    def test_summary_includes_prose_and_validated_context(self):
        out=self.folder/'good';context=self.folder/'context.json'
        context.write_text(json.dumps({'normative_context':self.context}))
        result=runner.run(self.doc,out,'institutional-r5')
        self.assertEqual(result['structural_gate'],'passed_partial_scope',result)
        summary=runner.consolidate(self.doc,out,'native_direct',context_record=context)
        actual=json.loads((out/'audit.json').read_text())['prose_typography']
        self.assertEqual(summary['coverage']['prose_typography'],{k:v for k,v in actual.items() if k!='occurrences'})
        self.assertEqual(summary['normative_context'],self.context)
        self.assertEqual(summary['technical_profile'],'institutional-r5')
        self.assertEqual(summary['consistency_errors'],[])
        # Do not let incompatible declared binding promote the structural result.
        bad=copy.deepcopy(self.context);bad['audit_profile_mapping']['profile']='institutional-r4'
        context.write_text(json.dumps({'normative_context':bad}))
        summary=runner.consolidate(self.doc,out,'native_direct',context_record=context)
        self.assertEqual(summary['structural_gate'],'not_verifiable')
        self.assertIn('normative_context_invalid_or_incompatible',summary['consistency_errors'])


if __name__=='__main__': unittest.main()
