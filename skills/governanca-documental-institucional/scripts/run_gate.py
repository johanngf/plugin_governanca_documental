#!/usr/bin/env python3
"""Orquestra gate OOXML PARCIAL sobre um DOCX final com trilha local sequencial.

Não autoriza sozinho a liberação institucional. Cada execução gera novos arquivos
em uma pasta de saída que não pode existir anteriormente.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time
import zipfile

HERE = Path(__file__).resolve().parent
AUDIT = HERE / 'audit_docx.py'
VERIFY = HERE / 'verify_gate_evidence.py'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')


def environment(docx):
    return {
        'python': platform.python_version(),
        'docx_exists': docx.is_file(),
        'docx_readable': docx.is_file() and docx.stat().st_size > 0,
        'auditor_accessible': AUDIT.is_file(),
        'verifier_accessible': VERIFY.is_file(),
        'renderer_libreoffice_available': bool(shutil.which('libreoffice') or shutil.which('soffice')),
        'word_web_tested': False,
        'note': 'LibreOffice disponível não significa inspeção visual realizada; Word para Web depende de teste externo.'
    }


def run(docx, output_dir, profile, cover=True, bookmark_pages=None, exception_reason=None):
    from audit_docx import resolve_profile
    technical_profile = resolve_profile(profile)
    if output_dir.exists():
        raise FileExistsError('A pasta de saída deve ser nova; não sobrescrever evidências: ' + str(output_dir))
    output_dir.mkdir(parents=True, exist_ok=False)
    record = {
        'schema': 'gd-gate-execution-2.0',
        'gate_scope': 'auditoria estrutural e tipográfica PARCIAL; não é aprovação institucional',
        'docx': str(docx),
        'profile': profile,
        'technical_profile': technical_profile,
        'cover_required': cover,
        'cover_exception_reason': exception_reason,
        'environment': environment(docx),
        'started_utc': utc(),
        'events': [],
        'structural_gate': 'not_verifiable',
        'semantic_gate': 'not_evaluated',
        'visual_gate': 'not_evaluated',
        'institutional_release': 'not_authorized',
        'limitations': [
            'Timestamp e ordem são registrados pelo processo local; não são log autenticado do host',
            'Não substitui inspeção visual, gate semântico nem avaliação institucional',
            'Não comprova interoperabilidade no Word para Web'
        ]
    }
    start = time.monotonic_ns()
    def event(phase, **details):
        record['events'].append({'order': len(record['events']) + 1,
                                 'phase': phase, 'at_utc': utc(),
                                 'elapsed_monotonic_ms': (time.monotonic_ns()-start)//1_000_000,
                                 **details})

    def finish():
        # Também preserva a identidade final em falhas precoces, quando mensurável.
        if 'artifact_sha256_before' in record and 'artifact_sha256_after' not in record:
            try:
                record['artifact_sha256_after'] = sha(docx)
                event('document_hash_reconfirmed', sha256=record['artifact_sha256_after'],
                      unchanged=record['artifact_sha256_after']==record['artifact_sha256_before'])
                if record['artifact_sha256_after'] != record['artifact_sha256_before']:
                    record['structural_gate'] = 'blocked'
                    record['failure'] = 'DOCX mudou durante a auditoria'
            except OSError:
                record['structural_gate'] = 'not_verifiable'
        record['ended_utc'] = utc()
        (output_dir/'execution.json').write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        return record

    if not docx.is_file():
        event('preflight_failed', reason='DOCX ausente')
        return finish()
    if not AUDIT.is_file() or not VERIFY.is_file():
        event('preflight_failed', reason='Ferramentas de auditoria indisponíveis')
        return finish()
    try:
        initial = sha(docx)
    except OSError as exc:
        event('preflight_failed', reason=str(exc))
        return finish()
    record['artifact_sha256_before'] = initial
    record['auditor_sha256'] = sha(AUDIT)
    record['verifier_sha256'] = sha(VERIFY)
    record['runner_sha256'] = sha(Path(__file__))
    event('document_frozen', sha256=initial)
    cmd = [sys.executable, str(AUDIT), str(docx), '--profile', profile,
           '--report', str(output_dir/'audit.json'), '--json']
    if cover:
        cmd.append('--check-cover-identification')
    if bookmark_pages is not None:
        cmd.extend(['--bookmark-pages', str(bookmark_pages)])
    event('audit_started', argv=cmd)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    (output_dir/'audit.stderr.txt').write_text(proc.stderr, encoding='utf-8')
    event('audit_finished', returncode=proc.returncode,
          report_created=(output_dir/'audit.json').is_file())
    if proc.returncode not in (0, 1) or not (output_dir/'audit.json').is_file():
        record['failure'] = 'Auditoria não executável ou sem relatório'
        return finish()
    record['audit_sha256'] = sha(output_dir/'audit.json')
    if proc.returncode == 1:
        record['structural_gate'] = 'blocked'
        record['failure'] = 'Auditor identificou problemas bloqueantes'
        return finish()
    report_hash = sha(output_dir/'audit.json')
    record['audit_sha256'] = report_hash
    event('audit_report_persisted', audit_sha256=report_hash)
    vcmd = [sys.executable, str(VERIFY), str(docx), str(output_dir/'audit.json'),
            '--expected-profile', profile]
    if cover:
        vcmd.append('--require-cover-roles')
    event('verification_started', argv=vcmd)
    verified = subprocess.run(vcmd, capture_output=True, text=True)
    (output_dir/'verify.stderr.txt').write_text(verified.stderr, encoding='utf-8')
    # Conservar saída bruta inclusive quando não for JSON. Nunca confundir
    # existência de arquivo com reauditoria efetiva.
    (output_dir/'verify.stdout.txt').write_text(verified.stdout, encoding='utf-8')
    raw = None
    try:
        candidate = json.loads(verified.stdout)
        if isinstance(candidate, dict):
            raw = candidate
            write_json(output_dir/'verification.json', raw)
            record['verification_sha256'] = sha(output_dir/'verification.json')
    except ValueError:
        pass
    event('verification_finished', returncode=verified.returncode,
          rechecked=isinstance(raw, dict) and raw.get('recheck_performed') is True,
          report_created=raw is not None)
    try:
        final_sha = sha(docx)
    except OSError:
        record['failure'] = 'DOCX final indisponível'
        return finish()
    record['artifact_sha256_after'] = final_sha
    event('document_hash_reconfirmed', sha256=final_sha, unchanged=final_sha==initial)
    audit_data = read_object(output_dir/'audit.json')
    problems = approval_problems(record, audit_data, raw, sha(output_dir/'audit.json') if (output_dir/'audit.json').is_file() else None,
                                 sha(output_dir/'verification.json') if (output_dir/'verification.json').is_file() else None)
    record['evidence_consistency_errors'] = problems
    if final_sha != initial or verified.returncode == 1 or (raw and raw.get('ok') is False):
        record['structural_gate'] = 'blocked'
    elif verified.returncode == 0 and not problems:
        record['structural_gate'] = 'passed_partial_scope' if cover else 'pending_cover_exception_review'
    if record['structural_gate'] in ('blocked', 'not_verifiable'):
        record['failure'] = 'Verificador reprovou, evidência inválida/ausente ou DOCX alterado'
    return finish()



def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def read_object(path):
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def approval_problems(record, audit, verify, audit_hash, verify_hash):
    """Contrato de aprovação da execução corrente, não interpretação histórica."""
    issues = []
    expected = record.get('artifact_sha256_before')
    if not expected or record.get('artifact_sha256_after') != expected:
        issues.append('artifact_hash_mismatch_or_missing')
    if not audit or audit.get('ok') is not True or audit.get('profile') != record.get('profile') or audit.get('artifact_sha256') != expected:
        issues.append('audit_missing_or_inconsistent')
    if audit and audit.get('technical_profile') != record.get('technical_profile'):
        issues.append('audit_technical_profile_mismatch')
    items = audit.get('issues') if audit else None
    if not isinstance(items, list) or any(not isinstance(i, dict) or i.get('severity') not in ('warning','error') or i.get('severity') == 'error' for i in items):
        issues.append('audit_issues_invalid_or_blocking')
    if not audit_hash or audit_hash != record.get('audit_sha256'):
        issues.append('audit_file_hash_mismatch')
    if not verify_hash or verify_hash != record.get('verification_sha256'):
        issues.append('verification_file_hash_mismatch')
    if not verify:
        return issues + ['verification_missing_or_invalid']
    checks = {
        'schema': 'gd-gate-verification-2.0', 'ok': True,
        'artifact_sha256': expected, 'reported_artifact_sha256': expected,
        'report_sha256': audit_hash, 'profile': record.get('profile'),
        'technical_profile': record.get('technical_profile'), 'expected_technical_profile': record.get('technical_profile'),
        'expected_profile': record.get('profile'), 'cover_check_required': record.get('cover_required'),
        'recheck_performed': True, 'recheck_ok': True, 'errors': [], 'recheck_errors': [],
        'issues_reported': len(items) if isinstance(items,list) else None,
    }
    for key, expected_value in checks.items():
        actual = verify.get(key)
        if type(actual) is not type(expected_value) or actual != expected_value:
            issues.append('verification_' + key + '_mismatch')
    if not isinstance(verify.get('recheck_warnings'), list):
        issues.append('verification_warnings_invalid')
    events = record.get('events', [])
    expected_phases = ['document_frozen','audit_started','audit_finished','audit_report_persisted','verification_started','verification_finished','document_hash_reconfirmed']
    if [e.get('phase') for e in events] != expected_phases or [e.get('order') for e in events] != list(range(1,len(events)+1)):
        issues.append('execution_event_sequence_mismatch')
    for phase in ('audit_finished','verification_finished'):
        matches = [e for e in events if e.get('phase') == phase]
        if len(matches) != 1 or matches[0].get('returncode') != 0:
            issues.append(phase+'_unsuccessful')
    return issues


def valid_normative_context(value, technical_profile):
    """Conferência de consistência da declaração, não autenticação nem interpretação de normas."""
    def digest(v):
        return isinstance(v, str) and len(v) == 64 and all(c in '0123456789abcdef' for c in v)
    if not isinstance(value, dict) or not digest(value.get('manifest_sha256')):
        return False
    entries = value.get('sources')
    if not isinstance(entries, list) or len(entries) != 4 or any(not isinstance(x, dict) for x in entries):
        return False
    roles = ('padronizacao','qualidade','contrato-operacional','modelo-formal')
    if any(x.get('role') not in roles or not isinstance(x.get('version'), str) or not x['version'].strip()
           or not isinstance(x.get('path'), str) or not x['path'].strip() or not digest(x.get('sha256')) for x in entries):
        return False
    if len({x['role'] for x in entries}) != len(roles) or len({x['path'] for x in entries}) != len(roles):
        return False
    mapping = value.get('audit_profile_mapping')
    source = next(x for x in entries if x['role'] == 'padronizacao')
    return (isinstance(mapping, dict) and mapping.get('role') == source['role']
            and mapping.get('source_version') == source['version'] and mapping.get('source_sha256') == source['sha256']
            and technical_profile != 'none' and mapping.get('profile') == technical_profile
            and isinstance(mapping.get('reason'), str) and bool(mapping['reason'].strip()))


def consolidate(docx, output_dir, route, transport_timing=None, context_record=None, fragment_recovery=None):
    """Única implementação de coleta para rotas direta e portátil.

    Não reaudita, não promove estados; qualquer inconsistência impede entrega
    de uma conclusão positiva. Registros complementares são declarações locais.
    """
    started = time.monotonic_ns()
    e = read_object(output_dir/'execution.json')
    if e is None:
        raise ValueError('execution.json ausente ou inválido')
    a = read_object(output_dir/'audit.json')
    v = read_object(output_dir/'verification.json')
    b = read_object(output_dir/'bootstrap.json')
    ah = sha(output_dir/'audit.json') if (output_dir/'audit.json').is_file() else None
    vh = sha(output_dir/'verification.json') if (output_dir/'verification.json').is_file() else None
    current = sha(docx) if docx.is_file() else None
    state = e.get('structural_gate')
    problems = list(e.get('evidence_consistency_errors', []))
    if state in ('passed_partial_scope','pending_cover_exception_review'):
        problems.extend(approval_problems(e,a,v,ah,vh))
        if current != e.get('artifact_sha256_after'):
            problems.append('artifact_changed_after_gate')
        if state == 'passed_partial_scope' and e.get('cover_required') is not True:
            problems.append('cover_exception_cannot_pass')
        if e.get('runner_sha256') != sha(Path(__file__)):
            problems.append('runner_hash_mismatch')
        if route != 'native_direct' and (not b or b.get('artifact_unchanged') is not True or b.get('artifact_sha256_before') != current or b.get('artifact_sha256_after') != current or b.get('runner_returncode') != (0 if state == 'passed_partial_scope' else 1) or b.get('scripts_sha256', {}).get('audit_docx.py') != e.get('auditor_sha256') or b.get('scripts_sha256', {}).get('verify_gate_evidence.py') != e.get('verifier_sha256') or b.get('scripts_sha256', {}).get('run_gate.py') != e.get('runner_sha256') or b.get('route') != route):
            problems.append('bootstrap_missing_or_inconsistent')
    for key, expected in [('semantic_gate','not_evaluated'),('visual_gate','not_evaluated'),('institutional_release','not_authorized')]:
        if e.get(key) != expected:
            problems.append(key+'_unexpected')
    if state not in ('passed_partial_scope','pending_cover_exception_review','blocked','not_verifiable'):
        problems.append('unknown_structural_state')
    if problems and state not in ('blocked','not_verifiable'):
        state = 'not_verifiable'
    # Preserve a documentação complementar sem atribuir-lhe autoridade do gate.
    for src, name in ((transport_timing,'transport_timing.json'),(context_record,'context_record.json'),(fragment_recovery,'fragment_recovery.json')):
        if src is not None:
            if read_object(src) is None:
                raise ValueError('Registro complementar inválido: '+name)
            (output_dir/name).write_bytes(src.read_bytes())
    context = read_object(output_dir/'context_record.json') or {}
    events = e.get('events',[])
    def duration(first,last):
        x = [ev.get('elapsed_monotonic_ms') for ev in events if ev.get('phase') == first]
        y = [ev.get('elapsed_monotonic_ms') for ev in events if ev.get('phase') == last]
        return y[0]-x[0] if len(x)==len(y)==1 and isinstance(x[0],int) and isinstance(y[0],int) and y[0]>=x[0] else None
    items = a.get('issues') if a else None
    counts = {k:sum(isinstance(i,dict) and i.get('severity')==k for i in items) for k in ('error','warning')} if isinstance(items,list) else None
    coverage = {k:a.get(k) for k in ('heading_count','bookmark_count','captions','cell_typography','graphics','vertical_spacing','prose_typography','gate_limits') if k in a} if a else None
    if coverage and isinstance(coverage.get('graphics'),dict):
        graphics = dict(coverage['graphics'])
        if isinstance(graphics.get('alignment'),dict):
            graphics['alignment'] = {k:v for k,v in graphics['alignment'].items() if k!='occurrences'}
        coverage['graphics']=graphics
    if coverage and isinstance(coverage.get('vertical_spacing'),dict):
        coverage['vertical_spacing']={k:v for k,v in coverage['vertical_spacing'].items() if k!='occurrences'}
    if coverage and isinstance(coverage.get('prose_typography'),dict):
        coverage['prose_typography']={k:v for k,v in coverage['prose_typography'].items() if k!='occurrences'}
    if a and (a.get('profile') != e.get('profile') or a.get('technical_profile') != e.get('technical_profile')):
        problems.append('audit_profile_inconsistent')
    normative = context.get('normative_context')
    if 'normative_context' in context and not valid_normative_context(normative, e.get('technical_profile')):
        problems.append('normative_context_invalid_or_incompatible')
        normative = None
    if problems and state not in ('blocked','not_verifiable'):
        state = 'not_verifiable'
    summary = {
        'schema':'gd-gate-summary-1.0','scope':'Consolidação local derivada; não constitui novo gate, assinatura ou liberação institucional',
        'route':route,'route_source':'argumento local da execução; não atestado pelo host',
        'document':docx.name,'profile':e.get('profile'),'technical_profile':e.get('technical_profile'),'auditor_version':a.get('auditor_version') if a else None,
        'structural_gate':state,'execution_structural_gate':e.get('structural_gate'),
        'semantic_gate':'not_evaluated','visual_gate':'not_evaluated','institutional_release':'not_authorized',
        'artifact_sha256_before':e.get('artifact_sha256_before'),'artifact_sha256_after':current,
        'artifact_unchanged':current==e.get('artifact_sha256_before') if current is not None and e.get('artifact_sha256_before') else None,
        'audit_sha256':ah,'verification_sha256':vh,
        'execution_sha256':sha(output_dir/'execution.json'),
        'script_sha256':{'audit_docx.py':e.get('auditor_sha256'),'verify_gate_evidence.py':e.get('verifier_sha256'),'run_gate.py':sha(Path(__file__))},
        'counts':counts,'issues':items,'cover_roles':a.get('cover_roles') if a else None,
        'coverage':coverage,
        'normative_context':normative,
        'normative_context_source':'declaração local; consistência interna verificada, não autentica fonte nem prova consulta' if normative else None,
        'recheck_performed':v.get('recheck_performed') is True if v else False,'recheck_ok':v.get('recheck_ok') if v else None,
        'verification_errors':v.get('errors') if v else None,
        'consistency_errors':sorted(set(problems)),
        'timings_ms':{'audit':duration('audit_started','audit_finished'),'verification':duration('verification_started','verification_finished'), 'orchestrator':events[-1].get('elapsed_monotonic_ms') if events else None,'gate_through_bootstrap':b.get('gate_through_bootstrap_ms') if b else None},
        'bootstrap_sha256':b.get('bootstrap_sha256') if b else None,
        'transport_record':'transport_timing.json' if transport_timing else None,
        'transport_metadata':{k:context[k] for k in ('fragment_count','fragments_recovered','textual_transfers','reused','attempts','rejections') if k in context} if context_record else None,
        'transport_metadata_source':'registro complementar local declarado; não verificado pelo gate' if context_record else None,
        'fragment_recovery_record':'fragment_recovery.json' if fragment_recovery else None,
        'context_record':'context_record.json' if context_record else None,
        'limitations':e.get('limitations',[]), 'failure':e.get('failure'),
        'evidence_inventory':'evidence_sha256.txt',
    }
    summary['timings_ms']['consolidation_before_serialization']=(time.monotonic_ns()-started)/1e6
    write_json(output_dir/'summary.json', summary)
    return summary


def package_evidence(output_dir):
    """Inventário sem auto-hash, ZIP e recibo externo sem dependência circular."""
    start = time.monotonic_ns()
    archive = output_dir.with_name(output_dir.name+'.zip')
    receipt = output_dir.with_name(output_dir.name+'.delivery.json')
    inventory = output_dir/'evidence_sha256.txt'
    if archive.exists() or receipt.exists() or inventory.exists():
        raise FileExistsError('Entrega/inventário já existe; não sobrescrever')
    files = sorted(p for p in output_dir.iterdir() if p.is_file() and not p.is_symlink())
    inventory.write_text(''.join(f'{sha(p)}  {p.name}\n' for p in files),encoding='utf-8')
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for p in files+[inventory]:
            z.write(p,p.name)
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None or set(z.namelist()) != {p.name for p in files+[inventory]} or any(z.read(p.name)!=p.read_bytes() for p in files+[inventory]):
            raise ValueError('ZIP de evidências inconsistente')
    result={'schema':'gd-evidence-delivery-1.0','archive':str(archive),'archive_sha256':sha(archive),'file_count':len(files)+1,'inventory_sha256':sha(inventory),'packaging_ms':(time.monotonic_ns()-start)/1e6,'scope':'tempo local até validação do ZIP; exclui escrita deste recibo e entrega pelo host'}
    with receipt.open('x',encoding='utf-8') as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
        f.write('\n')
    return result


def finalize(docx, output_dir, route, transport_timing=None, context_record=None, fragment_recovery=None):
    summary = consolidate(docx, output_dir, route, transport_timing, context_record, fragment_recovery)
    delivery = package_evidence(output_dir)
    return {'structural_gate':summary['structural_gate'],'institutional_release':'not_authorized',
            'summary':str(output_dir/'summary.json'),'execution_record':str(output_dir/'execution.json'),
            'delivery':delivery,'delivery_record':str(output_dir.with_name(output_dir.name+'.delivery.json')),
            'counts':summary['counts'],'consistency_errors':summary['consistency_errors'],
            'artifact_sha256':summary['artifact_sha256_after'], 'errors':summary['failure']}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('docx', type=Path)
    ap.add_argument('--output-dir', type=Path)
    from audit_docx import SUPPORTED_PROFILES
    ap.add_argument('--profile', choices=SUPPORTED_PROFILES, help='Perfil técnico explícito; obrigatório fora de --diagnose')
    ap.add_argument('--no-standard-cover', action='store_true',
                    help='Uso excepcional: não valida capa e exige decisão manual separada; NÃO libera gate completo')
    ap.add_argument('--cover-exception-reason', type=str,
                    help='Justificativa obrigatória quando --no-standard-cover; não implica aprovação')
    ap.add_argument('--bookmark-pages', type=Path, help='Mapa externo verificado; não inferir páginas')
    ap.add_argument('--diagnose', action='store_true', help='Apenas diagnostica capacidades, sem declarar gate aprovado')
    ap.add_argument('--defer-package', action='store_true', help=argparse.SUPPRESS)
    ap.add_argument('--transport-timing', type=Path)
    ap.add_argument('--context-record', type=Path)
    ap.add_argument('--fragment-recovery', type=Path)
    args = ap.parse_args()
    if args.diagnose:
        print(json.dumps(environment(args.docx), ensure_ascii=False, indent=2))
        return 0
    if args.profile is None:
        ap.error('--profile é obrigatório fora de --diagnose')
    if not args.output_dir:
        ap.error('--output-dir é obrigatório fora de --diagnose')
    if args.no_standard_cover and not (args.cover_exception_reason or '').strip():
        ap.error('--no-standard-cover exige --cover-exception-reason')
    if not args.no_standard_cover and args.cover_exception_reason:
        ap.error('--cover-exception-reason exige --no-standard-cover')
    try:
        result = run(args.docx, args.output_dir, args.profile,
                     not args.no_standard_cover, args.bookmark_pages,
                     args.cover_exception_reason)
    except (OSError, ValueError) as exc:
        print('ERRO:', exc, file=sys.stderr)
        return 2
    if args.defer_package:
        response = {'structural_gate':result['structural_gate'],'institutional_release':'not_authorized','execution_record':str(args.output_dir/'execution.json')}
    else:
        try:
            response = finalize(args.docx, args.output_dir, 'native_direct', args.transport_timing, args.context_record, args.fragment_recovery)
        except (OSError, ValueError, zipfile.BadZipFile) as exc:
            print('ERRO na consolidação/entrega:',exc,file=sys.stderr)
            return 2
    print(json.dumps(response, ensure_ascii=False, indent=2))
    if args.no_standard_cover:
        # O gate não pode ser considerado completo sob exceção não verificada.
        return 1
    return 0 if response['structural_gate'] == 'passed_partial_scope' else 1


if __name__ == '__main__':
    sys.exit(main())
