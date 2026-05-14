// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

import "./CreateAccount.sol";
import "./TransactionUtils.sol";
import "./Transfer.sol";
import "./Pull.sol";


contract MultiSigTransaction {
    using TransactionUtils for TransactionUtils.Transaction;
    
    HierarchicalAccountManager public accountManager;
    TransferContract public transferContract;
    PullMoneyContract public pullContract;

    constructor(address accountManagerAddress) {
        accountManager = HierarchicalAccountManager(accountManagerAddress);
        transferContract = TransferContract(accountManagerAddress);
        pullContract = PullMoneyContract(accountManagerAddress);
    }

    function requestTransaction(string memory srcUsername, string memory dstUsername, 
            uint256 amount, string memory operation) public returns (TransactionUtils.Transaction memory) {

        TransactionUtils.Transaction memory txn;
        require(amount > 0, "Amount must be greater than zero");
        txn.from = accountManager.getAccountAddress(srcUsername);
        txn.from_user = srcUsername;
        txn.to = accountManager.getAccountAddress(dstUsername);
        txn.to_user = dstUsername;
        require(txn.from != address(0), "Invalid source account");
        require(txn.to != address(0), "Invalid destination account");

        if (keccak256(bytes(operation)) == keccak256(bytes("pull"))) {
            require(accountManager.getAccountCompany(txn.from) == accountManager.getAccountCompany(txn.to), "Companies must be the same for pulls");
        } else if (keccak256(bytes(operation)) == keccak256(bytes("transfer"))) {
            require(accountManager.getAccountCompany(txn.from) != accountManager.getAccountCompany(txn.to), "Companies must be different for transfers");
        }

        (, , uint256 srcLimit, , , bool srcUnlimited, ,address srcParentAddress) = accountManager.getAccountDetails(txn.from);
        txn.handler_user = accountManager.getaccountusername(srcParentAddress);
        uint256 srcLevel = accountManager.getAccountLevel(txn.from);

        if (!srcUnlimited) {
            require(amount <= accountManager.getAccountBalance(txn.from), "Amount is greater than the balance of the account");
            if (amount > srcLimit) {
                TransactionUtils.Transaction memory new_txn = TransactionUtils.Transaction(
                    txn.from, srcUsername, txn.to, dstUsername, amount,
                    false, srcLevel, accountManager.getAccountCompany(txn.from), operation, 
                    srcParentAddress, txn.handler_user, block.timestamp
                );
                return new_txn;
            } else {
                // Direct execution
                string memory from = accountManager.getaccountusername(txn.from);
                string memory to = accountManager.getaccountusername(txn.to);
                executeTransaction(from, to, amount, operation);
                // executeTransaction(txn.from, txn.to, amount, operation); HANI
            }
        } else {
            require(amount <= accountManager.getAccountBalance(txn.from), "Amount is greater than the balance of the account");
            string memory from = accountManager.getaccountusername(txn.from);
            string memory to = accountManager.getaccountusername(txn.to);
            executeTransaction(from, to, amount, operation);
            // executeTransaction(txn.from, txn.to, amount, operation); HANI
        }
        return TransactionUtils.Transaction(
            address(0),
            "",
            address(0),
            "",
            0,
            false,
            0,
            address(0),
            "",
            address(0),
            "",
            0
        );
    }

    function approveTransaction(string memory approver, string memory operation, string memory dst,
                                     uint256 amount, uint256 initiator_level) public returns (uint256) {
        address approverAccount = accountManager.getAccountAddress(approver);
        address dstAccount = accountManager.getAccountAddress(dst);
        require(approverAccount != address(0), "Invalid approver account");
        require(dstAccount != address(0), "Invalid destination account");
        

        uint256 approverLevel = accountManager.getAccountLevel(approverAccount);
        address approverCompany = accountManager.getAccountCompany(approverAccount);
        address dstCompany = accountManager.getAccountCompany(dstAccount);

        if (keccak256(bytes(operation)) == keccak256(bytes("pull"))) {
            require(approverCompany == dstCompany, "Companies must be the same for pulls");
        } else if (keccak256(bytes(operation)) == keccak256(bytes("transfer"))) {
            require(approverCompany != dstCompany, "Companies must be different for transfers");
        }

        require(approverLevel < initiator_level, "Approver level must be (greater) than initiator level");

        
        // executeTransaction(approverAccount, dstAccount, amount, operation); HANI
        executeTransaction(approver, dst, amount, operation);
        return block.timestamp;
    }

    function denyTransaction(string memory denier) public view returns (uint256) {
        address denierAccount = accountManager.getAccountAddress(denier);
        require(denierAccount != address(0), "Invalid denier account");
        return block.timestamp;
    }

    // function executeTransaction(address from, address to, uint256 amount, string memory txnType) internal { HANI
    function executeTransaction(string memory from_user, string memory to_user, uint256 amount, string memory txnType) internal {
        // string memory from_user = accountManager.getaccountusername(from);
        if (keccak256(bytes(txnType)) == keccak256(bytes("transfer"))) {
            // accountManager.adjustBalanceAndLimit(from, -int256(amount));
            // accountManager.adjustBalanceAndLimit(to, int256(amount));

            // string memory to_user = accountManager.getaccountusername(to);
            transferContract.transferBalance(from_user, to_user, amount);
        } else if (keccak256(bytes(txnType)) == keccak256(bytes("pull"))) {
            // accountManager.adjustBalanceAndLimit(from, -int256(amount));
            pullContract.pullMoney(from_user, amount);
        }
    }

    function getTime() public view returns (uint256) {
        return block.timestamp;
    }

    // function transferBalance(string memory from_user, string memory to_user, uint256 amount) public {
    //     require(amount > 0, "Amount must be greater than zero");
    //     address from = accountManager.getAccountAddress(from_user);
    //     address to = accountManager.getAccountAddress(to_user);
    //     require(from != address(0), "Invalid sender address");
    //     require(to != address(0), "Invalid recipient address");
    //     require(accountManager.getAccountCompany(from) != accountManager.getAccountCompany(to), "Companies must be different");

    //     accountManager.adjustBalanceAndLimit(from, -int256(amount));
    //     accountManager.adjustBalanceAndLimit(to, int256(amount));
    // }

    // function pullMoney(string memory user, uint256 amount) public {
    //     require(amount > 0, "Amount must be greater than zero");
    //     address account = accountManager.getAccountAddress(user);
    //     require(account != address(0), "Account does not exist");
    //     accountManager.adjustBalanceAndLimit(account, -int256(amount));
    // }
}
