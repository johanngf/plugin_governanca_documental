# Governança Documental Institucional — Plugin

A [release estável v0.3.0](https://github.com/johanngf/plugin_governanca_documental/releases/tag/v0.3.0) do plugin de Governança Documental Institucional, com a **Skill v1.2.0**, foi publicada em 30/11/2026. Baixe o [ZIP oficial](https://github.com/johanngf/plugin_governanca_documental/releases/download/v0.3.0/Governanca_Documental_Plugin_Importavel_v0.3.0_ESTAVEL.zip) e consulte o [portal de instalação e uso](https://johanngf.github.io/gf_ferramentas_internas/governanca/).

O repositório foi renomeado de `skill_governanca_documental` para `plugin_governanca_documental`. A [v0.2.2](https://github.com/johanngf/plugin_governanca_documental/releases/tag/v0.2.2) é uma release histórica do plugin. A tag histórica [v1.0.0](https://github.com/johanngf/plugin_governanca_documental/tree/v1.0.0) registra a distribuição da Skill independente, com seus procedimentos e evidências próprios.

## Estrutura e autoridade

A raiz `governanca-documental-plugin/` do ZIP corresponde a `plugin.json`, `.codex-plugin/plugin.json` e `skills/governanca-documental-institucional/` no repositório. Os quatro DOCX canônicos são Contrato Operacional 0.9, Padronização 3.6, Qualidade e Construção de Conteúdo 1.4 e Modelo Formal do Workflow 0.6. As transcrições Markdown e o [portal de consulta](https://johanngf.github.io/gf_ferramentas_internas/governanca/) são referências complementares.

## Origem e distribuição

O ZIP aprovado `Governanca_Documental_Plugin_Importavel_v0.3.0_ESTAVEL.zip` tem 398.476 bytes e SHA-256 `d8b4811e733b8f45e0ac9acd5736d4beffa7d412c4d25d5b0eeae8976e9af8f2`. O inventário `tests/source_0.3.0.json` registra os 41 arquivos originais por caminho, tamanho e hash. O inventário da v0.2.2 permanece como registro histórico.

As notas originais registram a distribuição interna. Uma decisão posterior autorizou a distribuição pública do ZIP original aprovado. A release foi publicada como imutável e constava como **Latest** na conferência de 01/12/2026. A tag anotada `v0.3.0` resolve para o commit `e4f54dd586cb6062590c2ae30e84fabbba58867e`. O [CI pós-merge](https://github.com/johanngf/plugin_governanca_documental/actions/runs/46441187138) foi concluído com sucesso. O uso permanece institucional, com autoria e titularidade da organização e direitos reservados. Os snapshots Source code do GitHub são gerados separadamente.

Para instalar ou atualizar, baixe o ZIP oficial, remova a instalação anterior e instale o pacote atual. Confira a Skill v1.2.0 e as quatro fontes canônicas. Selecione e invoque o plugin explicitamente na conversa. O [README versionado](https://github.com/johanngf/plugin_governanca_documental/blob/v0.3.0/README.md) preserva o snapshot de integração da tag.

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
python3 -m unittest discover -s skills/governanca-documental-institucional/tests -v
python3 -m unittest discover -s tests -v
```

O verificador original confere versões, fontes, hashes, transcrições e bootstrap. Os testes do repositório complementam a conferência de tamanhos e da identidade byte a byte de todos os arquivos distribuídos. Para detalhes de execução, consulte os documentos originais em `skills/governanca-documental-institucional/docs/`, em especial `EXECUCAO_PORTATIL.md` e `GATE_FORMAL_EVIDENCIAS.md`.

O workflow `.github/workflows/validate.yml` executa os mesmos seis comandos em pull requests e pushes para `main`, com Ubuntu 24.04, Python 3.12 e permissões de leitura. A regressão local descobriu 140 testes em 13 módulos da Skill, com 139 aprovados e um ignorado pela ausência de amostra externa. Os 11 testes complementares do repositório passaram. Na promoção da RC.9, os 140 testes da Skill passaram. No CI pós-merge da tag v0.3.0, os quatro verificadores passaram, 139 testes da Skill passaram e um foi ignorado por ausência da amostra externa. Os 11 testes complementares também passaram no CI.

A suíte original inclui um teste condicional com amostra externa em `/mnt/data/`; ele é ignorado quando a amostra não está disponível. Os scripts `regression_samples.py` e `regression_bt01_bt04.py` exigem artefatos externos não incluídos no pacote. Sua presença não comprova execução desses cenários nesta migração.

## Limites da evidência

A auditoria OOXML é parcial e os gates automatizados têm escopo limitado. A execução depende de leitura íntegra, escrita, Python e acesso aos bytes do DOCX no host consumidor. Os resultados automatizados não substituem inspeção visual, avaliação semântica, validação humana ou aprovação institucional.

O gate portátil foi registrado nas notas como `passed_partial_scope`, com `institutional_release: not_authorized` para a liberação documental institucional. A atualização dos campos TOC, SEQ e REF no Word e no Word para Web permanece sem demonstração para esta versão. H-07 ficou fora do escopo da release. Referências a ensaios históricos nos manifestos foram preservadas com os bytes do instalável.

O registro histórico da preparação local permanece em [docs/MIGRACAO_0.2.2.md](docs/MIGRACAO_0.2.2.md). O estado pós-merge, a reexecução dos testes e a conferência do ZIP original estão em [docs/PRE_RELEASE_0.2.2.md](docs/PRE_RELEASE_0.2.2.md).
