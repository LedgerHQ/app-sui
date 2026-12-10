# Security regressions for PROVIDE_TRUSTED_DYNAMIC_DESCRIPTOR.
#
# 1. Domain binding. The SDK verifies the descriptor's signature against the
#    COIN_META key, which every app taking dynamic token descriptors shares, and
#    leaves version, app name and SLIP-44 coin type unchecked; SDK versions before
#    1.48.1 left the structure type unchecked too. A descriptor signed for another
#    app's token, or for another structure, was therefore accepted and installed as
#    a Sui token. Each case below changes one domain field of an otherwise valid
#    descriptor and must be refused with TLV_ERROR_OFFSET + TlvError::HandlerFailed.
#    Without the check the APDU succeeds and no exception is raised.
#
# 2. Empty TUID module or struct name. A Move identifier is never empty; such a
#    TUID must be refused with TlvError::HandlerFailed.
#
# 3. Overlong package address. The TUID's package address was only checked for
#    being too short; a hex address longer than 32 bytes reached copy_from_slice
#    and panicked the app. It must be refused with TlvError::LengthOverflow.

import pytest

from application_client.client import Client
from ragger.error import ExceptionRAPDU

TLV_LENGTH_OVERFLOW = 0x7002  # TLV_ERROR_OFFSET + TlvError::LengthOverflow
TLV_HANDLER_FAILED = 0x7004  # TLV_ERROR_OFFSET + TlvError::HandlerFailed

DEEP_ADDRESS = "0xdeeb7a4662eec9f2f3def03fb937a663dddaa2e215b8078a284d026b7946c270"


@pytest.mark.parametrize("overrides", [
    {"app": "Aptos"},
    {"app": "sui"},
    {"coin_type": 0x8000027D},  # Aptos, SLIP-44 637
    {"coin_type": 0x80000310_00},  # 5 bytes, not a u32
    {"version": 2},
    {"structure_type": 0x91},
    {"structure_type": 0x190},  # its low byte is 0x90
], ids=["app_aptos", "app_lowercase", "coin_type_aptos", "coin_type_overlong", "version_2",
        "structure_type_0x91", "structure_type_0x190"])
def test_provide_dynamic_descriptor_foreign_domain_rejected(backend, firmware, overrides):
    client = Client(backend, use_block_protocol=True)

    with pytest.raises(ExceptionRAPDU) as e:
        client.provide_dynamic_token("DEEP", 6, DEEP_ADDRESS, "deep", "DEEP", **overrides)

    assert e.value.status == TLV_HANDLER_FAILED


# Positive control: the unhardened SLIP-44 coin type is accepted too, so the
# rejections above are due to the field each one changes.
def test_provide_dynamic_descriptor_unhardened_coin_type_accepted(backend, firmware):
    client = Client(backend, use_block_protocol=True)
    client.provide_dynamic_token("DEEP", 6, DEEP_ADDRESS, "deep", "DEEP", coin_type=784)


@pytest.mark.parametrize("module,struct", [("", "DEEP"), ("deep", "")], ids=["empty_module", "empty_struct"])
def test_provide_dynamic_descriptor_empty_tuid_name_rejected(backend, firmware, module, struct):
    client = Client(backend, use_block_protocol=True)

    with pytest.raises(ExceptionRAPDU) as e:
        client.provide_dynamic_token("DEEP", 6, DEEP_ADDRESS, module, struct)

    assert e.value.status == TLV_HANDLER_FAILED


def test_provide_dynamic_descriptor_overlong_package_rejected(backend, firmware):
    client = Client(backend, use_block_protocol=True)

    # 33 bytes: one more than a Sui address.
    overlong_address = DEEP_ADDRESS + "00"

    with pytest.raises(ExceptionRAPDU) as e:
        client.provide_dynamic_token("DEEP", 6, overlong_address, "deep", "DEEP")

    assert e.value.status == TLV_LENGTH_OVERFLOW
