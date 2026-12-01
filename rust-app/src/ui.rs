use ledger_device_sdk::include_gif;
use ledger_device_sdk::nbgl::*;

#[cfg(any(ledger_device = "nanosplus", ledger_device = "nanox"))]
pub const APP_ICON_HOME: NbglGlyph =
    NbglGlyph::from_include(include_gif!("home_nano_nbgl.png", NBGL));
#[cfg(any(
    ledger_device = "stax",
    ledger_device = "flex",
    ledger_device = "apex_p"
))]
pub const APP_ICON_HOME: NbglGlyph = APP_ICON;
#[cfg(any(ledger_device = "nanosplus", ledger_device = "nanox"))]
pub const APP_ICON: NbglGlyph = NbglGlyph::from_include(include_gif!("sui-small.gif", NBGL));
#[cfg(ledger_device = "apex_p")]
pub const APP_ICON: NbglGlyph = NbglGlyph::from_include(include_gif!("sui_48x48.png", NBGL));
#[cfg(any(ledger_device = "stax", ledger_device = "flex"))]
pub const APP_ICON: NbglGlyph = NbglGlyph::from_include(include_gif!("sui_64x64.gif", NBGL));

pub mod nbgl;
pub use nbgl::*;
pub mod bech32;
pub mod common;
