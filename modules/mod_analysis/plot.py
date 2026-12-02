'''
Descrição: este script serve para extrair as horas de cada observação
do experimento pela tag e plotar as métricas de cada observação em
função do tempo, em formato adequado para publicação científica
(média ± desvio padrão, paleta amigável a daltônicos, marcadores
distintos, fontes editáveis em PDF/SVG e resolução de 600 dpi).
'''
import os

import matplotlib.pyplot as plt
import pandas as pd
from cycler import cycler
from matplotlib.ticker import AutoMinorLocator

# ---------- estilo de publicação ----------
# Paleta de Okabe-Ito (distinguível por daltônicos e em escala de cinza)
SERIES = ["#000000", "#D55E00", "#0072B2", "#009E73",
          "#CC79A7", "#E69F00", "#56B4E9", "#F0E442"]
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "h"]

# Larguras usuais de periódicos (polegadas): coluna simples ~89 mm, dupla ~183 mm
SINGLE_COLUMN = (3.5, 2.8)
DOUBLE_COLUMN = (7.2, 4.5)


def apply_theme():
    """Aplica o estilo de publicação via rcParams."""
    plt.rcParams.update({
        # fontes (Arial/Helvetica são o padrão da maioria dos periódicos)
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "Liberation Sans", "DejaVu Sans"],
        "mathtext.default": "regular",
        "font.size": 8,
        "axes.labelsize": 9,
        "axes.titlesize": 9,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "legend.fontsize": 7.5,
        "legend.title_fontsize": 8,
        # fundo branco e eixos pretos
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "axes.edgecolor": "black",
        "axes.linewidth": 0.8,
        "axes.labelcolor": "black",
        "text.color": "black",
        "axes.prop_cycle": cycler(color=SERIES),
        # ticks para fora, nos dois lados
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
    """Converte a tag VX_{dia}_{mes}_{ano}_{hora}H em Timestamp."""
    parts = tag.split("_")  # ex.: ['V0', '03', '10', '2026', '9H']
    day, month, year, hour = parts[1], parts[2], parts[3], parts[4][:-1]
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
        raise FileNotFoundError(f"Nenhum .csv em {folder}")

    obs.sort(key=lambda x: x[0])  # ordem cronológica
    t0 = obs[0][0]

    hours = [(dt - t0).total_seconds() / 3600 for dt, _ in obs]
    means = pd.DataFrame([df.loc["Média"] for _, df in obs], index=hours)
    stds = pd.DataFrame([df.loc["Desvio padrão"] for _, df in obs], index=hours)
    return means, stds


def plot_curve(folder, output_path=None, title=None, figsize=SINGLE_COLUMN,
               log_y=False, legend_title=None, legend_loc="best", show=True):
    """
    Plota média ± desvio padrão de cada coluna em função do tempo (h).

    folder: pasta com os CSVs (ex.: data_analysis/3_remove_negative_control).
    output_path: se informado, salva a figura (extensão define o formato:
        .pdf/.svg para vetorial, .png/.tiff para raster a 600 dpi).
    title: título opcional (artigos costumam omitir; use a legenda da figura).
    figsize: SINGLE_COLUMN (padrão) ou DOUBLE_COLUMN, ou tupla em polegadas.
    log_y: True para eixo y logarítmico (útil para fase exponencial).
    legend_title: título opcional da legenda.
    legend_loc: posição da legenda (padrão "best").
    show: se True, chama plt.show().
    Retorna (médias, desvios): DataFrames com índice em horas.
    """
    means, stds = load_observations(folder)

    apply_theme()
    fig, ax = plt.subplots(figsize=figsize)

    for i, col in enumerate(means.columns):
        color = SERIES[i % len(SERIES)]
        marker = MARKERS[i % len(MARKERS)]
        ax.errorbar(
            means.index, means[col], yerr=stds[col].fillna(0),
            label=str(col), color=color, marker=marker, linestyle="-",
            lw=1.2, ms=4.5, mfc=color, mec=color, mew=0.6,
            capsize=2, capthick=0.8, elinewidth=0.8, zorder=3,
        )

    # eixos
    ax.set_xlabel("Time (h)")
    ax.set_ylabel(r"OD$_{600}$")
    if log_y:
        ax.set_yscale("log")
    else:
        ax.set_ylim(bottom=0)
        ax.yaxis.set_minor_locator(AutoMinorLocator(2))
    ax.set_xlim(left=0)
    ax.xaxis.set_minor_locator(AutoMinorLocator(2))

    # sem grade, apenas eixos esquerdo e inferior
    ax.grid(False)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

    if title:
        ax.set_title(title, loc="left", fontweight="bold")

    # legenda discreta, sem moldura
    ax.legend(title=legend_title, loc=legend_loc, frameon=False,
              handlelength=1.8, handletextpad=0.5, borderaxespad=0.3)

    fig.tight_layout(pad=0.4)

    if output_path:
        fig.savefig(output_path, bbox_inches="tight", pad_inches=0.05)
    if show:
        plt.show()

    return means, stds