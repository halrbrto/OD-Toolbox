'''
Descrição: este script serve para extrair as
horas de cada observação do experimento pela tag
e plotar as métricas de cada observação em função do tempo.
'''
import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from cycler import cycler
from matplotlib.colors import to_rgb
from matplotlib.legend_handler import HandlerBase
from matplotlib.lines import Line2D
from matplotlib.patches import Ellipse

# ---------- tema "high tech" claro ----------
BG = "#F4F7FB"        # fundo da figura
PANEL = "#FFFFFF"     # fundo da área do gráfico
ACCENT = "#0077B6"    # azul para bordas, título e ticks
TEXT = "#14213D"      # texto principal
GRID = "#D5DEEA"      # grid
SERIES = ["#0077B6", "#E63946", "#2A9D8F", "#F77F00",
          "#7B2CBF", "#C99700", "#4361EE", "#6C757D"]
MONO = "DejaVu Sans Mono"


def apply_theme():
    """Aplica o tema claro via rcParams."""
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


class LeishmaniaHandle:
    """Objeto que carrega a cor de uma série para desenhar a Leishmania na legenda."""
    def __init__(self, color):
        self.color = color


class HandlerLeishmania(HandlerBase):
    """Desenha uma promastigota (corpo + núcleo + flagelo) como marcador da legenda."""
    def create_artists(self, legend, orig_handle, xdescent, ydescent,
                       width, height, fontsize, trans):
        color = orig_handle.color
        dark = tuple(c * 0.6 for c in to_rgb(color))  # contorno mais escuro (fundo claro)

        cy = ydescent + height / 2
        body_w, body_h = width * 0.42, height * 0.85
        cx = xdescent + width * 0.04 + body_w / 2

        # corpo celular alongado
        body = Ellipse((cx, cy), body_w, body_h, facecolor=color,
                       edgecolor=dark, lw=0.9, transform=trans)
        # núcleo
        nucleus = Ellipse((cx - body_w * 0.05, cy), body_w * 0.22, body_h * 0.40,
                          facecolor="white", alpha=0.85, edgecolor="none",
                          transform=trans)
        # flagelo ondulado saindo da extremidade direita do corpo
        x0, x1 = cx + body_w / 2, xdescent + width
        xs = np.linspace(x0, x1, 40)
        ys = cy + height * 0.22 * np.sin((xs - x0) / (x1 - x0) * 2 * np.pi * 1.5)
        flagellum = Line2D(xs, ys, color=dark, lw=1.4, transform=trans)

        return [flagellum, body, nucleus]


def tag_to_datetime(tag):
    """Converte a tag VX_{dia}_{mes}_{ano}_{hora}H em Timestamp."""
    parts = tag.split("_")  # ex.: ['V0', '03', '10', '2026', '9H']
    day, month, year, hour = parts[1], parts[2], parts[3], parts[4][:-1]
    return pd.to_datetime(f"{year}-{month}-{day} {hour}:00")


def _glow(ax, x, y, color, n=4):
    """Desenha camadas translúcidas de linha atrás da curva para criar um halo suave."""
    for i in range(1, n + 1):
        ax.plot(x, y, "-", color=color, lw=2 + i * 2.2, alpha=0.07,
                solid_capstyle="round", zorder=2)


def plot_curve(folder, output_path=None):
    """
    Lê os CSVs <tag>.csv da pasta, calcula a hora de cada observação
    (horas decorridas desde V0) e plota média ± desvio padrão por coluna.
    folder: pasta com os CSVs (ex.: data_analysis/3_remove_negative_control).
    output_path: se informado, salva a figura nesse caminho.
    Retorna (médias, desvios): DataFrames com índice em horas.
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

    apply_theme()
    fig, ax = plt.subplots(figsize=(9, 5.5))

    colors = []
    for i, col in enumerate(means.columns):
        color = SERIES[i % len(SERIES)]
        colors.append(color)
        x, y, e = means.index, means[col], stds[col]

        _glow(ax, x, y, color)                                  # halo
        ax.fill_between(x, y - e, y + e, color=color,           # faixa do desvio
                        alpha=0.12, linewidth=0, zorder=2)
        ax.errorbar(x, y, yerr=e, fmt="-o", color=color, capsize=3,
                    lw=2, ms=6, mfc=PANEL, mec=color, mew=1.8,  # marcador vazado
                    ecolor=color, elinewidth=1.1, zorder=3)

    # grid "blueprint"
    ax.grid(True, which="major", linestyle="-", linewidth=0.7, color=GRID, alpha=1.0)
    ax.minorticks_on()
    ax.grid(True, which="minor", linestyle=":", linewidth=0.5, color=GRID, alpha=0.8)
    ax.set_axisbelow(True)

    # bordas: só esquerda e inferior, com leve brilho azul
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_linewidth(1.4)
        ax.spines[side].set_path_effects(
            [pe.Stroke(linewidth=4, foreground=ACCENT, alpha=0.20), pe.Normal()])
    ax.tick_params(which="major", length=6, width=1.2, color=ACCENT, labelsize=14)
    ax.tick_params(which="minor", length=3, width=0.8, color="#9AA9BD", labelsize=12)

    # rótulos em negrito; DO com 600 subscrito
    ax.set_xlabel("Time (h)", fontweight="bold", fontsize=14, labelpad=8)
    ax.set_ylabel(r"$\mathbf{OD}_{\mathbf{600}}$", fontsize=14, labelpad=8)

    # cabeçalho estilo painel de controle
    Cab = input("Digite o nome do experimento (ou deixe em branco): ")
    ax.set_title(Cab, loc="left",
                 fontsize=10, color=ACCENT, fontweight="bold", pad=12)

    # legenda com Leishmania colorida no lugar do ponto
    handles = [LeishmaniaHandle(c) for c in colors]
    leg = ax.legend(handles, list(means.columns), title="Figure Legend:",
                    handler_map={LeishmaniaHandle: HandlerLeishmania()},
                    handlelength=3, handleheight=1, loc="best",
                    frameon=True, fancybox=False, framealpha=0.95,
                    facecolor=PANEL, edgecolor=ACCENT, labelcolor=TEXT)
    leg.get_title().set_color(ACCENT)
    leg.get_title().set_fontweight("bold")
    leg.get_frame().set_linewidth(1.2)

    fig.tight_layout()

    if output_path:
        fig.savefig(output_path, dpi=300, facecolor=fig.get_facecolor())
    plt.show()

    return means, stds