// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

import "./CreateAccount.sol";

contract PullMoneyContract {
    HierarchicalAccountManager public accountManager;

    constructor(address accountManagerAddress) {
        accountManager = HierarchicalAccountManager(accountManagerAddress);
    }

    function pullMoney(string memory user, uint256 amount) public {
        require(amount > 0, "Amount must be greater than zero");
        address account = accountManager.getAccountAddress(user);
        require(account != address(0), "Account does not exist");
        accountManager.adjustBalanceAndLimit(account, -int256(amount));
    }
}
