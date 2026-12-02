'''
Descrição:
Extrai os horários de cada observação experimental pela tag
e plota as métricas em função do tempo, em formato adequado
para publicação científica.

Cada coluna experimental é um painel (A, B, C...) com seu próprio
eixo temporal (X, iniciando em zero na primeira observação válida),
enquanto todos compartilham o mesmo eixo de OD600 (Y).
Média ± desvio padrão, paleta amigável a daltônicos, fontes
editáveis em PDF/SVG e resolução de 600 dpi.
'''
import math
import os
import string

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from cycler import cycler
from matplotlib.ticker import AutoMinorLocator

# ---------- estilo de publicação ----------
# Paleta de Okabe-Ito (distinguível por daltônicos e em escala de cinza)
SERIES = ["#000000", "#D55E00", "#0072B2", "#009E73",
          "#CC79A7", "#E69F00", "#56B4E9", "#F0E442"]
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "h"]

# Larguras usuais de periódicos (polegadas): coluna simples ~89 mm, dupla ~183 mm
SINGLE_COLUMN_WIDTH = 3.5
DOUBLE_COLUMN_WIDTH = 7.2


def apply_theme():
    """Aplica o estilo de publicação via rcParams."""
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "Liberation Sans", "DejaVu Sans"],
        "mathtext.default": "regular",
        "font.size": 8,
        "axes.labelsize": 9,
        "axes.titlesize": 9,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "axes.edgecolor": "black",
        "axes.linewidth": 0.8,
        "axes.labelcolor": "black",
        "text.color": "black",
        "axes.prop_cycle": cycler(color=SERIES),
        "xtick.direction": "out",
        "ytick.direction": "out",
        "xtick.major.size": 3.5,
        "ytick.major.size": 3.5,
        "xtick.minor.size": 2,
        "ytick.minor.size": 2,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
        "xtick.minor.width": 0.6,
        "ytick.minor.width": 0.6,
        "xtick.color": "black",
        "ytick.color": "black",
        # exportação vetorial com texto editável (Illustrator/Inkscape)
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "savefig.dpi": 600,
    })


def tag_to_datetime(tag):
    """
    Converte VX_dia_mes_ano_horaH em Timestamp.
    Exemplo: V0_03_10_2026_9H
    """
    parts = tag.split("_")
    day, month, year = parts[1], parts[2], parts[3]
    hour = parts[4][:-1]
    return pd.to_datetime(f"{year}-{month}-{day} {hour}:00")


def load_observations(folder):
    """
    Lê os CSVs <tag>.csv da pasta e devolve (médias, desvios) como
    DataFrames indexados pelas horas decorridas desde a primeira observação.
    """
    obs = []
    for name in os.listdir(folder):
        if not name.endswith(".csv"):
            continue
        tag = os.path.splitext(name)[0]
        df = pd.read_csv(os.path.join(folder, name), index_col=0, decimal=",")
        df = df.apply(pd.to_numeric, errors="coerce")
        obs.append((tag_to_datetime(tag), df))

    if not obs:
        raise FileNotFoundError(f"Nenhum .csv encontrado em {folder}")

    obs.sort(key=lambda x: x[0])
    t0 = obs[0][0]

    hours = [(dt - t0).total_seconds() / 3600 for dt, _ in obs]
    means = pd.DataFrame([df.loc["Média"] for _, df in obs], index=hours)
    stds = pd.DataFrame([df.loc["Desvio padrão"] for _, df in obs], index=hours)
    return means, stds


def style_axis(ax):
    """Estilo limpo: só eixos esquerdo e inferior, sem grade."""
    ax.grid(False)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.xaxis.set_minor_locator(AutoMinorLocator(2))


def plot_pool_curves(folder, output_path=None, ncols=2, title=None,
                     panel_height=2.4, width=DOUBLE_COLUMN_WIDTH,
                     log_y=False, panel_labels=True, show=True):
    """
    Plota média ± desvio padrão de cada coluna em um painel próprio,
    com eixo X independente e eixo Y (OD600) compartilhado.

    folder: pasta com os CSVs.
    output_path: se informado, salva a figura (extensão define o formato:
        .pdf/.svg para vetorial, .png/.tiff para raster a 600 dpi).
    ncols: número de painéis por linha.
    title: título opcional (artigos costumam omitir; use a legenda da figura).
    panel_height: altura de cada linha de painéis, em polegadas.
    width: largura total da figura em polegadas
        (SINGLE_COLUMN_WIDTH ou DOUBLE_COLUMN_WIDTH).
    log_y: True para eixo y logarítmico.
    panel_labels: True para rotular os painéis com A, B, C...
    show: se True, chama plt.show().
    Retorna (médias, desvios): DataFrames com índice em horas globais.
    """
    means, stds = load_observations(folder)

    apply_theme()

    columns = list(means.columns)
    nplots = len(columns)
    ncols = max(1, min(ncols, nplots))
    nrows = math.ceil(nplots / ncols)

    fig, axes = plt.subplots(
        nrows=nrows, ncols=ncols,
        figsize=(width, panel_height * nrows),
        sharey=True, squeeze=False,
    )
    axes = axes.flatten()

    for i, col in enumerate(columns):
        ax = axes[i]
        color = SERIES[i % len(SERIES)]
        marker = MARKERS[i % len(MARKERS)]

        x = means.index.to_numpy(dtype=float)
        y = means[col].to_numpy(dtype=float)
        e = stds[col].to_numpy(dtype=float)

        valid = np.isfinite(x) & np.isfinite(y)
        if not valid.any():
            ax.set_visible(False)
            continue

        x, y, e = x[valid], y[valid], e[valid]
        x = x - x[0]                         # tempo próprio de cada coluna
        e = np.where(np.isfinite(e), e, 0)   # desvio ausente -> 0

        ax.errorbar(
            x, y, yerr=e,
            color=color, marker=marker, linestyle="-",
            lw=1.2, ms=4.5, mfc=color, mec=color, mew=0.6,
            capsize=2, capthick=0.8, elinewidth=0.8, zorder=3,
        )

        ax.set_title(str(col), loc="left", fontsize=8.5, pad=4)
        ax.set_xlabel("Time (h)")
        ax.set_xlim(left=0)

        if i % ncols == 0:
            ax.set_ylabel(r"OD$_{600}$")
        if panel_labels:
            ax.text(-0.02, 1.18, string.ascii_uppercase[i % 26],
                    transform=ax.transAxes, fontsize=11, fontweight="bold",
                    va="bottom", ha="right")

        style_axis(ax)

    # escala Y compartilhada (definida uma única vez)
    if log_y:
        axes[0].set_yscale("log")
    else:
        axes[0].set_ylim(bottom=0)
        axes[0].yaxis.set_minor_locator(AutoMinorLocator(2))

    # remove os eixos vazios
    for j in range(nplots, len(axes)):
        fig.delaxes(axes[j])

    if title:
        fig.suptitle(title, x=0.01, ha="left", fontweight="bold")

    fig.tight_layout(pad=0.5, h_pad=1.2, w_pad=1.0)

    if output_path:
        fig.savefig(output_path, bbox_inches="tight", pad_inches=0.05)
    if show:
        plt.show()

    return means, stds