#!/usr/bin/env python3
"""Dibuja la comparación de clasificadores a partir de la última ``kedro run``.

Lee ``data/08_reporting/classification_metrics.json`` y escribe
``docs/media/resultados_clasificacion.png``. La línea de referencia es el modelo
trivial que siempre predice «gana el local»: con p = proporción de victorias
locales en test, su exactitud es p y su F1 macro es (2p / (1 + p)) / 3.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parents[1]
METRICAS = RAIZ / "data/08_reporting/classification_metrics.json"
SALIDA = RAIZ / "docs/media/resultados_clasificacion.png"

FONDO, TINTA, TINTA_2 = "#ffffff", "#191919", "#666666"
AZUL, EJE = "#257de0", "#c2c2c2"
NOMBRES = {
    "LogisticRegression": "Regresión logística",
    "LinearSVC": "SVM lineal",
    "KNN_k15": "k-NN (k = 15)",
    "RandomForest": "Bosque aleatorio",
    "HistGradientBoosting": "Gradient boosting",
}


def _pct(valor: float) -> str:
    return f"{100 * valor:.1f} %".replace(".", ",")


def main() -> None:
    datos = json.loads(METRICAS.read_text(encoding="utf-8"))
    modelos = sorted(datos["leaderboard"], key=lambda m: m["accuracy"])
    n_test = datos["n_test"]
    p = datos["classification_report"]["home_win"]["support"] / n_test
    paneles = [
        ("accuracy", "Exactitud", p),
        ("f1_macro", "F1 macro (criterio de selección)", 2 * p / (1 + p) / 3),
    ]

    plt.rcParams.update({"font.family": "sans-serif", "font.size": 12})
    fig, ejes = plt.subplots(1, 2, figsize=(12, 5.2), sharey=True, facecolor=FONDO)
    etiquetas = [NOMBRES.get(m["model"], m["model"]) for m in modelos]
    for eje, (clave, titulo, base) in zip(ejes, paneles, strict=True):
        valores = [m[clave] for m in modelos]
        eje.barh(etiquetas, valores, height=0.42, color=AZUL)
        for i, v in enumerate(valores):
            eje.text(v + 0.008, i, _pct(v), va="center", color=TINTA)
        eje.axvline(base, color=TINTA_2, linewidth=1.5, linestyle=(0, (4, 2.7)))
        eje.text(
            base,
            len(modelos) - 0.42,
            f"Siempre «gana el local»: {_pct(base)}",
            ha="center",
            va="bottom",
            color=TINTA_2,
            fontsize=11,
        )
        eje.set_title(titulo, loc="left", color=TINTA, fontweight="bold", pad=30)
        eje.set_xlim(0, 0.64)
        eje.set_ylim(-0.55, len(modelos) - 0.45)
        eje.set_xticks([])
        eje.tick_params(axis="y", length=0, labelcolor=TINTA)
        for lado in ("top", "right", "bottom"):
            eje.spines[lado].set_visible(False)
        eje.spines["left"].set_color(EJE)
    fig.text(
        0.012,
        0.02,
        f"{n_test:,} partidos de prueba. Entradas: cuotas Bet365.".replace(",", "."),
        color=TINTA_2,
        fontsize=11,
    )
    fig.tight_layout(rect=(0, 0.06, 1, 1), w_pad=3)
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(SALIDA, dpi=130, facecolor=FONDO)
    plt.close(fig)
    print(f"Figura escrita en {SALIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
