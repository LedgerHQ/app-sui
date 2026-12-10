# Security regression for Cerberus V-159: a SIP-58 withdrawal_split did not reduce
# the reservation it split.
#
# `0x2::funds_accumulator::withdrawal_split(withdrawal, amount)` takes `amount` out
# of the withdrawal, which keeps only the rest. The parser checked the split against
# the reservation but kept the full reservation on the input, so a later
# `coin::redeem_funds` of the same input counted the split amount a second time.
#
# This transaction reserves 612_000 MIST (Input 0) and:
#   0. withdrawal_split(Input 0, 400_000)
#   1. balance::redeem_funds(Result 0)          -> 400_000
#   2. coin::redeem_funds(Input 0)              -> the remaining 212_000
#   3. balance::send_funds(Result 1, recipient)
#   4. TransferObjects([Result 2], recipient)
# The recipient gets 612_000 MIST in all. Without the fix the device showed (and a
# swap matched) 1_012_000. Sender, recipient, amount and gas are those of
# test_sign_tx_sui_funds_withdrawal, so the review must show exactly its screens.

import base64

from application_client.client import Client
from ragger.navigator import NavInsID
from utils import check_signature_validity, run_apdu_and_nav_tasks_concurrently

SAME_SCREENS_AS = "test_sign_tx_sui_funds_withdrawal"


def test_sign_tx_sui_funds_withdrawal_split_then_redeem(backend, scenario_navigator, firmware, navigator):
    client = Client(backend, use_block_protocol=True)
    path = "m/44'/784'/0'/0'/0'"

    _, public_key, _, _ = client.get_public_key(path=path)
    assert len(public_key) == 32

    transaction = base64.b64decode(
        "AAAAAAADAgCgVgkAAAAAAAAHAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAIDc3VpA1NVSQAAAAiAGgYAAAAAAAAgHT8mQzBXYCJuUYybWpYWU4OAjdl3lx9z3qlxVDsL5IgFAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACEWZ1bmRzX2FjY3VtdWxhdG9yEHdpdGhkcmF3YWxfc3BsaXQBBwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACB2JhbGFuY2UHQmFsYW5jZQEHAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAIDc3VpA1NVSQACAQAAAQEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACB2JhbGFuY2UMcmVkZWVtX2Z1bmRzAQcAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAgNzdWkDU1VJAAECAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAIEY29pbgxyZWRlZW1fZnVuZHMBBwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACA3N1aQNTVUkAAQEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAgdiYWxhbmNlCnNlbmRfZnVuZHMBBwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACA3N1aQNTVUkAAgIBAAECAAEBAgIAAQIAb7If7q0CfaSHMpWv/WxPNhj+F2+i+/Pnte8dlGOzHiEBQA29z+2o4eZOu/VxDM9aZ7+m5/lFySvIYR4MtEtyGd7TdkIRAAAAACBmxatlSYqdNxYAGgNIFf9KvKdl9/byN1zJHSrdt5wgim+yH+6tAn2khzKVr/1sTzYY/hdvovvz57XvHZRjsx4h6AMAAAAAAAAgoQcAAAAAAAA="
    )
    # Gas object for payment (same as test_sign_tx_sui_funds_withdrawal)
    object_list = [
        base64.b64decode(
            "AAEB03ZCEQAAAAAoQA29z+2o4eZOu/VxDM9aZ7+m5/lFySvIYR4MtEtyGd4QDpQ5AAAAAABvsh/urQJ9pIcyla/9bE82GP4Xb6L78+e17x2UY7MeISB0/j3Uc6ljNbb1tbWgvj5PAz7MCgIO6e91iU9asLM9x2ATDwAAAAAA"
        )
    ]

    def apdu_task():
        return client.sign_tx(path=path, transaction=transaction, object_list=object_list)

    def nav_task():
        if firmware.device.startswith("nano"):
            navigator.navigate_and_compare(
                instructions=[
                    NavInsID.RIGHT_CLICK,  # Transfer SUI
                    NavInsID.RIGHT_CLICK,
                    NavInsID.RIGHT_CLICK,  # From ...
                    NavInsID.RIGHT_CLICK,
                    NavInsID.RIGHT_CLICK,  # To ...
                    NavInsID.RIGHT_CLICK,  # Amount -- must read 0.000612, not 0.001012
                    NavInsID.RIGHT_CLICK,  # Max Gas
                    NavInsID.BOTH_CLICK,
                ],
                timeout=10,
                test_case_name=SAME_SCREENS_AS,
                path=scenario_navigator.screenshot_path,
                screen_change_before_first_instruction=True,
                screen_change_after_last_instruction=False,
            )
        else:
            scenario_navigator.review_approve(test_name=SAME_SCREENS_AS)

    def check_result(result):
        assert len(result) == 64
        assert check_signature_validity(public_key, result, transaction)

    run_apdu_and_nav_tasks_concurrently(apdu_task, nav_task, check_result)
