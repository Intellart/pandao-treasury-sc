#!/usr/bin/env python

# Filename: treasury.py
# Author: Albert Feghaly
# Copyright: Intellart, 2025
# Published: 2025.08.15
# Description: PubWeave treasury smart contract.
# Version: 4

from opshin.prelude import *


@dataclass
class Treasury(PlutusData):
    price_cap: int      # Maximum lovelace amount of all UTxOs excluding signatories
    max_utxo: int       # Maximum treasury UTxO counts allowed to be consumed
    master: PubKeyHash  # Moderator key address for conflict resolution
    root: PubKeyHash    # Secure key address with the power to override all checks
    sender: PubKeyHash  # Sender key address for signing accepted transactions
    target: PubKeyHash  # Receiver key address that will get the funds


@dataclass
class Pay(PlutusData):
    # Redeemer to pay reviewers
    CONSTR_ID = 0


@dataclass
class Override(PlutusData):
    # Redeemer to override checks
    CONSTR_ID = 1


SpendingOption = Union[Pay, Override]


def compare_data_pairs(txo: TxOut, datum: Treasury) -> bool:
    out_datum = txo.datum
    if isinstance(out_datum, SomeOutputDatum):
        treasury: Treasury = out_datum.datum
        return (
            datum.price_cap == treasury.price_cap and
            datum.max_utxo == treasury.max_utxo and
            datum.sender == treasury.sender and
            datum.master == treasury.master and
            datum.root == treasury.root
        )
    return False


def calculate_lovelace_amount(txouts: List[TxOut], pkh: PubKeyHash) -> int:
    """Calculate total ADA in a TxOut list at a certain address ignoring native tokens"""
    return sum([
        txo.value.get(b"", {b"": 0}).get(b"", 0)
        for txo in txouts
        if txo.address.payment_credential.credential_hash == pkh
    ])


def validator(datum: Treasury, redeemer: SpendingOption, context: ScriptContext) -> None:
    purpose = context.purpose
    tx_info = context.tx_info

    assert isinstance(purpose, Spending), "[PubWeave] ERROR: Wrong script purpose"
    assert len(tx_info.signatories) == 1, "[PubWeave] ERROR: Cannot have more than 1 signatory"

    own_addr = resolve_spent_utxo(tx_info.inputs, purpose).address
    own_pkh = own_addr.payment_credential.credential_hash
    signatory = tx_info.signatories[0]

    if signatory == datum.root:
        return

    if isinstance(redeemer, Override):
        # forcing a signatory is useless in override mode
        recipients = [own_pkh]

        assert datum.sender == datum.target, "[PubWeave] ERROR: UTxO not in override mode"

        assert all([
            compare_data_pairs(txo, datum)
            for txo in tx_info.outputs
            if txo.address == own_addr
        ]), "[PubWeave] ERROR: Input and output UTxO data differ"

    elif isinstance(redeemer, Pay):
        if signatory == datum.master:
            recipients = [datum.sender, datum.target]

        elif signatory == datum.sender:
            recipients = [datum.target]

        else:
            assert False, "[PubWeave] ERROR: Incorrect signatory"

    else:
        assert False, "[PubWeave] ERROR: Wrong redeemer"

    ada_in = calculate_lovelace_amount([txi.resolved for txi in tx_info.inputs], own_pkh)
    ada_out = sum([calculate_lovelace_amount(tx_info.outputs, pkh) for pkh in recipients])
    assert ada_in <= ada_out, "[PubWeave] ERROR: Missing ADA for recipients"

    # Verify that total ADA in outputs does not exceed price cap
    assert sum([
        txo.value.get(b"", {b"": 0}).get(b"", 0)
        for txo in tx_info.outputs
        if txo.address.payment_credential.credential_hash != signatory
    ]) <= datum.price_cap, "[PubWeave] ERROR: Total ADA output exceeds maximum allowed"

    # To prevent double spending, count how many UTxOs are unlocked from the contract address
    count = sum([1 if txi.resolved.address == own_addr else 0 for txi in tx_info.inputs])
    assert count <= datum.max_utxo, "[PubWeave] ERROR: UTxO input count exceeds maximum allowed"
