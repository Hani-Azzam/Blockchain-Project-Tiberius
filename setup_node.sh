#!/bin/bash

# Default values
DEFAULT_PASSWORD="saleh" # DEFAULT_PASSWORD as used in your code, should also appear in constants.py
DEFAULT_GETH_PATH="/home/saleh_hani/Block-Chain-Project/geth-linux-amd64-1.13.11-8f7eb9cc/blockchain/geth" # absolute path to the geth executable you want to use
DEFAULT_BLOCKCHAIN_DIR="/home/saleh_hani/Block-Chain-Project/geth-linux-amd64-1.13.11-8f7eb9cc/blockchain" # absolute path of where you nodes will be stored!
DEFAULT_BACKEND_DIR="/home/saleh_hani/Block-Chain-Project/backend" # absolute path of where Backend.py is located!

PASSWORD="${PASSWORD:-$DEFAULT_PASSWORD}"
GETH_PATH="${GETH_PATH:-$DEFAULT_GETH_PATH}"
BLOCKCHAIN_DIR="${BLOCKCHAIN_DIR:-$DEFAULT_BLOCKCHAIN_DIR}"
BACKEND_DIR="${BACKEND_DIR:-$DEFAULT_BACKEND_DIR}"
RESET_NODE=false

# Parse command-line arguments
while [[ $# -gt 0 ]]; do
    key="$1"

    case $key in
        --password)
            PASSWORD="$2"
            shift # past argument
            shift # past value
            ;;
        --geth-path)
            GETH_PATH="$2"
            shift
            shift
            ;;
        --blockchain-dir)
            BLOCKCHAIN_DIR="$2"
            shift
            shift
            ;;
        --backend-dir)
            BACKEND_DIR="$2"
            shift
            shift
            ;;
        --reset)
            RESET_NODE=true
            shift
            ;;
        *)
            NODE_NAME="$1"
            shift
            ;;
    esac
done

# echo "PASSWORD: $PASSWORD"
# echo "GETH_PATH: $GETH_PATH"
# echo "BLOCKCHAIN_DIR: $BLOCKCHAIN_DIR"
# echo "BACKEND_DIR: $BACKEND_DIR"
# echo "NODE_NAME: $NODE_NAME"

# Check if node name is provided
if [ -z "$NODE_NAME" ]; then
  echo "Usage: $0 <node_name> [--password <password>] [--geth-path <path>] [--blockchain-dir <path>] [--backend-dir <path>]"
  exit 1
fi

# # Create blockchain directory
DATADIR="$BLOCKCHAIN_DIR/$NODE_NAME"

# Reset node if requested
if [ "$RESET_NODE" = true ]; then
    echo "Resetting node: $NODE_NAME"
    if [ -d "$DATADIR" ]; then
        rm -rf "$DATADIR"
        echo "Node directory $DATADIR removed."
    else
        echo "Node directory $DATADIR does not exist."
    fi
    
    FDATABASE_PATH="$BACKEND_DIR/instance"
    if [ -d "$FDATABASE_PATH" ]; then
        rm -rf "$FDATABASE_PATH"
        echo "fdatabase file removed."
    else
        echo "fdatabase file does not exist."
    fi
    
fi

mkdir -p $DATADIR

# Create the first account and capture its address
ACCOUNT_ADDRESS=$(echo -e "$PASSWORD\n$PASSWORD" | $GETH_PATH --datadir $DATADIR account new | grep -o -E '0x[a-fA-F0-9]{40}' | sed 's/^0x//')
KEYSTORE_PATH="$DATADIR/keystore"
KEYSTORE_FILE=$(ls -t $KEYSTORE_PATH | head -n 1)
KEYSTORE_FILE_PATH="$KEYSTORE_PATH/$KEYSTORE_FILE"


GENESIS_JSON=$(cat <<EOF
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
  "extradata": "0x0000000000000000000000000000000000000000000000000000000000000000${ACCOUNT_ADDRESS}0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000",
  "alloc": {
    "0x$ACCOUNT_ADDRESS": {
      "balance": "10000000000000000000"
    }
  }
}
EOF
)

# Save the genesis.json
GENESIS_FILE_PATH="$DATADIR/genesis.json"
echo "$GENESIS_JSON" > "$GENESIS_FILE_PATH"

# Initialize the node with the updated genesis.json
$GETH_PATH --datadir "$DATADIR" init "$GENESIS_FILE_PATH"

PYTHON_SCRIPT=$(cat <<EOF
from eth_account import Account
import json

# Load keystore file
with open('$KEYSTORE_FILE_PATH') as f:
    keystore_json = json.load(f)

# Decrypt keystore file
private_key = Account.decrypt(keystore_json, '$PASSWORD').hex()

# Create the JSON content
data = {
    "sender_address": "0x$ACCOUNT_ADDRESS",  # Add '0x' prefix back for JSON
    "private_key": private_key
}

# Write to JSON file
with open('$BACKEND_DIR/default_sender.json', 'w') as json_file:
    json.dump(data, json_file, indent=4)

print("Sender address and private key have been saved to $BACKEND_DIR/default_sender.json")
EOF
)

python3 -c "$PYTHON_SCRIPT"
