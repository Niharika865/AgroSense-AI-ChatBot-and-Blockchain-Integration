from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Optional

from web3 import Web3
from web3.middleware import geth_poa_middleware

# Public polygonscan URL format for the Amoy testnet used in the project.
AMOY_POLYGONSCAN_TX = "https://amoy.polygonscan.com/tx/{tx_hash}"

# Deployed contract address (your contract).
CONTRACT_ADDRESS = "0xBBfde68C6eCe076b4b3Bc5b3d4b2fCe6A848d82A"

# Amoy chain id (80002) as used in your setup.
CHAIN_ID = 80002

# RPC endpoint (the project included an Infura-like URL). You may want to
# move this + PRIVATE_KEY to environment variables (os.environ) in future.
#RPC_URL = "https://polygon-amoy.infura.io/v3/597ff407feb14a98b1a400aaf9623a45"
RPC_URL = "https://rpc-amoy.polygon.technology/"
PRIVATE_KEY = "6a7a52fbc96b57dba0b084695747f8906ffd9c1e549e91c12419deae320a3a5e"

# Derive the signer address from private key once at module load.
_acct = Web3().eth.account.from_key(PRIVATE_KEY)
FROM_ADDRESS = _acct.address
print("BACKEND WALLET:", FROM_ADDRESS)

# Minimal ABI required for the contract functions we call.
ABI: list[dict[str, Any]] = [
	{
		"anonymous": False,
		"inputs": [
			{
				"indexed": False,
				"internalType": "uint256",
				"name": "id",
				"type": "uint256"
			},
			{
				"indexed": False,
				"internalType": "string",
				"name": "cropName",
				"type": "string"
			},
			{
				"indexed": False,
				"internalType": "address",
				"name": "owner",
				"type": "address"
			}
		],
		"name": "BatchCreated",
		"type": "event"
	},
	{
		"inputs": [
			{
				"internalType": "string",
				"name": "_cropName",
				"type": "string"
			},
			{
				"internalType": "string",
				"name": "_details",
				"type": "string"
			}
		],
		"name": "createBatch",
		"outputs": [],
		"stateMutability": "nonpayable",
		"type": "function"
	},
	{
		"anonymous": False,
		"inputs": [
			{
				"indexed": False,
				"internalType": "uint256",
				"name": "id",
				"type": "uint256"
			},
			{
				"indexed": False,
				"internalType": "address",
				"name": "from",
				"type": "address"
			},
			{
				"indexed": False,
				"internalType": "address",
				"name": "to",
				"type": "address"
			}
		],
		"name": "OwnershipTransferred",
		"type": "event"
	},
	{
		"inputs": [
			{
				"internalType": "uint256",
				"name": "_id",
				"type": "uint256"
			},
			{
				"internalType": "address",
				"name": "_newOwner",
				"type": "address"
			}
		],
		"name": "transferOwnership",
		"outputs": [],
		"stateMutability": "nonpayable",
		"type": "function"
	},
	{
		"inputs": [],
		"name": "batchCounter",
		"outputs": [
			{
				"internalType": "uint256",
				"name": "",
				"type": "uint256"
			}
		],
		"stateMutability": "view",
		"type": "function"
	},
	{
		"inputs": [
			{
				"internalType": "uint256",
				"name": "",
				"type": "uint256"
			}
		],
		"name": "batches",
		"outputs": [
			{
				"internalType": "uint256",
				"name": "id",
				"type": "uint256"
			},
			{
				"internalType": "string",
				"name": "cropName",
				"type": "string"
			},
			{
				"internalType": "string",
				"name": "details",
				"type": "string"
			},
			{
				"internalType": "address",
				"name": "currentOwner",
				"type": "address"
			},
			{
				"internalType": "bool",
				"name": "exists",
				"type": "bool"
			}
		],
		"stateMutability": "view",
		"type": "function"
	},
	{
		"inputs": [
			{
				"internalType": "uint256",
				"name": "_id",
				"type": "uint256"
			}
		],
		"name": "getBatch",
		"outputs": [
			{
				"internalType": "uint256",
				"name": "",
				"type": "uint256"
			},
			{
				"internalType": "string",
				"name": "",
				"type": "string"
			},
			{
				"internalType": "string",
				"name": "",
				"type": "string"
			},
			{
				"internalType": "address",
				"name": "",
				"type": "address"
			},
			{
				"internalType": "bool",
				"name": "",
				"type": "bool"
			}
		],
		"stateMutability": "view",
		"type": "function"
	}
]

def _get_w3() -> Web3:
    """
    Create and return a Web3 instance connected to RPC_URL, with POA middleware for Amoy.
    Raises a RuntimeError if the provider is not reachable.
    """
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    # Amoy / some testnets require the POA middleware
    w3.middleware_onion.inject(geth_poa_middleware, layer=0)

    # Quick connectivity check (will not raise on slow networks — only a basic check)
    try:
        if not w3.is_connected():
            raise RuntimeError(f"Unable to connect to RPC provider at {RPC_URL}")
    except Exception as exc:
        raise RuntimeError(f"Web3 connection error: {exc}") from exc

    return w3


def _contract(w3: Web3):
    """
    Return a contract instance for the configured ABI and address.
    """
    checksum = Web3.to_checksum_address(CONTRACT_ADDRESS)
    return w3.eth.contract(address=checksum, abi=ABI)


def get_signer_address() -> str:
    """Return the configured signer (backend) address."""
    return FROM_ADDRESS


@dataclass
class TxResult:
    tx_hash: str
    polygonscan_url: str


def _to_wei(value: str | Decimal | float) -> int:
    """
    Convert an ether-like decimal amount (or numeric string) to wei (int).
    NOTE: in this project we intentionally pass 0 as on-chain price (record-only).
    This helper is provided if you later want to pass non-zero values.
    """
    d = Decimal(str(value))
    return int(d * Decimal(10 ** 18))

def create_batch_on_chain(crop_name: str, details: str) -> TxResult:
    w3 = _get_w3()
    contract = _contract(w3)

    nonce = w3.eth.get_transaction_count(FROM_ADDRESS)
    gas_price = w3.eth.gas_price

    tx = contract.functions.createBatch(
        crop_name,
        details
    ).build_transaction({
        "from": FROM_ADDRESS,
        "nonce": nonce,
        "chainId": CHAIN_ID,
        "gasPrice": gas_price
    })

    try:
        estimate = w3.eth.estimate_gas(tx)
        tx["gas"] = int(estimate * 1.2)
    except Exception:
        tx["gas"] = 500000

    signed = w3.eth.account.sign_transaction(tx, PRIVATE_KEY)
    tx_hash = w3.eth.send_raw_transaction(signed.rawTransaction)

    hex_hash = tx_hash.hex()
    return TxResult(
        tx_hash=hex_hash,
        polygonscan_url=AMOY_POLYGONSCAN_TX.format(tx_hash=hex_hash)
    )


def get_tx_info(tx_hash: str) -> dict:
    """
    Return basic transaction info for a given tx hash.
    The structure contains tx_hash, status ("success" | "failed" | "pending"),
    blockNumber (or None), and polygonscan_url.
    """
    w3 = _get_w3()
    try:
        receipt = w3.eth.get_transaction_receipt(tx_hash)
        status = "success" if receipt.status == 1 else "failed"
        block_number = receipt.blockNumber
    except Exception:
        # If receipt isn't available yet, mark as pending
        status = "pending"
        block_number = None

    return {"tx_hash": tx_hash, "status": status, "blockNumber": block_number, "polygonscan_url": AMOY_POLYGONSCAN_TX.format(tx_hash=tx_hash)}

def get_batch_on_chain(batch_id: int) -> dict:
    w3 = _get_w3()
    contract = _contract(w3)

    data = contract.functions.getBatch(int(batch_id)).call()

    return {
        "batch_id": int(data[0]),
        "crop_name": data[1],
        "details": data[2],
        "current_owner": data[3],
        "exists": bool(data[4]),
        "contract_address": CONTRACT_ADDRESS,
    }

def transfer_batch_on_chain(batch_id: int, new_owner: str) -> TxResult:
    w3 = _get_w3()
    contract = _contract(w3)

    nonce = w3.eth.get_transaction_count(FROM_ADDRESS)
    gas_price = w3.eth.gas_price

    tx = contract.functions.transferOwnership(
        int(batch_id),
        Web3.to_checksum_address(new_owner)
    ).build_transaction({
        "from": FROM_ADDRESS,
        "nonce": nonce,
        "chainId": CHAIN_ID,
        "gasPrice": gas_price
    })

    try:
        estimate = w3.eth.estimate_gas(tx)
        tx["gas"] = int(estimate * 1.2)
    except Exception:
        tx["gas"] = 300000

    signed = w3.eth.account.sign_transaction(tx, PRIVATE_KEY)
    tx_hash = w3.eth.send_raw_transaction(signed.rawTransaction)

    hex_hash = tx_hash.hex()
    return TxResult(
        tx_hash=hex_hash,
        polygonscan_url=AMOY_POLYGONSCAN_TX.format(tx_hash=hex_hash)
    )