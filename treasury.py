#!/usr/bin/env python

# Filename: treasury.py
# Author: Albert Feghaly
# Copyright: Intellart, 2024
# Published: 2024.12.31
# Description: PubWeave treasury smart contract.
# Version: 3

from hebi.prelude import *


@dataclass
class Treasury(PlutusData):
    price_cap: int      # Maximum lovelace amount of all UTxOs excluding signatories
    max_utxo: int       # Maximum treasury UTxO counts allowed to be consumed
    master: PubKeyHash  # Master key address that can sign transactions
    root: PubKeyHash    # Secure key address with the power to override all checks


@dataclass
class Pay(PlutusData):
    # Redeemer to pay reviewers
    CONSTR_ID = 0


@dataclass
class Override(PlutusData):
    # Redeemer to override checks
    CONSTR_ID = 1


SpendingOption = Union[Pay, Override]


def check_price_cap(txouts: List[TxOut], max_price: int, signatory: PubKeyHash) -> None:
    assert sum(
        [
            txo.value.get(b"", {b"": 0}).get(b"", 0)
            for txo in txouts
            if txo.address.payment_credential.credential_hash != signatory
        ]
    ) <= max_price, "[PubWeave] ERROR: Total output amount exceeds maximum allowed"


def check_max_utxo_spent(txins: List[TxInInfo], addr: Address, max_utxo: int) -> None:
    """To prevent double spending, count how many UTxOs are unlocked from the contract address"""
    count = sum(
        [
            1 if txi.resolved.address == addr else 0 for txi in txins
        ]
    )
    assert count <= max_utxo, "[PubWeave] ERROR: Number of input UTxOs exceeds maximum allowed"


def check_signatory(signatories: List[PubKeyHash], addr: PubKeyHash) -> None:
    assert addr in signatories, "[PubWeave] ERROR: Missing required signatory"
    assert len(signatories) == 1, "[PubWeave] ERROR: Cannot have more than 1 signatory"


def validator(datum: Treasury, redeemer: SpendingOption, context: ScriptContext) -> None:
    purpose = context.purpose
    tx_info = context.tx_info
    if isinstance(purpose, Spending):
        if isinstance(redeemer, Pay):
            check_signatory(tx_info.signatories, datum.master)
            check_price_cap(tx_info.outputs, datum.price_cap, tx_info.signatories[0])
            own_addr = resolve_spent_utxo(tx_info.inputs, purpose).address
            check_max_utxo_spent(tx_info.inputs, own_addr, datum.max_utxo)
        elif isinstance(redeemer, Override):
            check_signatory(tx_info.signatories, datum.root)
        else:
            assert False, "[PubWeave] ERROR: Wrong redeemer given"
    else:
        assert False, "[PubWeave] ERROR: Wrong script purpose"
