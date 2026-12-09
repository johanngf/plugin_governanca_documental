# Notas técnicas históricas — origem na candidata 1.1.0-rc.4

Documento de engenharia **não normativo**. As fontes canônicas permanecem os quatro DOCX em `references/normativas/`.

## Verificações implementadas

- Duplicidade de `w:style/@w:styleId` em `word/styles.xml`.
- Duplicidade de `w:outlineLvl` em um mesmo `w:pPr`.
- Ordem dos elementos reconhecidos em `w:tblPr` conforme a sequência de `CT_TblPrBase` (incluindo `tblBorders` antes de `tblLayout`/`tblLook`).
- Presença de atributo obrigatório `w:val` em `w:shd`.
- Integridade básica de bookmark/âncora, `w:pPr` no início, campos complexos (inclusive TOC que cruza parágrafos) e `PAGEREF`.
- Comparação opcional de cache `PAGEREF` com mapa produzido por verificação independente de páginas (`--bookmark-pages`).
- Perfil formal opcional `--profile institutional-v3.5` (alias legado `institutional-v3.4`) para estilos `Normal` e `Heading1`/`Heading2`/`Heading3`, incluindo nomes e tamanhos de fontes, e formato Carta/Letter. A seleção exige avaliação de templates específicos.

**Não implementado:** validador integral OOXML/XSD, renderização incorporada, atualização real de TOC, testes no Word para Web, validação de todos os campos PAGE/NUMPAGES armazenados, aplicação de correção e certificação institucional. Nenhum resultado `ok: true` substitui os gates da governança.

## Rastreamento das verificações externas

Consulta em 13/11/2026, para verificar a base de duas regras estruturais utilizadas no script:

- `CT_TblPrBase`/`CT_TblPr` — sequência de filhos de propriedades de tabela, incluindo `tblBorders` antes de `tblLayout` e `tblLook`:
  https://c-rex.net/samples/ooxml/e1/part4/OOXML_P4_DOCX_tblPr_topic_ID0EFWLR.html
- `CT_Shd` — declara `w:val` com `use="required"`:
  https://c-rex.net/samples/ooxml/e1/part4/OOXML_P4_DOCX_shd_topic_ID0EGNAR.html

Essas referências descrevem fragmentos do esquema OOXML, sem substituir teste contra o esquema completo e sem representar afirmação de homologação do artefato.

## Regressão sobre o material recebido

Mapa de páginas utilizado apenas durante a regressão local (não distribuído como fonte autoritativa): `sec01` a `sec04` = página 3; `sec05`, `sec06`, `rev`, `refs` = página 4. Confrontado com renderização local de 4 páginas. A atualização em Word/Word para Web não foi testada.

- **PT-05 original:** duplicidade `TOCHeading`, 3 `outlineLvl` duplicados, 4 caches PAGEREF inconsistentes; adicionalmente 3 tabelas com ordem incorreta e 23 `w:shd` sem `w:val`.
- **PT-06 corrigido:** duplicidades removidas e 4 caches comparados corretos; 3 tabelas e 23 `w:shd` continuam pendentes; a presença de `TOC` não comprova sua regeneração.
- **PT-01:** perfil institucional acusa página A4 e divergências tipográficas; não é uma verificação de acionamento automático da Skill.

## Descoberta independente — quatro fontes originais (histórico, antes do saneamento)

O auditor também encontrou situações estruturais na materialização DOCX das normas vigentes, **sem qualquer alteração nos seus arquivos**:

| Fonte | `w:shd` sem `w:val` | Tabelas com ordem de `tblPr` divergente |
|---|---:|---:|
| Qualidade 1.2 | 16 | 13 |
| Padronização 3.4 | 21 | 11 |
| Contrato 0.7 | 19 | 11 |
| Modelo Formal 0.4 | 348 | 27 |

Esses achados não alteram a autoridade institucional das fontes nem implicam autorização para substituir documentos normativos. Requerem um **trabalho separado de saneamento formal**, com preservação de conteúdo, rastreabilidade e validação cruzada. A candidata não foi homologada para distribuição geral.

## Evolução dirigida BT-01/BT-04 (17/11/2026)

- **BT-01 (geração):** acrescentado `scripts/normalize_docx_tables.py` como reparo auxiliar *somente para `word/document.xml`*, exigindo `--output` e preservando a origem. O mecanismo reorganiza `w:tblPr` conforme a sequência conhecida. Em caso de filhos desconhecidos ou duplicados, **recusa** o reparo; não tenta substituir uma validação XSD completa. Recomendação primária: corrigir a rotina de geração. Reexecutar auditoria, gates e comparação do arquivo resultante.
- **BT-04 (auditoria):** tornou-se obrigatório executar o auditor disponível sobre o DOCX efetivo antes do parecer/liberação. `audit_docx.py --report` grava JSON com hash SHA-256 e classe de limitações. A mera leitura do script e a ausência de erros no subconjunto auditado **não** aprovam por si os gates semântico, visual, formal completo ou consumidor.
- **Reprodutibilidade:** scripts e testes de regressão verificam os defeitos reais da amostra original e a correção de ordenação das três tabelas BT-01. `lxml` é dependência **opcional do reparador**, não do auditor (que usa biblioteca padrão). Se indisponível, não executar reparo automatizado nem declarar sucesso.
- **Fontes canônicas:** os quatro DOCX e transcrições derivadas são mantidos idênticos à candidata anterior. Seus achados estruturais preexistentes continuam pendentes de processo separado, sem retificação silenciosa.
- **Rastreabilidade técnica externa** (verificação dirigida em 17/11/2026): sequência de `CT_TblPrBase` https://schemas.liquid-technologies.com/officeopenxml/2006/ct_tblprbase.html ; atributo obrigatório `CT_Shd/@w:val` https://schemas.liquid-technologies.com/officeopenxml/2006/shd.html . São fontes explicativas de esquema, não certificação integral.

## Atualização normativa e versionamento 1.1.0-rc.3 — 17/11/2026

- Após autorização humana de versionamento, os quatro DOCX passaram para Qualidade v1.3, Padronização v3.5, Contrato v0.8 e Modelo Formal v0.5. O saneamento estrutural OOXML foi realizado previamente em cópias, com evidência de preservação textual e visual; esta etapa acrescentou capa, histórico e referências de rastreabilidade.
- Apenas uma versão de cada fonte está empacotada em `references/normativas/`. Derivados `.md` foram regenerados, e o `manifest.json` registra os hashes finais.
- O perfil `institutional-v3.5` verifica os mesmos parâmetros tipográficos do perfil v3.4, pois a v3.5 não alterou esses parâmetros. `institutional-v3.4` permanece como alias para a bateria histórica, sem pretender aplicar versões diferentes.
- Limitações: validador OOXML parcial; 14 páginas no Contrato v0.8 em razão do novo histórico, com Referências iniciadas em página própria e Sumário ajustado; sem teste na instalação do plugin em host externo nem atualização efetiva de campos em Word para Web nesta revisão.
- As irregularidades descritas na seção histórica anterior foram corrigidas nas quatro novas fontes; não representam achados abertos nas revisões presentes. O pacote permanece candidato até validação de ativação e liberação do ciclo institucional.

## Refinamento dirigido BT-01 — candidata 1.1.0-rc.4

- Mantidas integralmente as quatro fontes canônicas Qualidade 1.3, Padronização 3.5, Contrato 0.8 e Modelo 0.5, com hashes originais intactos.
- `audit_docx.py --check-cover-identification` verifica na tabela de metadados da capa padronizada a presença de **dois campos distintos**: `Responsável pelo documento` e `Autoria`, com valores não vazios. Essa análise é opt-in porque templates institucionais específicos podem adotar composição diferente. A verificação não identifica pessoas nem certifica a autoria intelectual ou aprovação.
- `verify_gate_evidence.py` rejeita relatório JSON sem campos essenciais, com SHA divergente, com `ok=false`, com erros reportados, ou com evidência incompleta de identificação de capa quando ela é exigida. Pode validar um relatório de auditor independente somente após sua normalização fiel para o esquema declarado. Não autentica logs nem prova ordem temporal do gate.
- A Skill instrui a entregar o relatório JSON ao lado do DOCX; uma resposta textual dizendo que auditou não constitui evidência suficiente. Não autoriza afirmar resultados de ferramentas indisponíveis.
- Regressões dirigidas: BT-01 da terceira bateria deve falhar por dois papéis ausentes; BT-05 aprovado anteriormente deve passar na conferência de presença dos papéis, mantendo avisos conhecidos sobre campos que requerem validação independente.

## Revisão 1.2.0-rc.1 — 24/11/2026

- Padronização 3.6 candidata: A4 retrato como padrão; paisagem ou orientação mista mediante decisão já estabelecida ou aprovação prévia fundamentada.
- Perfil `institutional-v3.6` é o padrão do orquestrador e do bootstrap; os perfis 3.4 e 3.5 continuam disponíveis apenas para auditoria histórica. O auditor direto mantém perfil `none` por padrão para não impor parâmetros quando templates específicos prevalecerem.
- A4 em twips: 11906 × 16838 (retrato), inverso em paisagem; tolerância de 2 twips apenas para arredondamentos de serialização, sem tolerância estética. A orientação omitida é interpretada como retrato.
- Largura de tabelas fixas de primeiro nível em seções simples: análise conservadora das dimensões explicitadas e do recuo; não substitui renderização nem verifica todas as formas de posicionamento.
- Outras três normas e transcrições preservadas byte a byte; referências a 3.5 são históricas e não concorrentes.
- A aprovação de uma orientação é decisão operacional; não pode ser autenticada por auditoria isolada.

## Revisão 1.2.0-rc.2 — consistência tipográfica em células

O auditor verifica fonte e tamanho efetivos de texto latino para os quatro papéis reconhecidos em células. Contexto da capa, cabeçalhos explicitamente marcados e nomes de estilos reconhecidos permitem classificar papéis sem inferir o papel a partir do tamanho observado. Resolve propriedades diretas de run, estilos de caractere, estilo de parágrafo (inclusive padrão e basedOn) e defaults de documento, com resolução de fontes de tema latino quando disponível. Não confunde propriedades do marcador de parágrafo com o run existente. Divergências comprovadas de fonte/tamanho e de papel aplicado são erros; definições de estilos divergentes e estilos diferentes para o mesmo papel são advertências para análise. Não se tenta resolver integralmente a cascata Word, incluindo formatação condicional de tabela, numeração, scripts complexos e elementos não reconhecidos: nesses casos emitir limitações e exigir revisão. Caixas de destaque sem papéis identificáveis não são presumidas como tabelas de dados. Peso, cor e layout continuam sujeitos à verificação formal. O perfil v3.6 mantém A4; os perfis históricos mantêm Carta, mas recebem a nova cobertura tipográfica. A melhoria não altera nenhuma fonte normativa.


## Revisão 1.2.0-rc.3 — saneamento de fontes

Qualidade 1.4 e Contrato 0.9 candidatos corrigem, respectivamente, 3 e 16 ocorrências de tamanho efetivo em células, preservam regras e histórico e adotam A4 retrato. Sumários atualizáveis, identificação, referências e hashes atualizados. Padronização 3.6 e Modelo Formal 0.5 permanecem byte a byte idênticos aos da rc.2. O Modelo mantém materialização histórica Carta. Nenhuma alteração de critérios do auditor; apenas identificação da nova revisão e regeneração do payload. Homologação no host e aprovação das fontes pendentes.
 A inspeção manual corrigiu também a distinção tipográfica do bloco Gate de qualidade (Qualidade, tabela 12). Os 73 testes de regressão passaram em lotes; foram verificados 60 campos PAGEREF nas novas revisões.

## Revisão 1.2.0-rc.4 — classificação semântica e saneamento formal

Padronização 3.6 candidata define classes semânticas e bloco técnico/diagrama textual (Courier New 8,5 pt). Qualidade 1.4 e Contrato 0.9 candidatos recebem estilos identificáveis; Modelo Formal 0.6 candidato preserva estados, transições e invariantes de 0.5, com A4 e Sumário atualizável. A seção 8.4 da Padronização consolida as regras de blocos técnicos. O auditor reconhece papéis semânticos em células e parágrafos explícitos no corpo, não infere papel pela fonte/tamanho e mantém advertências de incerteza. Verifica peso quando determinado sem ambiguidade para rótulos, cabeçalhos, código, diagrama e legenda; não resolve todos os casos de peso, cor, cascata condicional, espaçamento, layout e conteúdo aninhado. Os perfis históricos continuam disponíveis. A conformidade semântica da classificação e as decisões de orientação exigem inspeção própria. As quatro fontes passam no escopo auditado em A4; 119 caches PAGEREF conferidos na renderização local. Atualização de TOC no Word permanece pendente. Nenhuma vigência ou liberação institucional antecipada.

## Revisão focalizada rc.5

Ordem interna de `w:pPr` (sequência CT_PPr, conferida na implementação python-docx) e detector restrito de afastamento interno indevido na capa H-08. A validação é parcial: não mede layout nem verifica XSD integral. H-07 permanece fora do escopo por decisão do solicitante.

## Consolidação rc.5 — 25/11/2026

Saneadas 11 inversões internas de w:pPr nas quatro fontes candidatas; preservados estados e transições. Qualidade 1.4 e Padronização 3.6 complementadas com critérios de glossário condicional, avaliação obrigatória de aplicabilidade e materialização padronizada. H-08 e H-09 originais bloqueados, respectivamente por afastamento interno e três divergências tipográficas mais uma inversão w:pPr. 89 testes distintos aprovados em lotes. Quatro advertências de atualização de TOC no Word mantidas; H-07 excluído por decisão do solicitante. Homologação no host pendente.


## Promoção estável — 30/11/2026

Plugin 0.3.0 / Skill 1.2.0. Quatro fontes aprovadas; registros administrativos atualizados, regras preservadas. Regressão local: 140 testes em 13 módulos. Quatro auditorias parciais sem erros, oito advertências de atualização de campos no Word; 125 caches confrontados com mapas preservados. D-00 demonstrou recuperação e execução do gerador oficial no host; D-01/D-02 usaram alternativas, D-03 parcialmente demonstrado com controle local complementar. H-07 excluído. O transporte dos scripts varia por host. A distribuição não substitui os gates nem autoriza automaticamente a liberação institucional de resultados.


## Revisão 1.2.1-rc.1 — 30/11/2026

Candidata de manutenção do plugin 0.3.1-rc.1. Transporte Base64 segmentado do bootstrap oficial, gerado automaticamente e conferido por SHA-256. Os quatro DOCX aprovados, transcrições e scripts de auditoria 1.2.0 permanecem byte a byte iguais à distribuição 0.3.0. A alternativa é condicional às capacidades do host; não cria runtime nem substitui evidência de execução. Teste em chat comum e Projeto fechado pendente.

## Revisão 1.2.1-rc.2 — 30/11/2026

Candidata operacional: reúso condicionado a SHA-256 e payload, eliminação de tentativa integral redundante no mesmo contexto, transporte zlib+Base64 e registro temporal. Auditor 1.2.0 e fontes canônicas intactos. Desempenho no consumidor ainda depende de teste comparável.

## Distribuição 0.4.0 — 01/12/2026

Baseline: ZIP original 0.3.1-rc.2, verificado antes das alterações. A promoção intermediária 0.3.1 foi aprovada pelo solicitante, mas não foi materializada como pacote separado. Evolução 0.4.0 / Skill 1.3.0 / Auditor 1.3.0 / Padronização 3.7: §§ 8.5, 8.6 e 13 refinam alinhamento efetivo e verificação na apresentação final. As demais três fontes e seus espelhos permanecem binariamente idênticos. O perfil 3.7 amplia apenas diagnóstico declarativo de figuras; 3.6 permanece histórico. A auditoria não mede posição renderizada. A normalização de distâncias é orientação operacional para figuras inline centralizadas simples, não reparo universal.

Validação local: 174 testes distintos passaram (15 novos); 1 amostra histórica v3.5 indisponível foi pulada. Execução geral interrompida pelo limite de tempo; módulos restantes executados em lotes. Norma 3.7 renderizada em 16 páginas, inspeção por folhas de contato, 31 destinos PAGEREF conferidos; auditoria e reauditoria parciais sem erros, duas advertências sobre atualização de campos no Word. Amostra A com perfil 3.7: sem erros, uma advertência, reauditoria positiva. Nenhuma alegação de compatibilidade adicional com Word ou Word para Web; o documento real do incidente não foi fornecido. Bateria manual de figuras dispensada por decisão do solicitante; acompanhamento no uso real. Aprovação de implementação e versionamento não implica liberação institucional de todo artefato auditado.

Transporte zlib+Base64, seleção de rota, reúso verificado e instrumentação da RC.2 preservados. A ampliação do núcleo elevou a quantidade de fragmentos de 9 para 10 (36.840 para 39.572 caracteres Base64); a otimização adicional será tratada separadamente. Não há novo benchmark no host consumidor. Ativação do ZIP pelo usuário ainda necessária.

## Distribuição 0.4.1 — 01/12/2026

Baseline 0.4.0 verificada. Skill 1.3.1 seleciona automaticamente a rota binária do executor auxiliar opcional das fontes autorizadas do Projeto, ou reúso privado, antes de transportar texto. Nome indicado no manifesto: `Governanca_Documental_Executor_0.4.0.py`; não substituir enquanto o SHA-256 permanecer idêntico ao bootstrap vigente. Candidato divergente é rejeitado antes de executar; rotas seguintes preservadas. Nenhuma alteração nos quatro DOCX canônicos, espelhos, scripts oficiais, gerador de diagramas, bootstrap ou 10 fragmentos (39.572 caracteres). O-01 demonstrou a rota no Projeto mediante prompt explícito; a descoberta autônoma na 0.4.1 depende de teste no host.

Validação local focal: 36 testes aprovados (7 novos), 1 teste de amostra histórica externa dispensado por indisponibilidade. Amostra A reexecutada via auxiliar e scripts diretos sob perfil 3.7: relatórios de auditoria binariamente idênticos, 0 erros, 1 advertência, reauditoria positiva, DOCX preservado. Não repetida a suíte funcional integral porque os scripts e normas são idênticos à baseline. Não constitui homologação visual, interoperabilidade ou benchmark de ponta a ponta.

## Arquivo de metadados históricos — extração do manifesto 1.3.1

Registro histórico, não consultar na execução corrente; valores originais preservados, inclusive estados de candidatas que não são estados vigentes.

<!-- HISTORICAL_MANIFEST_BEGIN -->
```json
{
  "compatibility_evidence": {
    "governance_rules": "T01-T10, S01-S06, A/B/C e R01 homologados anteriormente",
    "explicit_skill_execution": "H00-H05 aprovados com auditorias de artefatos e ressalvas registradas; H00/H04 parcialmente baseados no relato do executor",
    "word_web_with_skill": "H06: navegação visível em captura; salvamento efetivo confirmado por DOCX rebaixado, com uma única alteração de texto e estrutura preservada",
    "implicit_activation": "H07 em conversa independente sem @; DOCX auditado, fontes do pacote utilizadas e usuário forneceu indicação visual de acionamento da Skill. Sem log interno do host; não garante seleção automática em outros ambientes.",
    "word_web_limitations": "Sem garantia geral de compatibilidade, nem validação completa por schema OOXML",
    "h07": "Documento Registro Inicial de Riscos na Triagem de Solicitacoes: 3 paginas; conteudo e estrutura inspecionados; 7 titulos Heading1; sem violacao w:pPr; campos PAGE/NUMPAGES; audit_docx.py aprovado. O H07 nao inclui novo teste do Word para Web.",
    "release_limitations": "Validacao OOXML parcial; fontes Arial/Calibri podem ser substituidas na renderizacao local; compatibilidade Word para Web verificada somente no cenario H06; acionamento automatico sem instrumentacao do host."
  },
  "historical_candidate_validation_rc6": {
    "status": "bootstrap_portatil_implementado_regressao_local_pendente_host",
    "baseline": "Skill 1.1.0-rc.5 / Plugin 0.2.0-rc.5",
    "change_scope": "recuperacao textual verificavel de scripts com Python disponivel; sem MCP ou rede",
    "external_word_web": "historico anterior; nao repetido nesta evolucao",
    "implicit_activation_chatgpt": "historico anterior; nao repetido nesta evolucao",
    "runtime_access": "pendente demonstracao no host consumidor"
  },
  "historical_release_validation_0_2_0": {
    "status": "stable_internal_controlled",
    "promoted_from": {
      "plugin": "0.2.0-rc.6",
      "skill": "1.1.0-rc.6"
    },
    "promoted_on": "2026-11-19",
    "change_scope": "Apenas versionamento, metadados, instruções de release e identificador do auditor; regras de auditoria e fontes normativas inalteradas.",
    "evidence": {
      "explicit_chatgpt_execution": "Demonstração em 2026-11-19: bootstrap portátil, audit.json, verification.json e execution.json reportados; verificação de hashes e reauditoria independente do DOCX final.",
      "final_docx_sha256": "bd221e5f522d70152ca0dcedb0608aae77976128358ee0d9b9e8549f857903ee",
      "implicit_chatgpt_execution": "Acesso à Skill demonstrado em projeto isolado, mas transporte completo e execução do gate portátil não comprovados naquele teste.",
      "word_web": "Evidência histórica de edição e preservação de estrutura no cenário anterior; atualização de TOC nativo não testada."
    },
    "gate_scope": "Auditoria OOXML e tipográfica parcial; nenhuma aprovação automática dos gates semântico, visual, workflow, Word para Web ou institucional.",
    "portability": "Execução dos scripts condicionada a recursos de leitura íntegra, escrita, Python e bytes do DOCX no host; em caso contrário falha fechada.",
    "host_attestation": "Não fornecida; hashes e timestamps locais não autenticam a ordem de entrega pelo host.",
    "distribution": "Pacote importável preparado, não publicado nem instalado automaticamente."
  },
  "historical_maintenance_revision": {
    "plugin_version": "0.2.1",
    "skill_version": "1.1.1",
    "date": "2026-11-19",
    "change_scope": "Adição de referência ao portal complementar no plugin, na Skill e no manifesto, sem alterações de regras, scripts, fontes canônicas ou hashes.",
    "previous_stable": {
      "plugin": "0.2.0",
      "skill": "1.1.0"
    }
  },
  "cell_typography_revision": {
    "status": "candidate",
    "scope": "Ampliação parcial da resolução de fonte e tamanho em células; sem alterações nas fontes canônicas.",
    "legacy_profiles": "Mantêm configuração Carta; cobertura tipográfica ampliada também em auditoria histórica.",
    "limitations": "Papéis ou propriedades não resolvidos exigem inspeção; não substitui cascata Word integral nem avaliação formal."
  },
  "source_sanitation_rc3": {
    "status": "candidate_pending_approval",
    "source_baseline": "0.3.0-rc.2",
    "scope": "Qualidade 1.3 -> 1.4 (3 correções); Contrato 0.8 -> 0.9 (16 correções); A4 retrato, sumários atualizáveis, referências e identificação de revisão; conteúdo normativo e histórico preservados. Inspeção manual corrigiu adicionalmente um bloco Gate de qualidade (rótulo e conteúdo separados tipograficamente).",
    "page_counts": {
      "qualidade": 10,
      "contrato-operacional": 12
    },
    "pageref_caches_verified": {
      "qualidade": 31,
      "contrato-operacional": 29
    },
    "limitations": "Inspeção visual local e auditoria parcial, Word/Word Web e validação integral XSD não executados; advertências de papéis não classificados sujeitas a inspeção. Nenhuma vigência antecipada."
  },
  "historical_rc3_validation": {
    "status": "candidate_pending_host_and_normative_approval",
    "baseline": "Plugin 0.2.2 / Skill 1.1.1",
    "change_scope": "Padronização 3.6 candidata: A4 retrato, paisagem integral/mista mediante decisão; perfil v3.6 e checkpoint.",
    "historical_sources": "Modelo Formal 0.5 preservado byte a byte; materialização Carta histórica. Padronização 3.6 preservada desde rc.1; Qualidade 1.4 e Contrato 0.9 candidatos saneados formalmente, sem mudanças nas regras.",
    "local_regression": "73 testes aprovados: 62 no lote inicial, 1 restante de hardened e 10 de portable, sem sobreposição. Execução única interrompida pelo limite de tempo. Não comprova comportamento no host.",
    "page_profile": "institutional-v3.6",
    "legacy_profiles": "institutional-v3.4 e institutional-v3.5 exclusivamente históricos",
    "normative_artifact": "Padronização 3.6 candidata, 13 páginas renderizadas; 27 caches PAGEREF conferidos contra mapa de páginas, zero erros; Word/TOC pendente",
    "orientation_checkpoint": "Recomendação e decisão humana anterior à materialização dependente quando a orientação não foi estabelecida; aprovação não inferida pelo auditor."
  },
  "semantic_component_revision": {
    "status": "candidate",
    "roles": [
      "GDComponentLabel",
      "GDComponentContent",
      "GDTableHeader",
      "GDTableBody",
      "GDCodeBlock",
      "GDTextDiagram",
      "GDCaption"
    ],
    "coverage": "20 destaques, 10 blocos técnicos/diagramas nas fontes; classificação independente da tipografia; fonte/tamanho e peso em casos inequívocos; não equivale à cascata completa do Word.",
    "model_formal": "0.5 -> 0.6; revisão exclusivamente formal, A4 e TOC nativo."
  },
  "historical_rc4_validation": {
    "status": "candidate_pending_host_and_normative_approval",
    "baseline": "Plugin 0.3.0-rc.3 / Skill 1.2.0-rc.3",
    "change_scope": "Classificação semântica de componentes, novo papel monoespaçado, Modelo Formal 0.6 com saneamento formal A4, evidência de paginação e revisão dos quatro DOCX. Nenhuma mudança nos estados e transições do Modelo.",
    "page_profile": "institutional-v3.6",
    "legacy_profiles": "institutional-v3.4 e institutional-v3.5 exclusivamente históricos",
    "limits": "Auditoria parcial; validação de atualização de TOC no Word e homologação no host pendentes. Aprovação institucional não autorizada.",
    "local_regression": "83 testes: 63 anteriores concluídos no lote geral, 10 de execução portátil em lote separado e 10 novos de componentes em lote separado; todos aprovados. A execução única foi interrompida pelo limite de tempo.",
    "pages_rendered": {
      "Diretriz_Qualidade_Construcao_Conteudo_Documental_Institucional_v1.4": 10,
      "Modelo_Formal_Workflow_Execucao_Documental_IA_v0.6": 11,
      "Diretriz_Padronizacao_Documental_Institucional_v3.6": 14,
      "Contrato_Operacional_Execucao_Documental_por_IA_v0.9": 12
    },
    "pageref_caches_verified": {
      "Diretriz_Qualidade_Construcao_Conteudo_Documental_Institucional_v1.4": 31,
      "Modelo_Formal_Workflow_Execucao_Documental_IA_v0.6": 31,
      "Diretriz_Padronizacao_Documental_Institucional_v3.6": 28,
      "Contrato_Operacional_Execucao_Documental_por_IA_v0.9": 29
    },
    "source_audit": "Quatro fontes: zero erros e somente advertência de atualização de TOC não testada no Word em cada fonte."
  },
  "historical_rc5_validation": {
    "status": "candidate_pending_host_and_normative_approval",
    "baseline": "Plugin 0.3.0-rc.4 / Skill 1.2.0-rc.4",
    "change_scope": "Glossário condicional, ordem interna de pPr, afastamento da capa e reauditoria restrita; saneamento de 11 inversões nas fontes.",
    "limits": "H-07 excluído por decisão do solicitante; atualização TOC em Word não demonstrada; auditoria parcial; execução no host condicionada.",
    "local_regression": "89 testes distintos aprovados em lotes, execução única interrompida; sem duplicar contagem.",
    "source_audit": "4 DOCX, 0 erros, 4 advertências toc_update_not_tested após mapas independentes.",
    "pages_rendered": 47,
    "pageref_caches_verified": 119,
    "sanitation_pPr": 11,
    "glossary": "avaliação condicional obrigatória no gate semântico; estrutura e inspeção no gate formal; necessidade semântica não automatizada."
  },
  "final_candidate_correction": {
    "baseline": "0.3.0-rc.6 / 1.2.0-rc.6",
    "scope": "Detecção de espaçamento interno em linha mesclada da capa e alcance incompleto de bookmark REF de legenda; quatro fontes inalteradas.",
    "status": "candidate_pending_final_normative_approval",
    "host": "H-07 excluído; transporte do bootstrap não demonstrado na bateria rc.6; não implica execução oficial no host.",
    "local_regression": "114 testes distintos aprovados: 78 registrados no lote interrompido e 36 nos quatro módulos restantes; 10 novos.",
    "source_audit": "4 fontes inalteradas, zero erros, 8 advertências relativas à atualização de TOC e SEQ/REF; 120 PAGEREF conferidos com mapas rc.6.",
    "real_samples": "H-09: afastamento interno detectado; F-06: destino REF incompleto detectado; F-02/F-03/F-05 sem erros; F-04 preserva achados preexistentes."
  },
  "historical_rc7_validation": {
    "status": "candidate_pending_host_and_normative_approval",
    "baseline": "Plugin 0.3.0-rc.5 / Skill 1.2.0-rc.5",
    "change_scope": "Legendas numeradas, fontes, referências cruzadas, listas condicionais; cobertura de auditoria parcial; adequação das quatro fontes candidatas.",
    "limits": "H-07 excluído; atualização de campos no Word não demonstrada; teste do host pendente.",
    "local_regression": "104 testes distintos aprovados; execução conjunta interrompida; módulos e caso restante concluídos separadamente.",
    "source_audit": "4 fontes: 0 erros e 8 advertências (4 TOC, 4 SEQ/REF não testados no Word).",
    "pages_rendered": 50,
    "pageref_caches_verified": 120,
    "table_captions": 24,
    "figure_captions": 9,
    "visual_scope": "Inspeção de composição em folhas de contato e páginas afetadas, não gate visual integral em escala 100%."
  },
  "rc9_validation": {
    "baseline": "0.3.0-rc.8 / 1.2.0-rc.8",
    "status": "historical_candidate_validation_completed",
    "tests": {
      "distinct_passed": 140,
      "previous": 116,
      "new": 24,
      "method": "lotes; execução conjunta interrompida após 76 sucessos, módulos restantes concluídos"
    },
    "sources": {
      "errors": 0,
      "warnings": 8,
      "pageref_checked": 125,
      "new_rendered_pages": 27,
      "visual_scope": "inspeção por amostragem, sem gate visual integral"
    },
    "diagrams": {
      "reference_figures_regenerated": 11,
      "additional_cases": 3,
      "validation": "comparação visual; não equivalência pixel a pixel"
    },
    "glossary": "M-01 e M-03: zero erros; advertência de nomenclatura; M-02 sem erros ou advertências",
    "limits": "H-07 excluído; Word e execução do gerador no host pendentes; auditoria parcial; gerador opcional.",
    "host_review": "Parecer RC.9: favorável, com ressalvas D-02 e D-03; aprovação normativa final em 30/11/2026."
  },
  "historical_rc9_candidate_release": {
    "status": "candidate_pending_host_and_normative_approval",
    "baseline": "Plugin 0.3.0-rc.8 / Skill 1.2.0-rc.8",
    "change_scope": "Diagramas gráficos institucionais; gerador opcional, auditoria parcial de figuras e classificação do glossário.",
    "limits": "H-07 excluído; atualização dos campos no Word não demonstrada; aprovação normativa e teste focal no host pendentes."
  },
  "historical_release_validation_0_3_0": {
    "status": "stable_internal_controlled",
    "promoted_from": "Plugin 0.3.0-rc.9 / Skill 1.2.0-rc.9",
    "normative_approval_date": "2026-11-30",
    "change_scope": "Promoção: metadados, registro de aprovação, identificador do auditor e payload. Sem mudança funcional ou normativa.",
    "host_evidence": "D-00: gerador oficial recuperado e executado, reprodução local com PNG/SVG idênticos. D-01/D-02: geradores alternativos; D-03 parcial com controle negativo local; D-04 aprovado.",
    "limits": "H-07 excluído; atualização de TOC, SEQ e REF no Word não demonstrada; auditoria parcial; transporte dos scripts variável no host; ativação e publicação externas não realizadas.",
    "local_regression": {
      "passed": 140,
      "modules": 13,
      "source_audits": 4,
      "source_errors": 0,
      "source_warnings": 8,
      "pageref_checked": 125,
      "rendered_pages": 52,
      "changed_pages": 8,
      "unchanged_pages": 44,
      "notes": "Comparação de renderizações antes/depois; inspeção de páginas alteradas em folha de contato; não equivale a gate visual integral nem atualização no Word."
    }
  },
  "historical_rc_0_3_1_1": {
    "status": "candidate_pending_host_validation",
    "baseline": "Plugin 0.3.0 / Skill 1.2.0",
    "change_scope": "Somente transporte segmentado e verificável do mesmo bootstrap oficial; normas, auditor 1.2.0 e payload preservados.",
    "limits": "Execução em chats comuns e projetos fechados pendente; sem mudança de autoridade, gate ou H-07.",
    "local_validation": {
      "new_tests_passed": 13,
      "previous_portable_tests_reexecuted_passed": 9,
      "previous_external_sample_test": "interrompido pelo limite de execução; não contabilizado",
      "real_samples": "A: 0 erros, 1 advertência; B: 5 erros, 1 advertência; DOCX inalterados",
      "host": "pendente; não repetir bateria geral de 140 testes nesta alteração operacional"
    }
  },
  "historical_release_validation_0_3_1_rc2": {
    "status": "candidate_pending_host_validation",
    "baseline": "Plugin 0.3.0 / Skill 1.2.0; predecessor 0.3.1-rc.1",
    "change_scope": "Reuso local validado, selecao de rota sem repeticao redundante, transporte zlib+Base64 e medicao; auditor 1.2.0 e normas intactos",
    "limits": "Desempenho ponta a ponta e transporte no host pendentes; H-07 excluido",
    "local_validation": {
      "segmented_regression_passed": 13,
      "efficiency_tests_passed": 7,
      "host": "pending",
      "full_140_suite": "not repeated; operational change only"
    },
    "host_validation_summary": {
      "decision": "Promoção 0.3.1 aprovada pelo solicitante; ZIP estável intermediário não materializado",
      "perceived_minutes": {
        "E-00_RC1": 19,
        "E-01_RC2": 12,
        "E-02_RC2": 3
      },
      "limits": "Uma execução medida por condição; sem comparação pré-plugin; ausência de regressão limitada à amostra."
    }
  },
  "historical_release_validation_0_4_0": {
    "status": "local_validation_completed_controlled_release",
    "baseline": "0.3.1-rc.2 (promoção 0.3.1 aprovada, sem artefato intermediário)",
    "scope": "Padronização 3.7 §§8.5, 8.6, 13; perfil 3.7, diagnóstico geométrico declarado, orientações de renderização; preservação das otimizações RC.2",
    "limits": "Bateria manual de figuras dispensada pelo solicitante; documento real do incidente indisponível; Word/Word Web não testados; inspeção de posição no uso real; otimização adicional postergada.",
    "local_validation": {
      "tests_distinct_passed": 174,
      "tests_skipped": 1,
      "skip_reason": "Amostra histórica externa v3.5 não disponível",
      "method": "Execução geral interrompida por tempo; módulos restantes reexecutados em lotes, resultados distintos deduplicados",
      "new_alignment_tests_passed": 15,
      "package_integrity": "passed",
      "normative_docx": "16 páginas renderizadas em LibreOffice, inspeção visual por folhas de contato; 31 caches PAGEREF conferidos com mapa de destinos da renderização, auditoria parcial e reauditoria OK, 0 erros, 2 advertências de atualização de campos no Word",
      "sample_A": "Perfil 3.7, 0 erros e 1 advertência; reauditoria OK; duas figuras elegíveis sem riscos declarados; sem comprovação de alinhamento renderizado",
      "unchanged_sources": "Qualidade 1.4, Contrato 0.9, Modelo 0.6 e espelhos textuais idênticos à RC.2"
    },
    "transport_delta": {
      "previous_fragments": 9,
      "current_fragments": 10,
      "previous_encoded_chars": 36840,
      "current_encoded_chars": 39572,
      "note": "Formato zlib+Base64, verificação de integridade, seleção de rota, reúso e temporização preservados; nenhum benchmark de host novo"
    }
  },
  "release_validation": {
    "status": "local_validation_completed_controlled_release",
    "baseline": "0.4.0 / Skill 1.3.0",
    "scope": "Seleção automática de rota binária opcional, sem alteração de normas, auditor 1.3.0, bootstrap, fragmentos ou cobertura.",
    "host": "O-01 demonstrou acesso binário mediante solicitação explícita na 0.4.0; seleção automática na 0.4.1 pendente.",
    "local_validation": {
      "tests_passed": 36,
      "new_tests_passed": 7,
      "skipped": 1,
      "skip_reason": "Amostra histórica externa indisponível",
      "modules": [
        "test_auxiliary_route",
        "test_portable_gate",
        "test_segmented_gate",
        "test_transport_efficiency"
      ],
      "sample_A": {
        "artifact_sha256": "20dedab60f4640e24425431a4a5f5d6f583b6d57a9ba3eeb115b083ce003e049",
        "artifact_unchanged": true,
        "bootstrap_sha256": "89e17d467998a1cac012b1ea9257457877f67d77270a0d2b3d3dd073b71e29ae",
        "audit_binary_identical": true,
        "audit_sha256": "fc6f16dbd712fd5eb79d807075bbfcc8de512f0fcc00c75b9c3da9e45e740b9e",
        "errors": 0,
        "warnings": 1,
        "structural_gate": "passed_partial_scope",
        "recheck_ok": true,
        "institutional_release": "not_authorized",
        "local_seconds": {
          "auxiliary_validation": 1.9479844439999852,
          "auxiliary_gate": 3.6541729319999376,
          "direct_gate": 2.228863517000036
        },
        "scope": "Local, sem medir montagem pelo host ou tempo total percebido."
      },
      "full_functional_suite": "not_repeated; core and normative sources byte-identical"
    },
    "limits": "Descoberta autônoma da Skill no host e tempo de ponta a ponta pendentes; sem alteração da cobertura do auditor; auditoria parcial."
  }
}
```
<!-- HISTORICAL_MANIFEST_END -->

## Distribuição 0.4.2 — 01/12/2026

Refatoração exclusivamente operacional, sem alteração de fontes, núcleo, bootstrap ou fragmentos. Caminho comum e contingência separados; consulta progressiva e reaproveitamento de leituras verificadas. A seleção autônoma e a redução de latência ainda exigem ensaio no host após instalação.


## Evolução 0.4.3 / Skill 1.3.3 (01/12/2026)

Baseline 0.4.2 homologada pelo solicitante após O-05. Alteração exclusivamente operacional: esquemas de verificação e execução 2.0, validação fechada de saída do verificador, consolidação compartilhada e empacotamento de evidências com recibo externo. Auditor 1.3.0 e quatro normas preservados. Bootstrap e fragmentos regenerados; substituir auxiliar do Projeto pelo arquivo da versão 0.4.3. Homologação no host pendente.

Registro de validação da distribuição 0.4.2 (preservado como histórico, antes da homologação O-05):

```json
{
  "status": "local_validation_completed_pending_host",
  "baseline": "0.4.1 / Skill 1.3.1",
  "scope": "Refatoração de instruções, consultas progressivas, manifesto e documentação; fontes e executor preservados",
  "host_validation": "pending",
  "normative_change": false,
  "tests": {
    "distinct_passed": 36,
    "failed": 0,
    "skipped": 1,
    "scope": "transport and bootstrap focal regressions; aggregate interrupted, missing modules rerun",
    "sample_audit_matches_O02": true
  }
}
```

## Distribuição 0.4.4 / Skill 1.3.4 — 01/12/2026

Baseline 0.4.3 homologada pelo solicitante após O-06 (consolidação e robustez). Escopo da 0.4.4 aprovado: agrupamento de consultas independentes quando suportado, com controle de completude e contingência sequencial; consulta condicionada de guias auxiliares; separação entre duração de leitura, janela operacional e processamento da IA efetivamente medido. Não altera auditor, verificador, orquestrador, bootstrap, fragmentos, esquemas ou normas. O auxiliar 0.4.3 continua válido. Ajustada referência desatualizada à Skill na descrição dos manifestos do plugin. O-07 pendente no host; não presumir ganho de latência.

Registro de validação 0.4.3 preservado como histórico anterior à homologação O-06:

```json
{
  "status": "local_validation_completed_pending_host",
  "baseline": "0.4.2 / Skill 1.3.2",
  "scope": "Consolidação determinística e robustez de aprovação; auditor e fontes preservados",
  "host_validation": "pending",
  "normative_change": false,
  "tests": {
    "distinct_passed": 198,
    "failed": 0,
    "skipped": 1,
    "new_passed": 17,
    "scope": "Todos os módulos test_*.py; execução paralela inicial interrompida, complementação individual dos testes faltantes; amostra v3.5 externa ausente",
    "sample_audit_matches_O05": true,
    "historical_O05_recheck_ok": true
  }
}
```

## Evolução 0.4.5 / Skill 1.3.5 — 03/12/2026

Baseline 0.4.4 homologada. Evolução aprovada para implementação: Padronização 3.8, política de composição vertical na seção 8, manutenção da aplicabilidade condicional de fontes/notas, auditor 1.4.0 e perfil institutional-v3.8. Perfis históricos preservados. Afastamentos declarados resolvidos não comprovam geometria renderizada; casos complexos exigem verificação contextual. Executor auxiliar regenerado. Validação focal local concluída (19 testes de transição, duas amostras renderizadas, gate parcial da norma, preservação dos resultados da Amostra A no perfil 3.7 e rejeição de evidência adulterada); regressão ampliada interrompida pelo limite de execução do ambiente. Distribuição para validação, não homologação ou vigência; não ativar antes da conclusão da regressão e homologação no consumidor.

## Evolução 0.4.6 / Skill 1.3.6 — 03/12/2026

Complementação focal após o piloto 0.4.5: aplicação da regra preexistente de prosa (§ 8.1), auditor 1.5.0 com evidências declarativas e reauditoria, orientações para separadores estruturais de tabelas consecutivas e distinção entre justificação declarada e renderizada. Quatro normas, perfis históricos 3.4–3.7 e orquestrador preservados. Novo controle somente no perfil 3.8. Relatórios 3.8 anteriores conservam seu significado histórico. Não corrige divergência de renderização entre Word e LibreOffice. Distribuição para validação local e no consumidor.

Validação local: 244 testes distintos aprovados, 1 dispensado por amostra histórica indisponível, 27 testes específicos novos. Regressão completada em módulos e casos restantes. Diretriz de Branches v1.9: 17 erros de justificação, 1 papel não resolvido, sem alteração do DOCX. Amostra A mantém dois erros verticais no perfil 3.8; cópia experimental corrigida passa com reauditoria. Diagnóstico prospectivo das quatro normas registrou problemas de materialização preexistentes, sem alteração das fontes aprovadas. Homologação no consumidor pendente.

## Evolução 0.4.7 / Skill 1.3.7 — 04/12/2026

Escopo aprovado: concepção preventiva e consolidação editorial global proporcional no percurso semântico existente, com aprofundamento condicionado em `docs/CONSOLIDACAO_EDITORIAL.md`; preservação de escopo, comparação por proposições materiais, complementaridade, autoridade e métricas exclusivamente diagnósticas. Nenhum novo gate, estado, transição, regra normativa ou controle OOXML. As quatro normas, espelhos, auditor 1.5.0, verificador, orquestrador, bootstrap, auxiliar 0.4.6 e 14 fragmentos são preservados byte a byte. Não substituir o auxiliar.

A regressão da 0.4.6 (244 aprovados, 1 dispensado) é evidência histórica do código inalterado; não foi repetida integralmente. A validação da 0.4.7 distingue verificação do pacote, regressão estrutural focal e avaliação de mesa de CE-01–CE-12 (entradas, saídas exemplificadas e critérios); esta última não constitui teste independente de comportamento no consumidor. Homologação cumulativa da 0.4.6 e 0.4.7 e piloto editorial pendentes. A v1.10 de Branches não foi disponibilizada nesta execução; não presumir sua equivalência semântica ou resultados do auditor 1.5.0. Permanecem as pendências de materialização das fontes normativas e de interoperabilidade já registradas, fora deste escopo.


## 0.4.8-rc.1 — 07/12/2026

Baseline funcional 0.4.7 homologada após O-09. Revisões formais candidatas: Padronização 3.9, Qualidade 1.5, Contrato 0.10, Modelo Formal 0.7. Corrigidos 205 desvios de justificação e 30 de espaçamento detectados, mais um ajuste contextual de lista–bloco. Identificação, Controle de Revisão, referência histórica 3.8 e dois caches PAGEREF atualizados. 125 PAGEREF conferidos; quatro gates e reauditorias parciais aprovados, 18 advertências. Perfil técnico `institutional-v3.8`, auditor 1.5.0, executor 0.4.6 e 14 fragmentos inalterados. Inspeção visual geral de 53 páginas e focal, sem conclusão integral em ampliação; interoperabilidade não testada. Candidata não liberada, portal não publicado. A omissão de `prose_typography` no resumo permanece dívida registrada, sem alteração do núcleo nesta distribuição.


## 0.4.8-rc.2 — identidades técnicas independentes (2026-12-07)

O manifesto é o ponto de vinculação explícita entre a fonte canônica vigente e o perfil técnico. As fontes da rc.1 permanecem binariamente preservadas. Os identificadores anteriores são aliases históricos, não critérios para escolher a norma vigente:

| Alias histórico | Identidade técnica |
|---|---|
| `institutional-v3.4` | `institutional-r1` |
| `institutional-v3.5` | `institutional-r2` |
| `institutional-v3.6` | `institutional-r3` |
| `institutional-v3.7` | `institutional-r4` |
| `institutional-v3.8` | `institutional-r5` |

A Padronização 3.9 mantém os requisitos de 3.8 e está vinculada a r5. A escolha do perfil é explícita; alias e identidade resolvida ficam nas evidências, sem alterar relatórios históricos. O verificador aceita equivalência de aliases, não ausência de cobertura requerida. Relatórios antigos sem evidência de prosa não passam por mera troca de nome. O auditor direto sem perfil continua diagnóstico `none`, nunca equivalente ao gate institucional. O resumo incorpora `prose_typography` sem a lista de ocorrências, que permanece no relatório completo. A declaração `normative_context` usa o registro complementar existente e não autentica fontes nem prova consulta; a Skill resolve o manifesto e controla aplicabilidade. A revisão documental futura pode atualizar a vinculação após avaliação expressa de compatibilidade, sem regenerar o executor quando os controles permanecerem iguais.


## 0.4.8-rc.3 — 07/12/2026

Política de definições aprovada: Qualidade 1.5 candidata complementada com § 6.2.1, substituição da disposição incompatível sobre glossário por remissão e adequação do gate semântico e instrução consolidada. Skill e guia editorial atualizados, sem novo gate. Identificação, revisão, referências, Sumário e navegação atualizados. Gate r5 e reauditoria da Qualidade: zero erros, quatro advertências, 33 PAGEREF, 12 páginas. Demais fontes, scripts, testes e fragmentos binariamente preservados; executor 0.4.8 mantido. Testes comportamentais independentes no host e interoperabilidade não executados; inspeção integral das três fontes preservadas ainda pendente. Distribuição candidata, não ativada.


## 0.4.8 — 08/12/2026

O-10 aprovado na rc.3 (gate parcial e avaliação terminológica). Consolidação: centralização de elementos de capa (Padronização, Qualidade, Contrato), 9 pt após títulos de capa (Padronização e Qualidade), centralização dos títulos de Sumário (Qualidade e Contrato), remoção de filete de cabeçalho da capa do Contrato e atualização da identificação das quatro fontes para ativação coordenada. Corpo normativo e histórico preservados; 54 páginas, 48 pixel-identênticas à rc.3, seis alteradas examinadas; 126 PAGEREF conferidos, quatro gates e reauditorias aprovados no escopo parcial, 18 advertências primárias. Núcleo, executor 0.4.8 e fragmentos preservados; regressão de 258 testes herdada da rc.2 e homologação O-10 herdada da rc.3. Reauditoria não repete comparação com mapa de páginas: dívida técnica registrada. Word/Word para Web não testados, atualização efetiva de campos não comprovada. Ativação coordenada e portal pendentes; não declarar instalação ou publicação realizada.


## 0.4.9 / Skill 1.3.9 — 08/12/2026

Evolução operacional aprovada: tabulação de Sumário centralizada nos estilos por nível, reserva de referência de 9 pt calculada da geometria útil, entrelinhamento simples e proteção de campos/navegação; parágrafo exclusivamente gráfico inline com entrelinhamento simples e fonte técnica de 1 pt no marcador e no run de desenho; preservação dos 3 pt de associação e avaliação de margens internas. Orientações condicionais de regressão e distinção entre cobertura declarada e renderizada. Nenhum requisito normativo, perfil, gate, script, teste de código ou fragmento alterado. Auditor 1.5.1, executor 0.4.8, perfil r5 e as quatro fontes da 0.4.8 preservados.

Fundamento: v1.14 da Diretriz de Governança de Releases (50 entradas, três estilos, tabulação 9118 twips para largura 9298 twips, sem tabulação local; renderização local informada pelo tópico de origem). Não houve reprodução independente da correção do Sumário no Word para Web; a resolução foi relatada pelo solicitante. Provas locais anteriores mostraram risco de reservas fixas para títulos longos. Figura: primeiro A/B no Word para Web não resolveu; segundo C/D com fonte técnica de 1 pt reduziu visualmente o afastamento (aprox. 23→8 px na captura, estimativa sem escala em pt). A alteração simultânea de marcador e run não permite atribuir efeito individual a cada propriedade. Preservar ambas as configurações do cenário D. Não fixar margem interna de 8 pt ou reserva de 9 pt como norma; não exigir terceiro teste manual. Evidências focais e integridade da distribuição registradas separadamente. Não declarar regravação, atualização de campos ou compatibilidade universal. Não repetir regressão completa de 258 testes do núcleo inalterado. Ativação e publicação da 0.4.9 pendentes.


## 0.4.10 / Skill 1.3.10 — 09/12/2026

Evolução operacional aprovada: ordenação preferencial por primeiras remissões substantivas na concepção e em R2, ponderada por exigências específicas, estabilidade externa, dependências semânticas/operacionais e unidade temática. Distinguir remissões primárias de sínteses derivadas; preservar anexos sem remissão quando pertinentes, ordem justificada, escopo e condições de RT21. Quando autorizada a reorganização, conferir correspondência entre unidades anteriores e novas, remissões abreviadas, referências externas, campos, navegação e identidade semântica dos destinos. Nenhum novo gate, estado, controle estrutural, algoritmo obrigatório ou artefato adicional. Skill e guia editorial complementados; quatro normas, transcrições, demais guias, scripts, testes, auditor 1.5.1, auxiliar 0.4.8, perfil r5 e 14 fragmentos preservados.

Fundamento: proposta de ordenação de anexos baseada na v1.15 (arquivo e auditoria não recebidos nesta execução); confirmação direta das remissões na v1.14. Avaliação de mesa OA-01 a OA-10 e verificações objetivas de correspondência em projeção não materializada; não constituem testes independentes da Skill no host, nova auditoria institucional ou revisão da Diretriz de Releases. Não repetir regressão completa de 258 testes do núcleo inalterado. Preservar evidências e limitações de interoperabilidade da 0.4.9, sem declarar ativação/publicação da 0.4.10.
