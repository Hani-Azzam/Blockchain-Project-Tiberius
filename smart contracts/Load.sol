// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

import "./CreateAccount.sol";

contract LoadBalanceContract {
    HierarchicalAccountManager public accountManager;

    constructor(address accountManagerAddress) {
        accountManager = HierarchicalAccountManager(accountManagerAddress);
    }

    function loadBalance(address account, uint256 amount) public {
        require(amount > 0, "Amount must be greater than zero");
        accountManager.adjustBalanceAndLimit(account, int256(amount));
    }
}
