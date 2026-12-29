"""Genera el video explicativo (en inglés) con una corrida real: nada se escribe a mano.

    pip install playwright && playwright install chromium   # además: ffmpeg y sqlite3
    python video/render.py grabar CARPETA          # con la base real y Kedro-Viz abierto
    python video/render.py montar CARPETA SALIDA   # ya no necesita Kedro

CARPETA debe traer `kedro.log`, la salida de `kedro run`.
"""

import json
import multiprocessing
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
REPORTES = RAIZ / "data/08_reporting"
FPS = 30
ESCALA = 4 / 3  # diseño de 1920x1080 -> 2560x1440 píxeles
PROCESOS = 4
KEDRO_VIZ = os.environ.get("KEDRO_VIZ_URL", "http://127.0.0.1:4141/")
NOMBRES = {
    "LogisticRegression": "Logistic regression",
    "LinearSVC": "Linear SVM",
    "KNN_k15": "k-NN (k = 15)",
    "RandomForest": "Random forest",
    "HistGradientBoosting": "Gradient boosting",
}


def abrir_navegador(p):
    return p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None)


# --- Grabar -----------------------------------------------------------------


def resumir_registro(carpeta: Path) -> None:
    """Deja una línea por paso del registro de Kedro (sin hora, nivel ni archivo)."""
    registro = (carpeta / "kedro.log").read_text(encoding="utf-8")
    pasos = (
        r"(Running node: \w+|Completed \d out of \d tasks|Pipeline execution .*? sec\.)"
    )
    lineas = re.findall(pasos, registro)
    (carpeta / "corrida.txt").write_text("\n".join(lineas), encoding="utf-8")


def ejecutar_comandos(escenas: list[dict], carpeta: Path) -> None:
    """Reemplaza cada comando de terminal por su salida real."""
    for paso in (paso for escena in escenas for paso in escena.get("terminal", [])):
        if paso.pop(
            "skip_run", False
        ):  # se muestra como instrucción, no como evidencia
            paso["lines"] = []
            continue
        if archivo := paso.pop(
            "from_file", None
        ):  # salida guardada al ejecutarlo antes
            salida, error = (carpeta / archivo).read_text(encoding="utf-8"), ""
        else:
            r = subprocess.run(
                paso["cmd"],
                shell=True,
                check=False,
                capture_output=True,
                text=True,
                cwd=RAIZ,
                timeout=300,
            )
            salida, error = r.stdout, r.stderr
        paso["lines"] = salida.rstrip().split("\n")
        # Un error nunca debe terminar en el video como si fuera el resultado.
        if paso.pop("expect") not in salida:
            raise SystemExit(
                f"Salida inesperada de: {paso['cmd']}\n{salida[-300:]}{error[-300:]}"
            )


def poner_resultados(escenas: list[dict]) -> list[dict]:
    """Completa textos y gráfico con las métricas que dejó `kedro run`."""
    clasif = json.loads((REPORTES / "classification_metrics.json").read_text("utf-8"))
    regre = json.loads((REPORTES / "regression_metrics.json").read_text("utf-8"))
    modelos = sorted(clasif["leaderboard"], key=lambda m: -m["accuracy"])
    exacto = modelos[0]
    mejor_f1 = max(modelos, key=lambda m: m["f1_macro"])
    # Referencia: predecir siempre «gana el local», con p = proporción de esas victorias.
    # Su exactitud es p y su F1 macro es (2p / (1 + p)) / 3.
    p = clasif["classification_report"]["home_win"]["support"] / clasif["n_test"]
    valores = {
        "n_test": clasif["n_test"],
        "acc": exacto["accuracy"],
        "acc_model": NOMBRES[exacto["model"]],
        "base": p,
        "f1": mejor_f1["f1_macro"],
        "f1_model": NOMBRES[mejor_f1["model"]],
        "mae": regre["best_on_test"]["mae"],
    }
    for escena in escenas:
        if "chart" in escena:
            escena["chart"] = {
                "max": 0.64,
                "panels": [
                    {"title": "Accuracy", "baseline": p},
                    {"title": "Macro F1", "baseline": 2 * p / (1 + p) / 3},
                ],
                "models": [
                    {
                        "name": NOMBRES[m["model"]],
                        "values": [m["accuracy"], m["f1_macro"]],
                    }
                    for m in modelos
                ],
            }
            escena["caption"] = escena["caption"].format(**valores)
        if "rows" in escena:
            escena["rows"] = [[t.format(**valores) for t in f] for f in escena["rows"]]
    return escenas


def grabar_kedro_viz(escenas: list[dict], carpeta: Path) -> None:
    """Fotografía Kedro-Viz: el grafo, un nodo abierto y su código."""
    with sync_playwright() as p:
        navegador = abrir_navegador(p)
        pagina = navegador.new_page(
            viewport={"width": 1500, "height": 660}, device_scale_factor=2
        )
        pagina.goto(KEDRO_VIZ)
        nodo = pagina.locator(".pipeline-node", has_text="train_classification_bundle")
        nodo.wait_for(timeout=60_000)
        pagina.add_style_tag(  # avisos de novedades y globos de ayuda
            content="[class^=feature-hints], [class^=update-reminder], .sliced-pipeline-notification,"
            " .pipeline-toolbar__label { display: none !important; }"
        )
        for boton in ("Turn minimap off", "Hide menu", "Reset zoom"):
            pagina.get_by_label(boton, exact=True).click()
            pagina.wait_for_timeout(1_000)

        def foto(nombre: str) -> None:
            pagina.mouse.move(700, 5)
            pagina.wait_for_timeout(1_200)
            pagina.screenshot(path=carpeta / f"{nombre}.jpg", type="jpeg", quality=95)

        foto("graph")
        nodo.click()
        pagina.get_by_text("Inputs:").wait_for(timeout=10_000)
        foto("node")
        pagina.get_by_text("Show Code").click()
        pagina.get_by_text("Code block").wait_for(timeout=10_000)
        foto("code")
        navegador.close()
    for escena in escenas:
        if nombres := escena.pop("viz", None):
            escena["frames"] = [
                (carpeta / f"{n}.jpg").resolve().as_uri() for n in nombres
            ]


def grabar(carpeta: Path) -> None:
    escenas = json.loads((AQUI / "scenes.json").read_text(encoding="utf-8"))["scenes"]
    poner_resultados(escenas)
    resumir_registro(carpeta)
    ejecutar_comandos(escenas, carpeta)
    grabar_kedro_viz(escenas, carpeta)
    (carpeta / "grabacion.json").write_text(
        json.dumps(escenas, ensure_ascii=False), encoding="utf-8"
    )


# --- Montar -----------------------------------------------------------------


def abrir_escenas(navegador, escenas):
    pagina = navegador.new_page(
        viewport={"width": 1920, "height": 1080}, device_scale_factor=ESCALA
    )
    pagina.goto((AQUI / "player.html").as_uri())
    total = pagina.evaluate("data => build(data)", escenas)
    pagina.evaluate("() => Promise.all([...document.images].map(i => i.decode()))")
    return pagina, total


def dibujar_parte(args) -> None:
    escenas, carpeta, proceso = args
    with sync_playwright() as p:
        navegador = abrir_navegador(p)
        pagina, total = abrir_escenas(navegador, escenas)
        for cuadro in range(proceso, round(total * FPS), PROCESOS):
            pagina.evaluate("t => seek(t)", cuadro / FPS)
            pagina.screenshot(
                path=f"{carpeta}/{cuadro:05d}.jpg", type="jpeg", quality=95
            )
        navegador.close()


def revisar_diseno(escenas) -> None:
    """Falla si algo se sale del cuadro, en vez de publicar texto cortado."""
    with sync_playwright() as p:
        navegador = abrir_navegador(p)
        pagina, _ = abrir_escenas(navegador, escenas)
        malas = pagina.evaluate(
            """() => scenes.flatMap((s, i) => { seek(s.end - .5);
                const cap = s.root.querySelector('.caption')?.getBoundingClientRect().top ?? 1080;
                return [...s.root.children].filter(n => { const r = n.getBoundingClientRect();
                    return r.top < 20 || r.right > 1900 || (!n.matches('.caption') && r.bottom > cap - 10); })
                    .map(n => `escena ${i + 1}: ${n.className || n.tagName}`)
                    .concat(s.steps.some(x => x.at + (x.typed?.length ?? 0) / 32 + 1 > s.end - s.start) ? [`escena ${i + 1}: dura muy poco`] : []); })"""
        )
        navegador.close()
    if malas:
        raise SystemExit("Problemas de diseño:\n" + "\n".join(malas))


def montar(carpeta: Path, salida: str) -> None:
    escenas = json.loads((carpeta / "grabacion.json").read_text(encoding="utf-8"))
    revisar_diseno(escenas)
    cuadros = carpeta / "cuadros"
    cuadros.mkdir(exist_ok=True)
    partes = [(escenas, str(cuadros), n) for n in range(PROCESOS)]
    contexto = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(PROCESOS, mp_context=contexto) as grupo:
        list(grupo.map(dibujar_parte, partes))
    orden = (
        f"ffmpeg -y -v error -framerate {FPS} -i {cuadros}/%05d.jpg -c:v libx264"
        " -preset slow -crf 17 -tune animation -pix_fmt yuv420p -movflags +faststart"
    )
    subprocess.run([*orden.split(), salida], check=True)


if __name__ == "__main__":
    if sys.argv[1] == "grabar":
        grabar(Path(sys.argv[2]))
    else:
        montar(Path(sys.argv[2]), sys.argv[3])
