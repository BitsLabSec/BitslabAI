from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

from .detector import (
    INJECTIVE_CHECKLIST,
    Finding,
    PrecompileHit,
    discover_solidity_files,
    scan_path,
)
from .methodology import public_methodology, public_scope_notes


@dataclass(frozen=True)
class ScanSummary:
    files_scanned: int
    precompile_references: int
    injective_specific_findings: int
    high_or_above: int
    medium_or_above: int

    def to_dict(self) -> dict[str, int]:
        return asdict(self)


@dataclass(frozen=True)
class ScanResult:
    project_name: str
    source: str
    generated_at: str
    chain_profile: str
    summary: ScanSummary
    precompile_hits: list[PrecompileHit]
    findings: list[Finding]
    methodology: list[str]
    scope_notes: list[str]

    def to_dict(self) -> dict[str, object]:
        return {
            "project_name": self.project_name,
            "source": self.source,
            "generated_at": self.generated_at,
            "chain_profile": self.chain_profile,
            "summary": self.summary.to_dict(),
            "precompile_hits": [hit.to_dict() for hit in self.precompile_hits],
            "findings": [finding.to_dict() for finding in self.findings],
            "checklist": [asdict(item) for item in INJECTIVE_CHECKLIST],
            "methodology": self.methodology,
            "scope_notes": self.scope_notes,
        }


def run_scan(source: Path, *, project_name: str | None = None) -> ScanResult:
    source = source.resolve()
    if not source.exists():
        raise FileNotFoundError(f"Source path does not exist: {source}")
    files_scanned = len(discover_solidity_files(source))
    precompile_hits, findings = scan_path(source)
    high_or_above = sum(1 for finding in findings if finding.severity in {"Critical", "High"})
    medium_or_above = sum(
        1 for finding in findings if finding.severity in {"Critical", "High", "Medium"}
    )
    return ScanResult(
        project_name=project_name or source.name,
        source=str(source),
        generated_at=datetime.now(UTC).isoformat(),
        chain_profile="Injective EVM",
        summary=ScanSummary(
            files_scanned=files_scanned,
            precompile_references=len(precompile_hits),
            injective_specific_findings=len(findings),
            high_or_above=high_or_above,
            medium_or_above=medium_or_above,
        ),
        precompile_hits=precompile_hits,
        findings=findings,
        methodology=public_methodology(),
        scope_notes=public_scope_notes(),
    )


def write_json(result: ScanResult, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def write_markdown(result: ScanResult, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_markdown(result), encoding="utf-8")
    return path


def render_markdown(result: ScanResult) -> str:
    severity_counts: dict[str, int] = {}
    for finding in result.findings:
        severity_counts[finding.severity] = severity_counts.get(finding.severity, 0) + 1

    lines = [
        f"# {result.project_name} Injective EVM Solidity Scan",
        "",
        f"- Chain profile: `{result.chain_profile}`",
        f"- Source: `{result.source}`",
        f"- Generated: `{result.generated_at}`",
        f"- Solidity files scanned: `{result.summary.files_scanned}`",
        f"- Injective precompile references: `{result.summary.precompile_references}`",
        f"- Injective-specific findings: `{result.summary.injective_specific_findings}`",
        f"- High or above: `{result.summary.high_or_above}`",
        f"- Medium or above: `{result.summary.medium_or_above}`",
        "",
        "## Scope",
        "",
        *[f"- {note}" for note in result.scope_notes],
        "",
        "## Methodology",
        "",
        *[f"{index}. {step}" for index, step in enumerate(result.methodology, 1)],
        "",
        "## Severity Summary",
        "",
        "| Severity | Count |",
        "| --- | ---: |",
    ]
    for severity in ("Critical", "High", "Medium", "Low", "Info"):
        lines.append(f"| {severity} | {severity_counts.get(severity, 0)} |")

    lines.extend(["", "## Precompile References", ""])
    if not result.precompile_hits:
        lines.extend(["No Injective precompile addresses were detected.", ""])
    else:
        lines.extend(["| Precompile | Address | Location |", "| --- | --- | --- |"])
        for hit in result.precompile_hits:
            lines.append(
                f"| {hit.name} | `{hit.address}` | `{hit.file_path}:{hit.line}` |"
            )
        lines.append("")

    lines.extend(["## Findings", ""])
    if not result.findings:
        lines.extend(["No Injective-specific findings were detected.", ""])
    for index, finding in enumerate(result.findings, 1):
        lines.extend(
            [
                f"### {index}. {finding.title}",
                "",
                f"- Severity: **{finding.severity}**",
                f"- Precompile: `{finding.precompile}` / `{finding.address}`",
                f"- Location: `{finding.file_path}:{finding.line}`",
                f"- Checklist cards: {', '.join(f'`{card}`' for card in finding.checklist_cards)}",
                "",
                finding.description,
                "",
                "**Recommendation**",
                "",
                finding.recommendation,
                "",
            ]
        )
        if finding.evidence:
            lines.extend(["**Evidence**", ""])
            lines.extend(f"- `{line}`" for line in finding.evidence)
            lines.append("")

    lines.extend(["## Injective Solidity Checklist", ""])
    for item in INJECTIVE_CHECKLIST:
        lines.extend([f"- **{item.issue_id}: {item.title}**", f"  {item.description}"])
    lines.append("")
    return "\n".join(lines)
