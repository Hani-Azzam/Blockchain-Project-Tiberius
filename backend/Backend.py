from flask import Flask, request, jsonify, send_file
from flask_restful import Api, Resource
from flask_swagger_ui import get_swaggerui_blueprint
from StatusCodes import *
from Logger import Logger
import re
from BlockchainManager import BlockchainManager
import os
import sys
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime


# create the Flask app
app = Flask(__name__)
api = Api(app)
blockchain_manager = None

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///transactions.db'  # For SQLite, or use PostgreSQL, MySQL, etc.
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    from_address = db.Column(db.String(42), nullable=False)  # Ethereum address length is 42 characters including '0x'
    from_user = db.Column(db.String(100), nullable=False)
    to_address = db.Column(db.String(42), nullable=False)
    to_user = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.BigInteger, nullable=False)
    is_approved = db.Column(db.Boolean, nullable=False, default=False)  # Tracks approval status
    status = db.Column(db.String(20), nullable=False, default="pending")  # Tracks detailed status: 'pending', 'approved', 'denied'
    initiator_level = db.Column(db.BigInteger, nullable=False)
    company = db.Column(db.String(42), nullable=False)
    txn_type = db.Column(db.String(50), nullable=False)
    handler_address = db.Column(db.String(42), nullable=True)
    handler_user = db.Column(db.String(100), nullable=True)
    last_timestamp = db.Column(db.BigInteger, nullable=False)

    def __repr__(self):
        return f'<Transaction {self.id}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'from_address': self.from_address,
            'from_user': self.from_user,
            'to_address': self.to_address,
            'to_user': self.to_user,
            'amount': self.amount,
            'is_approved': self.is_approved,
            'status': self.status,  # Added status field
            'initiator_level': self.initiator_level,
            'company': self.company,
            'txn_type': self.txn_type,
            'handler_address': self.handler_address,
            'handler_user': self.handler_user,
            'last_timestamp': self.last_timestamp
        }

    def from_dict(data):
        return [
            data['from_address'],
            data['from_user'],
            data['to_address'],
            data['to_user'],
            data['amount'],
            data['is_approved'],
            data['initiator_level'],
            data['company'],
            data['txn_type'],
            data['handler_address'],
            data['handler_user'],
            data['last_timestamp']
        ]

# Swagger documentation
SWAGGER_URL = '/api/docs'
API_URL = '/swagger.json'
swagger_ui_blueprint = get_swaggerui_blueprint(
    SWAGGER_URL,
    API_URL,
    config={
        'app_name': "Your API Title"
    }
)
app.register_blueprint(swagger_ui_blueprint, url_prefix=SWAGGER_URL)

# Example API resource
class HelloWorld(Resource):
    def get(self):
        return {'hello': 'world'}

api.add_resource(HelloWorld, '/api/hello')

def jsonResponse(stringData):
    response = jsonify(stringData)
    response.headers.add('Access-Control-Allow-Origin', '*')
    return response

@app.route('/swagger.json', methods=['GET'])
def get_swagger():
    return send_file('swagger.json')

@app.route('/getallaccounts', methods=['GET'])
def getaccounts():
    # accounts, status = blockchain_manager.getAllMasterAccounts()
    accounts, status = blockchain_manager.getAllDerivableAccountUsernames()
    if status == STATUS_OK:
        return jsonResponse({'users': accounts})
    else:
        return jsonResponse({'error': accounts}), status

@app.route('/signup', methods=['POST'])
def signup():
    credentials = request.get_json()
    if (not ('username' in credentials and 'password' in credentials)):
        return jsonResponse({'request': 'sign-up', 'result': False, 'response': 'Invalid username/password'}), STATUS_BADREQUEST
    username = credentials['username']
    password = credentials['password']
    # print("DEBUG: Creating account!")
    response, status = blockchain_manager.createMasterAccount(username, password)
    # print("DEBUG: Account created!")
    return jsonResponse({'request': 'sign-up', 'result': status == STATUS_OK, 'response': response}), status

@app.route('/login', methods=['POST'])
def login():
    # print("DEBUG: Logging in!")
    credentials = request.get_json()
    # print("DEBUG: Got credentials: ", credentials)
    if (not ('username' in credentials and 'password' in credentials)):
        # print("DEBUG: Invalid credentials!")
        return jsonResponse({'request': 'sign-up', 'result': False, 'response': 'Invalid username/password'}), STATUS_BADREQUEST
    username = credentials['username']
    password = credentials['password']
    # print("DEBUG: Logging in with username: " + username + " and password: " + password)
    response, status = blockchain_manager.login(username, password)
    return jsonResponse({'request': 'login', 'result': status == STATUS_OK, 'response': response}), status

@app.route('/getaccountdetails', methods=['POST'])
def getbalance():
    data = request.get_json()
    if (not ('address' in data)):
        return jsonResponse({'request': 'getaccountdetails', 'result': False, 'response': 'Invalid address'}), STATUS_BADREQUEST
    address = data['address']
    response, status = blockchain_manager.getAccountDetails(address)
    return jsonResponse({'request': 'getaccountdetails', 'result': status == STATUS_OK, 'response': response}), status

@app.route('/transfer', methods=['POST'])
def transfer():
    data = request.get_json()
    if (not ('from_username' in data and 'to_username' in data and 'amount' in data)):
        return jsonResponse({'request': 'transfer', 'result': False, 'response': 'Missing paramaters'}), STATUS_BADREQUEST

    from_username = data['from_username']
    to_username = data['to_username']
    amount = data['amount']
    
    src_company, status = blockchain_manager.getAccountCompany(blockchain_manager.getAccountAddress(from_username)[0])
    dst_company, status = blockchain_manager.getAccountCompany(blockchain_manager.getAccountAddress(to_username)[0])
    if src_company == dst_company:
        return jsonResponse({'request': 'transfer', 'result': False, 'response': "Companies must be different for transfers"}), STATUS_BADREQUEST
    
    response, status = blockchain_manager.transferBalance(from_username, to_username, int(amount))
    return jsonResponse({'request': 'transfer', 'result': status == STATUS_OK, 'response': response}), status

@app.route('/loadbalance', methods=['POST'])
def loadbalance():
    data = request.get_json()
    if (not ('address' in data and 'amount' in data)):
        return jsonResponse({'request': 'loadbalance', 'result': False, 'response': 'Missing parameters'}), STATUS_BADREQUEST
    address = data['address']
    amount = data['amount']

    response, status = blockchain_manager.loadBalance(address, int(amount))
    return jsonResponse({'request': 'loadbalance', 'result': status == STATUS_OK, 'response': response}), status

@app.route('/pullmoney', methods=['POST'])
def pullmoney():
    data = request.get_json()
    if (not ('from_username' in data and 'amount' in data)):
        return jsonResponse({'request': 'pullmoney', 'result': False, 'response': 'Missing parameters'}), STATUS_BADREQUEST
    
    from_user = data['from_username']
    amount = data['amount']

    response, status = blockchain_manager.pullMoney(from_user, int(amount))
    return jsonResponse({'request': 'pullmoney', 'result': status == STATUS_OK, 'response': response}), status

@app.route('/request_transaction', methods=['POST'])
def request_approval():
    data = request.get_json()
    if not ('from_username' in data and 'to_username' in data and 'amount' in data and 'operation' in data):
        return jsonify({'request': 'request_approval', 'result': False, 'response': 'Missing parameters'}), STATUS_BADREQUEST
    # print("DEBUG: Requesting transaction with data: ", data)
    from_username = data['from_username']
    to_username = data['to_username']
    amount = data['amount']
    operation = data['operation']
    print("DEBUG: Requesting transaction from: ", from_username)
    print("DEBUG: Requesting transaction to: ", to_username)
    print("DEBUG: Requesting transaction amount: ", amount)
    print("DEBUG: Requesting transaction operation: ", operation)

    response, status = blockchain_manager.getAccountAddress(to_username)
    print("DEBUG: Response: ", response)
    if response == '0x0000000000000000000000000000000000000000':
        return jsonResponse({'request': 'request_approval', 'result': False, 'response': 'Invalid to account'}), STATUS_BADREQUEST
    
    src_company, status = blockchain_manager.getAccountCompany(blockchain_manager.getAccountAddress(from_username)[0])
    dst_company, status = blockchain_manager.getAccountCompany(blockchain_manager.getAccountAddress(to_username)[0])
    if operation == 'transfer':
        if src_company == dst_company:
            return jsonResponse({'request': 'transfer', 'result': False, 'response': "Companies must be different for transfers"}), STATUS_BADREQUEST
    elif operation == 'pull':
        if src_company != dst_company:
            return jsonResponse({'request': 'pull', 'result': False, 'response': "Companies must be the same for pulls"}), STATUS_BADREQUEST
        
    txn_tuple, status = blockchain_manager.requestTransaction(from_username, to_username, amount, operation)
    if status != STATUS_OK:
        return jsonify({'request': 'request_approval', 'result': False, 'response': 'Failed to send approval request'}), status

    # Unpack the tuple into individual variables
    (from_address, from_user, to_address, to_user, amount, is_approved, 
        initiator_level, company, txn_type, handler_address, handler_user, last_timestamp) = txn_tuple

    # Create a Transaction object using the unpacked values
    txn = Transaction(
        from_address=from_address,
        from_user=from_user,
        to_address=to_address,
        to_user=to_user,
        amount=amount,
        is_approved=is_approved, 
        status='pending',  # Default to pending
        initiator_level=initiator_level,
        company=company,
        txn_type=txn_type,
        handler_address=handler_address,
        handler_user=handler_user,
        last_timestamp=last_timestamp
    )

    # Save the transaction to the database
    db.session.add(txn)
    db.session.commit()

    # print("DEBUG: Approval request: ", txn_tuple)
    # print("DEBUG: Status: ", status)
    
    return jsonify({'request': 'request_approval', 'result': True, 'response': 'Approval request sent successfully'}), status
   

# New endpoint for creating sub-accounts
@app.route('/create_sub_account', methods=['POST'])
def create_sub_account():
    data = request.get_json()
    # print("DEBUG: Creating sub-account with data: ", data)
    if not ('username' in data and 'password' in data and 'parent' in data):
        return jsonResponse({'request': 'create_sub_account', 'result': False, 'response': 'Missing parameters'}), STATUS_BADREQUEST

    sub_username = data['username']
    sub_password = data['password']
    limit = data.get('limit', None)  # Allow limit to be optional
    if limit is None:
        limit = 2**128 - 1 # max num allowed in our system = type(uint128).max to represent unlimited
    parent_username = data['parent']
    parent_address, status = blockchain_manager.getAccountAddress(parent_username)
    
    if not parent_address:
        return jsonResponse({'request': 'create_sub_account', 'result': False, 'response': 'Invalid parent account'}), STATUS_BADREQUEST

    response, status = blockchain_manager.createSubAccount(parent_address, sub_username, sub_password, limit)
    return jsonResponse({'request': 'create_sub_account', 'result': status == STATUS_OK, 'response': response}), status

@app.route('/subusers', methods=['GET'])
def get_sub_users():
    master_account = request.args.get('master_account')
    
    if not master_account:
        return jsonResponse({'request': 'get_sub_users', 'result': False, 'response': 'Missing master account username'}), STATUS_BADREQUEST

    sub_users, status = blockchain_manager.getChildrenUsers(master_account)
    
    if status == STATUS_OK:
        return jsonResponse({'request': 'get_sub_users', 'result': True, 'sub_users': sub_users}), STATUS_OK
    else:
        return jsonResponse({'request': 'get_sub_users', 'result': False, 'response': 'Failed to retrieve sub-users'}), STATUS_SERVERERROR

@app.route('/approve_transaction', methods=['POST'])
def approve_transaction():
    data = request.get_json()
    if not ('approver' in data and 'operation' in data and 'dst' in data and 'amount' in data and 'initiator_level' in data and 'txn' in data):
        return jsonResponse({'request': 'approve_transaction', 'result': False, 'response': 'Missing parameters'}), STATUS_BADREQUEST

    approver = data['approver']
    operaion = data['operation']
    dst = data['dst']
    amount = data['amount']
    initiator_level = data['initiator_level']
    txn = data['txn']
    
    transaction = Transaction.query.filter_by(
        from_address=txn['from_address'],
        from_user=txn['from_user'],
        to_address=txn['to_address'],
        to_user=txn['to_user'],
        amount=txn['amount'],
        is_approved=txn['is_approved'],
        initiator_level=txn['initiator_level'],
        company=txn['company'],
        txn_type=txn['txn_type'],
        handler_address=txn['handler_address'],
        handler_user=txn['handler_user'],
        last_timestamp=txn['last_timestamp'] #differentiating factor
    ).first()
    if not transaction:
        return jsonResponse({'request': 'approve_transaction', 'result': False, 'response': 'Transaction not found'}), STATUS_BADREQUEST
    
    print("DEBUG: Details")
    details, status = blockchain_manager.getAccountDetails(blockchain_manager.getAccountAddress(approver)[0])
    approver_balance = details[1]
    approver_limit = details[2]
    print("DEBUG: Approver balance: ", approver_balance)
    print("DEBUG: Approver limit: ", approver_limit)
    if approver_balance < amount:
        return jsonResponse({'request': 'approve_transaction', 'result': False, 'response': 'Insufficient balance'}), STATUS_BADREQUEST
    if approver_limit < amount:
        return jsonResponse({'request': 'approve_transaction', 'result': False, 'response': 'Transaction amount exceeds limit'}), STATUS_BADREQUEST
    
    if operaion == 'transfer':
        response, status = blockchain_manager.transferBalance(approver, dst, amount)
    elif operaion == 'pull':
        response, status = blockchain_manager.pullMoney(approver, amount)
    
    transaction.status = 'approved'
    transaction.handler_user = approver
    transaction.is_approved = True
    transaction.last_timestamp = blockchain_manager.getTime()[0]
    db.session.commit()
    return jsonResponse({'request': 'approve_transaction', 'result': status == STATUS_OK, 'response': response}), status


@app.route('/deny_transaction', methods=['POST'])
def deny_transaction():
    # print("DEBUG: Denying transaction!<Backend.py>")
    data = request.get_json()
    if not ('denier' in data):
        return jsonResponse({'request': 'deny_transaction', 'result': False, 'response': 'Missing parameters'}), STATUS_BADREQUEST

    denier = data['denier']
    txn = data['txn']
    
    transaction = Transaction.query.filter_by(
        from_address=txn['from_address'],
        from_user=txn['from_user'],
        to_address=txn['to_address'],
        to_user=txn['to_user'],
        amount=txn['amount'],
        is_approved=txn['is_approved'],
        initiator_level=txn['initiator_level'],
        company=txn['company'],
        txn_type=txn['txn_type'],
        handler_address=txn['handler_address'],
        handler_user=txn['handler_user'],
        last_timestamp=txn['last_timestamp'] #differentiating factor
    ).first()
    if not transaction:
        return jsonResponse({'request': 'deny_transaction', 'result': False, 'response': 'Transaction not found'}), STATUS_BADREQUEST

    response, status = blockchain_manager.denyTransaction(denier)
    transaction.status = 'denied'
    transaction.is_approved = False
        
    transaction.handler_user = denier
    transaction.last_timestamp = response
    # print("DEBUG transaction: ", transaction)
    db.session.commit()
    return jsonResponse({'request': 'deny_transaction', 'result': status == STATUS_OK, 'response': response}), status

@app.route('/request_higher_approval', methods=['POST'])
def request_higher_approval():
    print("DEBUG: Requesting higher approval!")
    data = request.get_json()
    if not ('txn' in data):
        return jsonResponse({'request': 'request_higher_approval', 'result': False, 'response': 'Missing parameters'}), STATUS_BADREQUEST

    txn = data['txn']
    
    transaction = Transaction.query.filter_by(
        from_address=txn['from_address'],
        from_user=txn['from_user'],
        to_address=txn['to_address'],
        to_user=txn['to_user'],
        amount=txn['amount'],
        is_approved=txn['is_approved'],
        initiator_level=txn['initiator_level'],
        company=txn['company'],
        txn_type=txn['txn_type'],
        handler_address=txn['handler_address'],
        handler_user=txn['handler_user'],
        last_timestamp=txn['last_timestamp'] #differentiating factor
    ).first()
    if not transaction:
        return jsonResponse({'request': 'request_higher_approval', 'result': False, 'response': 'Transaction not found'}), STATUS_BADREQUEST

    parent_address, status = blockchain_manager.getAccountParent(transaction.handler_address)
    if parent_address == '0x0000000000000000000000000000000000000000':
        return jsonResponse({'request': 'request_higher_approval', 'result': False, 'response': 'No higher level to request'}), STATUS_BADREQUEST
    
    parent_user, status = blockchain_manager.getAccountUsername(parent_address)
    
    transaction.handler_user = parent_user
    transaction.handler_address = parent_address
    db.session.commit()
    print("DEBUG: Transaction moved: ", transaction)
    return jsonResponse({'request': 'request_higher_approval', 'result': status == STATUS_OK, 'response': 'Transaction Passed to a higher level'}), status


@app.route('/gettransactions', methods=['GET'])
def get_transactions():
    # print("DEBUG: Getting transactions!")
    data = request.get_json()
    user =  data['master_account']
    if not user:
        return jsonResponse({'request': 'get_transactions', 'result': False, 'response': 'Missing master account username'}), STATUS_BADREQUEST

    # Self-initiated transactions
    self_initiated_approved_transactions = Transaction.query.filter_by(from_user=user, status='approved', is_approved=True).all()
    self_initiated_denied_transactions = Transaction.query.filter_by(from_user=user, status='denied', is_approved=False).all()
    self_initiated_pending_transactions = Transaction.query.filter_by(from_user=user, status='pending').all()

    # Handler-assigned transactions
    handler_assigned_approved_transactions = Transaction.query.filter_by(handler_user=user, status='approved', is_approved=True).all()
    handler_assigned_denied_transactions = Transaction.query.filter_by(handler_user=user, status='denied', is_approved=False).all()
    handler_assigned_pending_transactions = Transaction.query.filter_by(handler_user=user, status='pending').all()

    # Convert to dict for JSON serialization
    transactions_dict = {
        'self_initiated_approved_transactions': [txn.to_dict() for txn in self_initiated_approved_transactions],
        'self_initiated_denied_transactions': [txn.to_dict() for txn in self_initiated_denied_transactions],
        'self_initiated_pending_transactions': [txn.to_dict() for txn in self_initiated_pending_transactions],
        'handler_assigned_approved_transactions': [txn.to_dict() for txn in handler_assigned_approved_transactions],
        'handler_assigned_denied_transactions': [txn.to_dict() for txn in handler_assigned_denied_transactions],
        'handler_assigned_pending_transactions': [txn.to_dict() for txn in handler_assigned_pending_transactions],
    }
    # print("DEBUG: Transactions: ", transactions_dict)
    return jsonResponse({'request': 'get_transactions', 'result': True, 'response': transactions_dict}), STATUS_OK


@app.route('/gettransactionindex', methods=['GET'])
def get_transaction_index():
    data = request.get_json()
    txn = data['txn']
    # txn = Transaction.from_dict(txn)
    transaction = Transaction.query.filter_by(
        from_address=txn['from_address'],
        from_user=txn['from_user'],
        to_address=txn['to_address'],
        to_user=txn['to_user'],
        amount=txn['amount'],
        is_approved=txn['is_approved'],
        initiator_level=txn['initiator_level'],
        company=txn['company'],
        txn_type=txn['txn_type'],
        handler_address=txn['handler_address'],
        handler_user=txn['handler_user'],
        last_timestamp=txn['last_timestamp']
    ).first()
    
    # print("DEBUG: Transaction: ", transaction)
    if transaction:
        transaction_index = transaction.id
        status = STATUS_OK
        resp = {
            'request': 'get_transaction_index',
            'result': True,
            'response': {
                'transaction_index': transaction_index
            }
        }
    else:
        transaction_index = -1
        status = STATUS_SERVERERROR
        resp = {'request': 'get_transaction_index', 'result': False, 'response': 'Failed to retrieve transaction index'}
        
    # print("DEBUG: Transaction index: ", transaction_index)
    return jsonResponse(resp), status


if __name__ == '__main__':
    with app.app_context():
        db.create_all()  # Create tables
    
    # run app in debug mode on port 5000
    logger = Logger()
    create_contracts = False
    if len(sys.argv) > 1:
        create_contracts = sys.argv[1].lower() == 'true'
    blockchain_manager = BlockchainManager(logger=logger, create_contracts=create_contracts)
    print('Starting App')
    app.run(host='0.0.0.0', debug=True, port=65435)
