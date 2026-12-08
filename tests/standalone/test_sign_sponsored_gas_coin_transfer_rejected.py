# A sponsored transaction that transfers the gas coin itself must not be
# clear-signed.
#
# In a sponsored transaction the gas coin belongs to the sponsor (this device) and
# every other input belongs to the sender. TransferObjects([GasCoin], recipient)
# hands the sponsor's whole coin to the recipient, but the review names the sender
# as `From` and the sponsor only as `Gas paid by`, so the sponsor's balance is shown
# as the sender's money. The existing gates refused a split/merge touching the gas
# coin and a stake consuming it, but not a plain transfer of it.
#
# The fixture is test_sign_tx_sui_whole_gas_coin's transaction (sender 0x6fb2...)
# with GasData.owner rewritten to the address of the signing path
# (m/44'/784'/0'/0'/1' = f65c72ab...). With the fix the parser fails closed, so with
# blind signing off the command is refused. Without it the device shows a sponsored
# "transfer SUI" review instead, which this navigation does not accept.

import base64

import pytest

from application_client.client import Client
from ragger.error import ExceptionRAPDU
from ragger.navigator import NavInsID
from utils import run_apdu_and_nav_tasks_concurrently

PATH = "m/44'/784'/0'/0'/1'"
LEDGER_ADDRESS = "f65c72abf52307bc1bd3c199534aaf04eb56c7be96ae2e74271b09508412e8fb"
SPONSORED_SENDER = "6fb21feead027da4873295affd6c4f3618fe176fa2fbf3e7b5ef1d9463b31e21"

SPONSORED_GAS_COIN_TRANSFER_TX = base64.b64decode(
    "AAAAAAABACAdPyZDMFdgIm5RjJtalhZTg4CN2XeXH3PeqXFUOwvkiAEBAQABAABvsh/urQJ9pIcy"
    "la/9bE82GP4Xb6L78+e17x2UY7MeIQFADb3P7ajh5k679XEMz1pnv6bn+UXJK8hhHgy0S3IZ3tN2"
    "QhEAAAAAIGbFq2VJip03FgAaA0gV/0q8p2X39vI3XMkdKt23nCCK9lxyq/UjB7wb08GZU0qvBOtW"
    "x76Wri50JxsJUIQS6PvoAwAAAAAAAOCXLQAAAAAAAA=="
)

OBJECT_LIST = [
    base64.b64decode(
        "AAEB03ZCEQAAAAAoQA29z+2o4eZOu/VxDM9aZ7+m5/lFySvIYR4MtEtyGd4QDpQ5AAAAAABvsh/u"
        "rQJ9pIcyla/9bE82GP4Xb6L78+e17x2UY7MeISB0/j3Uc6ljNbb1tbWgvj5PAz7MCgIO6e91iU9a"
        "sLM9x2ATDwAAAAAA"
    ),
]


def _sanity_check_fixture():
    """The fixture must be sponsored and transfer the gas coin by value."""
    tail = SPONSORED_GAS_COIN_TRANSFER_TX[-49:]  # owner(32) || price(8) || budget(8) || expiration(1)
    assert tail[:32].hex() == LEDGER_ADDRESS, "GasData.owner is not the Ledger address"
    assert bytes.fromhex(SPONSORED_SENDER) in SPONSORED_GAS_COIN_TRANSFER_TX[:-49], "sender was lost"
    # 0x01 == Command::TransferObjects, objects = [GasCoin (0x00)], address = Input(0).
    assert b"\x01\x01\x00\x01\x00\x00" in SPONSORED_GAS_COIN_TRANSFER_TX, "TransferObjects([GasCoin]) missing"


def test_sponsored_gas_coin_transfer_not_clear_signed(
    backend, scenario_navigator, firmware, navigator
):
    _sanity_check_fixture()
    client = Client(backend, use_block_protocol=True)

    def apdu_task():
        return client.sign_tx(
            path=PATH, transaction=SPONSORED_GAS_COIN_TRANSFER_TX, object_list=OBJECT_LIST
        )

    def nav_task():
        if firmware.device.startswith("nano"):
            navigator.navigate_and_compare(
                instructions=[NavInsID.RIGHT_CLICK, NavInsID.RIGHT_CLICK,
                              NavInsID.RIGHT_CLICK, NavInsID.BOTH_CLICK],
                timeout=10,
                test_case_name=scenario_navigator.test_name,
                path=scenario_navigator.screenshot_path,
                screen_change_before_first_instruction=True,
                screen_change_after_last_instruction=False,
            )
        else:
            # Clear signing failed -> dismiss the "Enable Blind signing" screen.
            navigator.navigate([NavInsID.USE_CASE_CHOICE_REJECT],
                               screen_change_before_first_instruction=False,
                               screen_change_after_last_instruction=False)

    def check_result(result):
        pytest.fail(
            "a sponsored transaction that transfers the gas coin must not be "
            "clear-signed: the sponsor's coin would be shown as sent by the sender"
        )

    with pytest.raises(ExceptionRAPDU) as e:
        run_apdu_and_nav_tasks_concurrently(apdu_task, nav_task, check_result)

    assert len(e.value.data) == 0
