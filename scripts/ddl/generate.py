"""CLI du générateur DDL PostgreSQL V2."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .merger import merge_files
from .validator import validation_report
from .dependency_resolver import resolve_dependencies
from .database_generator import generate_sql_files


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Génère les scripts DDL PostgreSQL depuis des paires dataset.yaml / ingestion.yaml V2."
    )
    parser.add_argument(
        "--config", action="append", required=True,
        help="Paire de chemins dataset.yaml,ingestion.yaml ; option répétable.",
    )
    parser.add_argument("--output", required=True, help="Répertoire de sortie SQL.")
    parser.add_argument("--owner", default="ban_owner")
    parser.add_argument("--app-role", default="ban_app")
    parser.add_argument(
        "--include-external-fks", action="store_true",
        help="Inclut les FK externes après validation explicite.",
    )
    args = parser.parse_args(argv)

    pairs = []
    for value in args.config:
        parts = value.split(",", 1)
        if len(parts) != 2 or not all(part.strip() for part in parts):
            raise SystemExit(
                f"--config attend dataset.yaml,ingestion.yaml ; valeur reçue : {value!r}"
            )
        pairs.append((parts[0].strip(), parts[1].strip()))

    model = merge_files(pairs)
    report = validation_report(model)
    if model.errors or not report.get("valid", False):
        raise SystemExit(
            "Validation du modèle en échec ; aucun SQL généré.\n"
            + json.dumps(report, ensure_ascii=False, indent=2)
        )

    dependencies = resolve_dependencies(model)
    if not dependencies.get("valid", False):
        raise SystemExit(
            "Résolution des dépendances en échec ; aucun SQL généré.\n"
            + json.dumps(dependencies, ensure_ascii=False, indent=2)
        )

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    (output / "validation_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (output / "dependency_report.json").write_text(
        json.dumps(dependencies, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    manifest = generate_sql_files(
        model, output, args.owner, args.app_role, args.include_external_fks
    )
    print(json.dumps({
        "status": "GENERATED_NOT_EXECUTED",
        "output": str(output),
        "manifest": manifest,
        "dependency_valid": dependencies.get("valid"),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
