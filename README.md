# Injective Solidity Worker

Public lightweight worker for scanning Solidity projects that target the
Injective EVM profile.

This repository intentionally contains only a standalone worker and a CLI
trigger script. It does not include private web applications, queues,
databases, LLM orchestration, or internal knowledge base assets.

## What It Checks

- Injective EVM precompile address references:
  - Bank: `0x0000000000000000000000000000000000000064`
  - Exchange: `0x0000000000000000000000000000000000000065`
  - Staking: `0x0000000000000000000000000000000000000066`
- Exchange proxy paths that pass user-like sender arguments into order,
  deposit, withdraw, or cancel flows.
- Staking delegation lifecycle calls without visible validator and amount
  validation.
- Bank token movement or supply flows without visible denom, decimal, and
  accounting guards.
- An Injective Solidity checklist in generated reports.

## Run

```bash
python scripts/run_injective_worker.py \
  --source /path/to/solidity/project \
  --project-name my-injective-app \
  --out-dir reports \
  --format both
```

Useful CI mode:

```bash
python scripts/run_injective_worker.py \
  --source /path/to/solidity/project \
  --fail-on medium
```

The script prints:

- `JSON_REPORT=...`
- `MARKDOWN_REPORT=...`
- `CHAIN_PROFILE=Injective EVM`
- `PRECOMPILE_REFERENCES=...`
- `INJECTIVE_FINDINGS=...`

## Notes

This worker is a deterministic pre-screening tool. Findings should be reviewed
by an auditor before being treated as confirmed vulnerabilities. General
Solidity issues such as reentrancy, access control, integer precision, ERC
standard compliance, and DeFi accounting bugs still require normal Solidity
security review in addition to this Injective-specific profile.
