// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

interface IExchangeModule {
    function createDerivativeLimitOrder(
        address sender,
        bytes calldata order
    ) external returns (bool success);
}

contract ExchangeProxy {
    address public constant EXCHANGE_PRECOMPILE =
        0x0000000000000000000000000000000000000065;

    IExchangeModule public immutable exchange = IExchangeModule(EXCHANGE_PRECOMPILE);

    function createDerivativeLimitOrder(
        address sender,
        bytes calldata order
    ) external returns (bool success) {
        return exchange.createDerivativeLimitOrder(sender, order);
    }
}
