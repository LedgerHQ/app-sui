use ledger_device_sdk::nvm::*;

const SETTINGS_SIZE: usize = 10;
// `nvm_data!` is necessary to store the object in NVM and not in RAM
ledger_device_sdk::nvm_data! {
    static mut SETTINGS: AtomicStorage<[u8; SETTINGS_SIZE]> = AtomicStorage::new(&[0u8; 10]);
}

const BLINDSIGN_IX: usize = 0;

#[derive(Clone, Copy)]
pub struct Settings;

impl Default for Settings {
    fn default() -> Self {
        Settings
    }
}

impl Settings {
    /// Returns mutable access to the raw persisted settings storage, for `nvm_settings`.
    ///
    /// # Safety
    /// No other reference to the storage may be in use while the returned one is: call it
    /// once, when the settings screen is built, and do not read the storage through another
    /// reference while that screen is shown.
    #[inline(never)]
    pub unsafe fn get_mut(&mut self) -> &'static mut AtomicStorage<[u8; SETTINGS_SIZE]> {
        let data = &raw mut SETTINGS;
        // SAFETY: the pointer to the static is valid and aligned, and the caller guarantees
        // that no other reference to the storage is in use while the returned one is.
        unsafe { (*data).get_mut() }
    }

    #[inline(never)]
    pub fn get_blind_sign(&self) -> bool {
        let data = &raw const SETTINGS;
        let settings = unsafe { (*data).get_ref() };
        settings.get_ref()[BLINDSIGN_IX] == 1
    }

    // The inline(never) is important. Otherwise weird segmentation faults happen on speculos.
    #[inline(never)]
    pub fn set_blind_sign(&mut self, enabled: bool) {
        let data = &raw mut SETTINGS;
        let settings = unsafe { (*data).get_mut() };
        let mut switch_values: [u8; SETTINGS_SIZE] = *settings.get_ref();
        if enabled {
            switch_values[BLINDSIGN_IX] = 1;
        } else {
            switch_values[BLINDSIGN_IX] = 0;
        }
        settings.update(&switch_values);
    }
}
