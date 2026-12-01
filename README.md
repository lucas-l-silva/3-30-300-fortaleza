# Regras 3-30-300 x Renda em Fortaleza, por bairro e hexágono

Projeto final da disciplina de Visualização de Dados (UFC, 2026.2), equipe 7: Lucas Lopes Silva e Francisco Lemuel.

Produto ao vivo: https://lucas-l-silva.github.io/3-30-300-fortaleza/

## Tema

A regra 3-30-300 é um critério de arborização urbana: cada residência deveria conseguir ver pelo menos 3 árvores da janela, o bairro deveria ter pelo menos 30% de cobertura de copa, e toda residência deveria estar a no máximo 300 metros de um espaço verde acessível. Este produto cruza o compliance das três regras, calculado para Fortaleza pelo ecossistema de pesquisa do GrID/INCT-INFRA (UFC), com a renda da população, por bairro e por hexágono. A pergunta que guiou o projeto foi se a arborização urbana em Fortaleza também é uma questão de desigualdade de renda.

## Perguntas e hipóteses

| # | Pergunta | O que encontramos |
|---|---|---|
| 1 | Bairros de renda mais alta têm mais cobertura de copa (Regra 30)? | Não, pelo menos não isoladamente. A correlação de Pearson entre os 120 bairros fica em torno de 0,08, considerada fraca. Tem bairro de renda baixa com cobertura alta (Siqueira, por exemplo) e bairro de renda alta com cobertura baixa (Salinas). |
| 2 | Bairros de renda mais alta têm mais acesso a área verde em 300m (Regra 300)? | Também não. A correlação fica perto de 0,07, fraca também, calculada a partir de 2.117 hexágonos residenciais e 729 mil edificações. |
| 3 | Bairros de renda mais alta têm mais residências vendo 3 árvores (Regra 3)? | Sim, de forma moderada, e é a correlação mais forte das três, por volta de 0,45. Só 13 dos 120 bairros têm maioria das residências vendo 3 árvores (usando o limiar de 50%), concentrados majoritariamente em bairros de renda mais alta, mas com exceções nos dois sentidos (Moura Brasil, de renda baixa, está entre os de maior compliance; Cidade 2000, de renda intermediária, está entre os de menor compliance). |
| 4 | Quais bairros sofrem mais com a falta de arborização, com ou sem relação de renda? | Só 8 dos 120 bairros cumprem a Regra 30 oficialmente. O ranking (P3) e o índice agregado (soma das três regras, de 0 a 3, com correlação com a renda em torno de 0,26) ajudam a identificar os bairros com pior situação nas três regras ao mesmo tempo, que seriam candidatos a priorização de políticas públicas de arborização. |

No fim, a Regra 30 e a Regra 300 não mostraram relação relevante com a renda nessa agregação por bairro. A Regra 3 foi a exceção, com uma correlação moderada, que não é forte o suficiente para confirmar causalidade nem explica sozinha a maioria dos casos, mas é a única das três com algum sinal real de associação com a renda.

## Como rodar localmente

```
cd site
python3 -m http.server 8000
```

Depois é só abrir `http://localhost:8000/`. Não tem build: Vega, Vega-Lite e Vega-Embed vêm direto de CDN no `index.html`. Não abra o arquivo com duplo clique (`file://`), porque os navegadores bloqueiam o carregamento dos dados locais e o mapa fica em branco.

## Dados

- Regras 3, 30 e 300: resultados já processados do ecossistema de pesquisa 3-30-300 do GrID/INCT-INFRA (UFC) para Fortaleza, com 2.480 hexágonos H3 cobrindo as três regras por completo, agregados também por bairro (120 no total). A Regra 3 usa a metodologia que o próprio artigo do GrID chama de "Proposed 3TV compliance". A Regra 300 foi recalculada a partir de 729 mil edificações e considera a orla (praia) como área verde por padrão.
- Renda: krigagem de 2022 da SEFIN agregada por hexágono (a cor do mapa usa quintis da distribuição real da cidade) e por bairro a partir do Censo 2022 do IBGE junto com a SEFIN. A faixa oficial do IBGE (baixa, média, alta) aparece como referência no tooltip.
- Áreas verdes: polígonos com pelo menos 0,5 hectare do mesmo inventário do pipeline 3-30-300, relacionado ao projeto [canopy-segmentation](https://copas-rmf.pages.dev/) (Lucas Lopes Silva).
- Processamento: Python (`geopandas`, `pandas`), em três scripts dentro de [`dados/`](dados/): [`cruzar_regras_renda.py`](dados/cruzar_regras_renda.py) monta a tabela por bairro, [`calcular_camadas_mapa.py`](dados/calcular_camadas_mapa.py) monta as camadas geoespaciais por hexágono e [`calcular_indice_agregado.py`](dados/calcular_indice_agregado.py) calcula o índice agregado de 0 a 3. A proveniência completa, as decisões de metodologia e as limitações estão declaradas em [`dados/README.md`](dados/README.md).
- Os dados brutos de edificações e da rede de caminhabilidade usados para calcular a Regra 300 (de centenas de MB a mais de 1GB) não entraram neste repositório por causa do tamanho. Só os resultados finais já processados estão aqui, que são os que o site realmente usa. A proveniência completa está registrada em `dados/README.md`.

## Tecnologias

- Visualização: Vega-Lite 5.21, Vega 5.30 e vega-embed 6.26, carregados via CDN, sem build e sem framework JS. A interação e as visões coordenadas usam seleções (`param`) do próprio Vega-Lite, com um pequeno orquestrador em JavaScript puro (`aplicarNovaSelecao`) que sincroniza o estado entre o mapa e os quatro painéis.
- Processamento de dados: Python 3, `geopandas`, `pandas`, H3 (grade hexagonal).
- Publicação: GitHub Pages, implantado por GitHub Actions a cada push em `site/`.

## Evidência dos requisitos mínimos

**Tecnologia Web (Vega-Lite):** implementação única em `site/index.html`, sem outra biblioteca de visualização.

**Interação com visões coordenadas:** clicar um bairro no mapa, numa fatia do donut, numa bolha ou numa barra do ranking atualiza todos os outros painéis e reduz a opacidade dos hexágonos não selecionados no mapa.

![Seleção coordenada: mapa, mini-dossiê, scatter e donut atualizados juntos](entregas/screenshots/05-selecao-bairro-coordenada.jpg)

![Seleção múltipla: hexágonos fora da seleção ficam com opacidade reduzida](entregas/screenshots/07-selecao-multipla-opacidade.jpg)

**Pelo menos 3 tipos de gráfico básico:** scatterplot (P1), donut/pizza (P2) e barras (P3, ranking), visíveis juntos.

![Ranking (barras), heatmap e texto de hipóteses](entregas/screenshots/06-ranking-heatmap-hipoteses.jpg)

**Pelo menos 2 tipos de gráfico especial:** mapa coroplético hexagonal (H3) e heatmap (acima). O painel P2 também vira um gráfico de bolhas na Regra 300.

| Regra 3 (mapa) | Regra 30 (mapa) |
|---|---|
| ![Mapa, 3 árvores visíveis](entregas/screenshots/01-mapa-regra3.jpg) | ![Mapa, cobertura de copa](entregas/screenshots/02-mapa-regra30.jpg) |

| Regra 300 (mapa + bolhas) | Índice agregado + camada de renda |
|---|---|
| ![Mapa, acesso a área verde ≤300m, com bolhas no painel](entregas/screenshots/03-mapa-regra300.jpg) | ![Índice agregado com camada de renda sobreposta](entregas/screenshots/04-mapa-indice-renda.jpg) |

**Cores acessíveis:** ver [`site/README.md#acessibilidade-de-cores`](site/README.md#acessibilidade-de-cores). Usamos escalas sequenciais de um hue só (nunca divergente entre vermelho e verde) para compliance, índice e renda, com legendas sempre com título e unidade.

## Divisão do trabalho

**Lucas Lopes Silva**

- Coleta e tratamento dos dados: os três scripts em `dados/` (cruzamento das regras com a renda por bairro, montagem das camadas geoespaciais por hexágono, cálculo do índice agregado).
- Investigação da proveniência da Regra 3 (identificar e corrigir o uso da metodologia errada, "baseline" em vez de "proposed", e recalcular os números que dependiam disso).
- Mapa principal: as camadas de hexágono por regra, a camada de renda sobreposta, o zoom e o pan, e a correção da geometria dos polígonos (winding).
- Tooltip do mapa e o painel de mini-dossiê do bairro selecionado.

**Francisco Lemuel**

- Painéis P1 (scatter), P2 (donut e bolhas) e P3 (ranking).
- Heatmap "Renda x regras".
- Sincronização da seleção entre os painéis e o mapa (clicar numa fatia do donut, numa bolha ou numa barra atualizando os outros gráficos).
- Revisão das cores e das legendas pensando em acessibilidade.

## Dificuldades enfrentadas e lições aprendidas

No começo tivemos bastante problema de camada no mapa. A ordem de desenho ficava errada e a camada de renda não aparecia no lugar certo em cima do hexágono, às vezes sumindo atrás do contorno dos bairros. Também passamos por uma fase em que os hexágonos ficavam com resolução ruim ao dar zoom, porque a primeira tentativa foi usar o próprio `bind: "scales"` do Vega-Lite num geoshape sem encoding de lon/lat, e isso não funciona direito. A solução foi fazer o zoom por fora, com um transform de CSS em cima do SVG já renderizado, o que também ajudou a entender melhor, na prática, a diferença entre a especificação do gráfico e o elemento efetivamente desenhado na tela, um ponto que vimos na disciplina.

Durante um tempo o tooltip simplesmente não aparecia. O nome do bairro, o tooltip e a interação de clique estavam numa camada de contorno separada por cima da camada de hexágono, e essa camada de cima acabava bloqueando o hover. O mesmo problema afetava a interatividade como um todo, porque o clique ia para o contorno em vez de ir para o hexágono, e nada acontecia nos outros gráficos. Resolvemos movendo toda a interação (clique, seleção e tooltip) para a própria camada de hexágono, deixando o contorno só como referência visual, sem capturar nenhum evento.

Teve também um bug de seleção que demorou para encontrar: quando a seleção de vários bairros vinha de fora do mapa, por exemplo ao clicar numa fatia do donut, só o primeiro bairro da lista ficava destacado. Empurrar uma seleção com vários valores de uma vez só funciona no Vega-Lite com uma tupla por valor dentro do armazenamento interno da seleção, não com uma única tupla contendo um array com vários valores de uma vez.

Outro bug parecido apareceu no mapa do índice agregado com a camada de renda ligada: a renda ficava praticamente invisível, porque o Vega-Lite funde a escala de cor entre camadas quando as duas são discretas, e a camada de renda acabava herdando a paleta de cor do hexágono. Resolvemos adicionando `resolve` com escala de cor independente para as duas camadas.

O heatmap de renda por regra também enganava no começo, porque ficava quase todo da mesma cor. Os limiares de cor estavam sendo calculados em cima da distribuição completa dos 120 bairros, só que o heatmap colore apenas 4 células agregadas (as médias por faixa de renda), que acabavam caindo quase todas na mesma faixa de cor. A correção foi calcular o domínio da escala a partir dos próprios valores agregados, e não da base inteira.

Por fim, revisamos as cores pensando em acessibilidade. A primeira versão do índice agregado usava uma escala que ia de vermelho a amarelo e depois verde, que é justamente uma combinação ruim para quem tem o tipo mais comum de daltonismo. Trocamos por uma escala sequencial de um hue só, do mais claro ao mais escuro, mais robusta nesse sentido.

## Apresentação e entregáveis

- Screenshots completos: [`entregas/screenshots/`](entregas/screenshots/).
