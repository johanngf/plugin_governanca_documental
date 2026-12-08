# Recuperação textual do gate — contingência

Recurso operacional não normativo; somente quando as rotas diretas/binárias/reúso de `docs/EXECUCAO_PORTATIL.md` não forem viáveis, ou para teste expressamente solicitado. Preservar o registro de tempos e hashes já obtidos do manifesto. Não repetir consulta enquanto o manifesto vigente permanecer acessível.

## Fluxo seguro (via integral, quando aplicável)

1. **Aplique a seleção de rota do guia de execução portátil:** execução direta, auxiliar binário e reúso validado precedem a transferência integral. Se já comprovada inviabilidade integral, avance à segmentada.
2. **Se faltarem arquivos montados, obtenha a versão textual integral** de `scripts/portable_gate.py` pela interface de recursos da Skill. Não resuma, traduza, reconstrua, modifique nem confunda com o conteúdo deste documento.
3. **Materialize o recurso exatamente** em arquivo temporário, por exemplo `/tmp/gd-portable/portable_gate.py`. A ferramenta de escrita deve suportar arquivos sem truncamento. Não utilize URLs externas.
4. **Confira SHA-256 do arquivo salvo** com o valor `runtime_bootstrap.sha256` em `manifest.json`. Se não coincidir, não execute a cópia inválida; tente a recuperação segmentada abaixo, se possível.
5. **Valide o payload:** `python /tmp/gd-portable/portable_gate.py --verify-payload`. A ferramenta verifica SHA-256 do ZIP interno e dos três scripts recuperados; comparar os hashes dos scripts com `runtime_bootstrap.core_files_sha256` do manifesto antes da execução.
6. **Execute (substitua `PERFIL_TECNICO` pelo perfil explícito resolvido no manifesto):** `python /tmp/gd-portable/portable_gate.py /caminho/arquivo-final.docx --output-dir /caminho/gate-novo --profile PERFIL_TECNICO`.
7. **Colete evidências:** `audit.json`, `verification.json`, `execution.json` e `bootstrap.json`, somente os efetivamente produzidos; confira `structural_gate`, `artifact_sha256` e limitações. Se qualquer etapa falhar, não declarar gate aprovado nem substituir os resultados por relato em prosa. Se a transferência integral falhar, tentar a alternativa segmentada antes da auditoria independente, quando viável.
8. **Complete separadamente, quando aplicáveis**, a inspeção visual, gate semântico, referências, limites de workflow e decisão institucional. `institutional_release` permanece `not_authorized` no gate automatizado, inclusive se a parcela estrutural passar.

### Exemplo de hash do recurso (após materializá-lo)

```bash
python -c "import hashlib,pathlib; p=pathlib.Path('/tmp/gd-portable/portable_gate.py'); print(hashlib.sha256(p.read_bytes()).hexdigest())"
```

**Nota de portabilidade:** é possível que a interface consiga retornar o texto completo da Skill, mas não transportar esse texto de volta ao runtime de escrita em uma única operação íntegra. Nesse caso, a recuperação integral NÃO está demonstrada; tentar a alternativa segmentada se houver capacidade de leitura, escrita e Python. Não conte com a execução em todo host ChatGPT somente porque o recurso existe.

**Nota de segurança:** o hash publicado em um manifesto não é assinatura digital nem garante autenticidade do plugin; ele serve à conferência de identidade dos arquivos da distribuição examinada. O payload executa apenas os scripts do próprio plugin, via `sys.executable`, sem shell nem download.

**Template excepcional:** a opção `--no-standard-cover --cover-exception-reason '...'` propaga a pendência de conferência específica de capa; não aprova a exceção automaticamente.

**Verificação do mantenedor:** com o pacote montado, execute `python scripts/portable_gate.py --verify-payload --compare-source`. Isso compara a cópia recuperável, byte a byte, com os três scripts originais distribuídos.

## Alternativa de transporte segmentado — preservada da versão 1.3.0

**Acionar automaticamente** quando montagem, auxiliar binário e reúso não estiverem disponíveis ou verificáveis e a recuperação integral não for viável ou falhar por transporte. Para uma prova de conceito expressamente solicitada, pode-se testar esta via diretamente. Não pedir anexos adicionais, não usar rede e não recriar o auditor. O auditor 1.3.0 amplia a cobertura focalizada de figuras; o transporte segmentado e o reúso validados na RC.2 são preservados. Cada recurso `.md` abaixo contém exclusivamente uma linha Base64 ASCII, sem cabeçalho nem cercas Markdown; a extensão é apenas para transporte textual. O índice JSON contém as entradas ordenadas declaradas no manifesto, cada uma com nome, tamanho em bytes decodificados e SHA-256. Os bytes decodificados são partes de uma representação zlib do bootstrap original; o índice contém tamanho e hash do bloco comprimido e do original.

1. Reutilize o `manifest.json` vigente já consultado (leia se ainda indisponível), registre `runtime_segments.index_sha256`, `runtime_segments.count`, `runtime_bootstrap.sha256` e `runtime_bootstrap.core_files_sha256`. Leia `references/runtime/fragments.json` integralmente. Materialize o texto literal do índice em `fragments.json` em **diretório temporário novo** (o índice empacotado não tem quebra de linha final; remover somente espaços/brancos externos de transporte). Valide o SHA-256 antes de confiar nas entradas. Não recalcule o valor esperado a partir da cópia recebida.
2. Leia **um recurso por operação de leitura**, na ordem do índice: `references/runtime/fragment_01.md` até o último recurso declarado no índice. Grave literalmente o Base64 em arquivo com o mesmo nome no diretório temporário. Não tente transportar todos em uma única chamada. Em cada escrita, valide o tamanho e SHA-256 dos bytes decodificados contra a entrada correspondente do índice já validado. Exemplo de comando curto, executado no diretório temporário, ajustando somente o nome do fragmento:

```python
import base64, hashlib, json
from pathlib import Path
name = 'fragment_01.md'
part = next(p for p in json.loads(Path('fragments.json').read_text())['parts'] if p['file'] == name)
raw = base64.b64decode(Path(name).read_bytes().strip(), validate=True)
if len(raw) != part['size'] or hashlib.sha256(raw).hexdigest() != part['sha256']:
    raise ValueError(f'Fragmento divergente: {name}')
print('OK', name, len(raw), hashlib.sha256(raw).hexdigest())
```

3. Se a leitura, escrita ou validação falhar, repetir **somente esse fragmento** uma vez, preservando os demais já conferidos. Se persistir, parar a recuperação e registrar qual recurso, fase e erro. Não adivinhar bytes ou alterar hashes. O SHA do índice deve ser verificado antes da etapa 2: `python -c "from pathlib import Path; import hashlib; print(hashlib.sha256(Path('fragments.json').read_bytes()).hexdigest())"` e comparar com o manifesto da Skill. A recuperação só é bem-sucedida após a verificação final abaixo.
4. No diretório temporário com os fragmentos, salvar o trecho curto a seguir em `assemble.py` e executar `python assemble.py SHA_INDICE SHA_BOOTSTRAP`, substituindo os dois argumentos pelos valores **do manifesto**, não pelos valores calculados dos arquivos recuperados. O trecho é o procedimento de recomposição de bytes, não um novo auditor.

<!-- SEGMENT_ASSEMBLY_BEGIN -->
```python
import base64, hashlib, json, sys, zlib
from pathlib import Path
sha = lambda b: hashlib.sha256(b).hexdigest()
index_sha, bootstrap_sha = sys.argv[1:]
idx = Path('fragments.json').read_bytes()
if sha(idx) != index_sha:
    raise ValueError('SHA-256 do índice divergente')
i = json.loads(idx)
parts = i['parts']
if i['schema'] != 'gd-segments-2.0' or i['encoding'] != 'base64+zlib' or i['sha256'] != bootstrap_sha:
    raise ValueError('Índice incompatível')
if not parts or [p['file'] for p in parts] != [f'fragment_{n:02d}.md' for n in range(1, len(parts)+1)]:
    raise ValueError('Ordem ou inventário inválido')
if {p.name for p in Path('.').glob('fragment_*.md')} != {p['file'] for p in parts}:
    raise ValueError('Inventário local divergente')
chunks = []
evidence = []
for p in parts:
    b = base64.b64decode(Path(p['file']).read_bytes().strip(), validate=True)
    actual = sha(b)
    if len(b) != p['size'] or actual != p['sha256']:
        raise ValueError('Fragmento divergente: '+p['file'])
    chunks.append(b)
    evidence.append({'file': p['file'], 'size': len(b), 'sha256': actual})
packed = b''.join(chunks)
if len(packed) != i['packed_size'] or sha(packed) != i['packed_sha256']:
    raise ValueError('Bloco comprimido divergente')
dec = zlib.decompressobj()
raw = dec.decompress(packed, i['size']+1)
if not dec.eof or dec.unused_data or dec.unconsumed_tail:
    raise ValueError('Compressao invalida ou tamanho excedido')
if len(raw) != i['size'] or sha(raw) != bootstrap_sha:
    raise ValueError('Bootstrap final divergente')
with Path('portable_gate.py').open('xb') as f:
    f.write(raw)
with Path('fragment_recovery.json').open('x', encoding='utf-8') as f:
    json.dump({'schema': 'gd-fragment-recovery-2.0', 'index_sha256': sha(idx),
               'bootstrap_sha256': sha(raw), 'bootstrap_size': len(raw),
               'packed_sha256': sha(packed), 'packed_size': len(packed),
               'fragments': evidence, 'host_attestation': False,
               'scope': 'recomposicao local; nao comprova execucao do gate'}, f, indent=2)
print('OK', len(evidence), len(raw), sha(raw))
```
<!-- SEGMENT_ASSEMBLY_END -->

5. Execute `python portable_gate.py --verify-payload`. Somente após saída efetivamente positiva e conferência dos três hashes com `runtime_bootstrap.core_files_sha256`, execute `python portable_gate.py DOCX_FINAL --output-dir PASTA_NOVA --profile PERFIL_TECNICO` (demais opções aplicáveis mantidas, inclusive `--bookmark-pages` quando houver mapa independente). Não modificar o DOCX na auditoria. Preserve o código de retorno e os relatórios realmente produzidos. Em caso de bloqueio estrutural, o orquestrador pode parar antes de criar `verification.json`; nesse caso não inventar relatório nem declarar reauditoria realizada. A falha estrutural não é falha de transporte.
6. Entregue `fragment_recovery.json`, `bootstrap.json`, `audit.json`, `execution.json` e `verification.json` se produzido, junto com identificação do mecanismo realmente utilizado. Conservar o bootstrap para reúso validado nesta conversa/runtime, conforme seleção de rota. A evidência de recomposição não prova por si só o acesso aos recursos do host, a execução do gate ou aprovação integral. Em caso de falha de transporte, registrar os fragmentos verificados, o ponto exato da falha e o mecanismo alternativo efetivamente usado. Sem ambiente de escrita/execução, a alternativa é inaplicável.

### Manutenção do pacote

`python scripts/rebuild_portable_gate.py --write` (somente quando o bootstrap oficial mudar), depois `python scripts/rebuild_segmented_gate.py --write`, e `python scripts/verify_package.py --strict-dir-name`. O verificador confere o inventário, conteúdo e metadados segmentados em relação ao bootstrap original. Nunca editar fragmentos manualmente. Todos os hashes devem ser sincronizados com a distribuição correspondente. Não editar manualmente os recursos derivados.
