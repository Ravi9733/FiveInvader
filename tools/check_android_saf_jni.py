#!/usr/bin/env python3
"""Check that the Android Java SAF native declaration and C++ JNI bridge stay in sync."""
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[1]
java_path = root / "android-app/app/src/main/java/io/github/ravi9733/fiveinvader/FiveInvaderActivity.java"
cpp_path = root / "FiveInvader/ui/installer_wizard.cpp"

java = java_path.read_text(encoding="utf-8")
cpp = cpp_path.read_text(encoding="utf-8")

checks = {
    "Java native callback declaration": re.search(
        r"private\s+static\s+native\s+void\s+nativeOnSafResult\s*"
        r"\(\s*String\s+\w+\s*,\s*boolean\s+\w+\s*,\s*String\s+\w+\s*\)\s*;",
        java,
    ),
    "C++ exported JNI callback": re.search(
        r'Java_io_github_ravi9733_fiveinvader_FiveInvaderActivity_nativeOnSafResult\s*'
        r"\(\s*JNIEnv\s*\*\s*\w+\s*,\s*jclass(?:\s+\w+)?\s*,"
        r"\s*jstring\s+\w+\s*,\s*jboolean(?:\s+\w+)?\s*,"
        r"\s*jstring\s+\w+\s*\)",
        cpp,
    ),
    "Java picker method": re.search(r"public\s+void\s+openSafPicker\s*\(\s*boolean\s+\w+\s*\)", java),
    "C++ method lookup uses matching Java name and signature": re.search(
        r'GetMethodID\s*\(\s*activityClass\s*,\s*"openSafPicker"\s*,\s*"' + r"\(Z\)V" + r'"\s*\)',
        cpp,
    ),
    "C++ callback publishes result with release ordering": re.search(
        r"g_currentPickerResultsReady\.store\s*\(\s*true\s*,\s*std::memory_order_release\s*\)",
        cpp,
    ),
    "C++ picker result consumer checks readiness": re.search(r"if\s*\(\s*!g_currentPickerResultsReady\s*\)", cpp),
    "Picker completion records the active picker mode": re.search(
        r"g_pickerTutorialCleared\s*\[\s*g_currentPickerFolderMode\s*\]\s*=\s*true",
        cpp,
    ),
    "JNI callback rejects mismatched picker mode": re.search(
        r"\(\s*folderMode\s*==\s*JNI_TRUE\s*\)\s*!=\s*g_currentPickerFolderMode",
        cpp,
    ),
}

failed = [name for name, match in checks.items() if match is None]
for name, match in checks.items():
    print(("FAIL" if match is None else "PASS") + ": " + name)
if failed:
    print("SAF/JNI bridge contract validation failed: " + ", ".join(failed), file=sys.stderr)
    raise SystemExit(1)
print("Android SAF/JNI bridge contract is consistent.")
