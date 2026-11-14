"""Export the actual local advisory contract; never touches evaluation artifacts."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from services.api.main import app

(ROOT / "docs/openapi.json").write_text(
    json.dumps(app.openapi(), indent=2, ensure_ascii=False) + "\n"
)
print("Exported docs/openapi.json")
