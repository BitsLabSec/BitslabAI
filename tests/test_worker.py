from pathlib import Path

from injective_worker.worker import render_markdown, run_scan


def test_worker_detects_injective_exchange_proxy(tmp_path: Path):
    contract = tmp_path / "ExchangeProxy.sol"
    contract.write_text(
        """
        pragma solidity ^0.8.20;

        interface IExchangeModule {
            function createDerivativeLimitOrder(address sender, bytes calldata order) external;
        }

        contract ExchangeProxy {
            address constant exchangeContract = 0x0000000000000000000000000000000000000065;
            IExchangeModule exchange = IExchangeModule(exchangeContract);

            function createDerivativeLimitOrder(address sender, bytes calldata order) external {
                exchange.createDerivativeLimitOrder(sender, order);
            }
        }
        """,
        encoding="utf-8",
    )

    result = run_scan(tmp_path, project_name="demo")

    assert result.chain_profile == "Injective EVM"
    assert len(result.precompile_hits) == 1
    assert result.precompile_hits[0].name == "Exchange"
    assert [finding.issue_id for finding in result.findings] == [
        "injective-exchange-proxy-authz"
    ]
    assert result.findings[0].checklist_cards[:2] == ["INJ-SOL-01", "INJ-SOL-02"]


def test_markdown_report_includes_injective_counts(tmp_path: Path):
    contract = tmp_path / "StakingRouter.sol"
    contract.write_text(
        """
        pragma solidity ^0.8.20;

        interface IStakingModule {
            function delegate(string memory validatorAddress, uint256 amount) external;
        }

        contract StakingRouter {
            address constant stakingContract = 0x0000000000000000000000000000000000000066;
            IStakingModule staking = IStakingModule(stakingContract);

            function delegateToValidator(string memory validatorAddress, uint256 amount) external {
                staking.delegate(validatorAddress, amount);
            }
        }
        """,
        encoding="utf-8",
    )

    markdown = render_markdown(run_scan(tmp_path, project_name="staking-demo"))

    assert "- Chain profile: `Injective EVM`" in markdown
    assert "- Injective-specific findings: `1`" in markdown
    assert "INJ-SOL-05" in markdown
