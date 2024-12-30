#!/usr/bin/env python

from opshin.prelude import dataclass, PlutusData #, ScriptContext, Spending, TxInInfo, Address, resolve_spent_utxo, PubKeyHash, Union, List, TxOut


@dataclass
class Pay(PlutusData):
    # Redeemer to pay reviewers
    CONSTR_ID = 0


@dataclass
class Override(PlutusData):
    # Redeemer to override checks
    CONSTR_ID = 1


print("Pay CBOR hex:", Pay().to_cbor_hex())
print("Override CBOR hex:", Override().to_cbor_hex())
