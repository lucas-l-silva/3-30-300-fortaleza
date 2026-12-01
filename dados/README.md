# Dados: como foram obtidos e processados

Este documento explica de onde vêm os números usados no site e como cada regra foi calculada. É a continuação natural do README principal, que fica na raiz do repositório.

## Fontes

As Regras 3, 30 e 300 não foram calculadas do zero para este projeto. Usamos resultados já processados do ecossistema de pesquisa 3-30-300 do GrID/INCT-INFRA, da UFC, para Fortaleza. A renda vem de duas fontes combinadas: a krigagem de 2022 feita pela SEFIN, que dá um valor contínuo por ponto no espaço, e o Censo 2022 do IBGE junto com a SEFIN para a renda por bairro. As áreas verdes usadas como referência visual no mapa vêm do mesmo inventário do pipeline 3-30-300.

## Renda por hexágono e por bairro

A renda por hexágono é a média dos pontos da krigagem de 2022 que caem dentro de cada hexágono. Guardamos duas classificações dessa renda: a faixa oficial do IBGE (baixa até R$6.484, média até R$16.210, alta acima disso) e o quintil da distribuição real da cidade. A faixa do IBGE é pensada para renda familiar, e estamos aplicando numa renda individual krigada, então ela acaba concentrando quase tudo em baixa ou média, com pouca distinção visual. Por isso o mapa usa o quintil para colorir, e a faixa do IBGE aparece só no tooltip, como referência. Os cortes de quintil foram calculados uma vez, usando os hexágonos da Regra 30 (que cobrem a cidade inteira), e reaplicados nos outros grids de hexágono, pra manter a mesma escala nos três mapas.

## Regra 3: qual metodologia estamos usando

A Regra 3 teve um problema de interpretação que vale registrar. O arquivo `dataset_delta/processamento_gs_nature.geojson` (e a versão em parquet) traz, para cada um dos 2480 hexágonos, duas colunas de compliance da Regra 3 lado a lado: `pct_rule3_nature` e `pct_rule3_regular`. São dois jeitos diferentes de calcular a visibilidade de árvores, não duas fontes de dado ou duas cidades diferentes. O notebook que o próprio GrID usa para gerar as figuras do artigo (`maps_gs.ipynb`, na mesma pasta do pipeline) rotula essas colunas: `pct_rule3_regular` é a que eles chamam de "Proposed 3TV compliance", e `pct_rule3_nature` é a "Baseline 3TV compliance".

Numa rodada anterior deste projeto usamos `pct_rule3_nature` por engano, achando que a versão "proposed" seria de outro pipeline (que na verdade cobre outras cidades, não Fortaleza). Isso só foi corrigido depois de ler o notebook do GrID com atenção. A correção mudou bastante os números principais do projeto:

| | Nature (usada por engano antes) | Regular / Proposed (versão atual) |
|---|---|---|
| Correlação com renda, por bairro | perto de 0,02, a mais fraca das três regras | perto de 0,45, a mais forte das três |
| Bairros que cumprem a Regra 3 | 107 de 120 | 13 de 120 |
| Índice agregado médio da cidade | perto de 1,01 | perto de 0,74 |
| Correlação do índice agregado com renda | perto de 0,09 | perto de 0,26 |

Com a correção, a Regra 3 deixou de ser a regra que praticamente todo mundo cumpria independente de renda, e passou a ser, como a Regra 30, uma regra que a maioria dos bairros não cumpre, e a única das três com uma correlação de renda que não é desprezível. O texto final sobre isso está no site, na seção de hipóteses.

A Regra 3 não existia agregada por bairro nas fontes originais. Calculamos isso em `calcular_camadas_mapa.py`, atribuindo cada hexágono ao bairro em que seu centroide cai e tirando a média de `pct_rule3_regular` por bairro. Para decidir se um bairro "cumpre" a Regra 3 usamos o limiar de 50% das residências (maioria), já que não existe um corte oficial como os 30% da Regra 30.

## Regra 300: de uma amostra pequena para a cobertura completa

A primeira versão da Regra 300 usada neste projeto vinha de uma amostra de comparação com e sem praia, com valor em só 49 dos 2480 hexágonos. Trocamos para a agregação real do pipeline de roteamento, calculada a partir de 729 mil edificações, que cobre 2117 hexágonos residenciais (o mesmo universo de hexágonos que tem dado na Regra 3). Os hexágonos sem residência continuam sem valor, mas agora é porque realmente não há residência ali, e não porque fazem parte de uma amostra pequena.

Também calculamos a Regra 300 considerando a orla como área verde, já que grande parte da cidade fica perto da praia e isso muda bastante o resultado (a média da cidade sobe de cerca de 27% para cerca de 30% quando a orla conta). Essa é a versão que o site mostra por padrão, sem ser mais um checkbox como foi numa versão anterior.

## Índice agregado

O índice agregado soma o compliance normalizado (0 a 1) das três regras em cada hexágono, dando um valor de 0 a 3. A Regra 30 usa um grid de hexágonos próprio, diferente do grid da Regra 3 e 300, então seu valor entra por uma junção espacial (centroide do hexágono dentro do polígono da Regra 30), não por id direto.

Cerca de 363 dos 2480 hexágonos não têm nenhuma residência cadastrada para a Regra 300. Para esses, a Regra 300 entra como 0 na soma, o que não é a mesma coisa que "não cumpre": é "não temos esse dado". Os dois casos ficam misturados no índice somado, uma simplificação que decidimos fazer por causa do tempo disponível, mas que está sinalizada numa coluna separada para quem quiser filtrar depois.

No nível de bairro, além da média do índice dos hexágonos, calculamos também quantas das três regras cada bairro cumpre (de 0 a 3), usando os mesmos limiares de "cumpre?" já definidos para cada regra individualmente. É esse número de regras cumpridas, e não o índice contínuo, que colore o mapa no modo "Índice agregado": o índice contínuo aparece no tooltip, no eixo do scatter e no ranking.

O índice médio da cidade, já com a Regra 3 na metodologia correta, fica perto de 0,74 (de 0 a 3). A correlação do índice por bairro com a renda fica perto de 0,26, puxada principalmente pela Regra 3.

## O nome do bairro ficou no próprio hexágono, não numa camada por cima

Numa versão anterior do mapa, o nome do bairro vinha de uma camada de contorno transparente desenhada por cima dos hexágonos, só para capturar clique e mostrar esse nome. O problema é que essa camada, mesmo transparente, bloqueava o hover dos hexágonos, escondendo o tooltip de compliance e renda que devia aparecer. A correção foi atribuir o nome do bairro a cada hexágono (pela mesma junção espacial por centroide usada para agregar a Regra 3) e mover clique, seleção e tooltip completo para a própria camada de hexágono. O contorno dos bairros continua visível no mapa, mas só como referência visual, sem capturar nenhum evento.

## Um detalhe de geometria que dá errado silenciosamente

Hexágonos vindos de fontes diferentes podem ter a orientação dos polígonos (winding) invertida entre si. Sem corrigir isso depois de qualquer reprojeção, o Vega-Lite (por baixo, o d3-geo) desenha a forma como o complemento dela: em vez do hexágono, aparece um retângulo ou blob cobrindo quase o mapa inteiro. A função `corrigir_winding()`, em `calcular_camadas_mapa.py`, cuida disso, e todos os arquivos finais em `site/dados/` já saem corrigidos.

## Limitações a declarar

- A Regra 3 e a Regra 300 usam o limiar de 50% das residências para definir "cumpre ou não" por bairro, porque não existe um corte oficial como o de 30% da Regra 30. É uma decisão nossa, documentada aqui, não um dado da pesquisa original.
- A faixa oficial do IBGE usada no tooltip é pensada para renda familiar, e está sendo aplicada aqui a uma renda individual krigada, por falta de um corte equivalente.
- O índice agregado trata hexágonos sem dado de Regra 300 como "não cumpre" na soma, o que mistura "não cumpre" com "sem dado". Isso é sinalizado numa coluna separada, mas não é visível no índice somado em si.
- Os dados brutos de edificações e da rede de caminhabilidade usados para calcular a Regra 300 (de centenas de MB a mais de 1GB) não entraram neste repositório por causa do tamanho. Só os resultados finais já processados, que são os que o site usa, estão aqui.
