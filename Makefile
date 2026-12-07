.PHONY: help sync verify verify-all verify-notebooks format lint test kedro-run bootstrap-minimal kedro-viz check-runtime infra-sync dvc-repro

help:
	@echo "Tip: usar  uv run make <objetivo>  si no activaste .venv (garantiza pyarrow/sklearn)."
	@echo ""
	@echo "Objetivos útiles:"
	@echo "  make sync            - instalar dependencias con uv"
	@echo "  make check-runtime   - comprobar pyarrow/sklearn/kedro en el Python activo"
	@echo "  make verify          - format, lint, SQLite mínima, check-runtime, pytest, kedro run"
	@echo "  make verify-all      - verify + ejecutar todos los notebooks (ensayo pre-clase)"
	@echo "  make verify-notebooks - solo notebooks en memoria con nbclient"
	@echo "  make test / lint / format / kedro-run / bootstrap-minimal - piezas sueltas"
	@echo "  make infra-sync       - deps dev (DVC va aparte, ver integrations/dvc)"
	@echo "  make dvc-repro        - ejecuta orden dvc repro (Bootstrap + Kedro)"
	@echo "Documentación: docs/GUIA_ESTUDIANTES.md y docs/README.md"

sync:
	uv sync --extra dev

# DVC no se instala en el entorno del proyecto: depende de diskcache, que tiene un aviso
# de seguridad sin versión corregida (CVE-2025-69872). `uv run --with` lo añade solo
# durante el comando, sobre el entorno del proyecto (así `python` sigue viendo Kedro).
DVC = uv run --with "dvc>=3,<4" dvc

infra-sync: sync

dvc-repro: sync
	$(DVC) repro

# Formato + lint + datos sintéticos + intérprete correcto + pruebas + pipeline completo
verify: format lint bootstrap-minimal check-runtime test kedro-run

verify-all: verify verify-notebooks

check-runtime:
	python scripts/check_runtime_deps.py

verify-notebooks:
	python scripts/verify_notebooks.py

format:
	ruff format src tests scripts

lint:
	ruff check src tests scripts

bootstrap-minimal:
	python scripts/bootstrap_data.py --source minimal

test:
	python -m pytest tests/ -q --tb=short

kedro-run:
	KEDRO_DISABLE_TELEMETRY=1 python -m kedro run

kedro-viz:
	kedro viz
