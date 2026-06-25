# Methodology

The worker performs deterministic pre-screening for Solidity contracts that
target the Injective EVM profile.

## Review Flow

1. Discover Solidity source files under the requested source path.
2. Exclude common dependency and build directories such as `node_modules`,
   `lib`, `out`, and `cache`.
3. Identify fixed Injective precompile addresses for Bank, Exchange, and
   Staking.
4. Classify the call surface based on nearby function names and arguments.
5. Match deterministic findings to public Injective Solidity checklist cards.
6. Generate JSON and Markdown reports with evidence lines.
7. Require manual review before treating a finding as confirmed.

## Public Checklist Themes

- Exchange proxy authorization and sender/subaccount binding.
- Exchange market, price, quantity, margin, and slippage constraints.
- Staking validator address and amount validation.
- Bank denom, decimal, and accounting consistency.
- Failure handling for precompile calls.
- Governance controls for routes, fees, and market configuration.

## Limitations

This worker does not prove exploitability. It is designed to highlight code
paths that deserve auditor attention. General Solidity review is still required
for access control, reentrancy, arithmetic, standards compliance, accounting,
upgrade safety, and integration risks outside the Injective precompile profile.
