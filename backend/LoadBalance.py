from constants import DEFAULT_PASSWORD
from BaseContract import BaseContract
from web3 import Web3

class LoadBalance(BaseContract):
    def __init__(self, web3: Web3, address, contract_dir="", contract_name = "Load", account_manager_address=None):
        super().__init__(web3= web3, contract_name=contract_name)
        if address is None:
            contract_factory = web3.eth.contract(abi=self.abi, bytecode=self.bytecode)
            self.tx_hash = contract_factory.constructor(account_manager_address).transact()
            web3.geth.personal.unlock_account(web3.eth.accounts[0], DEFAULT_PASSWORD, 0) 
            web3.geth.miner.start()
            self.tx_receipt = web3.eth.wait_for_transaction_receipt(self.tx_hash)
            web3.geth.miner.stop()
            self.address = self.tx_receipt.contractAddress
            self.contract = web3.eth.contract(address=self.address, abi=self.abi)
        else:
            self.address = address
            self.contract = web3.eth.contract(address=address, abi=self.abi)

    def load_balance(self, account, amount):
        try:
            tx_hash = self.execute_transaction(
                self.contract.functions.loadBalance,
                account,
                amount
            )
            return tx_hash
        except Exception as e:
            print(f"DEBUG, Caught an error: {e}")
            return None