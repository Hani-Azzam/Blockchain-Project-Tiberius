#!/bin/bash

# Default directories
DEFAULT_GETH_PATH="/home/saleh_hani/Block-Chain-Project/geth-linux-amd64-1.13.11-8f7eb9cc/blockchain/geth"
DEFAULT_BLOCKCHAIN_DIR="/home/saleh_hani/Block-Chain-Project/geth-linux-amd64-1.13.11-8f7eb9cc/blockchain"
DEFAULT_BACKEND_DIR="/home/saleh_hani/Block-Chain-Project/backend"
DEFAULT_FRONTEND_DIR="/home/saleh_hani/Block-Chain-Project/frontend"

GETH_PATH="${GETH_PATH:-$DEFAULT_GETH_PATH}"
BLOCKCHAIN_DIR="${BLOCKCHAIN_DIR:-$DEFAULT_BLOCKCHAIN_DIR}"
BACKEND_DIR="${BACKEND_DIR:-$DEFAULT_BACKEND_DIR}"
FRONTEND_DIR="${FRONTEND_DIR:-$DEFAULT_FRONTEND_DIR}"
CREATE_CONTRACTS=false

# Parse command-line arguments
while [[ $# -gt 0 ]]; do
    key="$1"

    case $key in
        --create-contracts)
            CREATE_CONTRACTS="$2"
            if [[ "$CREATE_CONTRACTS" != "true" && "$CREATE_CONTRACTS" != "false" ]]; then
                echo "Invalid value for --create-contracts. Use 'true' or 'false'."
                exit 1
            fi
            shift # past argument
            shift # past value
            ;;
        --geth-path)
            GETH_PATH="$2"
            shift # past argument
            shift # past value
            ;;
        --blockchain-dir)
            BLOCKCHAIN_DIR="$2"
            shift # past argument
            shift # past value
            ;;
        --backend-dir)
            BACKEND_DIR="$2"
            shift # past argument
            shift # past value
            ;;
        --frontend-dir)
            FRONTEND_DIR="$2"
            shift # past argument
            shift # past value
            ;;
        *)
            NODE_NAME="$1"
            shift # past argument
            ;;
    esac
done

# Check if node name is provided
if [ -z "$NODE_NAME" ]; then
  echo "Usage: $0 <node_name> [--create-contracts <true/false>] [--geth-path <path>] [--blockchain-dir <path>] [--backend-dir <path>] [--frontend-dir <path>]"
  exit 1
fi

# Directory for node data
DATADIR="$BLOCKCHAIN_DIR/$NODE_NAME"

ETHERBASE=$(python3 -c "import json; print(json.load(open('$BACKEND_DIR/default_sender.json'))['sender_address'])")

# Directory for node data
DATADIR="$BLOCKCHAIN_DIR/$NODE_NAME"

ETHERBASE=$(python3 -c "import json; print(json.load(open('$BACKEND_DIR/default_sender.json'))['sender_address'])")
echo CREATE CONTRACTS: $CREATE_CONTRACTS

kill_session_if_exists() {
    session_name=$1
    if tmux has-session -t $session_name 2>/dev/null; then
        tmux kill-session -t $session_name
    fi
}

# Kill existing sessions
kill_session_if_exists "main_view"

# Create a new tmux session for the main view
tmux new-session -d -s main_view

# Split the window into panes
tmux split-window -v -p 66 -t main_view
tmux split-window -h -p 50 -t main_view

# Run each command in its designated pane
tmux select-pane -t main_view.0
tmux send-keys -t main_view "$GETH_PATH --datadir $DATADIR --syncmode 'snap' --port 30304 --http --http.addr 'localhost' --http.port 8552 \
--http.api 'personal,eth,net,web3,txpool,miner,admin' --http.corsdomain='*' --networkid 1235 \
--allow-insecure-unlock --rpc.enabledeprecatedpersonal --miner.etherbase $ETHERBASE --authrpc.port 8553 console" Enter

sleep 1
tmux select-pane -t main_view.1
tmux send-keys -t main_view "cd $BACKEND_DIR && python3 Backend.py $CREATE_CONTRACTS" Enter

sleep 1
tmux select-pane -t main_view.2
tmux send-keys -t main_view "cd $FRONTEND_DIR && streamlit run Frontend.py" Enter

# Attach to the main_view session
tmux attach-session -t main_view


# Run each command in a new tmux window
# run_node() {
#     tmux new-session -d -s geth_node "$GETH_PATH --datadir $DATADIR --syncmode 'snap' --port 30304 --http --http.addr 'localhost' --http.port 8552 \
#     --http.api 'personal,eth,net,web3,txpool,miner,admin' --http.corsdomain='*' --networkid 1235 \
#     --allow-insecure-unlock --rpc.enabledeprecatedpersonal --miner.etherbase $ETHERBASE --authrpc.port 8553 console"
#     sleep 1
# }

# run_backend() {
#     tmux new-session -d -s backend "cd $BACKEND_DIR && python3 Backend.py $CREATE_CONTRACTS"
#     sleep 1
# }

# run_frontend() {
#     tmux new-session -d -s frontend "cd $FRONTEND_DIR && streamlit run Frontend.py"
# }