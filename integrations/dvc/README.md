# Notas rápidas DVC

Etapas (una sola) — `kedro_ml` — encadena **`bootstrap`** con SQLite mínima y **`kedro run`**.

> **SQLite + Git:** la base grande puede estar en Git LFS; esta etapa la **sobrescribe** cuando corres `dvc repro` (solo en entorno de experimentación donde quieras paridad rápida con CI). Para versionar sólo artefactos derivados, no declaramos `database.sqlite` como `outs` — sólo ficheros listados en `dvc.lock`.

Pasos típicos:

```bash
uv sync --extra dev
uv run --with "dvc>=3,<4" dvc repro   # mismo efecto práctico que `make dvc-repro`
uv run --with "dvc>=3,<4" dvc dag     # inspeccionar orden y dependencias
```

DVC no está en el lockfile a propósito: depende de `diskcache`, con un aviso de seguridad sin
versión corregida (CVE-2025-69872, deserialización con pickle de la caché local). Con
`uv run --with` se instala solo para ese comando. Si lo usas a menudo: `alias dvc='uv run --with "dvc>=3,<4" dvc'`.

Configura **`dvc remote`** antes de compartir datos entre estudiantes/CI externos (ver documentación consolidada).
