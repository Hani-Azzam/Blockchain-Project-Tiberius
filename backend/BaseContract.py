import json
from web3 import Web3
from constants import compile_contract

class BaseContract:
    def __init__(self, web3: Web3, contract_name, contract_directory=f"/home/saleh_hani/Block-Chain-Project/smart contracts" ):
        self.web3 = web3
        self.abi = compile_contract(contract_name=contract_name, contract_dir=contract_directory)['abi']
        self.bytecode = compile_contract(contract_name=contract_name)['bytecode']
        self.sender_address, self.private_key = self.read_default_sender()

    def read_default_sender(self):
        with open('default_sender.json') as f:
            data = json.load(f)
        return data['sender_address'], data['private_key']

    def execute_transaction(self, contract_function, *args):
        """Estimate gas, build, sign, and send a transaction.

        Args:
            contract_function: A web3 contract function object.
            create_contract (bool): Whether a new contract is being created, affecting nonce.
            order_num (int): Order number to influence nonce calculation.
            *args: Arguments for the contract function.

        Returns:
            str: Transaction hash.
        """
        try:
            gas = contract_function(*args).estimate_gas({'from': self.sender_address})
            
            transaction = contract_function(*args).build_transaction({
                'from': self.sender_address,
                'nonce': self.web3.eth.get_transaction_count(self.sender_address),
                'gas': gas,
                'gasPrice': self.web3.to_wei(0.00000003, "ether")
            })

            signed_transaction = self.web3.eth.account.sign_transaction(transaction, self.private_key)

            tx_hash = self.web3.eth.send_raw_transaction(signed_transaction.rawTransaction)

            print("Transaction Hash:", tx_hash.hex())
            return tx_hash
        except Exception as e:
            print(f"Error executing transaction: {str(e)}")
            return None