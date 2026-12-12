
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.cadastre.acquire import download_layer


ACQUISITION_ID = "22bc715a-9134-4b06-9830-ee7bab909b0e"

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SOURCE_FILE = (
    PROJECT_ROOT
    / "data"
    / "bronze"
    / "cadastre"
    / "acquisitions"
    / ACQUISITION_ID
    / "2026-09-01"
    / "34"
    / "cadastre-34-parcelles.json.gz"
)


def main():
    if not SOURCE_FILE.exists():
        raise FileNotFoundError(SOURCE_FILE)

    # Le test ne doit pas télécharger le fichier.
    # On utilise un faux URL et on remplace requests.get
    # par une lecture du fichier local.
    import scripts.cadastre.acquire as acquire_module

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def raise_for_status(self):
            pass

        def iter_content(self, chunk_size):
            with SOURCE_FILE.open("rb") as source:
                while True:
                    chunk = source.read(chunk_size)
                    if not chunk:
                        break
                    yield chunk

    original_get = acquire_module.requests.get
    acquire_module.requests.get = lambda *args, **kwargs: FakeResponse()

    try:
        with TemporaryDirectory() as temp_dir:
            destination = Path(temp_dir) / SOURCE_FILE.name

            result = download_layer(
                url="https://test.local/cadastre-34-parcelles.json.gz",
                destination=destination,
                timeout=10,
                retries=0,
                chunk_size=1024 * 1024,
            )

            print("Résultat du test d'intégration")
            print("------------------------------")
            print(f"Statut : {result['status']}")
            print(f"Features : {result.get('feature_count')}")
            print(f"SHA256 : {result.get('sha256')}")
            print(f"Validation : {result.get('validation', {}).get('status')}")
            print(f"Fichier publié : {destination.exists()}")

            assert result["status"] == "SUCCESS"
            assert result["validation"]["geojson_valid"] is True
            assert destination.exists()

    finally:
        acquire_module.requests.get = original_get


if __name__ == "__main__":
    main()
