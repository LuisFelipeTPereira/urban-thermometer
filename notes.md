## Arquivo: INMET_SE_SP_A701_SAO PAULO - MIRANTE_01-01-2025_A_31-12-2025.CSV

8769 Linhas No DOC CSV  [8 de metadados + 1 de cabeçalho + 8760 de dados (365 × 24)]
19 colunas 
Separador de colunas: ;
Separador decimal: vírgula (ex.: 21,5)
Codificação: latin-1 (acentos aparecem certos ao abrir como latin-1?)
Valor de falta: [-9999 / vazio — conferir no arquivo]

## Temperatura:

TEMPERATURA DO AR - BULBO SECO, HORARIA (°C)	

TEMPERATURA DO PONTO DE ORVALHO (°C)	
TEMPERATURA MÁXIMA NA HORA ANT. (AUT) (°C)	
TEMPERATURA MÍNIMA NA HORA ANT. (AUT) (°C)	
TEMPERATURA ORVALHO MAX. NA HORA ANT. (AUT) (°C)	TEMPERATURA ORVALHO MIN. NA HORA ANT. (AUT) (°C)

## Colunas data e hora 

Data: formato [ex.: 2025/01/01]

Hora UTC: formato [ex.: 0000 UTC] — está em UTC, São Paulo é UTC−3


## Plano da read_inmet_station

1. abrir o arquivo 2025.csv
2. pular as 8 linhas de metadados
3. ler com ; e vírgula decimal 
4. transformar -9999 em vazio 
5. juntar data e hora em UTC 
6. ficar só com temperatura, orvalho, umidade e chuva

REGIAO:;SE
UF:;SP
ESTACAO:;SAO PAULO - INTERLAGOS
CODIGO (WMO):;A771
LATITUDE:;-23,72444443
LONGITUDE:;-46,67749999
ALTITUDE:;771
DATA DE FUNDACAO:;14/03/18
Data;Hora UTC;PRECIPITAÇÃO TOTAL, HORÁRIO (mm);PRESSAO ATMOSFERICA AO NIVEL DA ESTACAO, HORARIA (mB);PRESSÃO ATMOSFERICA MAX.NA HORA ANT. (AUT) (mB);PRESSÃO ATMOSFERICA MIN. NA HORA ANT. (AUT) (mB);RADIACAO GLOBAL (Kj/m²);TEMPERATURA DO AR - BULBO SECO, HORARIA (°C);TEMPERATURA DO PONTO DE ORVALHO (°C);TEMPERATURA MÁXIMA NA HORA ANT. (AUT) (°C);TEMPERATURA MÍNIMA NA HORA ANT. (AUT) (°C);TEMPERATURA ORVALHO MAX. NA HORA ANT. (AUT) (°C);TEMPERATURA ORVALHO MIN. NA HORA ANT. (AUT) (°C);UMIDADE REL. MAX. NA HORA ANT. (AUT) (%);UMIDADE REL. MIN. NA HORA ANT. (AUT) (%);UMIDADE RELATIVA DO AR, HORARIA (%);VENTO, DIREÇÃO HORARIA (gr) (° (gr));VENTO, RAJADA MAXIMA (m/s);VENTO, VELOCIDADE HORARIA (m/s);
2025/01/01;0000 UTC;0;926,1;926,3;925,9;;19,9;18,5;20,4;19,6;18,7;18,4;93;89;92;93;3,7;1,3;

## Teste da leitura

# O que os resultados mostram

1. O arquivo de 2025 da A001 (Brasília) foi lido sem problemas 8760 linhas, que é exatamente 365 × 24. O ano está completo, de 01/01 00h até 31/12 23h UTC.
Nenhuma hora falta no arquivo. Então shift e rolling vão contar horas de verdade nesta estação.
Nenhum valor ficou fora das faixas plausíveis e o ponto de orvalho nunca passou da temperatura. Os avisos de ATENÇÃO não apareceram.

2. Há poucos dados faltando, e eles não vêm como -9999

Faltam 21 valores de temperatura, orvalho e umidade e 24 de chuva, cerca de 0,2–0,3%. Está ótimo para uma estação automática.
A linha valores -9999 transformados em vazio mostra 0 para tudo. Ou seja, neste arquivo os faltantes vêm como célula vazia. O tratamento do -9999 continua útil para os arquivos antigos, mas não fez nada aqui.
Os números iguais (21/21/21) sugerem que as três variáveis faltam nas mesmas horas, provavelmente uma falha da estação toda. A chuva tem 3 horas a mais sem dado, o que indica uma falha só do pluviômetro. Isso é uma hipótese; dá para confirmar assim:

df[df[["temp","orvalho","umidade"]].isna().any(axis=1)].index
df[df["chuva"].isna() & df["temp"].notna()].index
Se as falhas forem seguidas (um bloco de algumas horas), não preencha por interpolação. Se forem horas soltas, interpolar é aceitável.

3. O formato da data é diferente do que diz o comentário no código

O formato detectado foi '%Y/%m/%d', ou seja, 2025/01/01. Mas o comentário em src/inmet.py:25 diz que de 2019 em diante a data vem como 01/01/2025.
A leitura funcionou porque a função testa vários formatos. Mesmo assim, vale corrigir o comentário e conferir anos de 2019 a 2024: o formato pode ter mudado mais de uma vez.

4. A amostra de 15/01/2025 18:00 UTC é fisicamente coerente 18:00 UTC é 15h em Brasília, que está em UTC−3 e não tem horário de verão desde 2019.
Com temperatura de 24,7 °C e orvalho de 18,9 °C, a umidade calculada (fórmula de Magnus) dá cerca de 70%, igual ao valor medido. As três colunas estão alinhadas.
24,7 °C às 15h em janeiro é plausível para Brasília na estação chuvosa, quando há bastante nuvem. 

# O que isso ainda não mostra

Outros anos e outras estações: só um arquivo foi testado. Os riscos maiores estão nos arquivos até 2018, com outro cabeçalho e muitos -9999, e em estações com buracos no tempo.
Valores travados: um sensor que repete o mesmo valor por horas passa em todos os testes de faixa.
Representatividade urbana: para o termômetro urbano, ainda falta saber se a A001 é mesmo uma estação "urbana". Ela fica numa área relativamente arborizada e pode servir mais como referência do que como ponto de ilha de calor.