from scripts.common.config_loader import load_yaml
from scripts.common.paths import CADASTRE_ACQUISITION_CONFIG

from scripts.cadastre.catalog import (
    build_layer_url,
    discover_department,
    resolve_vintage,
)


def main():
    config = load_yaml(CADASTRE_ACQUISITION_CONFIG)

    base_url = config["source"]["base_url"]
    vintage = config["dataset"]["vintage"]
    file_format = config["dataset"]["format"]

    department = config["scope"]["codes"][0]
    layers = config["acquisition"]["layers"]

    print(f"Département : {department}")
    print(f"Millésime configuré : {vintage}")

    resolved_vintage = resolve_vintage(
        base_url=base_url,
        department=department,
        file_format=file_format,
    )

    print(f"Millésime résolu : {resolved_vintage}")

    results = discover_department(
        base_url=base_url,
        vintage=vintage,
        department=department,
        layers=layers,
        file_format=file_format,
    )

    print("\nDisponibilité des couches :")

    for result in results:
        status = "OK" if result.available else "ÉCHEC"
        print(
            f"{status:8} | {result.layer:25} | "
            f"HTTP {result.status_code} | {result.url}"
        )

    failures = [result for result in results if not result.available]

    print(f"\nCouches disponibles : {len(results) - len(failures)}/{len(results)}")

    if failures:
        raise SystemExit("Certaines couches sont indisponibles.")


if __name__ == "__main__":
    main()