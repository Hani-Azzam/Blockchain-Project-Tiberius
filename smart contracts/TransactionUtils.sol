// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;


library TransactionUtils {

    struct Transaction {
        address from;
        string from_user;
        address to;
        string to_user;
        uint256 amount;
        bool isApproved;
        uint256 initiatorLevel;
        address company;
        string txnType;
        address handler;
        string handler_user;
        uint256 lasttimestamp;
    }

    function compareTransactions(Transaction memory txn1, Transaction memory txn2) internal pure returns (bool) {
        return txn1.from == txn2.from &&
               keccak256(bytes(txn1.from_user)) == keccak256(bytes(txn2.from_user)) &&
               txn1.to == txn2.to &&
               keccak256(bytes(txn1.to_user)) == keccak256(bytes(txn2.to_user)) &&
               txn1.amount == txn2.amount &&
               txn1.isApproved == txn2.isApproved &&
               txn1.initiatorLevel == txn2.initiatorLevel &&
               txn1.company == txn2.company &&
               keccak256(bytes(txn1.txnType)) == keccak256(bytes(txn2.txnType)) &&
               txn1.handler == txn2.handler &&
               keccak256(bytes(txn1.handler_user)) == keccak256(bytes(txn2.handler_user)) &&
               txn1.lasttimestamp == txn2.lasttimestamp;
    }

    function findTransactionIndex(Transaction memory txn, Transaction[] memory transactions) internal pure returns (int256) {
        for (uint256 i = 0; i < transactions.length; i++) {
            if (compareTransactions(transactions[i], txn)) {
                return int256(i);
            }
        }
        return -1;
    }
}
