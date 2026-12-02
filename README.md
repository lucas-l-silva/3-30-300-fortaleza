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

- Coleta e tratamento dos dados: os três scripts em `dados/` (cruzamento das regras com a renda por bairro, montagem das camadas geoespaciais por hexágono, cálculo do índice agregado);
- Investigação da Regra 3: Reprodução e expansão da metodologia de Croeser, et al;
- Mapa principal: as camadas de hexágono por regra, a camada de renda sobreposta, o zoom e o pan, e a correção da geometria dos polígonos.
- Tooltip do mapa e o painel de mini-dossiê do bairro selecionado.

**Francisco Lemuel**

- Painéis P1 (scatter), P2 (donut e bolhas) e P3 (ranking).
- Heatmap "Renda x regras".
- Sincronização da seleção entre os painéis e o mapa (clicar numa fatia do donut, numa bolha ou numa barra atualizando os outros gráficos).
- Revisão das cores e das legendas pensando em acessibilidade.

## Dificuldades enfrentadas e lições aprendidas

Dificuldades enfrentadas e lições aprendidas
- Camadas e zoom do mapa: A ordem de desenho prejudicava a sobreposição da renda, e bind: "scales" não funcionava bem com o geoshape. Aplicamos o zoom ao SVG renderizado via CSS, o que também esclareceu a diferença entre a especificação e o elemento exibido.
- Tooltip e cliques: O contorno capturava os eventos antes dos hexágonos. Movemos tooltip, clique e seleção para os hexágonos e deixamos o contorno apenas como referência visual.
- Seleção de vários bairros: Seleções vindas de outros gráficos destacavam só o primeiro bairro. Corrigimos o armazenamento da seleção para usar uma tupla por valor.
- Cor da camada de renda: A fusão das escalas entre camadas tornava a renda quase invisível. Definimos escalas de cor independentes com resolve.
- Heatmap de renda: As cores pouco variavam porque o domínio vinha dos 120 bairros, enquanto o gráfico mostrava quatro médias. Passamos a calculá-lo a partir dessas médias.
- Acessibilidade: Substituímos a escala vermelho–amarelo–verde do índice por uma escala sequencial de um único matiz.

## Apresentação e entregáveis

- Screenshots completos: [`entregas/screenshots/`](entregas/screenshots/).
