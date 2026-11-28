import os
import pandas as pd
from .config_utils import load_bool_config
from .clean_files import count_lin_select

def select_lin_col(matrix_arquives, selected_matrix, config_path):
    os.makedirs(selected_matrix, exist_ok=True)

    col_config = load_bool_config('col_select')
    lin_config = load_bool_config('lin_select')
    n_lin = count_lin_select(config_path)  # linhas de cada matriz

    index_col = [i for i, select in enumerate(col_config) if select]
    index_lin = [i for i, select in enumerate(lin_config) if select]

    # Linhas selecionadas precisam existir na matriz
    if any(i >= n_lin for i in index_lin):
        raise ValueError(
            f"[lin_select] marca linhas além do número de linhas da matriz "
            f"([num_lin] = {n_lin}). Ajuste o config.txt.")

    for file in os.listdir(matrix_arquives):
        path = os.path.join(matrix_arquives, file)
        df = pd.read_csv(path)

        # Verifica se a matriz tem o formato esperado
        if df.shape[1] != len(col_config) or df.shape[0] != n_lin:
            print(f"{file}: matriz {df.shape[0]}x{df.shape[1]}, mas config espera "
                  f"{n_lin}x{len(col_config)}. Arquivo ignorado.")
            continue

        df = df.iloc[index_lin, index_col]

        df.to_csv(os.path.join(selected_matrix, file), index=False)
        print(f"Processado: {file}")