from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CONFIG_DIR = PROJECT_ROOT / "config"
DATA_DIR = PROJECT_ROOT / "data"
ENV_FILE = PROJECT_ROOT / ".env"

# BAN configuration is split by responsibility.
BAN_CONFIG_DIR = CONFIG_DIR / "ban"
BAN_ACQUISITION_CONFIG = BAN_CONFIG_DIR / "acquisition.yaml"
BAN_INGESTION_CONFIG = BAN_CONFIG_DIR / "ingestion.yaml"

# Backward-compatible alias for scripts that only need the ingestion model.
# Acquisition-aware scripts must use BAN_ACQUISITION_CONFIG explicitly.
BAN_CONFIG_FILE = BAN_INGESTION_CONFIG

CADASTRE_CONFIG_DIR = CONFIG_DIR / "cadastre"
CADASTRE_ACQUISITION_CONFIG = CADASTRE_CONFIG_DIR / "acquisition.yaml"
CADASTRE_INGESTION_CONFIG = CADASTRE_CONFIG_DIR / "ingestion.yaml"


BDTOPO_CONFIG_DIR = CONFIG_DIR / "bdtopo"
BDTOPO_ACQUISITION_CONFIG = BDTOPO_CONFIG_DIR / "acquisition.yaml"
BDTOPO_INGESTION_CONFIG = BDTOPO_CONFIG_DIR / "ingestion.yaml"