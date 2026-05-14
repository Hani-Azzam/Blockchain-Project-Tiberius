// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract HierarchicalAccountManager {
    struct Account {
        address owner;
        uint256 level; // Account level for hierarchy
        string username;
        uint256 limit;
        uint256 initialLimit;
        uint256 lastResetTime;
        address[] children;
        string derivationPath;  // New field for storing the derivation path
        bool isUnlimited;
        bool isMaster;
        address parent;
    }

    struct Credentials {
        address accountAddress;
        bytes32 passwordHash;
    }

    mapping(address => Account) public accounts;
    mapping(string => address) public usernameToAddress;
    mapping(address => address) public accountToCompany;
    mapping(address => uint256) public companyBalances;
    mapping(string => Credentials) private credentials;
    mapping(address => string) private originalSeed;
    address[] public accountAddresses;

    event AccountCreated(address indexed accountOwner, string username, uint256 initialBalance, uint256 limit, string derivationPath);
    event LimitUpdated(address indexed account, uint256 newLimit);
    event LimitReset(address indexed account, uint256 newLimit);
    event BalanceUpdated(address indexed account, uint256 newBalance);

    modifier onlyOwner(address account) {
        
        require(msg.sender == accounts[account].owner, "Not the account owner");
        _;
    }

    function createMasterAccount(address accountAddress, string memory username, string memory password, uint256 initialBalance, string memory seed) public {
        require(accounts[accountAddress].owner == address(0), "Account already exists");
        require(usernameToAddress[username] == address(0), "Username already taken");

        bytes32 passwordHash = keccak256(abi.encodePacked(password));

        accounts[accountAddress] = Account(
            accountAddress,
            0, // Initial level = 0 for master which is the highest level!
            username,
            type(uint128).max,
            type(uint128).max,
            block.timestamp,
            new address[](0),
            "m", // Initial derivation path
            true,
            true,
            address(0)
        );

        usernameToAddress[username] = accountAddress;
        credentials[username] = Credentials(accountAddress, passwordHash);
        accountAddresses.push(accountAddress);
        companyBalances[accountAddress] = initialBalance;
        accountToCompany[accountAddress] = accountAddress;
        originalSeed[accountAddress] = seed;

        emit AccountCreated(accountAddress, username, initialBalance, type(uint128).max, "m");
    }

    function createSubAccount(address masterAccount, address accountAddress, string memory username, string memory password, uint256 limit) public {
        require(accounts[masterAccount].owner != address(0), "Master account does not exist");
        require(accounts[accountAddress].owner == address(0), "Sub-account already exists");
        require(usernameToAddress[username] == address(0), "Username already taken");
        require(limit <= accounts[masterAccount].initialLimit, "Limit exceeds master's limit");
        
        bytes32 passwordHash = keccak256(abi.encodePacked(password));

        // Derive the path based on the number of children
        string memory derivationPath = string(abi.encodePacked(accounts[masterAccount].derivationPath, "/", uint2str(accounts[masterAccount].children.length), "'"));
        uint256 level = accounts[masterAccount].level + 1;
        bool isUnlimited = (limit == type(uint128).max);

        accounts[accountAddress] = Account(
            accountAddress,
            level,
            username,
            limit,
            limit,
            block.timestamp,
            new address[](0),
            derivationPath,
            isUnlimited,
            false,
            masterAccount
        );

        usernameToAddress[username] = accountAddress;
        credentials[username] = Credentials(accountAddress, passwordHash);
        accountAddresses.push(accountAddress);
        accounts[masterAccount].children.push(accountAddress);
        accounts[masterAccount].lastResetTime = block.timestamp;
        accountToCompany[accountAddress] = accountToCompany[masterAccount];
        originalSeed[accountAddress] = originalSeed[masterAccount];

        emit AccountCreated(accountAddress, username, companyBalances[accountToCompany[accountAddress]], limit, derivationPath);
    }

    function getMasterAccountUsernames() public view returns (string[] memory) {
        uint256 masterCount = 0;
        for (uint256 i = 0; i < accountAddresses.length; i++) {
            if (accounts[accountAddresses[i]].isMaster) {
                masterCount++;
            }
        }

        string[] memory masterUsernames = new string[](masterCount);
        uint256 index = 0;
        for (uint256 i = 0; i < accountAddresses.length; i++) {
            if (accounts[accountAddresses[i]].isMaster) {
                masterUsernames[index] = accounts[accountAddresses[i]].username;
                index++;
            }
        }
        return masterUsernames;
    }

    function getDerivableAccountUsernames() public view returns (string[] memory) {
        uint256 derivableCount = accountAddresses.length;
        // we can determine which accounts are derivable by checking for certain flags, for now we'll allow deriving from everyone to showcase our hierarchy!
        string[] memory derivableUsernames = new string[](derivableCount);
        uint256 index = 0;
        for (uint256 i = 0; i < accountAddresses.length; i++) {
            derivableUsernames[index] = accounts[accountAddresses[i]].username;
            index++;
        }
        return derivableUsernames;
    }
    
    function adjustBalanceAndLimit(address account, int256 balanceDifference) public { // should be public onlyOwner(account)
        resetLimitIfNeeded(account); // Ensure limit is reset if needed

        address companyWallet = accountToCompany[account];
        uint256 currentBalance = companyBalances[companyWallet];

        uint256 newBalance;

        if (balanceDifference < 0) {
            require(uint256(currentBalance) >= uint256(-balanceDifference), "New balance must be non-negative");
            accounts[account].limit -= uint256(-balanceDifference);
            newBalance = uint256(currentBalance) - uint256(-balanceDifference);
            companyBalances[companyWallet] = newBalance;
        } else {
            newBalance = uint256(currentBalance) + uint256(balanceDifference);
            require(newBalance >= 0, "New balance must be non-negative");
            // accounts[account].limit += uint256(balanceDifference); // should be minimum between this and initial limit
            companyBalances[companyWallet] = newBalance;
        }

        accounts[account].lastResetTime = block.timestamp;
        emit BalanceUpdated(account, uint256(newBalance));
        emit LimitUpdated(account, accounts[account].limit);
    }

    function setAccountLimit(address account, uint256 newLimit) public { // should be public onlyOwner(account)
        require(newLimit <= accounts[account].initialLimit, "New limit cannot exceed initial limit");
        resetLimitIfNeeded(account); // Ensure limit is reset if needed

        accounts[account].limit = newLimit;
        accounts[account].lastResetTime = block.timestamp;
        emit LimitUpdated(account, newLimit);
    }

    function getAccountDetails(address account) public view returns (string memory, uint256, uint256, address[] memory, string memory, bool, bool, address) {
        Account storage acc = accounts[account];
        return (acc.username, companyBalances[accountToCompany[account]], acc.limit, acc.children, acc.derivationPath, acc.isUnlimited, acc.isMaster, acc.parent);
    }

    function getAccountChildren(string memory user) public view returns (address[] memory) {
        address account = usernameToAddress[user];
        Account storage acc = accounts[account];
        return acc.children;
    }

    function getChildrenUsers(string memory user) public view returns (string[] memory) {
        address account = usernameToAddress[user];
        Account storage acc = accounts[account];
        string[] memory childrenUsernames = new string[](acc.children.length);

        for (uint256 i = 0; i < acc.children.length; i++) {
            childrenUsernames[i] = accounts[acc.children[i]].username;
        }
        return childrenUsernames;
    }

    function getAccountBalance(address account) public view returns (uint256) {
        return companyBalances[accountToCompany[account]]; // could be a little buggy!
    }

    function getAccountCompany(address account) public view returns (address) {
        return accountToCompany[account];
    }

    function getAccountAddress(string memory username) public view returns (address) {
        return usernameToAddress[username];
    }

    function getaccountusername(address account) public view returns (string memory) {
        return accounts[account].username;
    }

    function setAccountLevel(address _account, uint256 _level) public {
        accounts[_account].level = _level;
    }

    function getAccountLevel(address _account) public view returns (uint256) {
        return accounts[_account].level;
    }

    function getUnlimitedFlag(address account) public view returns (bool) {
        return accounts[account].isUnlimited;
    }

    function getAllAccountAddresses() public view returns (address[] memory) {
        return accountAddresses;
    }

    function getParentAccount(address account) public view returns (address) {
        return accounts[account].parent;
    }

    function login(string memory username, string memory password) public view returns (address) {
        Credentials memory cred = credentials[username];
        require(cred.accountAddress != address(0), "Invalid username");
        require(cred.passwordHash == keccak256(abi.encodePacked(password)), "Invalid password");
        // resetLimitIfNeeded(cred.accountAddress);
        return cred.accountAddress;
    }

    function getAccountSeedAndDerivationPath(address account) public view returns (string memory, string memory) {
        require(accounts[account].owner != address(0), "Account does not exist");
        address masterAccount = accountToCompany[account];
        string memory derivationPath = string(abi.encodePacked(accounts[masterAccount].derivationPath, "/", uint2str(accounts[masterAccount].children.length), "'"));
        return (originalSeed[masterAccount], derivationPath);
    }

    function resetLimitIfNeeded(address account) internal {
        Account storage acc = accounts[account];
        uint256 resetPeriod = 1 minutes;
        if (block.timestamp >= acc.lastResetTime + resetPeriod) {
            if (acc.limit != acc.initialLimit) {
                acc.limit = acc.initialLimit;
                acc.lastResetTime = block.timestamp;
                emit LimitReset(account, acc.initialLimit);
            }
        }
    }
    
    function uint2str(uint _i) internal pure returns (string memory) {
        if (_i == 0) {
            return "0";
        }
        uint j = _i;
        uint len;
        while (j != 0) {
            len++;
            j /= 10;
        }
        bytes memory bstr = new bytes(len);
        uint k = len;
        while (_i != 0) {
            k = k-1;
            uint8 temp = (48 + uint8(_i - _i / 10 * 10));
            bytes1 b1 = bytes1(temp);
            bstr[k] = b1;
            _i /= 10;
        }
        return string(bstr);
    }
}
