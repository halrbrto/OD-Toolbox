import pandas as pd
import os


def read_any_csv(path, **kwargs):
    '''
    Lê CSV exportado por diferentes programas:
    - Google Drive: UTF-8, separado por vírgula
    - LibreOffice (Texto Unicode): UTF-16, separado por tabulação
    '''
    # Detecta UTF-16 pelo BOM; senão, assume UTF-8
    with open(path, 'rb') as f:
        bom = f.read(2)
    encoding = 'utf-16' if bom in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig'

    # sep=None + engine='python' detecta vírgula ou tabulação sozinho
    return pd.read_csv(path, encoding=encoding, sep=None,
                       engine='python', **kwargs)


def count_lin_select(config_path):
    '''
    Lê a seção [num_lin] do config.txt e devolve o número
    de linhas de cada matriz (um único inteiro).
    '''
    in_section = False

    with open(config_path, encoding='utf-8-sig') as f:
        for line in f:
            # Remove comentários e espaços
            content = line.split('#')[0].strip()
            if not content:
                continue
            if content.startswith('['):
                in_section = (content == '[num_lin]')
                continue
            if in_section:
                try:
                    n_lin = int(content)
                except ValueError:
                    raise ValueError(
                        f"[num_lin] deve conter um número inteiro, mas encontrei '{content}'")
                if n_lin < 1:
                    raise ValueError("[num_lin] deve ser maior que zero")
                return n_lin

    raise ValueError("Seção [num_lin] não encontrada (ou sem valor) no config.txt")

def clean_files(folder, clean_arquives):
    '''
    Configuração de Colunas do Arquivo (Manual)
    '''
    Coluna_1 = 'A'
    Coluna_2 = 'B'
    Coluna_3 = 'C'
    Coluna_4 = 'D'
    Coluna_5 = 'E'
    Coluna_6 = 'F'
    Coluna_7 = 'G'
    Coluna_8 = 'H'

    for file in os.listdir(folder):
        df = read_any_csv(os.path.join(folder, file))
        df = df.iloc[2:]
        df = df.iloc[:, 2:]
        df = df.iloc[:, :8]
        # Remove linhas totalmente vazias (separadores e rodapé)
        df = df.dropna(how='all')
        # Preenche as células vazias restantes com zeros
        df = df.fillna(0)
        df.columns = [Coluna_1, Coluna_2, Coluna_3, Coluna_4,
                      Coluna_5, Coluna_6, Coluna_7, Coluna_8]

        df.to_csv(os.path.join(clean_arquives, file), index=False)


def separate_matrix(clean_arquives, matrix_arquives, config_path):
    n_lin = count_lin_select(config_path)

    for file in os.listdir(clean_arquives):
        if not file.endswith(".csv"):
            continue

        df = pd.read_csv(os.path.join(clean_arquives, file))

        for i in range(0, len(df), n_lin):
            matrix = df.iloc[i:i+n_lin, :]
            numero_matrix = i // n_lin + 1

            # Ignora blocos incompletos no final do arquivo
            if len(matrix) < n_lin:
                continue

            name_exit = file.replace(".csv", f"_matrix{numero_matrix}.csv")
            matrix.to_csv(os.path.join(matrix_arquives, name_exit), index=False)