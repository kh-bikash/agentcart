from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from app.audit_exports import build_audit_csv, build_audit_pdf  # noqa: E402
from app.config import Settings  # noqa: E402
from app.demo import DemoOrchestrator  # noqa: E402


def main() -> None:
    result = DemoOrchestrator(Settings()).run()
    pdf_dir = ROOT / "output" / "pdf"
    csv_dir = ROOT / "output" / "csv"
    pdf_dir.mkdir(parents=True, exist_ok=True)
    csv_dir.mkdir(parents=True, exist_ok=True)
    (pdf_dir / "agentcart-audit-sample.pdf").write_bytes(build_audit_pdf(result))
    (csv_dir / "agentcart-audit-sample.csv").write_bytes(build_audit_csv(result))


if __name__ == "__main__":
    main()
