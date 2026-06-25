from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from injective_worker.worker import run_scan, write_json, write_markdown  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the bundled Injective worker demo.")
    parser.add_argument(
        "--out-dir",
        default="reports",
        help="Directory for generated demo reports.",
    )
    args = parser.parse_args()

    sample_project = ROOT / "samples" / "injective_exchange_proxy"
    result = run_scan(sample_project, project_name="injective_demo")
    out_dir = Path(args.out_dir)

    json_path = write_json(result, out_dir / "injective_demo.json")
    markdown_path = write_markdown(result, out_dir / "injective_demo.md")

    print(f"DEMO_JSON_REPORT={json_path}")
    print(f"DEMO_MARKDOWN_REPORT={markdown_path}")
    print(f"DEMO_FINDINGS={result.summary.injective_specific_findings}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
