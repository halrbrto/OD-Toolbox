
'''
Descrição:
Extrai os horários de cada observação experimental pela tag
e plota as métricas em função do tempo.

Cada coluna experimental possui seu próprio eixo temporal (X),
enquanto todas compartilham o mesmo eixo de OD600 (Y).

A visualização utiliza subplots independentes com eixo Y compartilhado.
'''

import os
import math

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from cycler import cycler
from matplotlib.colors import to_rgb
from matplotlib.legend_handler import HandlerBase
from matplotlib.lines import Line2D
from matplotlib.patches import Ellipse


# ---------- TEMA HIGH TECH CLARO ----------

BG = "#F4F7FB"
PANEL = "#FFFFFF"
ACCENT = "#0077B6"
TEXT = "#14213D"
GRID = "#D5DEEA"

SERIES = [
    "#0077B6", "#E63946", "#2A9D8F", "#F77F00",
    "#7B2CBF", "#C99700", "#4361EE", "#6C757D"
]

MONO = "DejaVu Sans Mono"


def apply_theme():
    """Aplica o tema visual via rcParams."""

    plt.rcParams.update({
        "figure.facecolor": BG,
        "axes.facecolor": PANEL,
        "axes.edgecolor": ACCENT,
        "axes.labelcolor": TEXT,
        "axes.prop_cycle": cycler(color=SERIES),
        "xtick.color": TEXT,
        "ytick.color": TEXT,
        "text.color": TEXT,
        "font.family": MONO,
        "savefig.facecolor": BG,
    })


# ---------- LEGENDA PERSONALIZADA ----------

class LeishmaniaHandle:
    """Objeto que carrega a cor de uma série."""

    def __init__(self, color):
        self.color = color


class HandlerLeishmania(HandlerBase):
    """Desenha uma promastigota na legenda."""

    def create_artists(
        self, legend, orig_handle, xdescent, ydescent,
        width, height, fontsize, trans
    ):

        color = orig_handle.color
        dark = tuple(c * 0.6 for c in to_rgb(color))

        cy = ydescent + height / 2

        body_w = width * 0.42
        body_h = height * 0.85

        cx = xdescent + width * 0.04 + body_w / 2

        body = Ellipse(
            (cx, cy),
            body_w,
            body_h,
            facecolor=color,
            edgecolor=dark,
            lw=0.9,
            transform=trans
        )

        nucleus = Ellipse(
            (cx - body_w * 0.05, cy),
            body_w * 0.22,
            body_h * 0.40,
            facecolor="white",
            alpha=0.85,
            edgecolor="none",
            transform=trans
        )

        x0 = cx + body_w / 2
        x1 = xdescent + width

        xs = np.linspace(x0, x1, 40)

        ys = cy + height * 0.22 * np.sin(
            (xs - x0) / (x1 - x0) * 2 * np.pi * 1.5
        )

        flagellum = Line2D(
            xs, ys,
            color=dark,
            lw=1.4,
            transform=trans
        )

        return [flagellum, body, nucleus]


# ---------- CONVERSÃO DAS TAGS ----------

def tag_to_datetime(tag):
    """
    Converte VX_dia_mes_ano_horaH em Timestamp.

    Exemplo:
    V0_03_10_2026_9H
    """

    parts = tag.split("_")

    day, month, year = parts[1], parts[2], parts[3]
    hour = parts[4][:-1]

    return pd.to_datetime(
        f"{year}-{month}-{day} {hour}:00"
    )


# ---------- EFEITO GLOW ----------

def _glow(ax, x, y, color, n=4):
    """Adiciona um halo suave atrás da curva."""

    for i in range(1, n + 1):

        ax.plot(
            x, y,
            "-",
            color=color,
            lw=2 + i * 2.2,
            alpha=0.07,
            solid_capstyle="round",
            zorder=2
        )


# ---------- CONFIGURAÇÃO VISUAL DOS SUBPLOTS ----------

def style_axis(ax):

    ax.grid(
        True,
        which="major",
        linestyle="-",
        linewidth=0.7,
        color=GRID,
        alpha=1.0
    )

    ax.minorticks_on()

    ax.grid(
        True,
        which="minor",
        linestyle=":",
        linewidth=0.5,
        color=GRID,
        alpha=0.8
    )

    ax.set_axisbelow(True)

    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

    for side in ("left", "bottom"):

        ax.spines[side].set_linewidth(1.4)

        ax.spines[side].set_path_effects([
            pe.Stroke(
                linewidth=4,
                foreground=ACCENT,
                alpha=0.20
            ),
            pe.Normal()
        ])

    ax.tick_params(
        which="major",
        length=6,
        width=1.2,
        color=ACCENT,
        labelsize=11
    )

    ax.tick_params(
        which="minor",
        length=3,
        width=0.8,
        color="#9AA9BD",
        labelsize=9
    )


# ---------- FUNÇÃO PRINCIPAL ----------

def plot_pool_curves(folder, output_path=None, ncols=2):

    """
    Lê os CSVs <tag>.csv da pasta e calcula:

    - Média;
    - Desvio padrão;
    - Tempo decorrido desde V0.

    Cada coluna experimental recebe seu próprio subplot
    com eixo X independente.

    Todos os subplots compartilham o eixo Y (OD600).

    Parâmetros
    ----------
    folder : str
        Diretório contendo os CSVs.

    output_path : str, optional
        Caminho para salvar a figura.

    ncols : int
        Número de gráficos por linha.

    Retorna
    -------
    means, stds : DataFrames
        Médias e desvios padrão indexados pelo tempo
        global em horas.
    """

    # ---------- LEITURA DOS ARQUIVOS ----------

    obs = []

    for name in os.listdir(folder):

        if not name.endswith(".csv"):
            continue

        tag = os.path.splitext(name)[0]

        df = pd.read_csv(
            os.path.join(folder, name),
            index_col=0,
            decimal=","
        )

        df = df.apply(
            pd.to_numeric,
            errors="coerce"
        )

        obs.append((tag_to_datetime(tag), df))

    if not obs:
        raise FileNotFoundError(
            f"Nenhum .csv encontrado em {folder}"
        )

    obs.sort(key=lambda x: x[0])

    # ---------- ORGANIZAÇÃO TEMPORAL ----------

    t0 = obs[0][0]

    hours = [
        (dt - t0).total_seconds() / 3600
        for dt, _ in obs
    ]

    means = pd.DataFrame(
        [df.loc["Média"] for _, df in obs],
        index=hours
    )

    stds = pd.DataFrame(
        [df.loc["Desvio padrão"] for _, df in obs],
        index=hours
    )

    # ---------- PREPARAÇÃO DOS SUBPLOTS ----------

    apply_theme()

    columns = list(means.columns)

    nplots = len(columns)

    ncols = max(1, min(ncols, nplots))

    nrows = math.ceil(nplots / ncols)

    fig, axes = plt.subplots(
        nrows=nrows,
        ncols=ncols,
        figsize=(6.5 * ncols, 4.8 * nrows),
        sharey=True,
        squeeze=False
    )

    axes = axes.flatten()

    # ---------- TÍTULO ----------

    Cab = input(
        "Digite o nome do experimento "
        "(ou deixe em branco): "
    )

    fig.suptitle(
        Cab,
        fontsize=13,
        color=ACCENT,
        fontweight="bold",
        x=0.08,
        ha="left",
        y=0.99
    )

    # ---------- PLOTAGEM INDIVIDUAL ----------

    colors = []

    for i, col in enumerate(columns):

        ax = axes[i]

        color = SERIES[i % len(SERIES)]

        colors.append(color)

        # Dados temporais da coluna
        x = means.index.to_numpy(dtype=float)

        y = means[col].to_numpy(dtype=float)

        e = stds[col].to_numpy(dtype=float)

        # Tempo próprio de cada coluna:
        # começa em zero na primeira observação válida.
        valid = np.isfinite(x) & np.isfinite(y)

        if not valid.any():
            ax.set_visible(False)
            continue

        x = x[valid]
        y = y[valid]
        e = e[valid]

        # Tempo relativo à primeira observação válida
        x = x - x[0]

        # Desvio padrão pode conter valores ausentes
        e = np.where(np.isfinite(e), e, 0)

        # Halo
        _glow(ax, x, y, color)

        # Faixa de desvio padrão
        ax.fill_between(
            x,
            y - e,
            y + e,
            color=color,
            alpha=0.12,
            linewidth=0,
            zorder=2
        )

        # Curva e barras de erro
        ax.errorbar(
            x,
            y,
            yerr=e,
            fmt="-o",
            color=color,
            capsize=3,
            lw=2,
            ms=6,
            mfc=PANEL,
            mec=color,
            mew=1.8,
            ecolor=color,
            elinewidth=1.1,
            zorder=3
        )

        # Identificação da condição
        ax.set_title(
            str(col),
            fontsize=11,
            color=ACCENT,
            fontweight="bold",
            pad=10
        )

        ax.set_xlabel(
            "Time (h)",
            fontweight="bold",
            fontsize=12,
            labelpad=8
        )

        # Apenas a primeira coluna recebe rótulo Y
        if i % ncols == 0:

            ax.set_ylabel(
                r"$\mathbf{OD}_{\mathbf{600}}$",
                fontsize=12,
                labelpad=8
            )

        else:
            ax.tick_params(
                axis="y",
                labelleft=False
            )

        style_axis(ax)

        # Legenda individual
        handle = LeishmaniaHandle(color)

        leg = ax.legend(
            [handle],
            [str(col)],
            handler_map={
                LeishmaniaHandle: HandlerLeishmania()
            },
            handlelength=3,
            handleheight=1,
            loc="best",
            frameon=True,
            fancybox=False,
            framealpha=0.95,
            facecolor=PANEL,
            edgecolor=ACCENT,
            labelcolor=TEXT
        )

        leg.get_frame().set_linewidth(1.0)

    # ---------- REMOÇÃO DOS EIXOS VAZIOS ----------

    for j in range(nplots, len(axes)):
        fig.delaxes(axes[j])

    # ---------- AJUSTE FINAL ----------

    fig.tight_layout(
        rect=[0, 0, 1, 0.95],
        h_pad=2.0,
        w_pad=1.5
    )

    # ---------- EXPORTAÇÃO ----------

    if output_path:

        fig.savefig(
            output_path,
            dpi=300,
            bbox_inches="tight",
            facecolor=fig.get_facecolor()
        )

    plt.show()

    return means, stds
