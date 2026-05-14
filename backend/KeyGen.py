from mnemonic import Mnemonic
import binascii
from bip_utils import (
    Bip39SeedGenerator, Bip32Slip10Secp256k1, Bip32KeyData, Secp256k1PrivateKey, Secp256k1PublicKey,
    Bip32PathParser, Bip32KeyIndex, Bip32KeyError, Bip44, Bip44Coins, Bip44Changes, Bip44Levels, Bip44DepthError
)
import pprint
from eth_utils import keccak, to_checksum_address


# mnemonic - done
# create xpriv & xpub pair for master - done
# create hardened key pair for children (from keys prefrebely) - idk hows its derived exactly, but it hardened
# (follow account path convention) - nope
# (create sub child accounts from child accounts) - possible with this api
# verify keys are detirministic
# add a print_derivation_path() method
# extract account address from public key


def generate_seed_phrase(strength=256):
    """
    Generates a cryptographically secure seed phrase for wallet creation.

    Returns:
    str: A seed phrase consisting of 24 English words, with strength = 256 ( 12 words with strength = 128).
    """
    mnemo = Mnemonic("english")
    return mnemo.generate(strength)

def create_master_account(seed_phrase, coin_type=Bip44Coins.ETHEREUM):
    """
    Creates the master account for an HD wallet using the seed phrase.

    Parameters:
    - seed_phrase (str): The seed phrase used to generate the wallet.
    - coin_type (Bip44Coins): The coin type for which the account is created. [NOT USED]

    Returns:
    Bip32Slip10Secp256k1 class: A Bip32Base class representing the master account, containing keys and address
    """
    seed = Bip39SeedGenerator(seed_phrase).Generate()
    master_account = Bip32Slip10Secp256k1.FromSeed(seed)
    
    return master_account

def get_account_details(account):
    # address = account.PublicKey()
    public_key = account.PublicKey().RawUncompressed().ToHex()[2:]  # Remove the 0x04 prefix
    address = keccak(bytes.fromhex(public_key))[-20:]
    address = to_checksum_address(address)
    private_key, ext_private_key = account.PrivateKey().Raw().ToHex(), account.PrivateKey().ToExtended()
    public_key, ext_public_key = account.PublicKey().RawUncompressed().ToHex(), account.PublicKey().ToExtended()
    
    return address, private_key, public_key, ext_private_key, ext_public_key

def derive_sub_account(master_account, derivation_path = "0'"):
    sub_account = master_account.DerivePath(derivation_path) # m/0'
    return sub_account

def derive_sub_account_base(seed, derivation_path="0'"):
    """
    Creates a sub-account from a seed phrase.

    Parameters:
    - seed (str): The seed phrase used to generate the wallet.
    - derivation_path (str): The derivation path to follow.

    Returns:
    Bip32Slip10Secp256k1 class: A Bip32Base class representing the sub-account, containing keys and address.
    """
    seed_bytes = binascii.unhexlify(seed)
    master_account = Bip32Slip10Secp256k1.FromSeed(seed_bytes)
    return derive_sub_account(master_account, derivation_path)

if __name__ == "__main__":
   
    # Generate a new seed phrase
    seed_phrase = generate_seed_phrase()
    print("\n", 40 * '-')
    print("Generated Seed Phrase: \n", seed_phrase)
    print("Master seed: ", Bip39SeedGenerator(seed_phrase).Generate().hex())
    print("\n", 40 * '-')


    # Create the master account
    m_account = create_master_account(seed_phrase)
    master_account_address, private_key, public_key, master_ext_priv_key, master_ext_pub_key = get_account_details(m_account)
    print("Master Account Address: ", master_account_address)
    print("Master Private Key: ", private_key)
    print("Master Public Key: ", public_key)
    print("Master Extended Private Key: ", master_ext_priv_key)
    print("Master Extended Public Key: ", master_ext_pub_key)
    print("\n", 40 * '-')
    
    # Create sub account m/0''
    derivation_path = "0'" 
    print("Create Sub Account at path: ", "m/"+derivation_path)
    sub_account = derive_sub_account(m_account, derivation_path)
    sub_account_address, private_key, public_key, sub_ext_priv_key, sub_ext_pub_key = get_account_details(sub_account)
    print("Sub Account Address: ", sub_account_address)
    print("Sub Private Key: ", private_key)
    print("Sub Public Key: ", public_key)
    print("Sub Extended Private Key: ", sub_ext_priv_key)
    print("Sub Extended Public Key: ", sub_ext_pub_key)
    print("\n", 40 * '-')
    print("              FIN    ")
    
    # Its works!



def idk100_ignore_lol():
    # Create sub-account from private key at level  m/44'/60'/0'/0
    # create_subaccount from private key bytes
    private_key = binascii.unhexlify(b"e8f32e723decf4051aefac8e2c93c9c5b214313817cdb01a1494b917c8436b35")
    print("the priv key is: " , private_key)
    print("The priv key type class is ", type(private_key))
    # priv_key_account = Bip44.FromPrivateKey(private_key, Bip44Coins.ETHEREUM, Bip32KeyData(
    #     depth=2,
    #     index=2,
    #     parent_fprint=binascii.unhexlify(b"3442193e")
    # ))
    private_key = Bip44.FromSeed(seed_hex, Bip44Coins.ETHEREUM) #master
    bip44_chg_ctx = private_key.Purpose().Coin().Account(0).Change(Bip44Changes.CHAIN_EXT) #create child (yeps thats it)
    # Print keys in extended format
    print(bip44_chg_ctx.PrivateKey().ToExtended())
    print(bip44_chg_ctx.PublicKey().ToExtended())
    # Address of account level
    print(bip44_chg_ctx.PublicKey().ToAddress())
    # Print level
    print("\nThe level of new account is: ", bip44_chg_ctx.Level())
    print("\n")
    print( 40 * '-')
    
    # Create index sub-account from account:  m/44'/60'/0'/0/i
    # Derive the first 3 addresse
    for i in range(3):
        bip44_addr_ctx = bip44_chg_ctx.AddressIndex(i)

        # Print extended keys and address
        print("index", i)
        print("xpriv: ", bip44_addr_ctx.PrivateKey().ToExtended())
        print("xpub: ",bip44_addr_ctx.PublicKey().ToExtended())
        print("address: ",bip44_addr_ctx.PublicKey().ToAddress())