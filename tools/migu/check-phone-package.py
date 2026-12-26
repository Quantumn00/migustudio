#!/usr/bin/env python3
"""Check a built MiguStudio APK or IPA: right ID, right parts, licence inside.

    tools/migu/check-phone-package.py FILE.apk|FILE.ipa
"""
import plistlib
import sys
import zipfile

APP_ID = "org.migustudio.app"
path = sys.argv[1]
with zipfile.ZipFile(path) as z:
    assert z.testzip() is None, "damaged archive"
    if path.endswith(".apk"):
        manifest = z.read("AndroidManifest.xml")
        # Compiled manifests hold their strings as UTF-16 or UTF-8.
        has = lambda s: s.encode("utf-16-le") in manifest or s.encode() in manifest
        assert has(APP_ID) and has(APP_ID + ".documents"), "wrong app ID"
        assert not has("io.github.rippelz.rustudio.documents"), "upstream's provider ID"
        prefix, parts = "", ["classes.dex", "assets/resources/api-dump.json", "assets/resources/LICENSE", "assets/resources/CREDITS.md"]
        parts.append(next(n for n in z.namelist() if n.endswith("/librustudio_android.so")))
    else:
        prefix, parts = "Payload/MiguStudio.app/", ["MiguStudio", "Info.plist", "Assets.car", "api-dump.json", "LICENSE", "CREDITS.md"]
        info = plistlib.loads(z.read(prefix + "Info.plist"))
        assert info["CFBundleIdentifier"] == APP_ID, info["CFBundleIdentifier"]
        assert info["CFBundleDisplayName"] == "MiguStudio" and info["CFBundleExecutable"] == "MiguStudio"
        assert info["UIFileSharingEnabled"] and info["UILaunchStoryboardName"]
    for p in parts:
        assert z.getinfo(prefix + p).file_size, f"empty: {p}"
print("ok", path)
