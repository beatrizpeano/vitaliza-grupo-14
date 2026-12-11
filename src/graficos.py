"""Estilo único dos gráficos do projeto (paleta validada para daltonismo, modo claro)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SUPERFICIE = "#fcfcfb"
TINTA = "#0b0b0b"
TINTA_2 = "#52514e"
GRADE = "#e1e0d9"
EIXO = "#c3c2b7"
NEUTRO = "#f0efec"

# ordem fixa; a cor segue o segmento, nunca a posição no gráfico
CATEGORIAS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#8a5cc7"]
AZUL = CATEGORIAS[0]
VERMELHO = "#e34948"
AZUL_ESCURO = "#184f95"
CINZA_SERIE = "#9a9890"


def estilo():
    plt.rcParams.update({
        "figure.facecolor": SUPERFICIE, "axes.facecolor": SUPERFICIE, "savefig.facecolor": SUPERFICIE,
        "font.family": "Arial", "font.size": 10, "text.color": TINTA,
        "axes.edgecolor": EIXO, "axes.labelcolor": TINTA_2, "axes.titlecolor": TINTA,
        "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRADE, "grid.linewidth": 0.6,
        "xtick.color": TINTA_2, "ytick.color": TINTA_2,
        "legend.frameon": False, "lines.linewidth": 2,
    })


def salvar(fig, caminho):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(caminho, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"gráfico salvo: {caminho.name}")


def pct_fmt(v, casas=0):
    return f"{100 * v:.{casas}f}%".replace(".", ",")
