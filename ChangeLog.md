# Change Log

## 1.6.2
* Refuse to clear-sign a sponsored transaction that transfers the gas coin
* Refuse dynamic token descriptors not issued for Sui (structure type, app name, coin type, version), an over-long token package address, and an empty token module or struct name
* Swap: require the dynamic token descriptor's decimals to match the Exchange coin configuration
* Swap: refuse amounts and fees that do not fit in 64 bits instead of truncating them
* Fix SIP-58 transfer amount counting a split withdrawal twice when the rest of it is redeemed
* Update the Rust SDK to 1.48.1

## 1.6.1
* Build with the built-in Rust targets (`thumbv6m-none-eabi` for Nano X, `thumbv8m.main-none-eabi` for the other devices) instead of custom target specifications
* Update the Rust SDK to 1.47.1 and the Rust nightly to 2026-09-15

## 1.6.0
* Clear-sign Hashi (Sui-native Bitcoin bridge) transactions on mainnet and testnet: hBTC withdrawal to a Bitcoin address (P2WPKH or P2TR), withdrawal cancel and deposit registration
* Refuse Hashi transactions in swap mode
* Add mainnet hBTC to the known coins

## 1.5.9
* Fix SIP-58 address-balance transfers rejected as unknown transaction (`coin::redeem_funds`)

## 1.2.4
* Fix bug that causes a panic when an incomplete command is sent

## 1.2.2
* Use 'Ledger by P2P' instead of Ledger validator address when staking

## 1.2.1
* Fix for heap memory exception when signing transactions with many inputs

## 1.2.0
* Update hardcoded known coins

## 1.1.0
* Add swap token support

## 1.0.0
* Add token support
* Add stacking support

## 0.2.7
* Fix bug in swap `check_address` fn

## 0.2.6
* Change address size (64 => 66) in swap params
* Fix BE dpath endianness in swap params

## 0.2.5
* Fix displaying of UI warning in swap mode

## 0.2.4
* Add swap support
* Bump SDK version

## 0.2.1

* Update SDK
* Allow the app to auto lock for PIN, and show screensaver.
* Make the settings persist across app restarts.

## 0.2.0

There are now separate APDUs for getting public keys with an without prompts.

## 0.1.1

Restore prompting on device when getting public keys / addresses.

## 0.1.0

First version with changes in response to audit.
