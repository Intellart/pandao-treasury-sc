#!/usr/bin/env python

# Filename: treasury.py
# Author: Albert Feghaly
# Copyright: Intellart, 2023
# Published: 2023.10.20
# Description: PubWeave treasury smart contract.
# Version: 1

from hebi.prelude import *


@dataclass
class Treasury(PlutusData):
    # Maximum amount in lovelace allowed to be withdrawn per address per transaction
    price_cap: int
    # Maximum number of utxos allowed to be consumed
    max_utxo: int
    # Master key address that has the power to sign off on transactions
    master: PubKeyHash
    # Secure key address used in emergencies for overriding all checks
    root: PubKeyHash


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
    ), "Did not send required amount of lovelace to vendor"


def check_max_utxo_spent(txins: List[TxInInfo], addr: Address, max_utxo: int) -> None:
    """To prevent double spending, count how many UTxOs are unlocked from the contract address"""
    count = sum(
        [
            1 if txi.resolved.address == addr else 0 for txi in txins
        ]
    )
    assert count == max_utxo, "Only X contract utxo allowed"


def check_signed(signatories: List[PubKeyHash], addr: PubKeyHash) -> None:
    assert addr in signatories, "Required address did not sign transaction"


def validator(datum: Treasury, redeemer: SpendingOption, context: ScriptContext) -> None:
    purpose = context.purpose
    tx_info = context.tx_info
    if isinstance(purpose, Spending):
        own_utxo = resolve_spent_utxo(tx_info.inputs, purpose)
        own_addr = own_utxo.address
        check_max_utxo_spent(tx_info.inputs, own_addr, datum.max_utxo)
        if isinstance(redeemer, Pay):
            check_price_cap(tx_info.outputs, datum.price_cap)
            check_signed(tx_info.signatories, datum.master)
        elif isinstance(redeemer, Override):
            check_signed(tx_info.signatories, datum.root)
        else:
            assert False, "Wrong redeemer"
    else:
        assert False, "Wrong script purpose"
