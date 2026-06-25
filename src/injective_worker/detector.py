from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

BANK_PRECOMPILE = "0x0000000000000000000000000000000000000064"
EXCHANGE_PRECOMPILE = "0x0000000000000000000000000000000000000065"
STAKING_PRECOMPILE = "0x0000000000000000000000000000000000000066"


@dataclass(frozen=True)
class ChecklistItem:
    issue_id: str
    title: str
    description: str


@dataclass(frozen=True)
class Finding:
    issue_id: str
    severity: str
    title: str
    file_path: str
    line: int
    precompile: str
    address: str
    checklist_cards: list[str]
    description: str
    recommendation: str
    evidence: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class PrecompileHit:
    name: str
    address: str
    file_path: str
    line: int
    evidence: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


INJECTIVE_CHECKLIST: tuple[ChecklistItem, ...] = (
    ChecklistItem(
        "INJ-SOL-01",
        "Exchange precompile proxy actions require scoped user authorization",
        "Proxy calls to Exchange must verify grant scope, grantee, granter, market, and action.",
    ),
    ChecklistItem(
        "INJ-SOL-02",
        "Exchange sender and subaccount binding must be explicit",
        "Sender and subaccount fields must come from authenticated context or verified grants.",
    ),
    ChecklistItem(
        "INJ-SOL-03",
        "Bank precompile token accounting must preserve denom and decimal semantics",
        "Bank flows must validate denom allowlists, decimals, and balance reconciliation.",
    ),
    ChecklistItem(
        "INJ-SOL-04",
        "Mint, burn, and wrapped INJ permissions require narrow control",
        "Mint, burn, wrap, and unwrap permissions must be narrowly scoped and observable.",
    ),
    ChecklistItem(
        "INJ-SOL-05",
        "Staking precompile calls require validator and amount validation",
        "Delegation flows must validate validator format, amount, precision, and ownership.",
    ),
    ChecklistItem(
        "INJ-SOL-06",
        "Precompile call failures must be handled as state-changing failures",
        "Local state should update only after precompile calls succeed or return a success status.",
    ),
    ChecklistItem(
        "INJ-SOL-07",
        "Order parameters require market, price, quantity, and slippage bounds",
        "Order placement should validate market IDs, precision, size, price, margin, and slippage.",
    ),
    ChecklistItem(
        "INJ-SOL-08",
        "Fee recipient, route, and market configuration changes require governance controls",
        "Sensitive route, market, fee, and treasury setters need access control and events.",
    ),
)

_PRECOMPILES = {
    BANK_PRECOMPILE: "Bank",
    EXCHANGE_PRECOMPILE: "Exchange",
    STAKING_PRECOMPILE: "Staking",
}


def scan_path(source: Path) -> tuple[list[PrecompileHit], list[Finding]]:
    files = discover_solidity_files(source)
    hits: list[PrecompileHit] = []
    findings: list[Finding] = []
    for file_path in files:
        text = file_path.read_text(encoding="utf-8", errors="replace")
        relative_path = str(file_path if source.is_file() else file_path.relative_to(source))
        hits.extend(_detect_precompile_hits(relative_path, text))
        findings.extend(_detect_findings(relative_path, text))
    return hits, findings


def discover_solidity_files(source: Path) -> list[Path]:
    return list(_iter_solidity_files(source))


def _iter_solidity_files(source: Path):
    if source.is_file():
        if source.suffix == ".sol":
            yield source
        return
    for path in sorted(source.rglob("*.sol")):
        if any(part in {"node_modules", "lib", "out", "cache"} for part in path.parts):
            continue
        yield path


def _detect_precompile_hits(file_path: str, text: str) -> list[PrecompileHit]:
    hits: list[PrecompileHit] = []
    lower = text.lower()
    for address, name in _PRECOMPILES.items():
        start = 0
        while True:
            index = lower.find(address, start)
            if index < 0:
                break
            hits.append(
                PrecompileHit(
                    name=name,
                    address=address,
                    file_path=file_path,
                    line=_line_number(text, index),
                    evidence=_line_at(text, index),
                )
            )
            start = index + len(address)
    return hits


def _detect_findings(file_path: str, text: str) -> list[Finding]:
    findings: list[Finding] = []
    lower = text.lower()
    if EXCHANGE_PRECOMPILE in lower and _uses_exchange_proxy_sender(text):
        index = lower.find(EXCHANGE_PRECOMPILE)
        findings.append(
            Finding(
                issue_id="injective-exchange-proxy-authz",
                severity="High",
                title="Exchange precompile proxy path needs scoped user authorization",
                file_path=file_path,
                line=_line_number(text, index),
                precompile="Exchange",
                address=EXCHANGE_PRECOMPILE,
                checklist_cards=["INJ-SOL-01", "INJ-SOL-02", "INJ-SOL-07"],
                description=(
                    "The contract calls the Injective Exchange precompile with a sender-like "
                    "argument. Proxy paths must prove the user granted this contract the exact "
                    "market/action scope and bind sender/subaccount fields to authenticated "
                    "context."
                ),
                recommendation=(
                    "Validate authz allowance or grant scope before forwarding the call. Bind "
                    "sender and subaccount to the authenticated user, and enforce market, price, "
                    "quantity, expiration, and slippage constraints."
                ),
                evidence=_matching_lines(text, [EXCHANGE_PRECOMPILE, "sender", "create"]),
            )
        )

    if (
        STAKING_PRECOMPILE in lower
        and _uses_staking_state_change(text)
        and not _has_staking_parameter_validation(text)
    ):
        index = lower.find(STAKING_PRECOMPILE)
        findings.append(
            Finding(
                issue_id="injective-staking-parameter-validation",
                severity="Medium",
                title="Staking precompile call needs validator and amount validation",
                file_path=file_path,
                line=_line_number(text, index),
                precompile="Staking",
                address=STAKING_PRECOMPILE,
                checklist_cards=["INJ-SOL-05", "INJ-SOL-06"],
                description=(
                    "The contract calls the Injective Staking precompile for a "
                    "state-changing delegation lifecycle operation without visible "
                    "validator and amount guards."
                ),
                recommendation=(
                    "Validate Bech32 validator addresses, reject zero or incorrectly scaled "
                    "amounts, and update local state only after the precompile succeeds."
                ),
                evidence=_matching_lines(text, [STAKING_PRECOMPILE, "delegate", "amount"]),
            )
        )

    if (
        BANK_PRECOMPILE in lower
        and _uses_bank_value_flow(text)
        and not _has_bank_accounting_guards(text)
    ):
        index = lower.find(BANK_PRECOMPILE)
        findings.append(
            Finding(
                issue_id="injective-bank-accounting-consistency",
                severity="Medium",
                title="Bank precompile flow needs denom and decimal accounting checks",
                file_path=file_path,
                line=_line_number(text, index),
                precompile="Bank",
                address=BANK_PRECOMPILE,
                checklist_cards=["INJ-SOL-03", "INJ-SOL-04", "INJ-SOL-06"],
                description=(
                    "The contract calls the Injective Bank precompile for token movement or "
                    "supply changes without visible denom, decimal, or accounting guards."
                ),
                recommendation=(
                    "Add denom allowlists, explicit decimal conversion, supply/balance "
                    "reconciliation, and success handling around Bank precompile calls."
                ),
                evidence=_matching_lines(text, [BANK_PRECOMPILE, "transfer", "mint", "burn"]),
            )
        )
    return findings


def _uses_exchange_proxy_sender(text: str) -> bool:
    has_order_or_balance_call = re.search(
        r"\b(create(?:Spot|Derivative)(?:Limit|Market)?Order|deposit|withdraw|cancel)\s*\(",
        text,
    )
    has_sender_like_arg = re.search(
        r"\b(address\s+\w*sender\w*|\w*sender\w*\s*,|userAddress\s*,|account\s*,)",
        text,
        re.IGNORECASE,
    )
    return has_order_or_balance_call is not None and has_sender_like_arg is not None


def _uses_staking_state_change(text: str) -> bool:
    return (
        re.search(
            r"\b(delegate|undelegate|redelegate|withdrawDelegatorRewards)\s*\(",
            text,
        )
        is not None
    )


def _has_staking_parameter_validation(text: str) -> bool:
    compact = re.sub(r"\s+", "", text.lower())
    has_amount_guard = any(
        token in compact
        for token in (
            "require(amount>0",
            "require(amount!=0",
            "if(amount==0)revert",
            "if(amount<=0)revert",
        )
    )
    has_validator_guard = any(
        token in compact
        for token in (
            "validatoraddress.length",
            "validatevalidator",
            "isvalidvalidator",
            "bech32",
        )
    )
    return has_amount_guard and has_validator_guard


def _uses_bank_value_flow(text: str) -> bool:
    return re.search(r"\b(transfer|mint|burn|send|deposit|withdraw)\s*\(", text) is not None


def _has_bank_accounting_guards(text: str) -> bool:
    lower = text.lower()
    return all(token in lower for token in ("denom", "decimal")) and any(
        token in lower for token in ("allowlist", "whitelist", "supporteddenom")
    )


def _line_number(text: str, index: int) -> int:
    if index < 0:
        return 1
    return text.count("\n", 0, index) + 1


def _line_at(text: str, index: int) -> str:
    if index < 0:
        return ""
    start = text.rfind("\n", 0, index) + 1
    end = text.find("\n", index)
    if end < 0:
        end = len(text)
    return text[start:end].strip()


def _matching_lines(text: str, needles: list[str]) -> list[str]:
    result: list[str] = []
    lowered_needles = [needle.lower() for needle in needles]
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        lowered = stripped.lower()
        if any(needle in lowered for needle in lowered_needles):
            result.append(stripped)
        if len(result) >= 6:
            break
    return result
