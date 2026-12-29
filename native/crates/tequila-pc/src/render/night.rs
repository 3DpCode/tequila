//! Which rooms of the city's buildings are lit at night: the word the programs that draw windows read (`larp-shader`, `emit/window_rooms.rs`; the
//! pack has them so). The option `night_lights` (`LARP_NIGHT_LIGHTS`), on by itself; it can be switched while the game runs.
//!
//! As the title has it nearly every room near by is lit, and others than from afar. With the option on about fifteen of a hundred are, the same ones
//! near and far, and others the next night. The engine's side says once a frame which night it is ([`crate::engine::night_lights`]); until it has, and
//! where it cannot, the windows are as the title has them.
//!
//! (crsN's Nightlight Fix, git.gtahub.st/crsN/crsn-nightlight-fix, `3b2cce9`, by way of Hustler and LarpSandwich Native; GPL-3.0-or-later.)
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering::Relaxed};

/// `larp_shader::emit::window_rooms::USER_WINDOW_NIGHT`.
pub(super) const ROOMS: u32 = 0x113;

/// So many of a hundred ordinary rooms are lit, in the bits of the word where the programs look for it. (crsN's number.)
const SHARE: u32 = 15 << 17;
/// The share that leaves everything as the title has it.
const TITLES: u32 = 127 << 17;
/// What is said once a frame: the night's number (bits 0 to 16), and how far it has fallen (24 to 31, 0 by day).
const SAID: u32 = 0xff01_ffff;

static ON: AtomicBool = AtomicBool::new(true);
static NOW: AtomicU32 = AtomicU32::new(TITLES);

pub(crate) fn on() -> bool {
    ON.load(Relaxed)
}

pub(crate) fn set(on: bool) {
    ON.store(on, Relaxed);
}

/// The engine's clock says so; `None`: there is no world with a clock, or the option is off.
pub(crate) fn say(night: Option<u32>) {
    NOW.store(with_share(night), Relaxed);
}

fn with_share(night: Option<u32>) -> u32 {
    night.map_or(TITLES, |night| night & SAID | SHARE)
}

/// What the programs read.
#[inline]
pub(super) fn word() -> u32 {
    if on() { NOW.load(Relaxed) } else { TITLES }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_share_of_rooms_stands_beside_what_the_clock_says() {
        assert_eq!(with_share(Some(0)), 0x001e_0000);
        assert_eq!(with_share(Some(0x80ff_ffff)), 0x801f_ffff);
        let word = with_share(Some(0xff01_2345));
        assert_eq!((word >> 24, word >> 17 & 0x7f, word & 0x1_ffff), (255, 15, 0x1_2345));
        assert_eq!(with_share(None) >> 17 & 0x7f, 127);
    }
}
