# Termômetro Urbano

Quanto a temperatura subiu (°C por década) em Manaus, Cuiabá, São Paulo e Porto Alegre desde 2001, e os dias de calor extremo ficaram mais frequentes?

> *English summary: temperature trends and heat extremes in four Brazilian state capitals, using hourly INMET station data. Work in progress.*

## Resultado

Em construção. Aqui vai o resumo em 5 linhas, com a tendência e o intervalo de confiança de cada capital.


## Dados

- Fonte: [INMET — Dados Históricos](https://portal.inmet.gov.br/dadoshistoricos), dados horários de estações automáticas.
- Estações: (tabela com código, cidade e início de cada estação — semana 3)
- Os dados não estão no repositório; o script de download recria `data/raw/`.

## Método

1. Leitura e limpeza dos CSVs do INMET (`src/inmet.py`)
2. Relatório de qualidade e critério de cobertura
3. Análise exploratória (ciclo diurno e sazonal)
4. Tendência com três intervalos: OLS, Newey-West e bootstrap em blocos
5. Dias de calor extremo (acima do percentil 95 de 2001–2010)

## Estrutura

    src/          funções de leitura e limpeza
    notebooks/    qualidade, EDA e inferência
    data/         dados brutos e processados (fora do Git)
    reports/      gráficos finais

## Como reproduzir

    git clone https://github.com/SEU-USUARIO/urban-thermometer.git
    cd urban-thermometer
    python -m venv .venv
    .venv\Scripts\activate          # Windows
    source .venv/bin/activate       # Mac/Linux
    pip install -r requirements.txt

## Limitações

Em construção. Exemplo do que entra aqui: uma estação por cidade mede a tendência local, que inclui o efeito da urbanização, e não o clima da região.