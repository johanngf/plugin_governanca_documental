# Governança Documental Institucional — Plugin

A **release estável v0.4.8**, com a **Skill v1.3.8**, foi publicada em 08/12/2026 como pública e imutável. A distribuição inclui o ZIP oficial e o executor auxiliar opcional em dois downloads separados. [Release v0.4.8](https://github.com/johanngf/plugin_governanca_documental/releases/tag/v0.4.8) · [ZIP oficial](https://github.com/johanngf/plugin_governanca_documental/releases/download/v0.4.8/Governanca_Documental_Plugin_Importavel_v0.4.8.zip) · [Executor auxiliar v0.4.8](https://github.com/johanngf/plugin_governanca_documental/releases/download/v0.4.8/Governanca_Documental_Executor_0.4.8.py)

A publicação do pacote, a instalação e a homologação funcional são etapas distintas. O portal reúne orientações de instalação e uso. A referência versionada da v0.4.4 preserva o registro daquela integração. [Portal](https://johanngf.github.io/gf_ferramentas_internas/governanca/) · [Histórico da v0.4.4](https://github.com/johanngf/plugin_governanca_documental/blob/v0.4.4/README.md)

O repositório foi renomeado de `skill_governanca_documental` para `plugin_governanca_documental`. A [v0.2.2](https://github.com/johanngf/plugin_governanca_documental/releases/tag/v0.2.2) é uma release histórica do plugin. A tag histórica [v1.0.0](https://github.com/johanngf/plugin_governanca_documental/tree/v1.0.0) registra a distribuição da Skill independente, com seus procedimentos e evidências próprios.

## Estrutura e autoridade

A raiz `governanca-documental-plugin/` do ZIP corresponde a `plugin.json`, `.codex-plugin/plugin.json` e `skills/governanca-documental-institucional/` no repositório. Os quatro DOCX canônicos são Contrato Operacional 0.10, Padronização 3.9, Qualidade e Construção de Conteúdo 1.5 e Modelo Formal do Workflow 0.7. As transcrições Markdown e o [portal de consulta](https://johanngf.github.io/gf_ferramentas_internas/governanca/) são referências complementares. As Diretrizes gerais do Projeto 1.5 orientam o Projeto. A Skill e o executor são mecanismos de execução.

O manifesto vincula explicitamente o perfil `institutional-r5` do auditor 1.5.1 à Padronização 3.9 em `audit_profile_mapping`, com SHA-256 da fonte `90c30417381034074304cffaf6c77bf2aac0f00d0b1d47a4122b3099e148310d`.

## Origem e distribuição

O instalável homologado em 08/12/2026, `Governanca_Documental_Plugin_Importavel_v0.4.8.zip`, tem 527.008 bytes e SHA-256 `a653bd7cd058fce115dba5d73f91592a22204c3d6d4139f6493cc2d44a13fd3d`. O manifesto interno tem SHA-256 `8400a1147fc0f095c04716ff4e1fe014aa2292cc467c9b6e24679073eeb24b5d`. O inventário registra os 68 arquivos originais. Os inventários v0.4.4, v0.3.0 e v0.2.2 permanecem disponíveis para consulta histórica. Os dois assets da release foram verificados por download anônimo, com igualdade byte a byte com os originais. Os snapshots Source code do GitHub são gerados separadamente. [Inventário do instalável v0.4.8](tests/source_0.4.8.json)

O escopo de uso é institucional (`internal-single-organization`), com titularidade e direitos reservados. A distribuição é pública e segue o modelo aprovado. Para atualizar, remova a instalação anterior, instale o ZIP oficial, confira a Skill e as fontes e invoque o plugin explicitamente. A [documentação versionada da v0.3.0](https://github.com/johanngf/plugin_governanca_documental/blob/v0.3.0/README.md) registra a integração anterior.

## Rotas de execução

1. Prefira os scripts nativos quando o ambiente os disponibilizar.
2. Se necessário, use o auxiliar do Projeto ou um executor local reutilizável com integridade conferida. Quando o host permitir anexar arquivos às fontes do Projeto, o executor pode ser anexado como arquivo Python.
3. Se o auxiliar não estiver disponível, use a recuperação textual integral quando viável. A recuperação segmentada é a contingência.

O auxiliar opcional `Governanca_Documental_Executor_0.4.8.py` tem 56.847 bytes e SHA-256 `403a50ba907399bcb3b35f2b183ad4268578d5ea7c1f217feec29ffdcc67593a`, conforme `runtime_bootstrap.sha256` do manifesto. É byte a byte idêntico a `scripts/portable_gate.py` e está disponível como asset separado da v0.4.8. Ao atualizar para essa versão, substitua a cópia antiga nas fontes do Projeto se utilizar o auxiliar. Confira a integridade antes de executar e interrompa a rota afetada em caso de divergência. A descoberta e a execução dependem do suporte e das permissões do host.

Consulte os guias de [execução portátil](skills/governanca-documental-institucional/docs/EXECUCAO_PORTATIL.md), [materialização](skills/governanca-documental-institucional/docs/MATERIALIZACAO_COMPONENTES.md) e [recuperação textual](skills/governanca-documental-institucional/docs/RECUPERACAO_TEXTUAL.md).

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

A homologação anterior registrou 258 testes distintos aprovados, zero reprovados e um dispensado. O-10 foi aprovado na RC.3 com validação do comportamento das definições. O núcleo do executor foi preservado no pacote estável. O manifesto registra a ativação como pendente à época do empacotamento. Em 08/12/2026, o responsável informou a instalação da versão estável no Projeto. O registro dessa informação é posterior ao empacotamento e a instalação não foi revalidada nesta integração.

A auditoria primária final dos quatro DOCX registrou zero erros estruturais, 18 advertências e 126 destinos PAGEREF conferidos. As quatro reauditorias estritas passaram sem repetir a conferência dos caches. Das 54 páginas, 48 eram idênticas à renderização anterior e as seis alteradas foram examinadas localmente na apresentação disponível.

Os registros de gate indicam `passed_partial_scope` e `institutional_release: not_authorized`. A integração reproduz controles de pacote e regressões. As evidências permanecem limitadas quanto à autenticação de eventos do host, à atualização efetiva de TOC/SEQ/REF, à inspeção visual integral, à interoperabilidade entre Word e Word para Web e à conformidade documental integral.

O registro histórico da preparação local permanece em [docs/MIGRACAO_0.2.2.md](docs/MIGRACAO_0.2.2.md). O estado pós-merge, a reexecução dos testes e a conferência do ZIP original estão em [docs/PRE_RELEASE_0.2.2.md](docs/PRE_RELEASE_0.2.2.md).
