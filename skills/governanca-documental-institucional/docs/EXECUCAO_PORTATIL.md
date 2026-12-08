# Execução portátil do gate — caminho comum

Documento técnico auxiliar, **não normativo**. Este procedimento não modifica os quatro DOCX canônicos.

## Problema tratado

Em alguns hosts, os scripts da Skill são legíveis como **recursos textuais** mas não existem como caminhos locais. `portable_gate.py` reúne uma **cópia verificável dos três scripts oficiais** (`audit_docx.py`, `verify_gate_evidence.py`, `run_gate.py`) num único recurso de texto recuperável. Não implementa outro auditor nem fornece execução remota; a disponibilidade de uma ferramenta Python continua indispensável.

## Pré-requisitos

- DOCX final materializado e acessível como bytes no runtime Python.
- Python e escrita local disponíveis; preferir scripts montados ou bootstrap binário íntegro. Somente para a contingência textual, o host precisa ler o recurso da Skill e materializar seu texto exatamente. Sem internet nem dependências extras.
- `manifest.json` da Skill disponível para conferência do valor `runtime_bootstrap.sha256`.
- Pasta de saída **nova**, separada do DOCX; não sobrescrever relatórios.

## Seleção automática da rota e reaproveitamento

1. Iniciar a instrumentação antes da primeira consulta/sondagem possível. Obter uma vez os hashes esperados do manifesto vigente e reaproveitá-los enquanto versão, contexto e conteúdo acessível não mudarem. Verificar montagem direta dos três scripts e conferir seus hashes. Se disponíveis e íntegros, executar diretamente. Não repetir diagnóstico apenas para instrumentar: registrar fase anterior como não medida. Use `--diagnose` somente para dúvida real de capacidade; não substitui o gate.
2. Se não houver montagem dos três scripts, aplicar automaticamente a rota binária, sem aguardar prompt específico. Consultar `runtime_auxiliary.filename` no manifesto vigente. Identificar a fonte com esse nome no Projeto atual, pelos mecanismos autorizados do host, e usar o caminho binário efetivamente montado (por exemplo, `/mnt/data/` seguido do nome indicado, se esse for o diretório de arquivos disponibilizados pelo host). Verificar também o bootstrap já recuperado no diretório privado conhecido da mesma conversa/runtime. Priorizar cópias locais; se nenhuma íntegra estiver disponível, tentar materializar diretamente os bytes da fonte identificada, apenas se a ferramenta suportar essa operação e houver autorização. Não ler o conteúdo Python como texto para descobrir ou transportar o auxiliar; não fazer busca recursiva em diretórios alheios, nem presumir persistência ou montagem em outros hosts. Em todos os casos, usar apenas candidatos de origem autorizada e caminhos reais. A descoberta é responsabilidade da Skill no host; o trecho abaixo valida candidatos já localizados, não fornece uma API de montagem.
3. Conferir SHA-256 do candidato **antes de executar qualquer código** e validar o payload, comparando os três hashes com o manifesto. Preferir uma cópia privada dos bytes conferidos para evitar alteração do original entre conferência e execução. Se ausente, inacessível, desatualizado ou divergente, registrar o resultado e seguir para o próximo candidato ou rota. Não executar uma cópia divergente, não modificar a fonte do Projeto e não pedir novo anexo. O arquivo auxiliar é uma cópia operacional opcional; o manifesto vigente é a referência de integridade. O nome não determina compatibilidade. Se o hash continuar igual após atualização do plugin, manter o auxiliar existente. Nunca reutilizar relatório de outro gate.
4. Se nenhuma cópia binária ou reutilizável for válida, consultar `docs/RECUPERACAO_TEXTUAL.md` e usar a via integral quando viável. Se já houver evidência nesta conversa/runtime de que a transferência integral falhou ou não é suportada, não repetir: registrar e seguir à segmentada. Limitar a via integral a uma tentativa por contexto de capacidade conhecido; reavaliar se runtime ou distribuição mudar. Não confundir erro de gate estrutural com erro de transporte. Na ausência de leitura/escrita/Python, registrar impedimento sem insistir.
5. Conservar o bootstrap íntegro no diretório privado enquanto o mesmo runtime o disponibilizar. Cada nova auditoria deve executar o gate sobre o DOCX final, em pasta de relatórios nova. Mesmo hash do DOCX não autoriza reaproveitamento de relatório. Se o ambiente expirar, tentar novamente a rota binária antes do transporte textual. Não criar serviço/cache externo. Não executar novamente por outra rota apenas porque a auditoria reportou um defeito.

### Verificação de candidato binário (trecho curto)

Após localizar um candidato autorizado, gravar o trecho como `check_auxiliary.py` em diretório privado. Executar `python check_auxiliary.py CAMINHO_CANDIDATO SHA_BOOTSTRAP JSON_CORE DIRETORIO_PRIVADO_NOVO` (os hashes são do manifesto da Skill, não do candidato; o JSON é um único argumento). O diretório novo recebe uma cópia exata conferida; o original permanece intacto. Saída 0 indica apenas candidato validado; 3 indica rota indisponível ou rejeitada. Em caso de sucesso, usar o caminho `bootstrap` retornado e executar o gate oficial sobre o DOCX atual. Registrar cada tentativa com a origem real (`project_auxiliary`, `local_reuse`, ou outra rota efetivamente usada). Não declarar sucesso de gate a partir da saída deste verificador.

<!-- AUXILIARY_BEGIN -->
```python
import hashlib, json, subprocess, sys
from pathlib import Path
src, expected, core_json, target = sys.argv[1:]
src, target = Path(src), Path(target)
core = json.loads(core_json)
def sha(raw):
    return hashlib.sha256(raw).hexdigest()
def reject(reason):
    print(json.dumps({'status':'rejected','reason':reason}))
    raise SystemExit(3)
try:
    if not src.is_file():
        reject('candidate_missing')
    raw = src.read_bytes()
except OSError:
    reject('candidate_unreadable')
if sha(raw) != expected:
    reject('bootstrap_hash_mismatch')
try:
    target.mkdir(mode=0o700, parents=False, exist_ok=False)
    p = target / 'portable_gate.py'
    with p.open('xb') as f:
        f.write(raw)
    p.chmod(0o600)
    if sha(p.read_bytes()) != expected:
        reject('snapshot_hash_mismatch')
    r = subprocess.run([sys.executable, str(p.resolve()), '--verify-payload'],
                       capture_output=True, text=True, check=True)
    j = json.loads(r.stdout)
    if j.get('payload_verified') is not True or j.get('script_sha256') != core:
        reject('payload_mismatch')
except (OSError, ValueError, subprocess.CalledProcessError):
    reject('payload_or_snapshot_unavailable')
print(json.dumps({'status':'verified','bootstrap':str(p.resolve()),'sha256':expected}))
```
<!-- AUXILIARY_END -->

O hash do bootstrap completo vincula também o hash do ZIP interno, verificado pelo próprio `--verify-payload`. O trecho não exige que o manifesto ou o auxiliar estejam instalados em um caminho universal. Para cada candidato, usar diretório privado novo; não sobrescrever cópias nem executar uma saída rejeitada. A rota binária não precisa de índice ou fragmentos e não deve iniciar recuperação preventiva. Uma divergência de hash deve ser registrada, ainda que a rota seguinte funcione.

### Validação de reúso (trecho curto)

<!-- REUSE_BEGIN -->
```python
import hashlib, json, subprocess, sys
from pathlib import Path
p = Path(sys.argv[1])
expected = sys.argv[2]
core = json.loads(sys.argv[3])
if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != expected:
    raise ValueError('Bootstrap ausente ou divergente; nao executar')
r = subprocess.run([sys.executable, str(p.resolve()), '--verify-payload'], capture_output=True, text=True, check=True)
j = json.loads(r.stdout)
if j.get('payload_verified') is not True or j.get('script_sha256') != core:
    raise ValueError('Payload divergente; nao executar')
print('OK: bootstrap reutilizavel', expected)
```
<!-- REUSE_END -->

Salvar como `check_reuse.py` no diretório privado de trabalho. Chamar `python check_reuse.py CAMINHO_BOOTSTRAP SHA_BOOTSTRAP JSON_CORE` (último argumento é o objeto JSON `runtime_bootstrap.core_files_sha256` do manifesto, passado como um único argumento). Se aprovado, executar o bootstrap original sobre o DOCX atual, sem transportar fragmentos novamente. A conferência não comprova por si só execução de gate; preservar as evidências da nova auditoria. Não executar cópia que falhou no hash. Não modificar o bootstrap após a conferência.

### Execução agrupada e entrega (0.4.3)

Após as decisões e consultas aplicáveis, concentrar no mesmo runtime/chamada local o diagnóstico, conferência de hash do candidato autorizado, cópia privada, validação prévia de payload, execução oficial e leitura da saída consolidada. Os trechos de validação abaixo/anteriores continuam exigidos; não executar código divergente. Não é necessário escrever um novo consolidador nem fazer múltiplas leituras dos JSONs só para recomputar contagens/hashes que o orquestrador já verificou.

```bash
python /privado/portable_gate.py /caminho/documento.docx --output-dir /privado/evidencias-novas --profile PERFIL_TECNICO --route project_auxiliary --context-record CONTEXTO_JSON
```

Substituir `PERFIL_TECNICO` pelo identificador técnico explícito resolvido no manifesto. Para execução institucional vigente, registrar em `--context-record` a propriedade `normative_context`: `manifest_sha256` (bytes do manifesto), `sources` (quatro objetos com `role`, `version`, `path` e `sha256` canônicos) e `audit_profile_mapping` (cópia da vinculação vigente). Registrar separadamente quais fontes e trechos foram efetivamente consultados, não confundir inventário com consulta. O resumo confere consistência interna da declaração e perfil, não autentica o manifesto ou comprova a leitura; se o host não permitir calcular o hash, declarar limitação e não inventar o registro. Em avaliação histórica ou isolada, não declarar aplicação da vinculação vigente quando não aplicável; preservar a proveniência efetivamente disponível. Ausência de declaração não torna a execução técnica prova normativa.

Usar `--route` com a rota efetiva (`project_auxiliary`, `local_reuse`, `integral`, `segmented`); sem identificação explícita o executor registra `portable_unspecified`, não presume transporte. Para os três scripts nativos usar `run_gate.py` com os mesmos argumentos exceto `--route`. Ambos geram `summary.json`, relatórios originais, inventário, ZIP irmão e recibo externo `.delivery.json`. Opcionalmente passar `--transport-timing CAMINHO_JSON`, `--context-record CAMINHO_JSON` e `--fragment-recovery CAMINHO_JSON` para incorporar registros reais já disponíveis (snapshot antes do empacotamento). No contexto complementar registrar `fragments_recovered`, `textual_transfers`, `reused`, `attempts`, `rejections` conforme observação real; ausentes ficam desconhecidos, não inferir zeros. Esses valores são declarações locais e não atestação do host. A saída padrão contém estado efetivo, contagens, inconsistências e caminhos para o resumo e entrega. Em caso de falha, preservar evidências produzidas e interpretar o estado, sem trocar rota por erro estrutural.

Ler o resumo e recibo uma vez e apresentar os resultados contextualizados. Consultar os relatórios detalhados em caso de erro, advertência relevante, divergência, exceção ou outra necessidade de análise. Não inventar conteúdo do ZIP; DOCX é entregue separadamente. Se os registros complementares tiverem eventos posteriores ao snapshot, entregar também o registro final externo ao ZIP com identificação explícita; não alterar o ZIP finalizado nem simular auto-hash. A duração de `packaging_ms` inclui validação local do ZIP, exclui escrita do próprio recibo e entrega do host; os tempos de consolidação excluem sua serialização final. A instrumentação externa deve continuar até a conclusão da coleta/empacotamento, marcando separadamente fases não medidas.

### Registro de desempenho

Quando houver Python disponível, antes de iniciar diagnóstico/transferência, iniciar `transport_timing.json` em diretório privado novo por operação. Registrar eventos antes/depois de cada fase efetivamente executada, incluindo `skill_consult`, `manifest_consult`, `normative_consult`, `evidence_collection` quando o relógio do mesmo runtime permitir, além de: `diagnose`, `project_auxiliary`, `reuse`, `integral`, `index`, `fragment_NN` (cada tentativa), `assemble`, `payload`, `gate`, `complete`. Registrar apenas etapas efetivas (incluindo falhas e saltos fundamentados), não preencher tempos ausentes. Usar o trecho abaixo como `timing.py`; chamar `python timing.py ARQUIVO ETAPA ESTADO TENTATIVA DETALHE` (estados `start`, `end`, `failed`, `skipped`; tentativa inteira, 0 para salto). O arquivo é evidência local não autenticada. Chamar `complete end` após consolidar e empacotar evidências; manter o registro externo final quando houver eventos posteriores ao snapshot incluído no ZIP. Cada chamada inclui relógio UTC e monotônico; comparar monotônico apenas no mesmo runtime, sem reinício. O intervalo entre os eventos inclui espera e chamadas de transporte quando registrados antes/depois, mas não mede toda a duração percebida pelo usuário. Se não houver instrumentação antes de uma fase, marcar duração indisponível; não estimar por datas de arquivos. Entregar o JSON e identificar a rota efetiva, número de transferências textuais/tentativas, se houve reúso e eventual rejeição do auxiliar. Montagem anterior ao acionamento do runtime não tem latência mensurável por este procedimento; não confundir leitura binária com tempo de montagem ou tempo total percebido. Medir separadamente o tempo externo do envio à resposta para homologação, sem exigir cronômetro no uso cotidiano.

**Consultas e coordenação:** após qualificar aplicabilidade e dependências, agrupar somente leituras independentes necessárias em uma interação quando suportado pelo host, conforme a Skill. Usar lotes suficientemente pequenos para que o conteúdo integral necessário ou os trechos autorizados retornem sem truncamento; manter associação recurso/fonte/versão. Reutilizar retornos válidos; completar apenas lacunas ou consultar sequencialmente se agrupamento indisponível. Não presumir paralelismo, acesso a conteúdo ou disponibilidade de ferramenta. Não ler guias de materialização, diagramas ou contingência sem dependência concreta.

**Separação de métricas:** registrar, quando disponível, duração de cada leitura medida pela própria ferramenta e sua unidade/relógio, recursos efetivamente consultados, modalidade real (sequencial, agrupada ou mista), quantidade de grupos/chamadas observadas e falhas/reaproveitamentos. A janela operacional `normative_consult` do relógio monotônico inclui leitura, coordenação, espera e processamento associado; não é duração isolada de leitura nem do modelo. Medir intervalo de um grupo concorrente pelo início/fim efetivos no mesmo relógio, não pela soma das leituras. Não subtrair tempos de relógios/escopos distintos para declarar custo da IA; sem observação independente desse custo, declarar não isolado. Registrar no contexto complementar ou no detalhe dos eventos as fases não medidas, sem zeros fictícios ou repetições só para medir. Preservar o esquema de eventos abaixo e o registro final externo ao ZIP; para comparação entre ensaios indicar os marcos inicial/final, inclusão de consulta inicial, coleta/empacotamento, e tempo total percebido se informado. Não prometer ganho a partir apenas da leitura paralela ou do tamanho de arquivos.

<!-- TIMING_BEGIN -->
```python
import json, sys, time
from datetime import datetime, timezone
from pathlib import Path
p, stage, state, attempt, detail = sys.argv[1:]
p = Path(p)
if state not in ('start', 'end', 'failed', 'skipped') or int(attempt) < 0:
    raise ValueError('Evento invalido')
j = json.loads(p.read_text()) if p.exists() else {'schema':'gd-transport-timing-1.0','host_attestation':False,'events':[]}
e = {'stage':stage,'state':state,'attempt':int(attempt),'detail':detail,'utc':datetime.now(timezone.utc).isoformat(),'monotonic_ns':time.monotonic_ns()}
if j['events'] and e['monotonic_ns'] < j['events'][-1]['monotonic_ns']:
    raise ValueError('Relogio descontinuo; iniciar novo registro')
j['events'].append(e)
p.write_text(json.dumps(j, indent=2, ensure_ascii=False), encoding='utf-8')
```
<!-- TIMING_END -->

## Execução e limites

Para scripts diretos verificados, executar `python scripts/run_gate.py DOCX_FINAL --output-dir PASTA_NOVA --profile PERFIL_TECNICO`; para bootstrap verificado, executar `python CAMINHO_BOOTSTRAP DOCX_FINAL --output-dir PASTA_NOVA --profile PERFIL_TECNICO`. Selecionar perfil e opções de capa conforme `docs/GATE_FORMAL_EVIDENCIAS.md`; propagar `--bookmark-pages` quando houver mapa independente. Não executar por outra rota em razão de erro estrutural. Preservar os relatórios realmente produzidos, inclusive falhas. Se nenhuma rota íntegra for viável, registrar a execução oficial como não verificável e avaliar a alternativa independente apenas nos termos do guia de gate; não recriar scripts, não usar URLs inventadas ou código não autorizado. SHA-256 e logs locais não autenticam origem ou execução pelo host.

**Somente se o caminho direto/binário/reúso não for viável**, consultar `docs/RECUPERACAO_TEXTUAL.md`. Não carregar índice, fragmentos, bootstrap textual ou procedimentos de contingência preventivamente.
