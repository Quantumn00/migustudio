//! MiguStudio's identity: every name, folder, ID and address that differs from
//! upstream rustudio lives here. MiguStudio is a modified version of rustudio
//! (<https://github.com/rustudio-org/rustudio>), GPL-3.0-only.
//!
//! It sits in the account crate because that is the bottom of the crate graph;
//! everything else reads it as `rustudio_core::brand`.
//!
//! Crate names, JNI symbols, `RUSTUDIO_*` variables, the addon global
//! `rustudio.*` and network names keep upstream's spelling on purpose: see
//! `docs/MIGUSTUDIO.md`. `tools/migu/rebrand.py --check` guards the rest.

/// The name people see.
pub const NAME: &str = "MiguStudio";

/// The command, and the folder under the data, config, state and cache roots.
pub const DIR: &str = "migustudio";

/// Upstream's folder: only read, and only when the person asks to import it.
pub const UPSTREAM_DIR: &str = "rustudio";

/// Desktop app id. Matches `migustudio.desktop` and its `StartupWMClass`.
pub const DESKTOP_ID: &str = DIR;

/// Android application ID and Apple bundle identifier.
pub const APP_ID: &str = "org.migustudio.app";

/// MiguStudio's own version. The Cargo workspace version stays upstream's
/// ([`ENGINE_VERSION`]), so an upstream release never conflicts with ours.
pub const VERSION: &str = "1.0.0-alpha.1";

/// The rustudio version this build is based on.
pub const ENGINE_VERSION: &str = env!("CARGO_PKG_VERSION");

/// Sent with web requests.
pub const USER_AGENT: &str = concat!("migustudio (rustudio ", env!("CARGO_PKG_VERSION"), ")");

/// Source code and releases.
pub const REPO_URL: &str = "https://github.com/Quantumn00/migustudio";
pub const RELEASES_URL: &str = "https://github.com/Quantumn00/migustudio/releases";
/// Release tags are `migu-v1.2.3`, so they never collide with upstream's `v1.2.3`.
pub const TAG_PREFIX: &str = "migu-";
/// GitHub's latest release: never a draft or a pre-release.
pub const UPDATE_FEED: &str = "https://api.github.com/repos/Quantumn00/migustudio/releases/latest";
/// The Android manifest attached to that release.
pub const ANDROID_UPDATE_FEED: &str =
    "https://github.com/Quantumn00/migustudio/releases/latest/download/android-latest.json";

/// Where MiguStudio comes from, for About and `--version`.
pub const UPSTREAM_URL: &str = "https://github.com/rustudio-org/rustudio";
pub const ORIGIN_NOTICE: &str =
    "A modified version of rustudio, changed since December 2026. Not made or supported by the rustudio project.";
pub const LICENSE_NOTICE: &str = "GPL-3.0-only. Comes with no warranty.";

/// MiguStudio runs no servers, so there is no default address for diagnostics
/// or for the public MCP relay. Nothing is sent unless the person sets one
/// (`RUSTUDIO_DEBUG_REPORT_URL`, `RUSTUDIO_MCP_RELAY_URL`).
pub const DIAGNOSTICS_URL: Option<&str> = None;
pub const MCP_RELAY_WS_URL: Option<&str> = None;

/// `MiguStudio 1.0.0 (rustudio 0.11.4)`.
pub fn version_line() -> String {
    format!("{NAME} {VERSION} ({UPSTREAM_DIR} {ENGINE_VERSION})")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn identity_is_separate_from_upstream() {
        assert_ne!(DIR, UPSTREAM_DIR);
        assert!(!APP_ID.contains("rustudio"));
        for url in [REPO_URL, RELEASES_URL, UPDATE_FEED, ANDROID_UPDATE_FEED] {
            assert!(!url.contains("rustudio-org") && !url.contains("rustudio.org"), "{url}");
        }
        assert!(version_line().contains(ENGINE_VERSION));
    }
}
