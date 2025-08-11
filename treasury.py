#!/usr/bin/env python

# Filename: treasury.py
# Author: Albert Feghaly
# Copyright: Intellart, 2023
# Published: 2023.10.20
# Description: PubWeave treasury smart contract.
# Version: 0

from hebi.prelude import *


@dataclass
class Treasury(PlutusData):
    price_cap: int  # Maximum amount in lovelace allowed to be withdrawn per address per transaction
    master: PubKeyHash  # Maximum number of utxos allowed to be consumed
    root: PubKeyHash  # Secure key address used in emergencies for overriding all checks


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


def check_signed(signatories: List[PubKeyHash], addr: PubKeyHash) -> None:
    assert addr in signatories, "Required address did not sign transaction"


def validator(datum: Treasury, redeemer: SpendingOption, context: ScriptContext) -> None:
    purpose = context.purpose
    tx_info = context.tx_info
    if isinstance(purpose, Spending):
        own_utxo = resolve_spent_utxo(tx_info.inputs, purpose)
        own_addr = own_utxo.address
        if isinstance(redeemer, Pay):
            check_price_cap(tx_info.outputs, datum.price_cap)
            check_signed(tx_info.signatories, datum.master)
        elif isinstance(redeemer, Override):
            check_signed(tx_info.signatories, datum.root)
        else:
            assert False, "Wrong redeemer"
    else:
        assert False, "Wrong script purpose"
