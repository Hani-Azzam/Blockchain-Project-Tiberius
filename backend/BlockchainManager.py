from web3 import Web3
from web3.middleware import geth_poa_middleware
from web3.exceptions import ContractLogicError, Web3ValidationError
from contract_constants import CONTRACT_CLASSES
from StatusCodes import STATUS_OK, STATUS_SERVERERROR, STATUS_BADREQUEST
from concurrent.futures import ThreadPoolExecutor
from constants import DEFAULT_PASSWORD
import json
import os
import pprint
from KeyGen import create_master_account, derive_sub_account, derive_sub_account_base, get_account_details, generate_seed_phrase, Bip39SeedGenerator

class BlockchainManager:
    def __init__(self, logger, create_contracts=False): 
        self.web3 = Web3(Web3.HTTPProvider('http://localhost:8552'))
        self.web3.middleware_onion.inject(geth_poa_middleware, layer=0)
        self.logger = logger
        self.contract_instances = CONTRACT_CLASSES

        self.initialize_defaults()
        
        if not create_contracts:
            self.load_contract_addresses()
            self.initialize_contract_instances(create_contracts)
        else:
            self.initialize_contract_instances(create_contracts)
            self.create_and_save_contract_addresses()
            with ThreadPoolExecutor() as executor:
                for contract_name, _ in self.contract_instances.items():
                    if hasattr(self, f"{contract_name}_contract"):
                        contract = getattr(self, f"{contract_name}_contract")
                        # executor.submit(self.set_account_manager, contract_name, contract, create_contracts)
                    else:
                        print(f"DEBUG, Error: {contract_name}_contract not found.")
            self.logger.log('Set account manager contract for all contracts.')
    
    def load_contract_addresses(self):
        contract_addresses = self.load_json("contract_addresses.json")
        if contract_addresses:
            for contract_name, address in contract_addresses.items():
                setattr(self, f"{contract_name}_address", address)
            self.logger.log('Loaded contracts from contract_addresses.json file.')
        else:
            self.logger.log('contract_addresses.json file not found.') 

    def create_and_save_contract_addresses(self):
        # print("DEBUG: in create_and_save_contract_addresses")      
        contract_addresses = {}
        
        # Collect contract addresses
        for contract_name, _ in self.contract_instances.items():
            if hasattr(self, f"{contract_name}_contract"):
                contract = getattr(self, f"{contract_name}_contract")
                contract_addresses[contract_name] = contract.address
            else:
                print(f"DEBUG, Error: {contract_name}_contract not found.")
        self.save_json("contract_addresses.json", contract_addresses, 'Saved deployed contracts addresses.')

    def initialize_contract_instances(self, create_contracts):
        for contract_name, contract_class in self.contract_instances.items():
            # print("DEBUG, CONTRACT: ", contract_name)
            if contract_name == 'create_account': # create_account contract is a special case, make sure it's the first contract to be deployed!
                self.setup_contract_instance(contract_name, contract_class, create_contracts, None)
            else:
                self.setup_contract_instance(contract_name, contract_class, create_contracts, account_manager_address=self.create_account_contract.address)
    
    def initialize_defaults(self):
        self.web3.eth.default_account = self.web3.eth.accounts[0]  # first generated account
        self.web3.geth.personal.unlock_account(self.web3.eth.accounts[0], DEFAULT_PASSWORD, 0)  # first generated account + password
        self.logger.log('Initialized defaults.')

    def createMasterAccount(self, username, password):
        seed_phrase = generate_seed_phrase()
        seed = Bip39SeedGenerator(seed_phrase).Generate()
        m_account = create_master_account(seed_phrase)
        master_account_address, private_key, public_key, master_ext_priv_key, master_ext_pub_key = get_account_details(m_account)
        geth_addr = self.web3.geth.personal.import_raw_key(private_key, password)
        # print("DEBUG: master_account_address: ", master_account_address)
        # print("DEBUG: geth address: ", geth_addr)
        return self.execute_transaction(
            self.create_account_contract.create_master_account,
            (geth_addr, username, password, 0, seed.hex()),
            f'Successfully created new account(username: {username}).'
        )        
        
    def createSubAccount(self, parent_address, username, password, limit):
        seed, derivation_path = self.create_account_contract.get_account_seed_and_derivation_path(parent_address)
        sub_account = derive_sub_account_base(seed, derivation_path)
        sub_account_address, private_key, public_key, sub_ext_priv_key, sub_ext_pub_key = get_account_details(sub_account)
        geth_addr = self.web3.geth.personal.import_raw_key(private_key, password)
        # print("DEBUG: sub_account_address: ", sub_account_address)
        # print("DEBUG: geth address: ", geth_addr)
        return self.execute_transaction(
            self.create_account_contract.create_sub_account,
            (parent_address, geth_addr, username, password, limit),
            f'Successfully created new sub account(username: {username}).'
        )
        
    def getAllMasterAccounts(self):
        return self.call_contract_function(
            self.create_account_contract.get_all_master_accounts,
            (),
            f'Successfully handled getAllMasterAccounts.',
            'Error retrieving all master accounts.'
        )
        
    def getAllDerivableAccountUsernames(self):
        return self.call_contract_function(
            self.create_account_contract.get_all_deriveable_usernames,
            (),
            f'Successfully handled getAllMasterAccounts.',
            'Error retrieving all master accounts.'
        )

    def login(self, username, password):
        try:
            # print("DEBUG: in login try")
            response = self.create_account_contract.login(username, password)
            # print("DEBUG: after login call")
            if response == '0x0000000000000000000000000000000000000000':
                self.logger.log(f'Invalid login(username: {username}).')
                return 'Invalid username/password', STATUS_BADREQUEST
            self.logger.log(f'Successful login(username: {username}).')
            return response, STATUS_OK
        except (ContractLogicError, Web3ValidationError):
            self.logger.log(f'Invalid login(username: {username}).')
            return 'Invalid username/password', STATUS_BADREQUEST

    def getAccountBalance(self, address):
        return self.call_contract_function(
            self.create_account_contract.get_account_balance,
            (address,),
            f'Successfully handled getAccountBalance(address: {address}).',
            'Invalid address'
        )
        
    def getAccountAddress(self, username):
        try:
            response = self.create_account_contract.get_account_address(username)
            self.logger.log(f'Successfully handled getAccountAddress(username: {username}).')
            return response, STATUS_OK
        except (ContractLogicError, Web3ValidationError):
            self.logger.log(f'Error while handling getAccountAddress(username: {username} - Invalid username).')
            return 'Invalid username', STATUS_BADREQUEST

    def getAccountDetails(self, account):
        return self.call_contract_function(
                self.create_account_contract.get_account_details,
                (account,),
                f'Successfully handled getAccountDetails for account: {account}.',
                'Error retrieving account details'
        )
    
    def getAccountParent(self, account):
        return self.call_contract_function(
                self.create_account_contract.get_account_parent,
                (account,),
                f'Successfully handled getAccountParent for account: {account}.',
                'Error retrieving account parent'
        )
        
    def getAccountUsername(self, account):
        return self.call_contract_function(
                self.create_account_contract.get_account_user,
                (account,),
                f'Successfully handled getAccountUser for account: {account}.',
                'Error retrieving account Username'
        )
        
    def getAccountChildren(self, user):
        return self.call_contract_function(
            self.create_account_contract.get_account_children,
            (user,),
            f'Successfully handled getAccountChildren for user: {user}.',
            'Error retrieving account children'
        )

    def getChildrenUsers(self, user):
        return self.call_contract_function(
            self.create_account_contract.get_children_users,
            (user,),
            f'Successfully handled getChildrenUsers for user: {user}.',
            'Error retrieving children usernames'
        )
    
    def getAccountCompany(self, account):
        return self.call_contract_function(
            self.create_account_contract.get_account_company,
            (account,),
            f'Successfully handled getAccountCompany for account: {account}.',
            'Error retrieving account company'
        )
        
    def getAccountUnlimitedFlag(self, account):
        return self.call_contract_function(
                self.create_account_contract.get_account_details,
                (account,),
                f'Successfully handled getAccountUnlimitedFlag for account: {account}.',
                'Error retrieving account details'
        )

    def loadBalance(self, address, amount):
        if amount < 0:
            self.logger.log(f'Error while handling loadBalance(address: {address}, amount: {amount} - Invalid amount).')
            return 'Invalid amount', STATUS_BADREQUEST
        return self.execute_transaction(
            self.load_balance_contract.load_balance,
            (address, amount),
            f'Successfully handled loadBalance(address: {address}, amount: {amount}).'
        )

    def transferBalance(self, _from, _to, amount):
        if amount < 0:
            self.logger.log(f'Error while handling transferBalance(from: {_from}, to:{_to}, amount: {amount} - Invalid amount).')
            return 'Invalid amount', STATUS_BADREQUEST
        return self.execute_transaction(
            # self.multi_sig_transaction_contract.transfer_balance,
            self.transfer_contract.transfer_balance,
            (_from, _to, amount),
            f'Successfully handled transferBalance(from: {_from}, to:{_to}, amount: {amount}).'
        )

    def pullMoney(self, account, amount):
        if amount < 0:
            self.logger.log(f'Error while handling pullMoney(address: {account}, amount: {amount} - Invalid amount).')
            return 'Invalid amount', STATUS_BADREQUEST
        return self.execute_transaction(
            # self.multi_sig_transaction_contract.pull_money,
            self.pull_money_contract.pull_money,
            (account, amount),
            f'Successfully handled pullMoney(account: {account}, amount: {amount}).'
        )
        
    def requestTransaction(self, from_account, to_account, amount, txn_type):
        # print("DEBUG: in requestTransaction<BlockchainManager>")
        return self.call_contract_function(
            self.multi_sig_transaction_contract.request_transaction,
            (from_account, to_account, amount, txn_type),
            f'Successfully handled requestTransaction(from: {from_account}, to:{to_account}, amount: {amount}).',
            'Error requesting transaction'
        )

    def approveTransaction(self, approver, operation, dst, amount, initiator_level):
        print(" ~ Entering approval.\n approver:", str(approver), "\n  dst:", str(dst), "\n  operation:", str(operation), "\n  amount:", str(amount), "\n  init_level:", str(initiator_level))
        # self.logger.log("  HANI  : inside approveTransaction\n  approver is:", str(approver), "\n  dst:", str(dst), "\n  operation:", str(operation), "\n  amount:", str(amount), "\n  init_level:", str(initiator_level)) # HANI
        return self.call_contract_function(
                self.multi_sig_transaction_contract.approve_transaction,
                (approver, operation, dst, amount, initiator_level),
                f'Transaction approved by {approver}', 
                'Error approving transaction'
            )
    
    def getTime(self):
        return self.call_contract_function(
                self.multi_sig_transaction_contract.get_time,
                (),
                f'Successfully handled getTime.',
                'Error retrieving time'
        )

    def denyTransaction(self, denier):
        # print("DEBUG: in denyTransaction<BlockchainManager>")
        # print("DEBUG: denier: ", denier)
        return self.call_contract_function(
                self.multi_sig_transaction_contract.deny_transaction,
                (denier,),
                f'Transaction denied by {denier}',
                'Error denying transaction'
            )

    # Helper methods
    def setup_contract_instance(self, contract_name, contract_class, create_contracts, account_manager_address):
        if not create_contracts:
            address = getattr(self, f"{contract_name}_address", None)
            if address is not None:
                setattr(self, f"{contract_name}_contract", contract_class(web3=self.web3, address=address, account_manager_address=account_manager_address))
                self.logger.log(f'Loaded {contract_name} smart contract({address}).')
            else:
                print(f"DEBUG, Error: {contract_name} address not found.")
        else:
            setattr(self, f"{contract_name}_contract", contract_class(web3=self.web3, address=None, account_manager_address=account_manager_address))
            contract = getattr(self, f"{contract_name}_contract", None)
            if contract is not None:
                self.logger.log(f'Loaded {contract_name} smart contract({contract.address}).')
            else:
                print(f"DEBUG, Error: {contract_name}_contract not found.")
    
    def load_json(self, filepath):
        try:
            with open(filepath) as file:
                return json.load(file)
        except FileNotFoundError:
            return None

    def save_json(self, filepath, data, success_message):
        try:
            with open(filepath, 'w') as file:
                pprint.pprint(data)
                json.dump(data, file)
                file.flush()
                os.fsync(file.fileno())
            # print("DEBUG: after dumping contract addresses")
            self.logger.log(success_message)
        except IOError as e:
            self.logger.log(f'Error saving file: {str(e)}')
    
    def execute_transaction(self, contract_function, args, success_log):
        try:
            # print("DEBUG: in execute_transaction")
            # print("DEBUG: contract_function: ", contract_function)
            # print("DEBUG: args: ", args)
            self.web3.geth.miner.start()
            tx_hash = contract_function(*args)
            # print("DEBUG: tx_hash: ", tx_hash)
            receipt = self.web3.eth.wait_for_transaction_receipt(tx_hash)
            self.web3.geth.miner.stop()
            self.logger.log(success_log)
            return ('Success', STATUS_OK) if receipt["status"] == 1 else ('Server Error!', STATUS_SERVERERROR)
        except (ContractLogicError, Web3ValidationError) as e:
            print('Caught an error:', e)
            self.logger.log(f'Error executing transaction: {str(e)}.')
            return str(e), STATUS_BADREQUEST

    def call_contract_function(self, contract_function, args, success_log, error_message):
        print("DEBUG: in call_contract_function")
        try:
            response = contract_function(*args)
            self.logger.log(success_log)
            return response, STATUS_OK
        except (ContractLogicError, Web3ValidationError):
            self.logger.log(f'Error while handling contract function - {error_message}.')
            return error_message, STATUS_BADREQUEST
    