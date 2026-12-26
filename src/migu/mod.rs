//! What MiguStudio adds on top of upstream rustudio. New code lives here and
//! upstream files call in with one line, which keeps upstream merges small.
//! See `docs/MIGUSTUDIO.md`.

pub mod migrate;

use rustudio_core::brand;
use rustudio_engine::theme;

/// `--version`, `--import-rustudio`, and an import chosen in the last session.
/// Runs before settings load. True: the command is done, start nothing.
#[cfg(not(target_arch = "wasm32"))]
pub fn early_command() -> bool {
    let first = std::env::args().nth(1).unwrap_or_default();
    match first.as_str() {
        "--version" | "-V" => {
            println!("{}", version_text());
            true
        }
        "--import-rustudio" => {
            print!("{}", migrate::import_now());
            true
        }
        _ => {
            migrate::finish_pending();
            false
        }
    }
}

fn version_text() -> String {
    format!(
        "{}\n{}\n{}\nSource: {}\nOriginal project: {}",
        brand::version_line(),
        brand::ORIGIN_NOTICE,
        brand::LICENSE_NOTICE,
        brand::REPO_URL,
        brand::UPSTREAM_URL,
    )
}

/// About: where MiguStudio comes from and its licence (GPL-3.0 sections 5a, 5d).
pub fn about_origin(ui: &mut egui::Ui) {
    let line = |text: String| egui::RichText::new(text).small().color(theme::text_dim());
    ui.add_space(8.0);
    ui.vertical_centered(|ui| {
        ui.label(line(format!("Based on {} {}", brand::UPSTREAM_DIR, brand::ENGINE_VERSION)));
        ui.label(line(brand::ORIGIN_NOTICE.into()));
        ui.label(line(brand::LICENSE_NOTICE.into()));
        ui.add_space(4.0);
        ui.hyperlink_to(egui::RichText::new("MiguStudio source code").small(), brand::REPO_URL);
        ui.hyperlink_to(egui::RichText::new("Original rustudio project").small(), brand::UPSTREAM_URL);
    });
}

#[cfg(test)]
mod tests {
    #[test]
    fn version_names_origin_and_licence() {
        let v = super::version_text();
        for part in ["MiguStudio", "rustudio-org/rustudio", "GPL-3.0-only", "no warranty", "modified version"] {
            assert!(v.contains(part), "{part} missing: {v}");
        }
    }
}
