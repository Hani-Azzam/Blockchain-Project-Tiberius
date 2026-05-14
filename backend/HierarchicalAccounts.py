from hdwallet import BIP44HDWallet
from hdwallet.cryptocurrencies import EthereumMainnet
from mnemonic import Mnemonic
from BaseContract import BaseContract
from constants import hierarchicalAccountABI, hierarchicalAccountBytecode, MNEMONIC_STRENGTH, DEFAULT_PASSWORD


class HierarchicalAccount(BaseContract):
    def __init__(self, web3, address):
        super().__init__(web3)
        self.web3 = web3

        if address is not None:
            self.address = address
            self.contract = web3.eth.contract(address=address, abi=hierarchicalAccountABI)
        else:
            # Generate a new hierarchical wallet
            self.hdwallet = self.generate_hierarchical_wallet()
            self.address = self.hdwallet.address()
            print(f"DEBUG: Generated HD wallet address: {self.address}")

            # Deploy the contract for the hierarchical account
            contract_factory = web3.eth.contract(abi=hierarchicalAccountABI, bytecode=hierarchicalAccountBytecode)
            web3.eth.default_account = web3.eth.accounts[0]
            self.tx_hash = contract_factory.constructor().transact()
            web3.geth.miner.start()
            self.tx_receipt = web3.eth.wait_for_transaction_receipt(self.tx_hash)
            web3.geth.miner.stop()
            self.contract = web3.eth.contract(address=self.tx_receipt.contractAddress, abi=hierarchicalAccountABI)
            # print("DEBUG: Contract deployed at address:", self.tx_receipt.contractAddress)

    def generate_hierarchical_wallet(self):
        """Generate a new BIP44 hierarchical deterministic wallet."""
        # Create a mnemonic phrase
        mnemonic = Mnemonic("english").generate(strength=MNEMONIC_STRENGTH)

        # Create an HD wallet from the mnemonic
        hdwallet = BIP44HDWallet(cryptocurrency=EthereumMainnet)
        hdwallet.from_mnemonic(mnemonic=mnemonic)
        hdwallet.clean_derivation()

        derivation_path = "m/44'/60'/0'/0/0" # m := master, 44 := BIP44, 60 := Ethereum, 0 := Account 0, 0 := Address 0
        hdwallet.from_path(derivation_path)
        return hdwallet

    def create_account(self, username, password, create_contract=False ,order_num=4):
        gas = self.contract.functions.createAccount(self.address, username, password).estimate_gas({'from': self.sender_address})
        transaction = self.contract.functions.createAccount(self.address, username, password).build_transaction({
            'from': self.sender_address,
            'nonce': self.web3.eth.get_transaction_count(self.web3.eth.accounts[0]) + (int(create_contract) * order_num),
            'gas': gas,
            'gasPrice': self.web3.to_wei(0.00000003, "ether")
        })
        signed_transaction = self.web3.eth.account.sign_transaction(transaction, self.private_key)
        tx_hash = self.web3.eth.send_raw_transaction(signed_transaction.rawTransaction)
        print("Transaction Hash:", tx_hash.hex())
        return tx_hash

    def login(self, username, password):
        return self.contract.functions.login(username, password).call()

    def get_account_address(self, username):
        return self.contract.functions.getAccountAddress(username).call()
    
    # def getAccountOwner(self, address):
    #     return self.contract.functions.getAccountOwner(address).call()

    def get_account_balance(self, address):
        return self.contract.functions.getAccountBalance(address).call()
    
    # def setAccountBalance(self, address, amount):
    #     gas = self.contract.functions.setAccountBalance(address,amount).estimate_gas({'from': self.sender_address})
    #     transaction = self.contract.functions.setAccountBalance(address, amount).\
    #         build_transaction({
    #             'from': self.sender_address,
    #             'nonce': self.web3.eth.get_transaction_count(self.web3.eth.accounts[0]),
    #             'gas': gas,
    #             'gasPrice': self.web3.to_wei(0.00000003, "ether")
    #         })
    #     signed_transaction = self.web3.eth.account.sign_transaction(transaction, self.private_key)
    #     tx_hash = self.web3.eth.send_raw_transaction(signed_transaction.rawTransaction)
    #     print("Transaction Hash:", tx_hash.hex())
    #     return tx_hash

    # def getAllAccounts(self):
    #     return self.contract.functions.getAllAccounts().call()
