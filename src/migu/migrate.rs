//! Copies settings from an installed upstream rustudio, when the person asks.
//!
//! Nothing in rustudio's folders is changed. Only the files listed here are
//! read, so sign-in data, API keys, tokens and addon permissions stay behind,
//! and so does any new file upstream adds later. The copy runs before settings
//! load: the window only leaves a note and restarts, so a running session can't
//! write its own settings over the imported ones.

#[cfg(not(any(target_arch = "wasm32", target_os = "android", target_os = "ios")))]
mod desktop {
    use rustudio_core::{brand, paths};
    use std::path::{Path, PathBuf};
    use std::sync::Mutex;

    /// Settings with no secrets in them.
    const CONFIG_FILES: &[&str] = &[
        "rustudio-settings.json",
        "studio-settings.json",
        "shortcuts.json",
        "plugin-shortcuts.json",
        "layout.json",
        "start_page.json",
        "templates.json",
        "toolbox.json",
        "file-sync.json",
        "asset_manager.json",
        "anim_editor_settings.json",
        "devices.json",
        "user-game-settings.json",
        "mobile_layout.json",
        "mobile_virtual_keyboard.json",
        "desktop_virtual_keyboard.json",
    ];
    /// Themes are addons, so `addons` brings both.
    const DATA_DIRS: &[&str] = &["addons", "skills", "templates"];

    const PENDING: &str = "import-rustudio.pending";
    const ANSWERED: &str = "import-rustudio.answered";

    /// One program's config and data folders.
    struct Home {
        config: PathBuf,
        data: PathBuf,
    }

    impl Home {
        fn of(dir: &str) -> Self {
            Self { config: paths::config().join(dir), data: paths::data().join(dir) }
        }

        fn has_anything(&self) -> bool {
            CONFIG_FILES.iter().any(|f| self.config.join(f).is_file())
                || DATA_DIRS.iter().any(|d| std::fs::read_dir(self.data.join(d)).is_ok_and(|mut r| r.next().is_some()))
        }
    }

    #[derive(Default)]
    struct Report {
        copied: Vec<String>,
        kept: usize,
        failed: Vec<String>,
    }

    /// Settings files replace ours (ours is kept as `*.before-import`); inside
    /// the folders a file that already exists is left alone.
    fn import(from: &Home, to: &Home) -> Report {
        let mut r = Report::default();
        for name in CONFIG_FILES {
            let (src, dst) = (from.config.join(name), to.config.join(name));
            if !is_plain_file(&src) {
                continue;
            }
            let copy = || {
                std::fs::create_dir_all(&to.config)?;
                if dst.exists() {
                    std::fs::rename(&dst, to.config.join(format!("{name}.before-import")))?;
                }
                std::fs::copy(&src, &dst)
            };
            match copy() {
                Ok(_) => r.copied.push((*name).into()),
                Err(e) => r.failed.push(format!("{}: {e}", src.display())),
            }
        }
        for name in DATA_DIRS {
            let mut files = 0;
            copy_tree(&from.data.join(name), &to.data.join(name), &mut files, &mut r);
            if files > 0 {
                r.copied.push(format!("{name} ({files} files)"));
            }
        }
        r
    }

    fn is_plain_file(p: &Path) -> bool {
        std::fs::symlink_metadata(p).is_ok_and(|m| m.is_file())
    }

    /// Links are skipped: they can point anywhere, or back at a parent.
    fn copy_tree(src: &Path, dst: &Path, files: &mut usize, r: &mut Report) {
        let Ok(entries) = std::fs::read_dir(src) else { return };
        for e in entries.flatten() {
            let (from, to) = (e.path(), dst.join(e.file_name()));
            let Ok(kind) = e.file_type() else { continue };
            if kind.is_dir() {
                copy_tree(&from, &to, files, r);
            } else if kind.is_file() {
                if to.exists() {
                    r.kept += 1;
                    continue;
                }
                match std::fs::create_dir_all(dst).and_then(|()| std::fs::copy(&from, &to)) {
                    Ok(_) => *files += 1,
                    Err(e) => r.failed.push(format!("{}: {e}", from.display())),
                }
            }
        }
    }

    fn summary(from: &Home, r: &Report) -> String {
        let mut s = String::new();
        if r.copied.is_empty() && r.failed.is_empty() {
            s.push_str(&format!("Nothing to import from {} or {}.\n", from.config.display(), from.data.display()));
        }
        for c in &r.copied {
            s.push_str(&format!("copied  {c}\n"));
        }
        if r.kept > 0 {
            s.push_str(&format!("kept    {} files MiguStudio already had\n", r.kept));
        }
        for f in &r.failed {
            s.push_str(&format!("FAILED  {f}\n"));
        }
        s.push_str("Your Roblox sign-in, API keys and addon permissions are not copied.\n");
        s
    }

    fn write_note(home: &Home, name: &str, text: &str) -> std::io::Result<()> {
        std::fs::create_dir_all(&home.config)?;
        std::fs::write(home.config.join(name), text)
    }

    /// `--import-rustudio`.
    pub fn import_now() -> String {
        let (from, to) = (Home::of(brand::UPSTREAM_DIR), Home::of(brand::DIR));
        let text = summary(&from, &import(&from, &to));
        let _ = std::fs::remove_file(to.config.join(PENDING));
        let _ = write_note(&to, ANSWERED, &text);
        text
    }

    /// Start-up: does the import the person chose before restarting.
    pub fn finish_pending() {
        if Home::of(brand::DIR).config.join(PENDING).is_file() {
            eprint!("{}", import_now());
        }
    }

    enum Offer {
        Unknown,
        Hidden,
        Shown,
        Failed(String),
    }
    static OFFER: Mutex<Offer> = Mutex::new(Offer::Unknown);

    /// The first-run question. True once: restart now to import.
    pub fn offer_ui(ctx: &egui::Context, harness: &crate::app::Harness) -> bool {
        let Ok(mut offer) = OFFER.lock() else { return false };
        let home = || Home::of(brand::DIR);
        if matches!(*offer, Offer::Unknown) {
            let answered = [ANSWERED, PENDING].iter().any(|n| home().config.join(n).exists());
            let ask = harness.plain() && !harness.run.no_ui && !rustudio_core::deterministic();
            *offer = if ask && !answered && Home::of(brand::UPSTREAM_DIR).has_anything() { Offer::Shown } else { Offer::Hidden };
        }
        if matches!(*offer, Offer::Hidden) {
            return false;
        }
        let (mut import, mut skip) = (false, false);
        egui::Window::new("Bring your rustudio settings?")
            .id(egui::Id::new("migu_import_offer"))
            .collapsible(false)
            .resizable(false)
            .order(egui::Order::Foreground)
            .anchor(egui::Align2::CENTER_CENTER, egui::Vec2::ZERO)
            .default_width(400.0)
            .show(ctx, |ui| {
                ui.set_max_width(400.0);
                ui.label("MiguStudio found settings from rustudio on this computer. It can copy your settings, shortcuts, layout, themes, addons, skills and templates.");
                ui.add_space(6.0);
                ui.weak("rustudio itself is not changed. You will need to sign in to Roblox again, and API keys and addon permissions are not copied.");
                if let Offer::Failed(e) = &*offer {
                    ui.add_space(6.0);
                    ui.colored_label(rustudio_engine::theme::error(), e);
                }
                ui.add_space(10.0);
                ui.horizontal(|ui| {
                    import = ui.button("Copy and restart").clicked();
                    skip = ui.button("Start fresh").clicked();
                });
            });
        if !import && !skip {
            return false;
        }
        let note = if import { PENDING } else { ANSWERED };
        match write_note(&home(), note, "") {
            Ok(()) => {
                *offer = Offer::Hidden;
                import
            }
            Err(e) => {
                *offer = Offer::Failed(format!("Couldn't write to {}: {e}", home().config.display()));
                false
            }
        }
    }

    #[cfg(test)]
    mod tests {
        use super::*;

        fn homes(tag: &str) -> (PathBuf, Home, Home) {
            let root = std::env::temp_dir().join(format!("migu-import-{tag}-{}", std::process::id()));
            let _ = std::fs::remove_dir_all(&root);
            let home = |n: &str| Home { config: root.join("config").join(n), data: root.join("data").join(n) };
            (root.clone(), home("rustudio"), home("migustudio"))
        }

        fn put(p: PathBuf, text: &str) {
            std::fs::create_dir_all(p.parent().unwrap()).unwrap();
            std::fs::write(p, text).unwrap();
        }

        #[test]
        fn copies_settings_and_leaves_secrets_and_the_original() {
            let (root, from, to) = homes("secrets");
            assert!(!from.has_anything());
            put(from.config.join("rustudio-settings.json"), "{\"a\":1}");
            put(from.data.join("addons/mine/addon.toml"), "theirs");
            put(from.data.join("skills/x/SKILL.md"), "skill");
            for secret in ["account.toml", "roblox-cookie", "local-secrets.json", "assistant_byok.json", "mcp.json", "addon-permissions.json", "secrets/key"] {
                put(from.config.join(secret), "SECRET");
            }
            assert!(from.has_anything());
            let r = import(&from, &to);
            assert!(r.failed.is_empty(), "{:?}", r.failed);
            assert_eq!(std::fs::read_to_string(to.config.join("rustudio-settings.json")).unwrap(), "{\"a\":1}");
            assert!(to.data.join("skills/x/SKILL.md").is_file());
            let names: Vec<_> = std::fs::read_dir(&to.config).unwrap().flatten().map(|e| e.file_name()).collect();
            assert_eq!(names, ["rustudio-settings.json"], "only listed files");
            assert!(from.config.join("rustudio-settings.json").is_file() && from.config.join("account.toml").is_file());
            std::fs::remove_dir_all(root).unwrap();
        }

        #[test]
        fn never_loses_what_migustudio_already_has() {
            let (root, from, to) = homes("keep");
            put(from.config.join("shortcuts.json"), "new");
            put(to.config.join("shortcuts.json"), "old");
            put(from.data.join("addons/a/x"), "theirs");
            put(to.data.join("addons/a/x"), "mine");
            let r = import(&from, &to);
            assert_eq!(r.kept, 1);
            assert_eq!(std::fs::read_to_string(to.config.join("shortcuts.json")).unwrap(), "new");
            assert_eq!(std::fs::read_to_string(to.config.join("shortcuts.json.before-import")).unwrap(), "old");
            assert_eq!(std::fs::read_to_string(to.data.join("addons/a/x")).unwrap(), "mine");
            std::fs::remove_dir_all(root).unwrap();
        }
    }
}

#[cfg(not(any(target_arch = "wasm32", target_os = "android", target_os = "ios")))]
pub use desktop::{finish_pending, import_now, offer_ui};

/// Phones and browsers don't let one app read another's files.
#[cfg(any(target_arch = "wasm32", target_os = "android", target_os = "ios"))]
mod sandboxed {
    pub fn import_now() -> String {
        "Importing from rustudio is only possible on a computer.\n".into()
    }
    pub fn finish_pending() {}
    pub fn offer_ui(_: &egui::Context, _: &crate::app::Harness) -> bool {
        false
    }
}
#[cfg(any(target_arch = "wasm32", target_os = "android", target_os = "ios"))]
pub use sandboxed::{finish_pending, import_now, offer_ui};
