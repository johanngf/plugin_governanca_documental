# Geração de diagramas gráficos institucionais — recurso auxiliar

Este recurso operacionaliza as seções 6.3 da Qualidade vigente e 8.6 da Padronização vigente. Não é uma quinta fonte normativa. Use quando houver benefício semântico; não imponha cards a UML/BPMN ou outras notações específicas. Não converter automaticamente diagramas textuais em imagens.

## Contrato de entrada e execução

O gerador `scripts/render_diagram.py` exige Python com Pillow e fontes locais Arial ou equivalentes métricos reconhecidos (Arimo, Liberation Sans). Não instala dependências nem fontes, não usa rede. Não distribui fontes. Fontconfig é utilizado apenas para descoberta local; se indisponível, informe `--font-regular` e `--font-bold` com arquivos locais. Confira a família efetiva e os hashes no relatório. Para SVG, a fonte precisa existir também no ambiente de exibição; não se presume equivalência do rasterizador do editor.

Exemplo (`diagram.json`):

```json
{
  "type": "sequential",
  "width_pt": 464.8,
  "max_height_pt": 650,
  "max_per_row": 3,
  "alt_text": "A preparação antecede a validação; só então a entrega é registrada.",
  "note": "A entrega depende da validação.",
  "groups": [{"nodes": [
    {"id": "a", "title": "Preparar", "body": "Definir o escopo"},
    {"id": "b", "title": "Validar", "body": "Conferir evidências"},
    {"id": "c", "title": "Registrar", "body": "Identificar a entrega"}
  ]}],
  "edges": [{"from": "a", "to": "b"}, {"from": "b", "to": "c"}]
}
```

```bash
python scripts/render_diagram.py diagram.json --output-prefix pasta/figura
```

Produz `figura.png` (4 px/pt, 288 DPI), `figura.svg` (mesma geometria, texto vetorial) e `figura.json` (medidas planejadas, fontes, relações, descrição alternativa e hashes dos resultados). Preserve o JSON de entrada junto com o relatório, quando pertinente à rastreabilidade. Utilize um prefixo novo para evitar sobrescrever evidências. A largura deve refletir a largura real disponível; A4 padrão retrato ≈ 464,8 pt, paisagem ≈ 711,5 pt. `max_height_pt` deve refletir o espaço disponível incluindo a legenda e não é calculado pelo script. A saída não é um DOCX nem uma aprovação visual.

| `type` | Topologia admitida pelo gerador |
|---|---|
| `sequential` | Um grupo, arestas entre consecutivos, linhas adicionais com marcador de continuidade |
| `concepts` | Grupos de cards independentes, sem arestas |
| `lifecycle` | Um grupo sequencial; com `recurring: true`, incluir aresta final→início, representada por retorno externo e nota |
| `comparison` | Dois ou mais grupos com `label`, arestas consecutivas dentro de cada grupo, sem arestas entre grupos |
| `branch` | Dois grupos: um card de origem e dois a quatro destinos; arestas origem→destinos |
| `hierarchy` | Mesma topologia simples; relação hierárquica explicitada nos títulos/descrições |
| `decision` | Uma decisão superior (losango), dois a quatro destinos e `label` distinto obrigatório em cada aresta de saída |
| `relationship` | Cadeia horizontal de até quatro cards ou ramificação simples; rótulos de aresta opcionais, acomodados adaptativamente |

IDs únicos (letras ASCII, números, hífen, underscore). `groups` preserva a ordem de leitura; `edges` é explícito e validado, não é inferido pelo renderizador. `max_per_row` entre 1 e 4, padrão 3. Não representar ciclos, cruzamentos, convergências, múltiplos níveis ou relações arbitrárias que excedam a topologia admitida: utilizar outro mecanismo determinístico adequado, ou divisão semanticamente correta. Não omitir arestas para fazer o layout passar. Textos indivisíveis muito longos, rótulos que não cabem ou altura acima do limite provocam falha; reorganize o conteúdo sem perda semântica. Os valores dimensionais da norma são referências; a medição de fonte pode exigir entrelinhamento ou espaçamento maior. Não reescrever condições para contornar limitação do gerador.

## Inserção e validação

1. Defina o conteúdo e valide relações contra as fontes antes da geração. Quando complexo, preserve equivalente textual acessível; não invente ações, condições ou dependências.
2. Meça a largura útil efetiva e a altura disponível, respeitando a orientação autorizada; escolha SVG se o ambiente o suportar ou PNG para compatibilidade. Use largura planejada, calcule a altura proporcionalmente. Não ajuste ambos os eixos de forma independente. Centralize o parágrafo, sem recuos, e associe à legenda nativa de figura (SEQ Figura), fora da imagem.
3. Preencha `wp:docPr/@descr` com descrição alternativa específica, sem numeração obsoleta. Não confunda presença de descrição com qualidade semântica. Revise texto, legenda, descrição e referências juntos.
4. Renderize o documento final. Verifique cortes, fontes efetivas, cores, conectores, associação e paginação. O relatório do gerador registra medidas planejadas e a geometria suportada, mas não comprova a fidelidade semântica nem a aparência em Word. O auditor verifica presença de descrição alternativa de figuras informativas e proporção de PNG/JPEG simples (tolerância de arredondamento de 1%); vetores, recorte/rotação e composições complexas requerem inspeção. Não infere tamanhos internos de imagem.
5. Se o script estiver acessível apenas como texto, confira o SHA-256 do manifesto e da cópia local antes de executar. Não simule execução. Se não puder transportar, houver falta de Pillow ou fonte adequada, empregue mecanismo equivalente documentado e verifique o resultado; bloqueie apenas a parte que não puder ser validada. Não exigir MCP, rede ou instalação de fontes no host.

### Inserção e posicionamento efetivo

Em figuras simples centralizadas em parágrafo próprio, explicite `wp:inline/@distL="0"` e `@distR="0"`, salvo configuração específica justificada. Confira recuos diretos/herdados, área útil local, dimensões e `wp:effectExtent`. Objetos flutuantes exigem tratamento próprio. Inspecione a posição efetiva no documento renderizado; quando inconclusiva, meça os centros da referência e da figura, preservando proporções e conteúdo. Não compense deslocamentos do DOCX alterando a imagem.


### Associação com a legenda e margens internas

Avalie separadamente a área vazia incorporada à imagem e o afastamento externo produzido pela caixa de linha e pelos parágrafos. A margem externa interna de referência da Padronização continua aplicável; adapte-a quando a composição justificar, sem adotar novo mínimo ou máximo fixo. Evite áreas ociosas artificiais, especialmente abaixo da última informação gráfica próxima à legenda. Preserve contorno, notas, legibilidade, relações, proporções dos elementos e conteúdo; ao recortar área efetivamente vazia, recalcule a extensão de inserção proporcionalmente para não deformar ou redimensionar indevidamente os elementos, preserve a imagem original quando necessário e confira texto alternativo e referências. Não recorte conteúdo, não elimine notas nem reduza arbitrariamente fontes. Consulte a configuração técnica de parágrafos exclusivamente gráficos em `docs/MATERIALIZACAO_COMPONENTES.md`; não tente corrigir a caixa de linha do DOCX alterando a imagem. As medições locais da Figura 2 (v1.10) demonstraram contribuição da margem interna, não estabelecem 8 pt como novo parâmetro normativo. Não alterar o gerador por esse achado isolado.
