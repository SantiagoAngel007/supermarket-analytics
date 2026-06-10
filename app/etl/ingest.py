"""
Orquestador de ingesta: re-ejecuta ETL + customer_products + K-Means + FPGrowth.
Escribe estado en data/ingest_status.json para que la API lo pueda consultar.
"""

import sys
import json
import subprocess
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).resolve().parents[2]
STATUS_FILE  = PROJECT_ROOT / "data" / "ingest_status.json"


def set_status(status: str, message: str):
    STATUS_FILE.write_text(json.dumps({
        "status":     status,
        "message":    message,
        "updated_at": datetime.now().isoformat(),
    }))


def run_step(script: Path, label: str):
    set_status("running", label)
    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"{label} falló:\n{result.stderr[-2000:]}")


def main():
    try:
        run_step(PROJECT_ROOT / "app" / "etl" / "pipeline.py",
                 "Ejecutando ETL con PySpark... (2-3 min)")

        run_step(PROJECT_ROOT / "app" / "etl" / "build_customer_products.py",
                 "Construyendo historial cliente-producto...")

        run_step(PROJECT_ROOT / "app" / "ml" / "kmeans.py",
                 "Entrenando K-Means... (1-2 min)")

        run_step(PROJECT_ROOT / "app" / "ml" / "fpgrowth.py",
                 "Entrenando FPGrowth... (2-3 min)")

        set_status("completed", "Pipeline completado exitosamente. Refresca el dashboard.")
    except Exception as e:
        set_status("error", str(e)[:800])


if __name__ == "__main__":
    main()
