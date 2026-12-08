# Ensaio controlado de interoperabilidade — Word para Web

Documento **auxiliar de teste**, não fonte normativa. Não pressupõe que o host tenha executado este teste nem que todas as funções estejam disponíveis em todas as contas.

## Entrada

Usar cópia de DOCX previamente auditado e com título hierárquico, campo de página, sumário automático (quando aplicável), hyperlinks/bookmarks e controle de revisão. Preservar bytes e hash do original. Um DOCX sem sumário não testa atualização de sumário.

## Execução controlada no ambiente de consumo

Realize autonomamente quando houver acesso autorizado; use colaboração pontual de quem tenha acesso somente se necessária e acordada. Não exigir repetição manual de ensaios já suficientes nem presumir disponibilidade do editor. Para uma investigação focal, execute somente os passos pertinentes ao defeito, distinguindo abertura, renderização, edição e regravação.

1. Carregar cópia no OneDrive e abrir no Word para Web. Registrar se a abertura apresentou alerta de conversão, correção ou perda de recursos.
2. Conferir as seções no painel de navegação por títulos, quando disponível. Testar pelo menos um título do início e um do final; não aceitar identificadores técnicos no lugar de nomes.
3. Testar links de sumário e hyperlinks internos. Separar navegação bem-sucedida de ausência de recurso na interface.
4. Em **cópia de trabalho**, alterar temporariamente um título, tentar atualizar o sumário pelo recurso disponibilizado (quando existir), conferir se a alteração foi refletida e restaurar o título. Se a atualização não estiver disponível, classificar como `recurso não disponível/não verificável`, não como aprovação automática.
5. Salvar a alteração controlada, obter uma cópia do DOCX, fechar e reabrir; verificar se conteúdo, estilos, links, cabeçalhos, rodapés e paginação permaneceram legíveis. Registrar a operação efetivamente realizada — abertura não comprova salvamento.
6. Entregar os dois DOCX, uma nota dos passos realizados, capturas de eventuais problemas e os hashes. Reauditar o arquivo baixado e comparar alterações OOXML explicáveis.

## Resultados separáveis

- `abertura`: passou / falhou / não verificável
- `painel_titulos`: passou / falhou / não disponível
- `hyperlinks`: passou / falhou / não disponível
- `atualizacao_sumario`: passou / falhou / não disponível / não aplicável
- `edicao_salvamento_download`: passou / falhou / não realizado
- `reabertura`: passou / falhou / não realizado
- `comparacao_estrutural`: passou / falhou / pendente

**Não certificar compatibilidade universal** com Word para Web a partir de um único ensaio nem alterar o artefato original para forçar um resultado positivo.


## Cenários focais de regressão — Sumário e figura–legenda

Aplique somente quando houver produção, correção ou investigação que afete essas propriedades. Utilize cópias controladas e compare original/corrigido sem alterar conteúdo, campos, dimensões gráficas ou links desnecessariamente. Consulte o guia de materialização para as configurações de referência.

| Cenário | Conferência objetiva | Evidência e limite |
|---|---|---|
| Sumário com três níveis e títulos de extensões variadas | Tabulação direita comum nos estilos, líder pontilhado, recuos, entrelinha simples; ausência de número isolado em outra linha; números de 1–3 dígitos, retrato/paisagem quando pertinentes | Inspecionar todas as entradas afetadas, preservar PAGEREF/TOC e destinos; reavaliar títulos longos e reservas excessivas; registro de renderização local não comprova Word para Web |
| Figura inline e legenda inferior | Comparar a mesma imagem e dimensões, propriedades de associação, entrelinha e tamanho técnico do marcador/run; medir da borda inferior da imagem à legenda e avaliar também conteúdo gráfico visível e texto posterior | Registrar editor, versão quando conhecida, zoom ou escala quando disponível, unidade e método; medidas em pixels de captura não são pontos normativos |
| Atualização ou regravação | Quando realizada, conferir preservação da estrutura, campos, links, caches e composição após reabertura | Não equiparar abertura a regravação; se indisponível, registrar não verificado |

Referências de manutenção: v1.14 da Diretriz de Governança de Releases contém 50 entradas com reserva de 9 pt nos três estilos e renderização local bem-sucedida (relato do tópico de origem). A prova de estresse local mostrou risco em títulos longos. Para figuras, o primeiro ensaio A/B não resolveu o afastamento no Word para Web; o segundo C/D mostrou melhoria significativa ao aplicar 1 pt ao marcador e ao run exclusivamente gráfico. Capturas comprovam o comportamento naquele cenário, não a atualização de campos, a regravação ou compatibilidade universal. Não solicitar novo ensaio manual apenas para republicar a mesma orientação.
