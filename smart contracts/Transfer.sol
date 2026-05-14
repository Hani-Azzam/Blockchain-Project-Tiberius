// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

import "./CreateAccount.sol";

contract TransferContract {
    HierarchicalAccountManager public accountManager;

    constructor(address accountManagerAddress) {
        accountManager = HierarchicalAccountManager(accountManagerAddress);
    }

    function transferBalance(string memory from_user, string memory to_user, uint256 amount) public {
        require(amount > 0, "Amount must be greater than zero");
        address from = accountManager.getAccountAddress(from_user);
        address to = accountManager.getAccountAddress(to_user);
        require(from != address(0), "Invalid sender address");
        require(to != address(0), "Invalid recipient address");
        require(accountManager.getAccountCompany(from) != accountManager.getAccountCompany(to), "Companies must be different");

        accountManager.adjustBalanceAndLimit(from, -int256(amount));
        accountManager.adjustBalanceAndLimit(to, int256(amount));
    }
}
