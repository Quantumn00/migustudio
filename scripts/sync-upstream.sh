#!/usr/bin/env bash
# Merge upstream rustudio into MiguStudio (docs/MIGUSTUDIO.md).

# Usage:
#   ./scripts/sync-upstream.sh              # fetch + merge upstream/main + check wasm32
#   ./scripts/sync-upstream.sh --check      # fetch + preview incoming commits without merging
#   ./scripts/sync-upstream.sh <ref>        # merge a specific upstream tag/branch (e.g. v0.8.0)

set -euo pipefail

cd "$(dirname "$0")/.."

UPSTREAM_URL="https://github.com/rustudio-org/rustudio.git"
if ! git remote get-url upstream >/dev/null 2>&1; then
    echo "Adding 'upstream' remote -> ${UPSTREAM_URL}"
    git remote add upstream "${UPSTREAM_URL}"
fi

echo "Fetching upstream..."
git config rerere.enabled true
# Upstream's v* tags stay out of this repository; fetch one by name to merge it.
git fetch --no-tags upstream main
if [[ "${1:-}" == v* ]]; then git fetch --no-tags upstream "refs/tags/$1:refs/upstream-tags/$1"; set -- "refs/upstream-tags/$1"; fi

if [[ "${1:-}" == "--check" ]]; then
    echo ""
    echo "Incoming commits from upstream/main:"
    git log --oneline HEAD..upstream/main
    echo ""
    echo "Files touched by upstream since last merge:"
    git diff --stat "$(git merge-base HEAD upstream/main)"..upstream/main | tail -n 20
    exit 0
fi

TARGET="${1:-upstream/main}"

if ! git diff --quiet || ! git diff --cached --quiet; then
    echo "ERROR: Working tree has uncommitted changes. Commit or stash first." >&2
    exit 1
fi

echo "Merging ${TARGET} into $(git rev-parse --abbrev-ref HEAD)..."
if ! git merge --no-edit "${TARGET}"; then
    echo ""
    echo "Merge paused on conflicts in:"
    git diff --name-only --diff-filter=U
    echo ""
    echo "Web/mobile adaptations live mostly in:"
    echo "  - crates/rustudio-web/, web/, scripts/"
    echo "  - src/wasm_stubs.rs, crates/rustudio-player/src/wasm_stubs.rs"
    echo "  - src/mobile_ui.rs, crates/rustudio-core/src/studio_vfs.rs"
    echo "If only the name differs, take upstream's side: tools/migu/rebrand.py renames it again."
    echo "Resolve conflicts, run 'git commit', then verify with:"
    echo "  cargo check --target wasm32-unknown-unknown --manifest-path crates/rustudio-web/Cargo.toml"
    exit 2
fi

python3 tools/migu/rebrand.py || echo "Fix the addresses above, then commit."
echo "Checking wasm32-unknown-unknown build..."
cargo check --target wasm32-unknown-unknown --manifest-path crates/rustudio-web/Cargo.toml
echo "Sync complete! Run ./scripts/build-web-release.sh when ready to rebuild web/dist."
