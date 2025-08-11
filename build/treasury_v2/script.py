#!/usr/bin/env python

# Filename: treasury.py
# Author: Albert Feghaly
# Copyright: Intellart, 2024
# Published: 2024.02.12
# Description: PubWeave treasury smart contract.
# Version: 2

from hebi.prelude import *


@dataclass
class Treasury(PlutusData):
    price_cap: int  # Maximum amount in lovelace allowed to be withdrawn per address
    max_utxo: int  # Maximum number of utxos allowed to be consumed
    master: PubKeyHash  # Master key address that has the power to sign off transactions
    root: PubKeyHash  # Secure cold-storage emergency key address used for overriding all checks


@dataclass
class Pay(PlutusData):
    # Redeemer to pay reviewers
    CONSTR_ID = 0


@dataclass
class Override(PlutusData):
    # Redeemer to override checks
    CONSTR_ID = 1


SpendingOption = Union[Pay, Override]


def check_price_cap(txouts: List[TxOut], max_price: int) -> None:
    assert all(
        [
            txo.value.get(b"", {b"": 0}).get(b"", 0) <= max_price
            for txo in txouts
        ]
    ), "[PubWeave] ERROR: Payment value per UTxO exceeds maximum ADA allowed"


def check_max_utxo_spent(txins: List[TxInInfo], addr: Address, max_utxo: int) -> None:
    """To prevent double spending, count how many UTxOs are unlocked from the contract address"""
    count = sum(
        [
            1 if txi.resolved.address == addr else 0 for txi in txins
        ]
    )
    assert count <= max_utxo, "[PubWeave] ERROR: Number of input UTxOs exceeds maximum allowed"


def check_signed(signatories: List[PubKeyHash], addr: PubKeyHash) -> None:
    assert addr in signatories, "[PubWeave] ERROR: Required address did not sign transaction"


def validator(datum: Treasury, redeemer: SpendingOption, context: ScriptContext) -> None:
    purpose = context.purpose
    tx_info = context.tx_info
    if isinstance(purpose, Spending):
        if isinstance(redeemer, Pay):
            check_signed(tx_info.signatories, datum.master)
            check_price_cap(tx_info.outputs, datum.price_cap)
            own_addr = resolve_spent_utxo(tx_info.inputs, purpose).address
            check_max_utxo_spent(tx_info.inputs, own_addr, datum.max_utxo)
        elif isinstance(redeemer, Override):
            check_signed(tx_info.signatories, datum.root)
        else:
            assert False, "[PubWeave] ERROR: Wrong redeemer given"
    else:
        assert False, "[PubWeave] ERROR: Wrong script purpose"
