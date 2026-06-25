import json
import subprocess
import sys
from pathlib import Path

from injective_worker.methodology import public_methodology
from injective_worker.worker import run_scan, write_json, write_markdown

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_PROJECT = ROOT / "samples" / "injective_exchange_proxy"


def test_sample_project_runs_end_to_end(tmp_path: Path):
    result = run_scan(SAMPLE_PROJECT, project_name="sample")
    json_path = write_json(result, tmp_path / "sample.json")
    markdown_path = write_markdown(result, tmp_path / "sample.md")

    payload = json.loads(json_path.read_text(encoding="utf-8"))
    markdown = markdown_path.read_text(encoding="utf-8")

    assert payload["summary"]["files_scanned"] >= 1
    assert payload["summary"]["injective_specific_findings"] >= 1
    assert payload["methodology"]
    assert "Methodology" in markdown
    assert "Injective EVM" in markdown


def test_demo_script_runs_from_repository_root(tmp_path: Path):
    completed = subprocess.run(
        [
            sys.executable,
            "scripts/run_demo.py",
            "--out-dir",
            str(tmp_path),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    assert "DEMO_JSON_REPORT=" in completed.stdout
    assert "DEMO_MARKDOWN_REPORT=" in completed.stdout
    assert (tmp_path / "injective_demo.json").exists()
    assert (tmp_path / "injective_demo.md").exists()


def test_public_methodology_excludes_private_systems():
    methodology = " ".join(public_methodology()).lower()

    assert "precompile" in methodology
    assert "manual review" in methodology
    assert "private" not in methodology
    assert "internal" not in methodology
