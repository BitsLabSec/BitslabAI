from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from injective_worker.worker import run_scan, write_json, write_markdown  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run the public Injective EVM Solidity worker."
    )
    parser.add_argument("--source", required=True, help="Solidity file or project directory.")
    parser.add_argument("--project-name", default="", help="Optional display name.")
    parser.add_argument(
        "--out-dir",
        default="reports",
        help="Directory for generated JSON and Markdown reports.",
    )
    parser.add_argument(
        "--format",
        choices=["json", "markdown", "both"],
        default="both",
        help="Report output format.",
    )
    parser.add_argument(
        "--fail-on",
        choices=["none", "medium", "high"],
        default="none",
        help="Return a non-zero exit code when findings meet this severity threshold.",
    )
    args = parser.parse_args()

    result = run_scan(Path(args.source), project_name=args.project_name or None)
    out_dir = Path(args.out_dir)
    stem = result.project_name.replace(" ", "_").lower() or "injective_scan"

    if args.format in {"json", "both"}:
        json_path = write_json(result, out_dir / f"{stem}.json")
        print(f"JSON_REPORT={json_path}")
    if args.format in {"markdown", "both"}:
        markdown_path = write_markdown(result, out_dir / f"{stem}.md")
        print(f"MARKDOWN_REPORT={markdown_path}")

    print(f"CHAIN_PROFILE={result.chain_profile}")
    print(f"PRECOMPILE_REFERENCES={len(result.precompile_hits)}")
    print(f"INJECTIVE_FINDINGS={len(result.findings)}")

    if args.fail_on == "high" and any(f.severity in {"Critical", "High"} for f in result.findings):
        return 2
    if args.fail_on == "medium" and any(
        f.severity in {"Critical", "High", "Medium"} for f in result.findings
    ):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
