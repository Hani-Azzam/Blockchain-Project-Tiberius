from CreateAccount import CreateAccount
from LoadBalance import LoadBalance
from MultiSigTransaction import MultiSigTransaction
from Transfer import Transfer
from PullMoney import PullMoney

CONTRACT_CLASSES = {
    "create_account": CreateAccount,
    "load_balance": LoadBalance,
    "multi_sig_transaction": MultiSigTransaction,
    "transfer": Transfer,
    "pull_money": PullMoney
}