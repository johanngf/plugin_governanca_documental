# Governança Documental Institucional — Plugin

A **release estável v0.4.10**, com a **Skill v1.3.10**, foi publicada em 09/12/2026 como pública e imutável. O auxiliar opcional v0.4.8 continua disponível na release v0.4.9 e pode ser reutilizado. [Release v0.4.10](https://github.com/johanngf/plugin_governanca_documental/releases/tag/v0.4.10) · [ZIP oficial](https://github.com/johanngf/plugin_governanca_documental/releases/download/v0.4.10/Governanca_Documental_Plugin_Importavel_v0.4.10.zip) · [Executor auxiliar v0.4.8](https://github.com/johanngf/plugin_governanca_documental/releases/download/v0.4.9/Governanca_Documental_Executor_0.4.8.py)

A publicação do pacote, a instalação e a homologação funcional são etapas distintas. O portal reúne orientações de instalação e uso. A referência versionada da v0.4.4 preserva o registro daquela integração. [Portal](https://johanngf.github.io/gf_ferramentas_internas/governanca/) · [Histórico da v0.4.4](https://github.com/johanngf/plugin_governanca_documental/blob/v0.4.4/README.md)

A tag anotada `v0.4.9` aponta para `e4924ac7de7164a8d98be80c707d66fc2442f8be`. Os downloads anônimos foram conferidos por tamanho, SHA-256 e igualdade byte a byte. A tag preserva a documentação da integração. Este README acompanha a distribuição corrente. [CI pós-merge](https://github.com/johanngf/plugin_governanca_documental/actions/runs/48140361791) · [Referência versionada](https://github.com/johanngf/plugin_governanca_documental/blob/v0.4.9/README.md)

O repositório foi renomeado de `skill_governanca_documental` para `plugin_governanca_documental`. A [v0.2.2](https://github.com/johanngf/plugin_governanca_documental/releases/tag/v0.2.2) é uma release histórica do plugin. A tag histórica [v1.0.0](https://github.com/johanngf/plugin_governanca_documental/tree/v1.0.0) registra a distribuição da Skill independente, com seus procedimentos e evidências próprios.

A tag anotada `v0.4.10` aponta para `829822443d4556f55b817bd3b78e4237963f8252`. Os downloads anônimos do ZIP v0.4.10 e do auxiliar 0.4.8 foram conferidos por tamanho, SHA-256 e igualdade binária. A tag preserva a documentação da integração. Este README acompanha a distribuição corrente. [CI pós-merge](https://github.com/johanngf/plugin_governanca_documental/actions/runs/48357921342) · [Referência versionada](https://github.com/johanngf/plugin_governanca_documental/blob/v0.4.10/README.md)

## Estrutura e autoridade

A raiz `governanca-documental-plugin/` do ZIP corresponde a `plugin.json`, `.codex-plugin/plugin.json` e `skills/governanca-documental-institucional/` no repositório. Os quatro DOCX canônicos são Contrato Operacional 0.10, Padronização 3.9, Qualidade e Construção de Conteúdo 1.5 e Modelo Formal do Workflow 0.7. As transcrições Markdown e o [portal de consulta](https://johanngf.github.io/gf_ferramentas_internas/governanca/) são referências complementares. As Diretrizes gerais do Projeto 1.5 orientam o Projeto. A Skill e o executor são mecanismos de execução.

O manifesto vincula explicitamente o perfil `institutional-r5` do auditor 1.5.1 à Padronização 3.9 em `audit_profile_mapping`, com SHA-256 da fonte `90c30417381034074304cffaf6c77bf2aac0f00d0b1d47a4122b3099e148310d`.

## Origem e distribuição

O ZIP estável `Governanca_Documental_Plugin_Importavel_v0.4.10.zip` tem 532.977 bytes e SHA-256 `9fc32d7c2bba8477df18fb42b0dc1ec1d716001808a846f3c7f5dd4e993be175`. O manifesto interno tem SHA-256 `aae7e0eacb8c7b5e2852bf16dd1229a4dcc7385380ad62b586b974c3c55bcf38`. Dos 68 arquivos, 62 são idênticos aos da v0.4.9 e seis mudaram. Contra a v0.4.8, 59 são idênticos e nove mudaram. Normas, espelhos, scripts, testes internos, payload e 14 fragmentos permanecem idênticos. [Inventário v0.4.10](tests/source_0.4.10.json)

O escopo de uso é institucional (`internal-single-organization`), com titularidade e direitos reservados. A distribuição é pública e segue o modelo aprovado. Para atualizar, remova a instalação anterior, instale o ZIP oficial, confira a Skill e as fontes e invoque o plugin explicitamente. A [documentação versionada da v0.3.0](https://github.com/johanngf/plugin_governanca_documental/blob/v0.3.0/README.md) registra a integração anterior.

## Rotas de execução

1. Prefira os scripts nativos quando o ambiente os disponibilizar.
2. Se necessário, use o auxiliar do Projeto ou um executor local reutilizável com integridade conferida. Quando o host permitir anexar arquivos às fontes do Projeto, o executor pode ser anexado como arquivo Python.
3. Se o auxiliar não estiver disponível, use a recuperação textual integral quando viável. A recuperação segmentada é a contingência.

O auxiliar opcional `Governanca_Documental_Executor_0.4.8.py` tem 56.847 bytes e SHA-256 `403a50ba907399bcb3b35f2b183ad4268578d5ea7c1f217feec29ffdcc67593a`, conforme `runtime_bootstrap.sha256` do manifesto. É byte a byte idêntico a `scripts/portable_gate.py` nas versões 0.4.8 a 0.4.10. Quem já usa uma cópia íntegra do executor 0.4.8 pode reutilizá-la com o plugin 0.4.10. Se utilizar uma versão anterior do auxiliar, substitua-a nas fontes do Projeto. Confira a integridade antes de executar e interrompa a rota afetada em caso de divergência. A descoberta e a execução dependem do suporte e das permissões do host.

Consulte os guias de [execução portátil](skills/governanca-documental-institucional/docs/EXECUCAO_PORTATIL.md), [materialização](skills/governanca-documental-institucional/docs/MATERIALIZACAO_COMPONENTES.md) e [recuperação textual](skills/governanca-documental-institucional/docs/RECUPERACAO_TEXTUAL.md).

## Orientações operacionais da v0.4.9

- **Sumário.** Centralize propriedades comuns nos estilos dos níveis, com recuos hierárquicos e tabulação direita com líder pontilhado. Preserve campos, bookmarks e navegação. A reserva de 9 pt é uma referência operacional contextual. Avalie títulos longos e geometrias diferentes antes de aplicá-la.
- **Figuras inline.** Em parágrafo exclusivamente gráfico, trate a caixa de linha e a associação à legenda. O tamanho técnico de 1 pt se aplica ao marcador e ao run exclusivamente gráfico. Preserve prosa, texto visível, legenda, conteúdo, proporções e dimensões da figura. Avalie margens internas e externas separadamente.
- **Interoperabilidade.** Os cenários focais de Sumário e figura–legenda registram separadamente evidência de abertura e renderização, atualização de campos e regravação. As normas, o gerador, o auditor e o executor permanecem com os mesmos bytes.

## Consolidação editorial na v0.4.10

Na concepção e em R2, avalie a ordem contextual de anexos, apêndices, subdivisões e outras unidades complementares. Considere primeiro exigências específicas e estabilidade dos identificadores, depois dependências semânticas e operacionais e unidade temática, primeiras remissões substantivas no conteúdo primário e organização temática complementar. Diferencie remissões primárias, sínteses derivadas e menções incidentais. Preserve sequências justificadas e identificadores estáveis quando adequado, inclusive em anexos sem remissão expressa. Respeite o escopo autorizado e os checkpoints aplicáveis.

Quando houver mudança autorizada de ordem ou identificação, evite colisões e confira a correspondência semântica de cada destino. Atualize correlatamente títulos, legendas, matriz, checklist, campos SEQ/REF, bookmarks, hyperlinks, Sumário e paginação conforme a intervenção. Preserve o histórico e trate dependências externas. O guia orienta julgamento editorial dentro dos gates e estados vigentes. [Consolidação editorial](skills/governanca-documental-institucional/docs/CONSOLIDACAO_EDITORIAL.md)

## Validação local

A integração foi validada em Python 3.12.3. Para reproduzir a suíte, use um ambiente virtual com lxml para o reparador, Pillow para o gerador de diagramas, python-docx para os testes de figuras e uma fonte local Arial ou equivalente métrica, como Liberation Sans.

```bash
python3 -m pip install --only-binary=:all: lxml==6.1.3 Pillow==12.2.0 python-docx==1.2.0
```

Na raiz do repositório:

```bash
python3 skills/governanca-documental-institucional/scripts/sync_sources.py --check
python3 skills/governanca-documental-institucional/scripts/verify_package.py --strict-dir-name
python3 skills/governanca-documental-institucional/scripts/rebuild_portable_gate.py --check
python3 skills/governanca-documental-institucional/scripts/portable_gate.py --verify-payload --compare-source
python3 skills/governanca-documental-institucional/scripts/rebuild_segmented_gate.py --check
python3 -m unittest discover -s skills/governanca-documental-institucional/tests -v
python3 -m unittest discover -s tests -v
```

O verificador original confere versões, fontes, hashes, transcrições e bootstrap. Os testes do repositório complementam a conferência de tamanhos e da identidade byte a byte de todos os arquivos distribuídos. Para detalhes de execução, consulte os documentos originais em `skills/governanca-documental-institucional/docs/`, em especial `EXECUCAO_PORTATIL.md` e `GATE_FORMAL_EVIDENCIAS.md`.

Com Python 3.12.3 e as dependências fixadas no CI, passaram os cinco verificadores. A suíte da Skill descobriu 259 testes, com 258 aprovados, um ignorado por ausência de amostra externa e zero falhas. A suíte do repositório descobriu e aprovou 11 testes, sem casos ignorados ou falhas.

O workflow `.github/workflows/validate.yml` executa os sete comandos em pull requests e pushes para `main`, com Ubuntu 24.04, Python 3.12 e permissões de leitura. O [CI pós-merge da v0.4.4](https://github.com/johanngf/plugin_governanca_documental/actions/runs/46915315746) confirmou cinco verificadores e 209 testes aprovados, com um teste ignorado. Consulte o [CI pós-merge da v0.3.0](https://github.com/johanngf/plugin_governanca_documental/actions/runs/46441187138) para a evidência histórica.

A suíte original inclui um teste condicional com amostra externa em `/mnt/data/`; ele é ignorado quando a amostra não está disponível. Os scripts `regression_samples.py` e `regression_bt01_bt04.py` exigem artefatos externos não incluídos no pacote. Sua presença não comprova execução desses cenários nesta migração.

## Limites da evidência

A auditoria OOXML é parcial e os gates automatizados têm escopo limitado. A execução depende de leitura íntegra, escrita, Python e acesso aos bytes do DOCX no host consumidor. Os resultados automatizados não substituem inspeção visual, avaliação semântica, validação humana ou aprovação institucional.

A homologação da v0.4.8 registrou 258 testes distintos aprovados, zero reprovados e um dispensado. O-10 foi aprovado na RC.3 com validação do comportamento das definições. O núcleo do executor foi preservado no pacote estável. O manifesto registra a ativação como pendente à época do empacotamento. Em 08/12/2026, o responsável informou a instalação da versão estável no Projeto. O registro dessa informação é posterior ao empacotamento e a instalação não foi revalidada nesta integração.

A auditoria primária final dos quatro DOCX registrou zero erros estruturais, 18 advertências e 126 destinos PAGEREF conferidos. As quatro reauditorias estritas passaram sem repetir a conferência dos caches. Das 54 páginas, 48 eram idênticas à renderização anterior e as seis alteradas foram examinadas localmente na apresentação disponível.

Os registros de gate indicam `passed_partial_scope` e `institutional_release: not_authorized`. A integração reproduz controles de pacote e regressões. As evidências permanecem limitadas quanto à autenticação de eventos do host, à atualização efetiva de TOC/SEQ/REF, à inspeção visual integral, à interoperabilidade entre Word e Word para Web e à conformidade documental integral.

Na validação focal da v0.4.9, a referência v1.14 teve 21 páginas, 50 entradas de Sumário com líder na mesma linha, 50 links correspondentes aos caches, três estilos e nenhuma sobrescrita local de tabulação. A correção no Word para Web foi relatada pelo responsável. O ensaio A/B manteve o afastamento entre figura e legenda. Em C/D houve redução observável no cenário focal, com alteração simultânea do marcador e do run. O ensaio não isolou a contribuição de cada mudança.

O gate focal da Amostra A usou o perfil histórico `institutional-r4`. Registrou zero erros, uma advertência, reauditoria aprovada e documento preservado, com `passed_partial_scope` e `institutional_release: not_authorized`. A baseline vigente mantém `institutional-r5`. Os caches PAGEREF ficaram fora da reauditoria. A atualização efetiva de TOC/SEQ/REF e a regravação no Word para Web ficaram fora da validação. O manifesto registra `operational_guidance_update_local_validation_complete_activation_pending`. Esta integração não inclui demonstração independente de ativação ou comportamento da Skill 1.3.9.

Na v0.4.9, C/D apresentou redução visual estimada de 23 para 8 pixels, cerca de 65%, em captura do Word para Web relatada pelo responsável. A/B manteve o afastamento. O cenário alterou marcador e run juntos, e a estimativa permanece em pixels. A correção do Sumário no editor foi relatada pelo responsável, com conferência local da v1.14 descrita acima.

As evidências focais e de mesa da v0.4.10 registram dez exercícios OA-01 a OA-10 e sete verificações sobre projeções da v1.14, com 11 destinos e 12 remissões projetados. A Amostra A, no perfil histórico r4, teve zero erros, uma advertência, reauditoria aprovada e artefato preservado. Seu relatório de auditoria é idêntico ao da v0.4.9. Esses registros têm escopo focal, distinto da homologação de host e da regressão de integração.

O manifesto registra `operational_guidance_update_local_validation_complete_activation_pending`. Em 09/12/2026, o responsável informou aplicação posterior da Skill 1.3.10 na v1.16, com 12 remissões atualizadas, 50 destinos do Sumário conferidos, 11 legendas de tabelas e nove de figuras. Informou também correspondência entre as versões para 169 blocos examinados, 51 bookmarks e 12 arquivos de mídia. A conferência local de identidade dos artefatos posteriores vinculou o documento aos registros de rastreabilidade e à auditoria r5, com zero erros, quatro advertências e reauditoria estrita aprovada. A v1.16 permanece em validação controlada, com gate `passed_partial_scope` e `institutional_release: not_authorized`.

A atualização efetiva dos campos no editor tem cobertura parcial. A reauditoria estrita não repetiu a conferência dos caches PAGEREF com mapa externo. O contexto normativo da v1.16 foi registrado complementarmente e o resumo do gate tem `normative_context` nulo. Referências externas aos identificadores anteriores ficaram fora da verificação. Os registros não demonstram interoperabilidade universal no Word para Web ou ativação generalizada da Skill.

O registro histórico da preparação local permanece em [docs/MIGRACAO_0.2.2.md](docs/MIGRACAO_0.2.2.md). O estado pós-merge, a reexecução dos testes e a conferência do ZIP original estão em [docs/PRE_RELEASE_0.2.2.md](docs/PRE_RELEASE_0.2.2.md).
