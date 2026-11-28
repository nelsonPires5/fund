#!/usr/bin/env python3
"""Extract canonical outputs from a recalculated workbook.

Reads `model_config.output_keys` entries with sheet/cell metadata and writes
`outputs.json`. This script should run after LibreOffice/Excel recalculation.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from openpyxl import load_workbook


def load_json(path: Path) -> Any:
    return json.loads(path.read_text())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--workbook", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    run = args.run
    workbook_path = args.workbook or run / "model.xlsx"
    output_path = args.output or run / "outputs.json"
    config = load_json(run / "data" / "normalized" / "model_config.json")
    wb = load_workbook(workbook_path, data_only=True)

    outputs: Dict[str, Dict[str, Any]] = {}
    for key, meta in config.get("output_keys", {}).items():
        source = meta.get("source", {})
        sheet = source.get("sheet") or meta.get("sheet")
        cell = source.get("cell") or meta.get("cell")
        if not sheet or not cell:
            continue
        value = wb[sheet][cell].value
        outputs[key] = {
            "label": meta.get("label", key),
            "value": value,
            "type": meta.get("type"),
            "unit": meta.get("unit"),
            "currency": meta.get("currency", config.get("currency")),
            "scale": meta.get("scale", config.get("scale")),
            "source": {"workbook": str(workbook_path), "sheet": sheet, "cell": cell},
            "as_of": datetime.now(timezone.utc).isoformat()
        }

    payload = {
        "model": str(workbook_path),
        "run_id": run.name,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "outputs": outputs
    }
    output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
