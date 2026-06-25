from __future__ import annotations


def public_methodology() -> list[str]:
    return [
        "Discover Solidity source files and exclude common dependency/build folders.",
        "Identify Injective EVM precompile references by fixed address.",
        "Classify references by Bank, Exchange, and Staking precompile surfaces.",
        "Apply deterministic rules for proxy authorization, sender binding, validator "
        "validation, amount validation, denom handling, and precompile failure handling.",
        "Map each result to public Injective Solidity checklist cards.",
        "Generate JSON and Markdown artifacts for manual review.",
        "Treat output as pre-screening evidence; final severity and exploitability still "
        "require manual review.",
    ]


def public_scope_notes() -> list[str]:
    return [
        "This worker does not connect to a private database or queue.",
        "This worker does not require environment variables or API credentials.",
        "This worker does not include private knowledge retrieval systems.",
        "General Solidity review is still required for non-Injective issues.",
    ]
