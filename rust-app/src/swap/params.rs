use arrayvec::{ArrayString, ArrayVec};
use core::convert::{TryFrom, TryInto};
use core::mem;
use core::str;

use crate::parser::common::{CoinType, SuiAddressRaw, SUI_COIN_DECIMALS, SUI_COIN_TYPE};
use crate::swap::Error;
use crate::ui::common::coin_type_from_ticker;
use crate::utils::MAX_COIN_DECIMALS;

// Max SUI address str length is 32*2
const SUI_ADDRESS_STR_LENGTH: usize = 64;
const SUI_ADDRESS_PREFIX_STR_LENGTH: usize = 2;
const SUI_PREFIXED_ADDRESS_STR_LENGTH: usize =
    SUI_ADDRESS_STR_LENGTH + SUI_ADDRESS_PREFIX_STR_LENGTH;
const MAX_BIP32_PATH_LENGTH: usize = 5;
const BIP32_PATH_SEGMENT_LEN: usize = mem::size_of::<u32>();

// Should be enough for any coin ticker
#[cfg(not(ledger_device = "nanox"))]
pub const MAX_SWAP_TICKER_LENGTH: usize = 15;
// Limit stack usage on Nano X
#[cfg(ledger_device = "nanox")]
pub const MAX_SWAP_TICKER_LENGTH: usize = 8;
// ticker length + ticker + decimals
const COIN_CONFIG_BUF_SIZE: usize = 1 + MAX_SWAP_TICKER_LENGTH + 1;

mod custom {
    use super::COIN_CONFIG_BUF_SIZE;
    use super::SUI_PREFIXED_ADDRESS_STR_LENGTH;
    use ledger_device_sdk::libcall;

    pub type CheckAddressParams =
        libcall::swap::CheckAddressParams<COIN_CONFIG_BUF_SIZE, SUI_PREFIXED_ADDRESS_STR_LENGTH>;

    pub type PrintableAmountParams =
        libcall::swap::PrintableAmountParams<COIN_CONFIG_BUF_SIZE, SUI_PREFIXED_ADDRESS_STR_LENGTH>;

    pub type CreateTxParams =
        libcall::swap::CreateTxParams<COIN_CONFIG_BUF_SIZE, SUI_PREFIXED_ADDRESS_STR_LENGTH>;
}

#[derive(Debug)]
pub struct CheckAddressParams {
    pub dpath: ArrayVec<u32, MAX_BIP32_PATH_LENGTH>,
    pub ref_address: SuiAddressRaw,
}

impl TryFrom<&custom::CheckAddressParams> for CheckAddressParams {
    type Error = Error;

    fn try_from(params: &custom::CheckAddressParams) -> Result<Self, Self::Error> {
        let mut dpath = ArrayVec::from([0u32; MAX_BIP32_PATH_LENGTH]);
        let dpath_len = unpack_path(
            &params.dpath[..params.dpath_len * BIP32_PATH_SEGMENT_LEN],
            &mut dpath,
        )?;
        dpath.truncate(dpath_len);

        let ref_address = address_from_hex_cstr(params.ref_address.as_ptr())?;

        Ok(CheckAddressParams { dpath, ref_address })
    }
}

#[derive(Debug)]
pub struct CoinConfig {
    pub ticker: ArrayString<MAX_SWAP_TICKER_LENGTH>,
    pub decimals: u8,
}

impl CoinConfig {
    pub fn try_from_bytes(buf: &[u8]) -> Result<Option<Self>, Error> {
        if buf.is_empty() {
            return Ok(None);
        }

        // Decoding ticker
        let ticker_len = buf[0] as usize;
        let buf = &buf[1..];

        if ticker_len > MAX_SWAP_TICKER_LENGTH || ticker_len > buf.len() {
            return Err(Error::BadCoinConfigTicker);
        }

        let ticker_bytes = &buf[..ticker_len];
        let ticker_str = str::from_utf8(ticker_bytes).map_err(|_| Error::BadCoinConfigTicker)?;
        let ticker = ArrayString::from(ticker_str).map_err(|_| Error::BadCoinConfigTicker)?;

        // Decoding decimals
        let buf = &buf[ticker_len..];
        // Decimals is the last byte in the buffer without encoded length
        if buf.len() != 1 {
            return Err(Error::DecodeCoinConfig);
        }
        let decimals = buf[0];

        // The Exchange app supplies this unvalidated. Above MAX_COIN_DECIMALS the
        // divisor used to render the amount wraps, and from 10^64 it wraps to zero,
        // so a single out-of-range byte would panic the libcall.
        if decimals > MAX_COIN_DECIMALS {
            return Err(Error::DecodeCoinConfig);
        }

        Ok(Some(CoinConfig { ticker, decimals }))
    }
}

/// Exchange passes amounts as right-aligned big-endian buffers of up to 128 bits.
/// Sui amounts are u64, so a value with any non-zero byte above the low 8 cannot be
/// represented and must be refused rather than reduced mod 2^64.
fn u64_from_be_padded(buf: &[u8]) -> Option<u64> {
    let split = buf.len().checked_sub(mem::size_of::<u64>())?;
    let (hi, lo) = buf.split_at(split);
    if hi.iter().any(|&b| b != 0) {
        return None;
    }
    Some(u64::from_be_bytes(lo.try_into().ok()?))
}

#[derive(Debug)]
pub struct PrintableAmountParams {
    pub coin_config: Option<CoinConfig>,
    pub is_fee: bool,
    pub amount: u64,
}

impl TryFrom<&custom::PrintableAmountParams> for PrintableAmountParams {
    type Error = Error;

    fn try_from(params: &custom::PrintableAmountParams) -> Result<Self, Self::Error> {
        let coin_config =
            CoinConfig::try_from_bytes(&params.coin_config[..params.coin_config_len])?;
        let amount = u64_from_be_padded(&params.amount).ok_or(Error::WrongAmountLength)?;
        let is_fee = params.is_fee;

        Ok(PrintableAmountParams {
            coin_config,
            amount,
            is_fee,
        })
    }
}

#[derive(Debug)]
pub struct TxParams {
    pub amount: u64,
    pub fee: u64,
    pub destination_address: SuiAddressRaw,
    pub coin_type: CoinType,
    pub gas_from_address_balance: bool,
    /// Received-side only: the transferred coin *is* the gas coin, so `amount` is a
    /// pre-gas upper bound rather than what the recipient actually gets
    /// (B2CA-2793 follow-up finding 2). Always false on the expected side -- an
    /// Exchange quote is an exact figure, never a send-max.
    pub includes_gas_coin: bool,
    pub expected_ticker: ArrayString<MAX_SWAP_TICKER_LENGTH>,
    /// Decimals Exchange used to show the amount, from its coin config. Must match
    /// the dynamic descriptor's magnitude when the coin is resolved through one.
    pub expected_decimals: u8,
}

impl Default for TxParams {
    fn default() -> Self {
        Self {
            amount: 0,
            fee: 0,
            destination_address: SuiAddressRaw::default(),
            coin_type: SUI_COIN_TYPE,
            gas_from_address_balance: false,
            includes_gas_coin: false,
            expected_ticker: ArrayString::new(),
            expected_decimals: SUI_COIN_DECIMALS,
        }
    }
}

impl TryFrom<&custom::CreateTxParams> for TxParams {
    type Error = Error;

    fn try_from(params: &custom::CreateTxParams) -> Result<Self, Self::Error> {
        let amount = u64_from_be_padded(&params.amount).ok_or(Error::WrongAmountLength)?;

        let fee = u64_from_be_padded(&params.fee_amount).ok_or(Error::WrongFeeLength)?;

        let destination_address = address_from_hex_cstr(params.dest_address.as_ptr())?;

        let coin_config =
            CoinConfig::try_from_bytes(&params.coin_config[..params.coin_config_len])?;

        let (coin_type, expected_ticker, expected_decimals) = match coin_config.as_ref() {
            None => (SUI_COIN_TYPE, ArrayString::new(), SUI_COIN_DECIMALS),
            Some(cc) => (coin_type_from_ticker(&cc.ticker), cc.ticker, cc.decimals),
        };

        let gas_from_address_balance =
            params.dest_address_extra_id_len > 0 && params.dest_address_extra_id[0] != 0;

        Ok(TxParams {
            amount,
            fee,
            destination_address,
            coin_type,
            gas_from_address_balance,
            includes_gas_coin: false,
            expected_ticker,
            expected_decimals,
        })
    }
}

fn unpack_path(buf: &[u8], out_path: &mut [u32]) -> Result<usize, Error> {
    if !buf.len().is_multiple_of(BIP32_PATH_SEGMENT_LEN) {
        return Err(Error::DecodeDPathError);
    }
    let segments = buf.len() / BIP32_PATH_SEGMENT_LEN;
    if segments > out_path.len() {
        return Err(Error::DecodeDPathError);
    }
    for (i, v) in out_path.iter_mut().enumerate().take(segments) {
        let idx = i * BIP32_PATH_SEGMENT_LEN;
        *v = u32::from_be_bytes([buf[idx], buf[idx + 1], buf[idx + 2], buf[idx + 3]]);
    }
    Ok(segments)
}

// For some reason heavy inlining + lto cause UB here, so we disable it
#[inline(never)]
fn address_from_hex_cstr(c_str: *const u8) -> Result<SuiAddressRaw, Error> {
    // Calculate C-string length in the buffer
    let mut str_len = 0;
    while str_len < SUI_PREFIXED_ADDRESS_STR_LENGTH {
        let b = unsafe { *c_str.add(str_len) };
        if b == b'\0' {
            break;
        }
        str_len += 1;
    }
    if str_len != SUI_PREFIXED_ADDRESS_STR_LENGTH {
        return Err(Error::BadAddressLength);
    }

    let str = unsafe { core::slice::from_raw_parts(c_str, str_len) };

    // Trim zero terminator and '0x' prefix
    let str = &str[SUI_ADDRESS_PREFIX_STR_LENGTH..SUI_PREFIXED_ADDRESS_STR_LENGTH];

    let mut address = SuiAddressRaw::default();
    hex::decode_to_slice(str, &mut address).map_err(|_| Error::BadAddressHex)?;

    Ok(address)
}
