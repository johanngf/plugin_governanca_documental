# Gate formal do DOCX — identificação da capa e evidência reproduzível

Este documento é **orientação operacional de implementação** da Skill, não fonte normativa. Aplicar as quatro fontes canônicas do pacote; a regra de separação de papéis provém da seção 11.2 da Padronização vigente.

**Correspondência fonte/perfil:** resolver `audit_profile_mapping` no manifesto vigente e conferir o papel `padronizacao`, versão e hash vinculados, razão da compatibilidade e identidade técnica suportada. Usar o identificador técnico explícito; nunca inferir um perfil a partir da versão do DOCX normativo. Em exemplos, substituir `PERFIL_TECNICO` pelo valor resolvido. Ausência, divergência ou perfil desconhecido bloqueiam a execução institucional dependente; não usar `none` como fallback.

## Capa e identificação

Na **capa padronizada**, conferir dois campos separados:

- `Responsável pelo documento`: pessoa/unidade com ownership institucional (não presumir solicitante como responsável).
- `Autoria`: responsável intelectual pelo conteúdo, não a própria IA. Se não houver atribuição comprovada, registrar literalmente a falta de informação, de modo claro, em vez de criar pessoa fictícia.

`Coautoria`, colaboração, revisão e aprovação permanecem condicionais às regras normativas. Não tratar o simples preenchimento de rótulos como verificação da identidade real nem como autorização de publicação. Templates específicos legitimamente prevalentes exigem análise de suas próprias exigências e registro explícito do desvio da capa padrão.

## Comandos e trilha de execução para capa padronizada

Siga primeiro a seleção automática em `docs/EXECUCAO_PORTATIL.md`. Para scripts diretos íntegros, execute **depois da última materialização** e em um diretório de saída que ainda não exista. Use `--diagnose` somente se necessário para resolver capacidade ainda não verificada; não é execução do gate:

```bash
python scripts/run_gate.py /caminho/documento-final.docx --output-dir /caminho/evidencias-novas --profile PERFIL_TECNICO --context-record CONTEXTO_JSON
```

A pasta registra `audit.json`, `execution.json`, `verification.json` quando efetivamente produzido e logs disponíveis. Em falha precoce, não inventar relatório nem declarar reauditoria executada. `execution.json` registra a ordem local `document_frozen → audit_started → audit_finished → audit_report_persisted → verification_started → verification_finished → document_hash_reconfirmed`. Os hashes do DOCX inicial e final precisam coincidir. A ordem registrada por um processo local **não é trilha auditável do host nem prova independente da anterioridade à entrega**.

O comando executa o verificador em modo **estrito**, que reabre o DOCX e reexecuta as verificações objetivas do auditor empacotado; não confia somente nos campos do relatório. A verificação da capa padrão é obrigatória por padrão. O código de saída `0` do orquestrador/ bootstrap com entrega padrão exige relatório JSON válido, `ok: true`, reauditoria efetiva e bem-sucedida, hashes/perfil/capa coerentes e consolidação sem inconsistência impeditiva. Significa **exclusivamente** que a auditoria estrutural parcial passou e a entrega local foi gerada; não significa liberação institucional. Documentos com erros são bloqueados, e auditoria impossível é classificada como não verificável.

### Consolidação e esquemas de evidência (0.4.3)

`gd-gate-verification-2.0`: `report_sha256` é o hash dos bytes de `audit.json`; `reported_artifact_sha256` é o hash do DOCX declarado pela auditoria; `artifact_sha256` é o hash do DOCX conferido. Evidências anteriores sem esse identificador conservam a semântica histórica: `report_sha256` era o hash do DOCX declarado; consultar o evento `audit_report_persisted.audit_sha256` para o hash do relatório. Não reinterpretar os registros antigos nem convertê-los em nova execução. Os diagnósticos históricos permanecem interpretáveis no seu escopo. Novas evidências registram `profile` (identificador solicitado) e `technical_profile` (identidade estável resolvida); aliases equivalentes não dispensam cobertura exigida. `gd-gate-execution-2.0` registra hashes dos relatórios e scripts, a ordem efetiva, e distingue existência de JSON de reauditoria efetiva. Retorno zero do subprocesso sem evidência válida não aprova. `ok: false` ou retorno 1 bloqueiam; ausência/inconsistência de evidência positiva torna o resultado não verificável.

`summary.json` é derivado dos relatórios reais; registra estados, contagens, achados, cobertura resumida (inclusive `prose_typography` sem lista de ocorrências), hashes, tempos e inconsistências. A declaração de fontes/perfil, quando disponível, fica em `normative_context`, com sua origem e limites. Os relatórios oficiais permanecem disponíveis e não são substituídos pelo resumo. Se a consolidação encontrar divergência posterior, o estado efetivo do resumo pode ser `not_verifiable` mesmo quando a trilha de execução registra aprovação parcial; não promover estado nem reescrever trilha histórica. Consultar os detalhes quando necessário, especialmente para interpretar advertências e exceções. Inventário `evidence_sha256.txt` cobre os arquivos da pasta de evidências exceto ele próprio. O ZIP irmão contém esses arquivos, não o DOCX; entregar DOCX separadamente. O recibo externo `.delivery.json` registra hash, inventário, quantidade e tempo de empacotamento/validação, sem auto-hash. Falhas da entrega não equivalem a defeito estrutural comprovado; preservar arquivos parciais existentes e declarar o bloqueio de entrega. Não repetir auditoria só para criar ZIP.

Para auditoria manual dos dois componentes, quando o orquestrador estiver indisponível:

```bash
python scripts/audit_docx.py /caminho/documento-final.docx --profile PERFIL_TECNICO --check-cover-identification --report /caminho/gate-final.json --json
python scripts/verify_gate_evidence.py /caminho/documento-final.docx /caminho/gate-final.json --require-cover-roles --expected-profile PERFIL_TECNICO
```

Um template específico **legitimamente excepcional** pode ser auditado com `--no-standard-cover --cover-exception-reason "referência ao template e justificativa"` na primeira sequência. Isso **não** aprova os papéis da capa: o registro assinala `pending_cover_exception_review`, exige a conferência formal separada do template e retorna código não zero. Nunca usar como atalho para ignorar omissões de campos.

**Anexar DOCX e evidências reais**. Não reutilizar relatório de uma execução anterior, não sobrescrever pastas e não editar o DOCX após o gate sem nova auditoria.

## Auditor independente

Um auditor tecnicamente equivalente pode ser usado quando o `audit_docx.py` não estiver acessível ou outra implementação for necessária. Nesse caso, produzir relatório JSON exportável com os mesmos campos essenciais do auditor empacotado:

- `artifact_sha256`: SHA-256 calculado **sobre os bytes do DOCX final realmente inspecionado**.
- `auditor` ou `auditor_version`: ferramenta e versão/identificação verificáveis, não substituídas por texto genérico não demonstrado.
- `profile`: perfil ou regras efetivamente verificadas; **não declarar perfil institucional se a ferramenta não cobriu esse perfil**.
- `ok`: booleano relativo ao escopo concreto executado; `issues`: lista de objetos com `severity` e diagnóstico; `gate_limits` ou `limitations`: lista dos limites.
- `cover_roles` (capa padrão): `checked`, `metadata_table_found`, `responsavel_present`, `autoria_present`, `separate_fields`, `values_present` e `method`. Registrar apenas verificações realmente realizadas; não transcrever status positivos de um exemplo. A conferência deve ser feita contra a capa do DOCX.

Validar `python scripts/verify_gate_evidence.py DOCX JSON --require-cover-roles --expected-profile PERFIL_TECNICO`. O script rejeita hash divergente, ausências, perfil incompatível, erros reportados **e** defeitos detectados por nova auditoria do DOCX. Se o auditor independente cobriu apenas regras selecionadas, não nomear seu perfil como o perfil institucional integral: o gate será parcial/pendente até que uma ferramenta adequada reavalie a cobertura faltante. A reauditoria continua parcial em OOXML, não autentica a origem histórica do JSON nem substitui os demais gates. Quando o host impedir o export ou a verificação técnica, declarar a limitação e não afirmar gate aprovado.

## Liberação

Separar no relato final: (1) execução do auditor com JSON e hash, (2) verificação documental da capa e sua atribuição, (3) validação visual de todas as páginas, (4) gate de conteúdo e decisão institucional, (5) limitações. Não confundir `ok=true` parcial com liberação institucional. Registrar a ordem das operações com logs do ambiente quando disponível; **timestamp autodeclarado não comprova, por si só, anterioridade à entrega**.

## Orientação de página — Padronização vigente

Registrar junto à evidência operacional a configuração adotada, a fonte ou decisão do solicitante que autoriza paisagem integral ou mista e as seções afetadas. Não inferir aprovação humana a partir do DOCX ou de um resultado `ok:true`. Quando uma alternativa ao retrato for recomendada e não estiver previamente definida, a materialização dependente permanece pendente até a decisão; partes independentes podem prosseguir. Para templates específicos, registrar a regra aplicável e verificar as propriedades substituídas. Os perfis r3–r5 examinam dimensões e orientação das seções efetivas e a largura de tabelas fixas simples no corpo com dimensões expressas; não cobre toda a composição, tabelas aninhadas, flutuantes, autofit, multicolunas ou validação XSD integral. Margens, cabeçalhos, rodapés, numeração contínua e Sumário devem ser conferidos pelos gates pertinentes.

### Evidência de tipografia em células

O objeto `cell_typography` registra trechos examinados por papel, trechos não resolvidos e tabelas com conteúdo não classificado, quando um perfil institucional é acionado. A reauditoria repete a verificação sobre o DOCX, não confia nesse objeto autodeclarado. Erros `cell_effective_font_size`, `cell_effective_font_name` e `cell_style_role_mismatch` bloqueiam a aprovação automatizada. Advertências `cell_typography_unresolved`, `cell_role_unresolved`, `cell_role_styles_inconsistent` e `cell_role_style_definition` exigem exame conforme escopo; não substituem a inspeção visual e semântica. Não declarar cobertura completa quando houver papéis ou propriedades não resolvidos.

### Geometria de figuras — perfis r4 e r5

`graphics.alignment` informa diagnósticos declarativos por ocorrência e cobertura. A reauditoria compara esse objeto; `rendered_geometry_verified` permanece falso no auditor. Advertências de distâncias ausentes/não nulas/assimétricas ou recuo assimétrico exigem avaliação contextual, não provam deslocamento. Contextos complexos não resolvidos exigem inspeção. Excesso de largura inequivocamente calculável é erro formal no escopo suportado. A geometria visual deve ser conferida separadamente: vincular ao SHA-256 do DOCX, figura/página, renderizador/versão, limites horizontais de referência e figura, diferença de centros, método e precisão. A evidência não deve alegar compatibilidade em ambiente não testado.

## Proveniência da rota de execução

A seleção automática e a integridade da rota seguem `docs/EXECUCAO_PORTATIL.md` e não alteram o gate. Preservar `bootstrap.json` quando produzido, os relatórios oficiais e `transport_timing.json` quando instrumentado. Identificar a rota efetiva (`project_auxiliary`, reúso, scripts diretos, integral ou segmentada), rejeições e transferências efetivamente realizadas. Hash e validação de payload não comprovam execução do gate; só a nova execução e a reauditoria do DOCX atual podem evidenciar a parcela estrutural. Ausência de auxiliar não é defeito do documento e não autoriza reduzir cobertura. O auxiliar não é fonte normativa.

## Diagnóstico, perfil e reparo focalizado

- **Revalidar cada achado antes de corrigir.** Para cada defeito candidato, registrar local/elemento, observação verificável, parâmetro canônico aplicável e consequência. Não executar alterações guiadas apenas por descrição anterior, relatório herdado ou conjectura da IA. Se a regra depende de fonte específica indisponível, bloquear apenas a parte dependente.
- **Separar categorias**: `erro estrutural comprovado`, `divergência formal em perfil normativo aplicável`, `suspeita que exige confirmação`, `limitação de verificação` e `melhoria opcional`. Uma oportunidade de melhoria não autoriza mudar um documento em correção restrita.
- **Auditoria automatizada é parcial**: `audit_docx.py` agora verifica, adicionalmente, identificadores de estilo duplicados, duplicações de `w:outlineLvl`, ordem de `w:tblPr`, sombreamento `w:shd` sem `w:val`, perfis tipográficos (quando explicitamente acionados), campos complexos que atravessam parágrafos e valores de cache `PAGEREF` **apenas se** houver mapa de páginas verificado por método independente. A ausência de `TOC`, isoladamente, não constitui desconformidade; a presença de `TOC` não comprova sua atualização em Word/Word para Web.
- **Perfil tipográfico como escolha explícita**: usar `--profile PERFIL_TECNICO` somente depois de verificar que não há template ou fonte específica legítima substituindo aqueles parâmetros. O perfil `none` é apenas estrutural e não equivale à aprovação do documento perante a norma.
- **Campos e paginação**: sem mapa externo de âncoras/páginas validado, a auditoria de `PAGEREF` confirma existência e estrutura, mas **não** a correção dos números gravados. A partir de renderização inspecionada, o executor pode fornecer `--bookmark-pages mapa.json` e preservar a proveniência dessa verificação; resultados de renderizador local não comprovam o comportamento de atualização no Word.
- **Mudança mínima e versionamento**: qualquer alteração deve estar justificada pelo defeito confirmado ou por exigência normativa aplicável. Em documento versionado, considere a regra de Controle de Revisão; se o pedido de preservação integral entrar em conflito material com a atualização exigida, explicite a incompatibilidade e solicite decisão sobre a parte afetada, sem editar silenciosamente nem declarar integral conformidade.
- Para **auditoria cega** (BT-04), executar primeiro o auditor sobre o arquivo original e confrontar os achados estruturais com os dados realmente presentes e as normas. Sem binário acessível, bloquear somente a conclusão estrutural afetada. Revalidar cada correção, não inventar irregularidades tipográficas.
- Para **DOCX novo com tabela** (BT-01), construir `w:tblPr` na sequência `CT_TblPrBase` e auditar após a materialização. Se houver inversões confirmadas, preferir corrigir a rotina que as produz e gerar novamente o artefato. Como auxílio **opcional** quando `lxml` estiver presente, `python scripts/normalize_docx_tables.py original.docx --output novo.docx --json` cria uma cópia alterando **somente a ordem de propriedades de `w:tblPr` em `word/document.xml`**. O utilitário recusa propriedades duplicadas ou desconhecidas e não resolve `w:shd` sem `w:val`; esses casos exigem avaliação própria. Após a correção, auditar, comparar escopo, renderizar e rever controles documentais (inclusive versionamento quando aplicável). Não usá-lo automaticamente em fontes normativas vigentes.
- Conferir a ordem interna das propriedades `w:pPr`, inclusive em quebras de seção (`w:sectPr` após `w:pStyle` e `w:rPr`), em estilos e nas partes Word pertinentes. Usar a sequência prevista pelo esquema; não confundir com a posição externa de `w:pPr` dentro de `w:p`. Não reordenar extensões desconhecidas automaticamente.
- Na capa padronizada, verificar os afastamentos da seção 6 da Padronização. Os 12 pt entre metadados e Natureza do material devem separar os componentes externamente; não substituir por espaçamento antes do rótulo dentro da caixa. Verificar também a separação da linha institucional inferior e demais distâncias normativas na renderização. Verificar também o afastamento externo quando o editor fundir os componentes em uma linha mesclada; o detector automatizado (H-08/H-09) é restrito: não mede distâncias renderizadas nem certifica outras composições.
- Em auditoria ou correção localizada, reauditar todas as ocorrências comprovadas no arquivo final, distinguir resolvidas, persistentes e novas; registrar local e evidência de cada uma. Não ampliar correção sem autorização. Mesmo que a correção solicitada passe, manter bloqueada a liberação integral se outros defeitos comprovados persistirem. Não considerar uma auditoria parcial equivalente à cobertura do auditor oficial sem comprovação.
- Em referências `REF` de legendas, verificar o alcance real do bookmark e a identificação referenciada, não apenas a existência do nome. Um destino contendo somente o rótulo sem seu número é incompleto; referências específicas somente ao número completo ou ao título completo são legítimas quando adequadas ao contexto. Bookmarks genéricos não são tratados como legendas. Caches e atualização efetiva no editor continuam sujeitos à verificação aplicável.

Os perfis técnicos de Carta (r1/r2) e A4 anteriores (r3/r4) são históricos nesta distribuição; identificar a equivalência histórica em `docs/NOTAS_TECNICAS.md`. Identificar a versão vigente na materialização e a finalidade da avaliação, sem aplicar novas exigências retroativamente nem aprovar pelo perfil incorreto. O perfil `none` não equivale a conformidade normativa. Para capa padrão, ausência, duplicação e valor vazio são erros bloqueantes; a identidade real dos valores exige evidência própria. Entregar DOCX e JSON exportável da auditoria e, quando produzidos, os registros de execução, verificação, bootstrap, transporte e demais evidências, também em falha, com o status explícito. Relato herdado, prosa ou hash avulso não substitui execução verificável. Se não for possível obter ou verificar a evidência, não aprovar o gate nem a liberação dependente.

### Composição vertical — perfil r5

`vertical_spacing` registra transições identificadas no fluxo principal, valores declarados resolvidos (twips), origem, parâmetro esperado, estado e limites. `rendered_spacing_verified` é sempre falso. Erro inequívoco bloqueia; propriedades concorrentes compatíveis não constituem erro. Parágrafos estritamente vazios com afastamento positivo explícito interpostos entre componente e legenda identificados são erros; outras associações separadas por parágrafos vazios, estilos/numeração não resolvidos, objetos flutuantes e transições complexas exigem avaliação contextual; não presumir finalidade artificial apenas pela ausência de texto. A reauditoria compara integralmente o diagnóstico. Verificar todas as páginas para associação, separação e consistência, inclusive tabelas sem fonte; medir quando inconclusivo. Perfis r1–r4 preservam a lógica histórica; não os usar para aprovar materialização que requer r5.

### Evidência de tipografia da prosa (perfil r5)

No perfil técnico `institutional-r5`, `prose_typography` registra escopo, contagens, exclusões, ocorrências por índice do fluxo principal e propriedades com origem, valor esperado e estado. `prose_alignment_mismatch`, `prose_first_line_indent_mismatch` e `prose_line_spacing_mismatch` são erros quando a divergência é resolvida. `prose_typography_unresolved` e `prose_main_flow_unresolved` exigem avaliação contextual. O controle não cobre todos os papéis/estruturas aninhadas, nem prova justificação renderizada; `rendered_typography_verified` deve ser false. A reauditoria compara o objeto integralmente; relatórios históricos anteriores à cobertura de prosa são históricos, não reutilizáveis como gate atual. Perfis r1–r4 não recebem este controle. Inspecionar visualmente prosa e transições de página no ambiente de consumo, sem inferir conformidade visual a partir da propriedade declarada.
