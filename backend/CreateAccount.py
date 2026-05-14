from web3 import Web3
from constants import DEFAULT_PASSWORD
from BaseContract import BaseContract

class CreateAccount(BaseContract):
    def __init__(self, web3: Web3, address, contract_dir="", contract_name = "CreateAccount", account_manager_address=None): # account_manager_address is added for consistency
        super().__init__(web3=web3, contract_name=contract_name)

        if address is None:
            contract_factory = web3.eth.contract(abi=self.abi, bytecode=self.bytecode)
            web3.eth.default_account = web3.eth.accounts[0]
            web3.geth.personal.unlock_account(web3.eth.accounts[0], DEFAULT_PASSWORD, 0)
            self.tx_hash = contract_factory.constructor().transact()
            web3.geth.miner.start()
            self.tx_receipt = web3.eth.wait_for_transaction_receipt(self.tx_hash)
            web3.geth.miner.stop()
            self.address = self.tx_receipt.contractAddress
        else:
            self.address = address

        self.contract = web3.eth.contract(address=self.address, abi=self.abi)

    def create_master_account(self, account_address, username, password, initial_balance, seed):
        return self.execute_transaction(
            self.contract.functions.createMasterAccount,
            account_address,
            username,
            password,
            initial_balance,
            seed
        )

    def create_sub_account(self, master_account, account_address, username, password, limit):
        return self.execute_transaction(
            self.contract.functions.createSubAccount,
            master_account,
            account_address,
            username,
            password,
            limit
        )
        
    def get_all_master_accounts(self):
        return self.contract.functions.getMasterAccountUsernames().call()
    
    def get_account_company(self, account):
        return self.contract.functions.getAccountCompany(account).call()

    def get_all_deriveable_usernames(self):
        return self.contract.functions.getDerivableAccountUsernames().call()
        
    def adjust_balance_and_limit(self, account, balance_difference):
        return self.execute_transaction(
            self.contract.functions.adjustBalanceAndLimit,
            account,
            balance_difference
        )

    def set_account_limit(self, account, new_limit):
        return self.execute_transaction(
            self.contract.functions.setAccountLimit,
            account,
            new_limit
        )

    def get_account_details(self, account):
        return self.contract.functions.getAccountDetails(account).call()
    
    def get_account_parent(self, account):
        return self.contract.functions.getParentAccount(account).call()
    
    def get_account_user(self, account):
        return self.contract.functions.getaccountusername(account).call()
    
    def get_account_unlimited_flag(self, account):
        return self.contract.functions.getUnlimitedFlag(account).call()    

    def get_account_address(self, username):
        return self.contract.functions.getAccountAddress(username).call()

    def get_account_balance(self, account):
        return self.contract.functions.getAccountBalance(account).call()
    
    def get_children_users(self, user):
        return self.contract.functions.getChildrenUsers(user).call()
    
    def get_account_children(self, user):
        return self.contract.functions.getAccountChildren(user).call()
    
    def get_account_seed_and_derivation_path(self, account):
        return self.contract.functions.getAccountSeedAndDerivationPath(account).call()

    def login(self, username, password):
        return self.contract.functions.login(username, password).call()
    