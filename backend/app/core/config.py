from pathlib import Path

ALLOWED_EXTENSIONS = {".csv", ".xls", ".xlsx", ".json"}
MAX_FILE_SIZE = 1_000_000_000  # 1 GB in bytes
STORAGE_DIR = Path(__file__).resolve().parents[2] / "data" / "datasets"
