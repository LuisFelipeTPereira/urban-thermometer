"""Leitura dos CSVs horários das estações automáticas do INMET (projeto termômetro urbano).

Uso:
    from src.inmet import read_inmet_station
    df = read_inmet_station("data/raw/2025/INMET_SE_SP_A701_....CSV")

A função devolve os dados em UTC; a conversão para hora local fica para a EDA.
"""

import pandas as pd  # única biblioteca permitida; open() e str são do próprio Python, sem import

# ---------------------------------------------------------------------------
# Constantes: ficam no topo para que uma mudança de formato do INMET seja
# corrigida em um lugar só, e não caçada no meio da lógica.
# ---------------------------------------------------------------------------

N_LINHAS_METADADOS = 8  # REGIAO..DATA DE FUNDACAO; a linha 9 é o cabeçalho das colunas
LINHA_CODIGO = 3  # "CODIGO (WMO):;A701" é a 4ª linha, índice 3 porque Python conta a partir de 0
SENTINELA_FALTANTE = -9999  # código que o INMET usa para "sem medição"; não é um valor físico

# Pares (coluna de data, coluna de hora) por geração de arquivo.
# Uma lista de pares, em vez de um if por ano, porque o que importa é o cabeçalho
# que está no arquivo, e não o ano que aparece no caminho (que pode estar errado).
COLUNAS_DATA_HORA = [
    ("Data", "Hora UTC"),  # 2019 em diante: 01/01/2025 e "0000 UTC"
    ("DATA (YYYY-MM-DD)", "HORA (UTC)"),  # até 2018: 2015-01-01 e "00:00"
]

# Formatos de data aceitos, todos explícitos: deixar o pandas adivinhar pode
# trocar dia e mês em datas como 03/04 sem dar erro nenhum.
# %m/%d/%Y fica de fora de propósito: o INMET não usa, e aceitá-lo abriria
# justamente a ambiguidade dia/mês.
FORMATOS_DATA = ["%d/%m/%Y", "%Y/%m/%d", "%Y-%m-%d"]

# Nome final -> trecho que identifica a coluna original.
# Busca por trecho, e não por nome exato, porque acentos, unidades e vírgulas
# mudam entre os anos; cada trecho foi escolhido para casar com UMA coluna só
# (ex.: "PONTO DE ORVALHO" não casa com "ORVALHO MAX. NA HORA ANT.").
VARIAVEIS = {
    "temp": "BULBO SECO",
    "orvalho": "PONTO DE ORVALHO",
    "umidade": "UMIDADE RELATIVA DO AR",
    "chuva": "PRECIPITA",  # sem o "ÇÃO" para não depender de como o acento foi gravado
}

# Faixas plausíveis só para AVISAR (print), não para apagar dados: decidir o que é
# erro de sensor é trabalho da limpeza/EDA, não do leitor.
FAIXAS_PLAUSIVEIS = {
    "temp": (-10.0, 45.0),  # °C, limites folgados para o Brasil
    "orvalho": (-30.0, 35.0),  # °C, ponto de orvalho fica abaixo da temperatura do ar
    "umidade": (0.0, 100.0),  # %, umidade relativa não passa de 100 por definição
    "chuva": (0.0, 150.0),  # mm/h, acima disso é praticamente certo que é erro
}


def _ler_codigo_estacao(path):
    """Lê o código WMO (ex.: A701) da 4ª linha dos metadados."""
    # Abrimos o arquivo à parte porque o read_csv vai pular essas linhas;
    # latin-1 pelo mesmo motivo da leitura principal (é como o INMET grava).
    with open(path, encoding="latin-1") as f:
        # readline lê só o necessário; não faz sentido carregar o arquivo inteiro para pegar 8 linhas
        linhas = [f.readline() for _ in range(N_LINHAS_METADADOS)]

    # Se o arquivo tiver menos de 8 linhas, readline devolve "" e o erro tem que aparecer aqui,
    # com mensagem clara, e não lá na frente como um erro confuso de coluna
    assert all(linhas), f"{path}: arquivo tem menos de {N_LINHAS_METADADOS} linhas de metadados"

    # Separamos por ";" porque é o separador do arquivo inteiro, metadados incluídos;
    # strip tira a quebra de linha e espaços que viriam colados no código
    rotulo, *resto = [campo.strip() for campo in linhas[LINHA_CODIGO].split(";")]

    # Confere o RÓTULO e não só a posição: se um arquivo tiver uma linha a mais no topo,
    # pegaríamos a latitude como "código" sem perceber
    assert rotulo.upper().startswith("CODIGO"), (
        f"{path}: linha {LINHA_CODIGO + 1} deveria ser 'CODIGO (WMO):', veio {rotulo!r}"
    )
    assert resto and resto[0], f"{path}: linha do código está sem valor"
    codigo = resto[0]

    # Estações automáticas têm código letra + 3 dígitos (A701); um formato diferente
    # indica que lemos o campo errado
    assert len(codigo) == 4 and codigo[0].isalpha() and codigo[1:].isdigit(), (
        f"{path}: código de estação inesperado {codigo!r}"
    )

    # O nome dos arquivos do INMET contém o código; se não bater, o arquivo pode estar
    # na pasta errada ou ter sido renomeado, e preferimos parar a misturar estações
    assert codigo in str(path), f"{path}: código {codigo} dos metadados não aparece no nome do arquivo"
    return codigo


def _achar_coluna(colunas, trecho, path):
    """Devolve o nome da única coluna que contém `trecho`; falha se houver 0 ou mais de 1."""
    # upper() nos dois lados para o casamento não depender de maiúsculas/minúsculas
    candidatas = [c for c in colunas if trecho.upper() in c.upper()]
    # Exatamente uma: zero significa que o INMET mudou o nome; duas significa que
    # escolheríamos uma ao acaso, que é o pior tipo de erro (silencioso)
    assert len(candidatas) == 1, (
        f"{path}: esperava 1 coluna contendo {trecho!r}, achei {candidatas}. Colunas: {list(colunas)}"
    )
    return candidatas[0]


def _converter_data(serie, path):
    """Converte a coluna de data testando os formatos conhecidos, um de cada vez."""
    for formato in FORMATOS_DATA:
        # errors="coerce" aqui é só para TESTAR o formato: se algo virar NaT, o formato
        # está errado e passamos ao próximo. O erro não é engolido: se nenhum servir,
        # levantamos ValueError logo abaixo.
        convertida = pd.to_datetime(serie, format=formato, errors="coerce")
        # Exigimos 100% das linhas: um formato que serve "para quase todas" é o formato errado
        if convertida.notna().all():
            return convertida, formato
    # Mostramos exemplos de valores para facilitar descobrir qual formato novo apareceu
    raise ValueError(
        f"{path}: nenhum formato em {FORMATOS_DATA} converteu todas as datas. "
        f"Exemplos: {serie.drop_duplicates().head(5).tolist()}"
    )


def _converter_hora(serie, path):
    """Converte '0000 UTC' (2019+) ou '00:00' (até 2018) em deslocamento de horas."""
    # Tiramos " UTC" e ":" para que os dois formatos virem o mesmo texto HHMM;
    # astype(str) garante que .str funcione mesmo se o pandas tiver lido como outro tipo
    hhmm = serie.astype(str).str.replace("UTC", "", regex=False).str.replace(":", "", regex=False).str.strip()

    # Conferimos o formato antes de fatiar: "100" (sem zero à esquerda) viraria hora 10
    # e minuto 0 no fatiamento, um erro silencioso que este assert impede
    assert hhmm.str.fullmatch(r"\d{4}").all(), (
        f"{path}: horas fora do padrão HHMM. Exemplos: {hhmm[~hhmm.str.fullmatch(r'\d{4}')].head().tolist()}"
    )
    horas = hhmm.str[:2].astype(int)  # dois primeiros dígitos = hora
    minutos = hhmm.str[2:].astype(int)  # dois últimos = minuto

    # Os dados são horários: hora fora de 0–23 ou minuto diferente de 0 quebra a premissa
    # de uma linha por hora cheia, e é melhor saber disso agora
    assert horas.between(0, 23).all(), f"{path}: hora fora de 0–23"
    assert (minutos == 0).all(), f"{path}: há minutos diferentes de 00; o arquivo não é horário como esperado"

    # Timedelta permite somar à data sem montar texto e reconverter (menos chance de erro de formato)
    return pd.to_timedelta(horas, unit="h")


def read_inmet_station(path, verbose=True):
    """Lê um CSV horário do INMET de qualquer ano e devolve um DataFrame padronizado.

    Parâmetros
    ----------
    path : str ou Path
        Caminho do CSV, ex.: data/raw/2025/INMET_SE_SP_A701_....CSV
    verbose : bool
        Se True, imprime os diagnósticos. Os asserts rodam SEMPRE, independente disto.

    Retorna
    -------
    DataFrame com índice `data_hora_utc` (datetime com fuso UTC) e colunas
    temp (°C), orvalho (°C), umidade (%), chuva (mm na hora) e estacao (código WMO).
    """
    # Passo 7 vem primeiro na prática: o código está nos metadados, que o read_csv vai pular
    codigo = _ler_codigo_estacao(path)

    # Passos 2 e 3: pular metadados, ler com ";" e vírgula decimal
    bruto = pd.read_csv(
        path,
        sep=";",  # separador do INMET
        decimal=",",  # "21,2" -> 21.2; sem isso os números viriam como texto
        skiprows=N_LINHAS_METADADOS,  # a linha 9 vira o cabeçalho
        encoding="latin-1",  # o INMET grava em latin-1; em utf-8 os acentos quebram a leitura
        # index_col=False é ESSENCIAL: se o cabeçalho não termina com ";" mas as linhas
        # terminam, as linhas têm um campo a mais e o pandas, por padrão, usa a primeira
        # coluna como índice e desloca todas as outras uma posição, sem avisar.
        # Com False, ele mantém o alinhamento pelo cabeçalho.
        index_col=False,
    )

    # ---------------- Verificações ANTES de transformar ----------------
    if verbose:
        # Mostrar o formato bruto ajuda a perceber de cara um arquivo estranho
        print(f"[{codigo}] lido: {bruto.shape[0]} linhas x {bruto.shape[1]} colunas")

    # Arquivo sem nenhuma linha de dado não é "ano sem chuva", é problema de arquivo
    assert len(bruto) > 0, f"{path}: nenhuma linha de dados depois dos metadados"

    # Descobre qual geração de cabeçalho este arquivo usa olhando o próprio cabeçalho
    pares = [(d, h) for d, h in COLUNAS_DATA_HORA if d in bruto.columns and h in bruto.columns]
    # Exatamente um par: zero significa que pulamos o número errado de linhas ou o
    # INMET mudou o nome; dois seria um cabeçalho que não sabemos interpretar
    assert len(pares) == 1, (
        f"{path}: colunas de data/hora não reconhecidas. Primeiras colunas: {list(bruto.columns[:3])}"
    )
    col_data, col_hora = pares[0]

    # O ";" no fim da linha cria uma coluna "Unnamed: N" quando o cabeçalho também termina em ";"
    sobras = [c for c in bruto.columns if str(c).startswith("Unnamed")]
    # Essa coluna TEM que estar vazia; se tiver dado, as colunas estão desalinhadas
    # e todo valor pode estar debaixo do nome errado
    assert all(bruto[c].isna().all() for c in sobras), (
        f"{path}: coluna extra {sobras} tem dados -> colunas provavelmente desalinhadas"
    )

    # Passo 6 (escolha das colunas) feito ANTES de converter, para falhar cedo se faltar alguma
    origem = {novo: _achar_coluna(bruto.columns, trecho, path) for novo, trecho in VARIAVEIS.items()}
    if verbose:
        # Mostra o mapeamento real para você conferir, ano a ano, se pegamos a coluna certa
        for novo, original in origem.items():
            print(f"   {novo:8s} <- {original}")

    # ---------------- Passo 6: ficar só com as quatro variáveis ----------------
    # rename + seleção na mesma operação: a ordem das colunas fica fixa para todos os anos
    dados = bruto[list(origem.values())].rename(columns={v: k for k, v in origem.items()})

    # Garante que tudo é número. errors="raise" (o padrão, escrito para ficar explícito):
    # se sobrou texto, queremos o erro, e não um NaN que pareceria "dado faltante"
    dados = dados.apply(pd.to_numeric, errors="raise").astype("float64")

    # ---------------- Passo 4: -9999 vira vazio ----------------
    # Feito DEPOIS da conversão numérica para pegar tanto "-9999" quanto "-9999,0"
    sentinela = dados == SENTINELA_FALTANTE
    if verbose:
        # Contar antes de mascarar mostra quanto do ano era falha de medição
        print(f"   valores -9999 transformados em vazio: {sentinela.sum().to_dict()}")
    # mask troca por NaN só onde a condição é verdadeira; não mexe no resto
    dados = dados.mask(sentinela)

    # ---------------- Passo 5: juntar data e hora em UTC ----------------
    datas, formato = _converter_data(bruto[col_data], path)
    # Soma data (meia-noite) + deslocamento em horas; tz_localize("UTC") registra que
    # esse horário É UTC, para que a conversão a hora local na EDA seja um tz_convert
    # correto, e não uma subtração manual de 3 h que esqueceria o horário de verão antigo
    indice = (datas + _converter_hora(bruto[col_hora], path)).dt.tz_localize("UTC")
    dados.index = pd.DatetimeIndex(indice, name="data_hora_utc")

    # ---------------- Passo 7: coluna da estação ----------------
    # Repetida em toda linha para que, ao juntar várias estações com concat, cada linha
    # continue sabendo de onde veio
    dados["estacao"] = codigo

    # Ordena pelo tempo: os arquivos já vêm em ordem, mas operações como shift/rolling
    # na EDA dependem disso e não custa garantir
    dados = dados.sort_index()

    # ---------------- Verificações DEPOIS ----------------
    # Formato exato combinado com a EDA: se alguém mexer na função, isto quebra primeiro
    assert list(dados.columns) == ["temp", "orvalho", "umidade", "chuva", "estacao"]
    assert dados.index.name == "data_hora_utc"
    assert str(dados.index.tz) == "UTC", "índice deveria estar em UTC"
    # Hora repetida indicaria linhas duplicadas; resample e médias contariam em dobro
    assert dados.index.is_unique, f"{path}: há horários duplicados: {dados.index[dados.index.duplicated()][:5].tolist()}"
    assert dados.index.is_monotonic_increasing
    # Nenhum -9999 pode ter sobrado, senão médias seriam arrastadas para baixo
    assert not (dados[list(VARIAVEIS)] == SENTINELA_FALTANTE).any().any()
    # Perder linhas no caminho seria grave: comparamos com o bruto
    assert len(dados) == len(bruto), "número de linhas mudou durante o processamento"

    if verbose:
        # Formato de data detectado: se um ano vier com um formato inesperado, você vê aqui
        print(f"   formato de data detectado: {formato!r}")
        print(f"   período (UTC): {dados.index.min()} -> {dados.index.max()}")
        print(f"   anos presentes (UTC): {sorted(dados.index.year.unique().tolist())}")

        # Buracos no tempo: linhas que nem existem no arquivo (diferente de -9999).
        # Importa porque rolling(24) e shift(1) contam LINHAS, não horas
        esperado = pd.date_range(dados.index.min(), dados.index.max(), freq="h", tz="UTC")
        print(f"   horas ausentes no arquivo (linhas que não existem): {len(esperado) - len(dados)}")

        # Percentual de vazios por variável: dá a dimensão do problema antes da EDA
        print(f"   % vazio: {(dados[list(VARIAVEIS)].isna().mean() * 100).round(1).to_dict()}")

        # Valores implausíveis: só AVISAMOS, porque apagar é decisão de limpeza
        for var, (minimo, maximo) in FAIXAS_PLAUSIVEIS.items():
            fora = ((dados[var] < minimo) | (dados[var] > maximo)).sum()
            if fora:
                print(f"   ATENÇÃO: {fora} valores de {var} fora de [{minimo}, {maximo}]")

        # Física: ponto de orvalho não pode passar da temperatura do ar (tolerância de 0,5 °C
        # para arredondamento e diferença de tempo de resposta dos sensores)
        incoerente = (dados["orvalho"] > dados["temp"] + 0.5).sum()
        if incoerente:
            print(f"   ATENÇÃO: {incoerente} horas com orvalho > temperatura + 0,5 °C")

    return dados