import streamlit as st
import requests
from time import sleep

# Initialize session state
if 'refresh_balance' not in st.session_state:
    st.session_state['refresh_balance'] = True
if 'page' not in st.session_state:
    st.session_state['page'] = 'login'
if 'request_approval_clicked' not in st.session_state:
    st.session_state['request_approval_clicked'] = False
if 'transfer_clicked' not in st.session_state:
    st.session_state['transfer_clicked'] = False
if 'selected_action' not in st.session_state:
    st.session_state['selected_action'] = 'Dashboard'
if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False

# Function to authenticate user
def authenticate(username, password):
    query_result = requests.post(
        url='http://localhost:65435/login',
        json={'username': username, 'password': password}
    )
    if query_result.status_code == 200:
        st.session_state['address'] = query_result.json()['response']
        st.session_state['is_logged_in'] = True
        return True
    st.error("Failed to log in.")
    return False

# Function to handle login page
def login_page():
    st.title("Login Page")
    username = st.text_input("Username", key="login_username")
    password = st.text_input("Password", type="password", key="login_password")
    
    if st.button("Login"):
        if authenticate(username, password):
            st.session_state['logged_in'] = True
            st.session_state['username'] = username
            st.session_state['refresh_balance'] = True  # Force refresh on login
            st.rerun()  # Immediately rerun the script to move to the dashboard

    st.text("Don't have an account?")
    if st.button("Sign up"):
        st.session_state['page'] = 'signup'
        st.rerun()

# Function to handle signup page
def signup_page():
    st.title("Signup Page")
    account_type = st.selectbox("Account Type", ["Master Account", "Child Account"], key="signup_account_type")
    new_username = st.text_input("Username", key="signup_username")
    new_password = st.text_input("Password", type="password", key="signup_password")
    new_password_verify = st.text_input("Re-enter Password", type="password", key="signup_password_verify")
    
    if account_type == "Child Account":
        master_accounts = get_master_accounts()
        parent_username = st.selectbox("Select Parent Account", master_accounts, key="signup_parent_username")
        set_limit = st.checkbox("Set Limit")
        sub_account_limit = st.number_input("Enter Limit", min_value=0, step=1, key="signup_sub_account_limit") if set_limit else None

    if st.button("Sign up"):
        if new_password != new_password_verify:
            st.error("Passwords do not match.")
            return

        payload = {
            'username': new_username,
            'password': new_password,
            'parent': parent_username if account_type == "Child Account" else None,
            'limit': sub_account_limit if account_type == "Child Account" else None
        }
        url = 'http://localhost:65435/create_sub_account' if account_type == "Child Account" else 'http://localhost:65435/signup'
        
        query_result = requests.post(url, json=payload)
        if query_result.status_code == 200:
            st.success("Account created successfully!")
            sleep(1)
            st.session_state['page'] = 'login'
            st.session_state.pop('signup_username', None)  # Clear username
            st.session_state.pop('signup_password', None)  # Clear password
            st.session_state.pop('signup_password_verify', None)  # Clear password verification
            st.rerun()
        else:
            st.error(f"Failed to create account. {query_result.json().get('response')}")

    if st.button("Go Back"):
        st.session_state['page'] = 'login'
        st.rerun()

# Function to fetch master accounts
def get_master_accounts():
    try:
        response = requests.get(url='http://localhost:65435/getallaccounts')
        if response.status_code == 200:
            return response.json().get('users', [])
    except requests.exceptions.RequestException as e:
        st.error(f"Failed to load master accounts: {e}")
    return []

# Function to load balance
def load_balance_section():
    st.subheader("Load Balance")
    amount_to_load = st.number_input("Enter amount to load:", min_value=0, step=1, key="load_balance_amount")

    if st.button("Load", key="load_balance_button"):
        query_result = requests.post(
            url='http://localhost:65435/loadbalance',
            json={'address': st.session_state['address'], 'amount': amount_to_load}
        )
        if query_result.status_code == 200:
            st.success("Balance loaded successfully!")
            sleep(1)  # to be able to read the success message
            st.session_state['refresh_balance'] = True
            st.rerun()
        else:
            st.error("Failed to load balance.")
            sleep(1)  # to be able to read the Failure message

# Function to handle money transfer
def transfer_section():
    st.subheader("Transfer Money")
    to_username = st.text_input("Recipient's username", key="transfer_to_username")
    amount_to_transfer = st.number_input("Amount to transfer", min_value=0, step=1, key="transfer_amount")

    if st.button("Transfer", key="transfer_button"):
        st.session_state['transfer_clicked'] = True

    if st.session_state.get('transfer_clicked', False):
        if amount_to_transfer > st.session_state['limit']:
            request_approval_or_cancel("transfer", to_username, amount_to_transfer)
        else:
            perform_transaction("transfer", to_username, amount_to_transfer)

# Function to handle money pull
def pull_section():
    st.subheader("Pull Money")
    amount_to_pull = st.number_input("Amount to pull", min_value=0, step=1, key="pull_amount")

    if st.button("Pull", key="pull_button"):
        if amount_to_pull > st.session_state['limit']:
            request_approval_or_cancel("pull", st.session_state['username'], amount_to_pull)
        else:
            perform_transaction("pull", st.session_state['username'], amount_to_pull)

# Function to request approval or cancel transaction
def request_approval_or_cancel(operation, to_username, amount):
    
    st.warning(f"The amount {amount} exceeds your limit.")

    # Display the buttons and wait for user action
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Request Approval"):
            st.session_state['request_approval_clicked'] = True
            st.rerun()  # Refresh to handle the button click

    with col2:
        if st.button("Cancel"):
            st.session_state['request_approval_clicked'] = False
            st.session_state['transfer_clicked'] = False
            st.rerun()  # Refresh to handle the button click

    # Now handle the state where the user has clicked "Request Approval"
    if st.session_state.get('request_approval_clicked', False):
        # print("DEBUG: Requesting approval...")
        try:
            query_result = requests.post(
                url='http://localhost:65435/request_transaction',
                json={
                    'from_username': st.session_state['username'],
                    'to_username': to_username,
                    'amount': amount,
                    'operation': operation
                }
            )
            if query_result.status_code == 200:
                st.success("Approval request sent successfully!")
                sleep(1)  # to allow the user to read the success message
            else:
                st.error("Failed to request approval.")
                sleep(1)  # to allow the user to read the error message
        except requests.exceptions.RequestException as e:
            st.error(f"Request failed: {e}")
        finally:
            st.session_state['request_approval_clicked'] = False
            st.session_state['transfer_clicked'] = False
            st.rerun()

# Function to perform a transaction
def perform_transaction(operation, to_username, amount):
    try:
        if operation == "transfer":
            url = 'http://localhost:65435/transfer' 
        elif operation == "pull":
            url = 'http://localhost:65435/pullmoney'
        query_result = requests.post(
            url=url,
            json={'from_username': st.session_state['username'], 'amount': amount, 'to_username': to_username}
        )
        if query_result.status_code == 200:
            st.success(f"{operation.capitalize()} successful!")
            sleep(1) # to be able to read the success message
            st.session_state['refresh_balance'] = True
            st.rerun()
        else:
            st.error(f"Failed to {operation} balance.")
            sleep(1) # to be able to read the Failure message
    except requests.exceptions.RequestException as e:
        st.error(f"Request failed: {e}")
    finally:
        st.session_state['transfer_clicked'] = False

# Function to display transaction history for initiated transactions
def initiated_transaction_history_section():
    st.subheader("Initiated Requests")
    status_filter = st.selectbox("Filter by Status", ["Pending", "Approved", "Denied"], key="initiated_status_filter_section")
    display_transactions("Initiated by You", status_filter)

# Function to display transaction history for handled transactions
def handled_transaction_history_section():
    st.subheader("Assigned Requests")
    status_filter = st.selectbox("Filter by Status", ["Pending", "Approved", "Denied"], key="assigned_status_filter_section")
    display_transactions("Assigned to You", status_filter)

# General function to display and manage transactions
def display_transactions(view_type, status_filter):
    try:
        response = requests.get(url='http://localhost:65435/gettransactions',
                                json={'master_account': st.session_state['username']})
        if response.status_code == 200:
            # print("DEBUG: response.json()", response.json())
            transactions = response.json().get('response', {})
            # print("DEBUG: Transactions fetched successfully.", transactions)
            if view_type == "Initiated by You":
                if status_filter == "Pending":
                    transactions_group = transactions.get('self_initiated_pending_transactions', [])
                elif status_filter == "Approved":
                    transactions_group = transactions.get('self_initiated_approved_transactions', [])
                elif status_filter == "Denied":
                    transactions_group = transactions.get('self_initiated_denied_transactions', [])
            elif view_type == "Assigned to You":
                if status_filter == "Pending":
                    transactions_group = transactions.get('handler_assigned_pending_transactions', [])
                elif status_filter == "Approved":
                    transactions_group = transactions.get('handler_assigned_approved_transactions', [])
                elif status_filter == "Denied":
                    transactions_group = transactions.get('handler_assigned_denied_transactions', [])

            display_transaction_group(transactions_group, status_filter, is_handler=(view_type == "Assigned to You"))
        else:
            st.error("Failed to fetch transactions.")
    except requests.exceptions.RequestException as e:
        st.error(f"Request failed: {e}")

# Function to display a group of transactions with an option to approve or deny
def display_transaction_group(transactions, status, is_handler=False):
    # print("DEBUG: transactions", transactions)
    # print("DEBUG: status", status)
    # print("DEBUG: is_handler", is_handler)
    if len(transactions) == 0:
        st.write("No transactions found.")
        return
    
    for idx, txn in enumerate(transactions):
        with st.expander(f"Transaction {idx + 1}"):
            # print("DEBUG: txn_info", txn)
            st.write(f"From: {txn['from_user']}")
            st.write(f"To: {txn['to_user']}")
            st.write(f"Amount: {txn['amount']}")
            st.write(f"Transaction Type: {txn['txn_type']}")
            st.write(f"Timestamp: {txn['last_timestamp']}")
            
            if is_handler and status == "Pending":
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("Approve", key=f"approve_{idx}"):
                        approve_or_request_higher_approval(txn)
                with col2:
                    if st.button("Deny", key=f"deny_{idx}"):
                        deny_transaction(st.session_state['username'], txn)

# Function to approve a transaction or request higher-level approval
def approve_or_request_higher_approval(txn):
    try:
        # print("DEBUG: txn", txn)
        if txn['amount'] > st.session_state['limit']:
            st.warning(f"The amount {txn['amount']} exceeds your limit.")
            col1, col2 = st.columns(2)
            with col1:
                if st.button("Request Higher-Level Approval"):
                    request_higher_approval(txn)

            with col2:
                if st.button("Cancel"):
                    st.session_state['request_approval_clicked'] = False
                    st.session_state['transfer_clicked'] = False
                    st.rerun()  # Refresh to handle the button click
        else:
            approve_transaction(txn['handler_user'], txn['txn_type'], txn['to_user'], txn['amount'], txn['initiator_level'], txn)
    except requests.exceptions.RequestException as e:
        st.error(f"Request failed: {e}")

# Function to approve a transaction
def approve_transaction(approver, operation, dst, amount, initiator_level, txn):
    try:
        query_result = requests.post(
                url='http://localhost:65435/getaccountdetails',
                json={'address': st.session_state['address']}
        )
        if query_result.status_code == 200:
            data = query_result.json()['response']
            # print("DEBUG: data BEFORE APPROVAL", data)
        query_result = requests.post(
            url='http://localhost:65435/approve_transaction',
            json={'approver': approver, 'operation': operation, 'dst': dst, 'amount': amount, 'initiator_level': initiator_level, 'txn': txn}
        )
        if query_result.status_code == 200:
            st.success("Transaction approved successfully!")
            sleep(1)  # to be able to read the success message
            st.session_state['refresh_balance'] = True
            # st.rerun()
            query_result = requests.post(
                url='http://localhost:65435/getaccountdetails',
                json={'address': st.session_state['address']}
            )
            if query_result.status_code == 200:
                data = query_result.json()['response']
                # print("DEBUG: data AFTER APPROVAL", data)
            st.rerun()
        else:
            st.error(f"Failed to approve transaction: {query_result.json().get('response')}")
            sleep(1)  # to be able to read the error message
            st.rerun()
    except requests.exceptions.RequestException as e:
        st.error(f"Request failed: {e}")

# Function to deny a transaction
def deny_transaction(denier, txn):
    try:
        query_result = requests.post(
            url='http://localhost:65435/deny_transaction',
            json={'denier': denier, 'txn': txn}
        )
        if query_result.status_code == 200:
            st.success("Transaction Denied!")
            sleep(1)  # to be able to read the success message
            st.session_state['refresh_balance'] = True
            st.rerun()
        else:
            st.error(f"Failed to deny transaction: {query_result.json().get('response')}")
            sleep(1)  # to be able to read the error message
            st.rerun()
    except requests.exceptions.RequestException as e:
        st.error(f"Request failed: {e}")

# Function to request higher-level approval
def request_higher_approval(txn):
    try:
        query_result = requests.post(
            url='http://localhost:65435/request_higher_approval',
            json={'txn': txn}
        )
        print("DEBUG: query_result", query_result)
        if query_result.status_code == 200:
            st.success("The Transaction has Been Passed to Your Parent For Approval!")
            st.session_state['request_approval_clicked'] = True
            sleep(1)  # to be able to read the success message
            st.rerun()
        else:
            st.error(f"Failed to request higher-level approval: {query_result.json().get('response')}")
            sleep(1)  # to be able to read the error message
            st.rerun()
    except requests.exceptions.RequestException as e:
        st.error(f"Request failed: {e}")

# Function to handle the main dashboard
def account_dashboard():
    st.title("Account Dashboard")
    st.write(f"Welcome, **{st.session_state['username']}**!")

    # Display account details
    if st.session_state['refresh_balance']:
        query_result = requests.post(
            url='http://localhost:65435/getaccountdetails',
            json={'address': st.session_state['address']}
        )
        if query_result.status_code == 200:
            data = query_result.json()['response']
            isUnlimited = data[5]
            st.session_state['balance'] = data[1]
            st.session_state['limit'] = data[2] if not isUnlimited else float('inf')
        st.session_state['refresh_balance'] = False

    st.markdown(f"<div style='text-align:center;'><h2>Balance: {st.session_state['balance']}</h2></div>", unsafe_allow_html=True)
    st.markdown(f"<div style='text-align:center;'><h2>Limit: {st.session_state['limit']}</h2></div>", unsafe_allow_html=True)

    # Custom CSS for sidebar buttons
    st.markdown("""
    <style>
    .sidebar-button {
        display: block;
        width: 100%;
        padding: 10px;
        margin: 5px 0;
        border-radius: 10px;
        color: white;
        text-align: center;
        font-weight: bold;
        border: none;
        cursor: pointer;
        background-color: #007bff; /* Default background color */
    }
    .sidebar-button.selected {
        background-color: #4CAF50; /* Highlighted background color */
    }
    </style>
    """, unsafe_allow_html=True)

    # Define actions and handle button clicks
    actions = ["Dashboard", "Load Balance", "Transfer Money", "Pull Money", "Initiated Requests", "Assigned Requests"]
    
    if 'selected_action' not in st.session_state:
        st.session_state['selected_action'] = "Dashboard"

    st.sidebar.title("Actions")

    for action in actions:
        # Check if the action is selected
        is_selected = st.session_state['selected_action'] == action
        button_class = 'sidebar-button selected' if is_selected else 'sidebar-button'

        # Render button with custom CSS class
        if st.sidebar.button(action, key=action):
            st.session_state['selected_action'] = action
            st.rerun()

    # Execute the selected action
    if st.session_state['selected_action'] == "Dashboard":
        st.subheader("Dashboard Overview")
        st.write("Choose an action from the sidebar.")
    elif st.session_state['selected_action'] == "Load Balance":
        load_balance_section()
    elif st.session_state['selected_action'] == "Transfer Money":
        transfer_section()
    elif st.session_state['selected_action'] == "Pull Money":
        pull_section()
    elif st.session_state['selected_action'] == "Initiated Requests":
        initiated_transaction_history_section()
    elif st.session_state['selected_action'] == "Assigned Requests":
        handled_transaction_history_section()
    # maybe add a page which displays the hierarchy of sub users in this account's tree and its parent account

    # Bottom buttons for refresh and exit
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Refresh"):
            st.session_state['refresh_balance'] = True
            st.rerun()
    with col2:
        if st.button("Exit"):
            st.session_state['logged_in'] = False
            st.session_state.username = ''
            st.rerun()

# Main app logic to control the flow
if 'logged_in' not in st.session_state or not st.session_state['logged_in']:
    if st.session_state['page'] == 'signup':
        signup_page()
    else:
        login_page()
else:
    account_dashboard()