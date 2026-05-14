from solcx import compile_standard, install_solc
import os

DEFAULT_PASSWORD = 'saleh'

MNEMONIC_STRENGTH = 256

LOGS_FILE_PATH = "/home/saleh_hani/Block-Chain-Project/backend/logs.log"

def compile_contract(contract_name, contract_dir = f"/home/saleh_hani/Block-Chain-Project/smart contracts"):
    install_solc('0.8.0')  
    contract_file_path = os.path.join(contract_dir, f"{contract_name}.sol")
    with open(contract_file_path, 'r') as file:
        contract_source_code = file.read()
    
    compiled_sol = compile_standard(
        {
            "language": "Solidity",
            "sources": {contract_file_path: {"content": contract_source_code}},
            "settings": {
                "optimizer": {
                    "enabled": True,
                    "runs": 200  # Adjust the number of runs for optimization
                },
                "outputSelection": {
                    "*": {
                        "*": ["abi", "metadata", "evm.bytecode", "evm.sourceMap"]
                    }
                }
            },
        },
        allow_paths=contract_dir,
        solc_version="0.8.0",
    )

    contract_name = list(compiled_sol['contracts'][contract_file_path].keys())[0]
    contract_data = compiled_sol['contracts'][contract_file_path][contract_name]
    
    abi = contract_data['abi']
    bytecode = contract_data['evm']['bytecode']['object']

    return {'abi': abi, 'bytecode': bytecode}

if __name__ == "__main__":
	for contract_name in ["CreateAccount", "Load", "MultiSigTransaction"]:	
		contract_dir = f"/home/saleh_hani/Block-Chain-Project/smart contracts" 
		abi, bytecode = compile_contract(contract_name, contract_dir)
		print(str(abi), str(bytecode))
