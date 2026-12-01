# Regras 3-30-300 x Renda em Fortaleza, por bairro

Produto da disciplina de Visualização de Dados, de Lucas Lopes Silva e Francisco Lemuel.

## Como rodar

```
python3 -m http.server 8000
```

Depois abrir `http://localhost:8000/`. Não tem build, Vega, Vega-Lite e Vega-Embed vêm direto de CDN no `index.html`. Não abra o arquivo com duplo clique: por `file://` os navegadores bloqueiam o carregamento dos dados locais e o mapa fica em branco.

## O que o produto mostra

O mapa principal tem quatro botões de métrica (Regra 3, Regra 30, Regra 300 e índice agregado). Cada um dos 2480 hexágonos, com cobertura completa nas três regras, é colorido em faixas de compliance ou, no modo índice, pela quantidade de regras que cumpre. O nome do bairro, o clique de seleção e o tooltip completo com compliance, renda e bairro estão na própria camada de hexágono, não numa camada de contorno separada por cima (isso chegou a esconder o tooltip numa versão anterior, está explicado em `dados/README.md`). O contorno dos 120 bairros continua visível no mapa, só que agora é só referência visual, sem capturar clique ou hover.

- 3 árvores visíveis: usa `pct_rule3_regular`, a metodologia que o GrID chama de "Proposed" (ver `dados/README.md`).
- Cobertura de copa: usa `cobertura_pct`, cumpre a regra a partir de 30%.
- Acesso a área verde em até 300m: usa `pct_rule300_sim_orla`, calculado a partir de 729 mil edificações, sempre considerando a orla (praia) como área verde. O contorno azul no mapa marca as áreas verdes de 0,5 hectare ou mais usadas no cálculo.
- Índice agregado: soma o compliance normalizado (0 a 1) das três regras por hexágono, dando um valor de 0 a 3. O mapa colore pela quantidade de regras cumpridas (ver a seção de acessibilidade de cores abaixo), não pelo índice contínuo, que aparece no tooltip, no scatter e no ranking. A combinação específica de regras cumpridas continua disponível como texto no tooltip. O cálculo completo e as limitações estão em `dados/README.md`.

O zoom do mapa (roda do mouse ou os botões de mais, menos e reset) e o arrastar para navegar são feitos por fora do Vega-Lite, com um transform de CSS sobre o SVG renderizado, porque o `bind: "scales"` do Vega-Lite não funciona direito num geoshape puro sem encoding de lon/lat.

A camada de renda (checkbox com controle de opacidade) sobrepõe o hexágono da métrica ativa, colorido pelo quintil de renda. O hover em qualquer hexágono sempre mostra o bairro, o valor de compliance e o quintil de renda, com ou sem essa camada ligada. A faixa oficial do IBGE também aparece no tooltip, mesmo não sendo mais a cor usada no mapa.

Os painéis estão todos ligados ao mapa nos dois sentidos: clicar um bairro no mapa filtra os painéis, e clicar numa fatia do donut, numa bolha ou numa barra do ranking destaca o bairro correspondente no mapa.

- Bairro selecionado (mini-dossiê): ao selecionar um bairro, um painel mostra de uma vez a renda média, a cobertura de copa, o percentual de 3 árvores visíveis, o acesso em até 300m e o índice agregado, não só o valor da métrica ativa no mapa.
- P1, scatter: o eixo X muda com a métrica ativa (compliance da regra ativa ou o índice de 0 a 3) e o eixo Y é a renda em escala logarítmica.
- P2, donut ou bolhas: nas Regras 3 e 30 é um donut de maioria cumpre/não cumpre, e no índice agregado é um donut de quantas das três regras o bairro cumpre, sempre com o valor exato do bairro selecionado no centro; clicar numa fatia lista os bairros daquela categoria. Na Regra 300, que não tem uma maioria clara, é um gráfico de bolhas por faixa de percentual, e clicar numa bolha destaca os bairros daquela faixa no mapa.
- P3, ranking: os 10 maiores (em verde) e os 10 menores (em terracota) na métrica ativa; clicar numa barra destaca o bairro no mapa.
- Heatmap "Renda x regras": três colunas, uma para cada regra, com o eixo de renda crescendo de baixo para cima.

No final da página, a seção de hipóteses comenta as três correlações entre renda e cada regra, além da pergunta sobre quais bairros sofrem mais.

## Dados

A proveniência completa está em [`../dados/README.md`](../dados/README.md), junto com os três scripts usados: [`cruzar_regras_renda.py`](../dados/cruzar_regras_renda.py) monta a tabela por bairro, [`calcular_camadas_mapa.py`](../dados/calcular_camadas_mapa.py) monta as camadas geoespaciais do mapa e [`calcular_indice_agregado.py`](../dados/calcular_indice_agregado.py) calcula o índice agregado. Vale destacar um detalhe técnico registrado lá: hexágonos vindos de fontes diferentes podem ter a orientação dos polígonos invertida entre si, e sem corrigir isso o mapa renderiza errado.

## Acessibilidade de cores

Revisamos as cores do produto sem usar um simulador dedicado de daltonismo, seguindo boas práticas gerais (paletas do ColorBrewer, escalas de um hue só para evitar confusão entre vermelho e verde).

- Índice agregado: o mapa, o scatter e o donut coloriam por quantas regras o bairro cumpre usando uma escala divergente de vermelho a amarelo a verde, que é uma combinação ruim para o tipo mais comum de daltonismo. Trocamos por uma escala sequencial de um hue só, do verde claro ao escuro, a mesma já usada nos mapas de compliance das três regras. A legenda também ficou mais simples, com 4 cores (de 0 a 3 regras cumpridas); a combinação específica de regras continua disponível como texto no tooltip.
- Renda por hexágono: trocamos de uma escala laranja/vermelho para uma escala azul sequencial, que não se confunde com a escala verde de compliance quando as duas camadas aparecem juntas e também é mais robusta a qualquer tipo de daltonismo.
- No ranking (P3) e nos pares de cumpre/não cumpre usamos verde escuro contra um tom claro ou neutro, então o contraste também funciona por luminosidade, não só pela cor em si.
- Não chegamos a fazer uma auditoria formal com simulador dedicado de daltonismo, algo que recomendaríamos antes de uma eventual publicação externa do produto.

## Pendências conhecidas

- Não implementamos uma janela de resolução variável de hexágono (H3 em diferentes resoluções): os dados que temos só têm uma resolução por regra.
- A faixa de renda do IBGE é pensada para renda familiar, e está sendo aplicada aqui a uma renda individual krigada, por falta de um corte equivalente. Por isso a cor do mapa usa quintis da distribuição real da cidade, e a faixa do IBGE fica só no tooltip, como referência oficial.
- O índice agregado trata hexágonos sem edificação residencial na Regra 300 (cerca de 363 dos 2480) como "não cumpre" essa regra na soma, o que não é o mesmo que "sem dado". Os dois casos ficam indistinguíveis no índice somado (mais detalhes em `dados/README.md`).
