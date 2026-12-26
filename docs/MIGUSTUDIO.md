# MiguStudio

What differs from upstream rustudio, and how to keep the two in step.

## What is different

- **Name, icon and folders.** The command is `migustudio`; settings live in
  `migustudio` folders beside rustudio's, so both can be installed together.
- **No upstream servers.** Update checks read MiguStudio's own GitHub releases.
  Diagnostics are never sent: Send Debug Report copies or saves a file. MCP works
  locally; there is no public relay.
- **Versions.** MiguStudio has its own (`brand.rs`). `Cargo.toml` keeps the
  rustudio version it is based on. Release tags are `migu-v1.0.0`.

To use a server of your own, set `RUSTUDIO_DEBUG_REPORT_URL` or
`RUSTUDIO_MCP_RELAY_URL` (with `RUSTUDIO_MCP_PUBLIC_ORIGIN` if its public address differs).

## Coming from rustudio

On its first start MiguStudio offers to copy your settings, shortcuts, layout,
themes, addons, skills and templates, then restarts. Later, run
`migustudio --import-rustudio`. rustudio's folders are only read. Your Roblox
sign-in, API keys, tokens and addon permissions are not copied. A MiguStudio
settings file that gets replaced is kept as `*.before-import`.

## What keeps the name rustudio

Changing these would break something or make every upstream merge harder:

| Kept | Reason |
|---|---|
| Crate names, Rust paths, JNI symbols, the Java package | Internal; renaming conflicts with every merge |
| `RUSTUDIO_*` variables | Scripts and docs use them |
| The addon global `rustudio.*`, `min_rustudio`, ids like `rustudio.studio-dark` | Existing addons keep working |
| Network names, `RSTUI1:` codes, MCP tool names | Works with rustudio users and existing clients |
| Settings file names such as `rustudio-settings.json` | They can be copied as they are |
| `vendor/` | Third-party code |

## Where things are

| Path | What |
|---|---|
| `crates/rustudio-account/src/brand.rs` | Every name, folder, ID, version and address (`rustudio_core::brand`) |
| `src/migu/` | MiguStudio's own code; upstream files call it with one line |
| `assets/migu/` | Icon source, phone icons |
| `tools/migu/rebrand.py` | Applies the name to upstream files; `--check` in CI |
| `tools/migu/icons.py` | Makes every icon from one picture |

## Merging upstream

```sh
./scripts/sync-upstream.sh --check    # what is new
./scripts/sync-upstream.sh            # merge upstream/main
./scripts/sync-upstream.sh v0.11.5    # or one release
```

When a conflict is only about the name, take upstream's side: `rebrand.py` runs
after the merge and renames it again. It also lists any new upstream address,
which needs a decision by hand.
