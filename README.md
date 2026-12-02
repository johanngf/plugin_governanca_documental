# Governança Documental Institucional — Plugin

A [release estável v0.4.4](https://github.com/johanngf/plugin_governanca_documental/releases/tag/v0.4.4) do plugin de Governança Documental Institucional, com a **Skill v1.3.4**, foi publicada em 02/12/2026. Baixe o [ZIP oficial](https://github.com/johanngf/plugin_governanca_documental/releases/download/v0.4.4/Governanca_Documental_Plugin_Importavel_v0.4.4.zip) e consulte o [portal de instalação e uso](https://johanngf.github.io/gf_ferramentas_internas/governanca/). O [executor auxiliar v0.4.3](https://github.com/johanngf/plugin_governanca_documental/releases/download/v0.4.4/Governanca_Documental_Executor_0.4.3.py) é opcional e está disponível separadamente.

A [referência versionada da v0.4.4](https://github.com/johanngf/plugin_governanca_documental/blob/v0.4.4/README.md) preserva o registro da integração na tag. A publicação do pacote, a instalação no ambiente do usuário e a homologação funcional são etapas distintas.

O repositório foi renomeado de `skill_governanca_documental` para `plugin_governanca_documental`. A [v0.2.2](https://github.com/johanngf/plugin_governanca_documental/releases/tag/v0.2.2) é uma release histórica do plugin. A tag histórica [v1.0.0](https://github.com/johanngf/plugin_governanca_documental/tree/v1.0.0) registra a distribuição da Skill independente, com seus procedimentos e evidências próprios.

## Estrutura e autoridade

A raiz `governanca-documental-plugin/` do ZIP corresponde a `plugin.json`, `.codex-plugin/plugin.json` e `skills/governanca-documental-institucional/` no repositório. Os quatro DOCX canônicos são Contrato Operacional 0.9, Padronização 3.7, Qualidade e Construção de Conteúdo 1.4 e Modelo Formal do Workflow 0.6. As transcrições Markdown e o [portal de consulta](https://johanngf.github.io/gf_ferramentas_internas/governanca/) são referências complementares.

## Origem e distribuição

O instalável homologado `Governanca_Documental_Plugin_Importavel_v0.4.4.zip` tem 481.425 bytes e SHA-256 `3b7d9fb31ab358b8687cb7a3d71a8eca660bb09a4dabcd836bd9128fa4ef787f`. O [inventário](tests/source_0.4.4.json) registra os 62 arquivos originais. Os inventários v0.3.0 e v0.2.2 permanecem disponíveis para consulta histórica. Os snapshots Source code do GitHub são gerados separadamente.

O escopo de uso é institucional (`internal-single-organization`), com titularidade e direitos reservados. A distribuição é pública e segue o modelo aprovado. Para atualizar, remova a instalação anterior, instale o ZIP oficial, confira a Skill e as fontes e invoque o plugin explicitamente. A [documentação versionada da v0.3.0](https://github.com/johanngf/plugin_governanca_documental/blob/v0.3.0/README.md) registra a integração anterior.

## Rotas de execução

1. Prefira os scripts nativos quando o ambiente os disponibilizar.
2. Se necessário, use o auxiliar do Projeto ou um executor local reutilizável com integridade conferida. Quando o host permitir anexar arquivos às fontes do Projeto, o executor pode ser anexado como arquivo Python.
3. Se o auxiliar não estiver disponível, use a recuperação textual integral quando viável. A recuperação segmentada é a contingência.

O auxiliar opcional `Governanca_Documental_Executor_0.4.3.py` tem 47.695 bytes e SHA-256 `1cd351d295940d32fbc7cc6f0ca8a2d5ce42957440377273f78998226ab09a71`, conforme `runtime_bootstrap.sha256` do manifesto. É idêntico a `scripts/portable_gate.py` e está disponível como asset separado da release. Um auxiliar 0.4.3 já instalado e íntegro pode ser reutilizado. Se houver divergência de integridade, interrompa a rota afetada sem executar a cópia divergente ou improvisar outro auditor. O plugin inclui os arquivos necessários, com execução dependente do runtime e das permissões do host.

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

A regressão local desta integração, com Python 3.12.3 e as dependências fixadas no CI, aprovou os cinco verificadores. A suíte da Skill descobriu 199 testes, com 198 aprovados e um ignorado por ausência de amostra externa. Os 11 testes do repositório passaram.

O workflow `.github/workflows/validate.yml` executa os sete comandos em pull requests e pushes para `main`, com Ubuntu 24.04, Python 3.12 e permissões de leitura. O [CI pós-merge da v0.4.4](https://github.com/johanngf/plugin_governanca_documental/actions/runs/46915315746) confirmou cinco verificadores e 209 testes aprovados, com um teste ignorado. Consulte o [CI pós-merge da v0.3.0](https://github.com/johanngf/plugin_governanca_documental/actions/runs/46441187138) para a evidência histórica.

A suíte original inclui um teste condicional com amostra externa em `/mnt/data/`; ele é ignorado quando a amostra não está disponível. Os scripts `regression_samples.py` e `regression_bt01_bt04.py` exigem artefatos externos não incluídos no pacote. Sua presença não comprova execução desses cenários nesta migração.

## Limites da evidência

A auditoria OOXML é parcial e os gates automatizados têm escopo limitado. A execução depende de leitura íntegra, escrita, Python e acesso aos bytes do DOCX no host consumidor. Os resultados automatizados não substituem inspeção visual, avaliação semântica, validação humana ou aprovação institucional.

A consolidação do responsável registra a homologação definitiva da 0.4.4 e a aprovação posterior de O-07. O manifesto original permanece com `release_status: stable`, `release_validation.status: local_validation_completed_pending_host` e `host_validation: pending_O07`. O pacote local de evidências antecede o fechamento de O-07 e os logs completos de host não foram fornecidos.

A consolidação cobre O-01 a O-07, com O-03/O-04 aprovados localmente. Na 0.4.3, a regressão histórica registrou 198 aprovados e um dispensado. Na 0.4.4, passaram sete verificações focais da rota auxiliar e sete de eficiência de transporte. As suítes se sobrepõem. Consulte o [changelog](CHANGELOG.md) para os escopos e métricas registrados.

Na Amostra A, o gate registrou `passed_partial_scope` e `institutional_release: not_authorized`, artefato inalterado, reauditoria positiva, zero erros e uma advertência sobre a atualização de SEQ/REF ainda sem demonstração. O perfil `institutional-v3.7` diagnostica alinhamento geométrico declarado de figuras. A auditoria não cobre todo o XSD nem comprova a geometria renderizada, a semântica ou a aprovação institucional. As evidências não estabelecem homologação universal em ChatGPT, Claude ou Word para Web.

O registro histórico da preparação local permanece em [docs/MIGRACAO_0.2.2.md](docs/MIGRACAO_0.2.2.md). O estado pós-merge, a reexecução dos testes e a conferência do ZIP original estão em [docs/PRE_RELEASE_0.2.2.md](docs/PRE_RELEASE_0.2.2.md).
