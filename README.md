# Blockchain Project

This project sets up a private Ethereum blockchain network with a complete ecosystem including a backend server and a frontend interface. The main focus of the project is to enable the creation and management of deterministic hierarchical accounts, allowing for efficient loading, transferring, and pulling of funds between accounts.
## Project Featues
- **Hierarchical Deterministic Accounts**: Create and manage a hierarchy of accounts where each account can have sub-accounts.
- **Transaction Management**: Handle transfers, balance loading, and multi-signature transactions.
- **Custom Contract Deployment**: Easily add and deploy new smart contracts to extend functionality.


## Prerequisites

1. **Python Version**: While the project can work with other Python versions, Python 3.11 is preferred to avoid potential compatibility issues with libraries.

2. **Virtual Environment** (optional but recommended): Creating a virtual environment is not strictly necessary but can help manage dependencies more effectively. If you choose to use a virtual environment, ensure it’s activated before proceeding.

    - **Create a Virtual Environment**:
    
        ```bash
        python -m venv venv
        ```
    
    - **Activate the Virtual Environment**:
    
        - **On Windows**:
        
            ```bash
            .\venv\Scripts\activate
            ```
        
        - **On macOS/Linux**:
        
            ```bash
            source venv/bin/activate
            ```

3. **Install Dependencies**: After ensuring you have the preferred Python version and optionally setting up a virtual environment, install the required packages using:

    ```bash
    pip install -r requirements.txt
    ```


## Deployement

### The Short way:
#### Running The Project For The First Time:
```bash
# Give the scripts execution privileges in your environment
chmod +x setup_node.sh
chmod +x run_project.sh
chmod +x stop_project.sh
```
```bash
./setup_node.sh nf1 --reset # reset removes existing nodes that have the same name with their database files
./run_project.sh nf1 --create-contracts true
# nf1 can be replaced by <node_name>
./run_project.sh nf1 --create-contracts false

# if you want to kill the tmux session you can run (from the bash terminal): 
./stop_project.sh
```
#### Running The Project Afterwards:
```bash
./run_project.sh nf1 --create-contracts false

# if you want to kill the tmux session you can run (from the bash terminal): 
./stop_project.sh
```

### Adding and Deploying New Contracts
To add and deploy a new smart contract, follow these steps:

1. **Add the Contract File**

    Place your .sol file in the smart_contracts/ directory. For example, create a file named NewContract.sol:
    ```bash
    // smart_contracts/NewContract.sol

    // SPDX-License-Identifier: MIT
    pragma solidity ^0.8.0;

    contract NewContract {
        // Your contract code here
    }
    ```
2. **Create a Python Wrapper**

    Create a new Python file for your contract in the backend/ directory. For example, create NewContract.py:
    ```python
    # backend/NewContract.py

    from constants import DEFAULT_PASSWORD
    from BaseContract import BaseContract
    from web3 import Web3

    class NewContract(BaseContract):
        def __init__(self, web3: Web3, address=None, contract_dir="", contract_name="NewContract", account_manager_address=None):
            super().__init__(web3=web3, contract_name=contract_name)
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

        def some_function(self, args):
            return self.execute_transaction(
                    self.contract.functions.someFunction,
                    args
                )

        def foo(self, args):
            return self.contract.functions.getAccountDetails(args).call()

        def bar(self, args):
            try:
                tx_hash = self.execute_transaction(
                    self.contract.functions.bar,
                    args,
                )
                return tx_hash
            except Exception as e:
                print(f"DEBUG, Caught an error: {e}")
                return None
    ```

3. **Update the Contract Registry**

    Add your new contract to the CONTRACT_CLASSES dictionary. Update the relevant Python file (e.g., contract_constants.py) as follows:
    ```python
    # contract_constants.py

    from CreateAccount import CreateAccount
    from LoadBalance import LoadBalance
    from MultiSigTransaction import MultiSigTransaction
    from Transfer import Transfer
    from PullMoney import PullMoney
    from NewContract import NewContract  # Import your new contract

    CONTRACT_CLASSES = {
        "create_account": CreateAccount,
        "load_balance": LoadBalance,
        "multi_sig_transaction": MultiSigTransaction,
        "transfer": Transfer,
        "pull_money": PullMoney,
        "new_contract": NewContract  # Add your new contract here
    }
    ```
4. **Add Backend / Frontend Support**

    To interact with your new contract from the backend or frontend, you need to add a wrapper function in BlockchainManager.py. For example:
    ```python
    def SomeFunction(self, account):
            return self.call_contract_function(
                self.new_contract_contract.some_function,
                (param1,param2,param3,),
                'Logger Success Message',
                'Logger Error Message'
            )
    ```
    You can then call this function from the backend as follows:
    ```python
    response, status = blockchain_manager.SomeFunction(param1,param2,param3)
    ```
    Ensure that the frontend is updated to display the appropriate response.

5. **Deploy the Contract**

    After making the necessary changes, deploy the project to test if everything is functioning correctly. Follow the initial setup instructions for deployment. It is recommended to compile your smart contract beforehand to ensure there are no compilation errors. More information on compiling contracts can be found in the relevant documentation

---
### The Long way:
#### Step 1: Running the Geth Node

1. **Download Geth:** (If you haven't already) 
    ```bash
    wget https://gethstore.blob.core.windows.net/builds/geth-linux-amd64-1.13.11-8f7eb9cc.tar.gz
    tar -xvf geth-linux-amd64-1.13.11-8f7eb9cc.tar.gz
    cd geth-linux-amd64-1.13.11-8f7eb9cc
    ```    

2. **Create a new directory for the blockchain data:**
    ```bash
    mkdir blockchain # inside geth-linux-amd64-1.13.11-8f7eb9cc
    cd blockchain 
    ```

3. **Initialize the Genesis Block:**
    - Create a `genesis.json` file with your preferred configuration - we used one like specified in the blockchain directory.
        ```bash
        {
        "config": {
            "chainId": 1235,
            "homesteadBlock": 0,
            "eip150Block": 0,
            "eip155Block": 0,
            "eip158Block": 0,
            "byzantiumBlock": 0,
            "constantinopleBlock": 0,
            "petersburgBlock": 0,
            "istanbulBlock": 0,
            "berlinBlock": 0,
            "clique": {
            "period": 5,
            "epoch": 30000
            }
        },
        "difficulty": "0x1",
        "gasLimit": "0x8000000",
        "extradata": "0x0000000000000000000000000000000000000000000000000000000000000000b0df920d17e9f277b970bc43c0ceb352d1427f700000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000",
        "alloc": {
            "0x403CA6211CC3F319ebF6546e4aD8763DDd9618e8": {
            "balance": "10000000000000000000"
            }
        }
        }
        ```
    - Initialize the node:
      ```bash
      ./geth --datadir ./nf1 init genesis.json # where nf1 is the name of the new node (node1)

      # it is worth noting that you have to run the command above if you change anything in the genesis.json file and for that to work you need to remove the node/geth directory
      ```
4. **Create The First Account For The New Node:**
    ```bash
    ./geth --datadir ./nf1 --syncmode "snap" --port 30304 --http --http.addr "localhost" --http.port 8552 --http.api "personal,eth,net,web3,txpool,miner,admin" --http.corsdomain="*" --networkid 1235 --allow-insecure-unlock --rpc.enabledeprecatedpersonal --authrpc.port 8553 console

    #inside the console, run:
    var DEFAULT_PASSWORD = 'saleh';
    personal.newAccount(DEFAULT_PASSWORD) # where "saleh" is the password
    # Note: in the provided code, it relies on a certain preset password, I currently set it to 'saleh', feel free to change this but you should change it in the code as well. when you make your first account password keep this in mind
    
    # save the address of the account which is printed in the terminal!
    ```

    Retrieve the private key
    ```python
    """
    How to Get the JSON Keystore File:
    For example, using Geth: `geth account new`
    2. Locate the keystore file in the `keystore` directory of your Ethereum client.
    - For this example, the file is located under `node/keystore/UTC--<current_date>`
    3. Copy the contents of the keystore file to a convenient location.
    4. Update the `keystore_path` variable below to point to your keystore file.
    5. Update the 'passphrase' variable below to be the password you chose for the user corresponding to the json file
    6. Run this python script (decrypt_key.py) and save the printed output as it is the private key!
    """
    # run this (decrypt_key.py) to get the private_key, it may include errors
    from eth_account import Account
    import json

    def extract_private_key(keystore_path, passphrase):
        with open(keystore_path) as keyfile:
            encrypted_key = keyfile.read()
            private_key = Account.decrypt(encrypted_key, passphrase)
            return private_key.hex()

    keystore_path = 'path/to/your/keystore/file' # for instance: /home/saleh/Block-Chain-Project/geth-linux-amd64-1.13.11-8f7eb9cc/blockchain/nf10/keystore/UTC--2024-07-17T09-21-37.198191073Z--403CA6211CC3F319ebF6546e4aD8763DDd9618e8
    passphrase = 'your-passphrase'

    private_key = extract_private_key(keystore_path, passphrase)
    print(f"Private Key: {private_key}")
    ```
- update 'default_sender.json' with your new sender_address and private_key with the new values you received, it should look like this:
    ```bash
    {
        "sender_address": "0x66d0947008E55dcb94B25Df653dDB7295350ca24",
        "private_key": "0x81f5ab0d50c635301c64fb54f3e883fbf2e81e7e1d20522154cf8d9396a92189"
    }
    ```
- update your genesis.json file with the address of your first account, in our case it's: "834554d766AafD2EaB3eEF1375169019e2847C5e"
- after updating the genesis.json file, remove the files under node/geth/ for instance by running: rm -rf ./nf1/geth
- after that,  rerun: ./geth --datadir ./nf1 init genesis.json

4. **Run the Geth Node:**
    ```bash
    # for this to work, you have to run this from geth-linux-amd64-1.13.11-8f7eb9cc/blockchain

    ./geth --datadir ./nf1 --syncmode "snap" --port 30304 --http --http.addr "localhost" --http.port 8552 --http.api "personal,eth,net,web3,txpool,miner,admin" --http.corsdomain="*" --networkid 1235 --allow-insecure-unlock --rpc.enabledeprecatedpersonal --miner.etherbase 0x5b9AF63Ea8E5730Af6F4CafEa800DeBc6f9Cab76 --authrpc.port 8553 console

    #note: miner.etherbase 0x403CA6211CC3F319ebF6546e4aD8763DDd9618e8 is the address of the first account you created, update it!
    ```

5. **Create Contract Addresses:**

    1. **Modify `Backend.py`:**
        - The first step is to set `create_contracts` to `True`. Modify the code as follows:

        ```python
        if __name__ == '__main__':
            # Run app in debug mode on port 65435
            logger = Logger()
            blockchain_manager = BlockchainManager(logger=logger, create_contracts=True)
            print('Starting App')
            app.run(host='0.0.0.0', debug=True, port=65435)
            ```
    2. **Run The Project:**
        - run the Geth Node, Backend by opening 2 seperate terminals:
        1. Geth Command: 
            ```bash
            # (inside geth-linux-amd64-1.13.11-8f7eb9cc/blockchain)
            ./geth --datadir ./nf1 --syncmode "snap" --port 30304 --http --http.addr "localhost" --http.port 8552 --http.api "personal,eth,net,web3,txpool,miner,admin" --http.corsdomain="*" --networkid 1235 --allow-insecure-unlock --rpc.enabledeprecatedpersonal --miner.etherbase 0x403CA6211CC3F319ebF6546e4aD8763DDd9618e8 --authrpc.port 8553 console
            ```
        2. Backend Command:
            ```python
                # (inside Backend/)
                python3 Backend.py
            ```
        
    3. **Check the Logs:**
    - Open the logs.txt file and scroll to the end. You should find entries similar to the following:
        ```bash
        2024-07-17 08:49:32: Loaded CreateAccount smart contract (0x0a911687305E1Dc2397594356C5163A1386Bfc46).
        2024-07-17 08:49:32: Loaded LoadBalance smart contract (0x54171C0C7fFBe7B62d32B59E8355dD81546C4AD1).
        2024-07-17 08:49:32: Loaded Transfer smart contract (0xB9a98F64B718A861439eA12c75dEA6AdAC79eF75).
        2024-07-17 08:49:32: Loaded PullMoney smart contract (0x45AE221DEEe36C85F1C4c2c62527dfB8B345be24).
        ```
    - After seeing those addresses added wait between 0 - 90 seconds and then press 'ctrl+C' to terminate the program
    - We terminate the program because there is a function which doesn't actually end waiting properly 
    (Need to handle later) and to solve that we can terminate the program
    - After ending, contract_addresses.json should have addresses like the following format: 
        {
            "create_account": "0x7823B9c87F7E4C07f9D3915914a7Aed089988d3a",
            "load_balance": "0xe3a7e5946654d9E5D70B060c257d0AB2e1065872",
            "transfer": "0x415b7bE3DAb729aaA2221957Fd35bF1bf8f1a34c",
            "pull_money": "0xF7eb2f3A946aA4f1b15264d8e66e62425B2BdBF8"
        }
    
    4. **Revert Changes in Backend.py:**
    - Now, change create_contracts back to False in Backend.py:
    ```python
    if __name__ == '__main__':
    # run app in debug mode on port 5000
    logger = Logger()
    blockchain_manager = BlockchainManager(logger=logger, create_contracts=False)
    print('Starting App')
    app.run(host='0.0.0.0', debug=True, port=65435)
    ```

#### Step 2: Running the Backend Server

1. **Create a virtual environment and activate it:**
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```

2. **Install the required Python packages:**
    ```bash
    pip install -r requirements.txt
    # additional requirement for testing: npm install --save-dev hardhat
    # and then initialize it by tunning: npx hardhat
    ```

3. **Run the Backend server:**
    ```bash
    cd backend
    python3 Backend.py
    ```

#### Step 3: Running the Frontend

1. **Run the Frontend:**
    ```bash
    cd frontend
    streamlit run Frontend.py
    ```

## Building Solidity Smart Contracts -- Not Necessary to Run The Project
1. **Download Solidity Compiler:**
    ```bash
    wget https://github.com/ethereum/solidity/releases/download/v0.8.0/solc-static-linux
    chmod +x solc-static-linux
    mv solc-static-linux /path/to/your/python/interpreter/venv/bin/solc # the interpreter you're using for this project
    ```
    
2. **Compile the Smart Contracts:**
    ```bash
    cd /path/to/your/smart contracts
    solc --abi --bin CreateAccount.sol -o build
    solc --abi --bin Load.sol -o build
    solc --abi --bin Pull.sol -o build
    solc --abi --bin Transfer.sol -o build
    # By the end of this you should have the compiled files under smart_contracts/build
    ```

3. **Is This Necessary?:**
    - I believe this step isn't necessary as the byte code shouldn't change between machines if the same compiler is used but feel free to do this!

## Additional Commands

### Checking the Balance of an Account

```bash
web3.eth.getBalance("account_address") # in the console
```

### Stopping the Services

- To stop the Geth node type: "exit" in the console or press `Ctrl+D`
- To stop the backend server, and frontend interface, you can use `Ctrl+C` in each terminal where they are running.

### Troubleshooting

1. **Connection Refused:**
    - Ensure that your Geth node is running and the correct HTTP port is open before running the backend.
    - Check the configuration and network settings.

2. **Module Not Found:**
    - Make sure all required Python packages are installed in your virtual environment (use the correct interpreter).


---