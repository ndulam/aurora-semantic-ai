
import json
from pathlib import Path

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService
)

BASE_DIR = Path(__file__).resolve().parent

service = EnterpriseKnowledgeService()

context = service.get_customer_context("C001")

print(json.dumps(context, indent=2))

output_dir = BASE_DIR / "output"
output_dir.mkdir(exist_ok=True)

output_file = output_dir / "john_smith_context.json"

output_file.write_text(
    json.dumps(context, indent=2),
    encoding="utf-8"
)

print("\nContext saved to:", output_file)
