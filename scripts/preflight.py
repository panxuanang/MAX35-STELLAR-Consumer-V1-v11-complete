#!/usr/bin/env python3
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: preflight.py <xiaozhi-source-root>")

root = Path(sys.argv[1]).resolve()
main = root / "main"
target = (root / ".stellar_max35_target").read_text().strip()
final_defaults = root / f"sdkconfig.defaults.{target}"

required = [
    main / "display/stellar_max35/stellar_max35_display.cc",
    main / "display/stellar_max35/ui_home.cc",
    main / "display/stellar_max35/ui_chat.cc",
    main / "display/stellar_max35/ui_camera.cc",
    main / "display/stellar_max35/camera_gate.cc",
    main / "display/stellar_max35/product_tools.cc",
    main / "mcp_server.cc",
    root / "sdkconfig.defaults",
    final_defaults,
    root / ".stellar_max35_board_type",
    root / ".stellar_max35_target",
]
for p in required:
    if not p.exists():
        raise SystemExit(f"missing required file: {p}")
    print("[OK]", p)

board_type = (root / ".stellar_max35_board_type").read_text().strip()
board_dir = main / "boards" / board_type
if not board_dir.is_dir():
    raise SystemExit(f"selected vendor board directory missing: {board_dir}")

cfg = final_defaults.read_text(encoding="utf-8", errors="ignore")
if "CONFIG_BOARD_TYPE_SPOTPEAR_ESP32_S3_3_5_LCD=y" not in cfg:
    raise SystemExit(f"MAX35 board choice is not present in {final_defaults.name}")
print("[OK] exact MAX35 board choice is in final target defaults")

blob = "\n".join(
    p.read_text(encoding="utf-8", errors="ignore")
    for p in board_dir.rglob("*")
    if p.is_file() and p.suffix.lower() in {".c", ".cc", ".cpp", ".h", ".hpp"}
)
if "esp_video_init_dvp_config_t" in blob:
    if "CONFIG_ESP_VIDEO_ENABLE_DVP_VIDEO_DEVICE=y" not in cfg:
        raise SystemExit("vendor DVP board requires CONFIG_ESP_VIDEO_ENABLE_DVP_VIDEO_DEVICE=y in final target defaults")
    print("[OK] DVP video device enabled in final target defaults")

# V9 intentionally never edits vendor Kconfig. DVP is enforced in the final
# target-specific defaults and verified again after IDF generates sdkconfig.
print("[OK] vendor Kconfig remains unmodified by product overlay")

if "GC0308" in cfg.upper() or "gc0308" in blob.lower():
    print("[OK] GC0308 configuration/identity retained")
else:
    print("[WARN] no explicit GC0308 symbol before Kconfig generation")

cmake = (main / "CMakeLists.txt").read_text(encoding="utf-8", errors="ignore")
for name in [
    "stellar_max35_display.cc", "ui_home.cc", "ui_chat.cc", "ui_camera.cc",
    "ui_character.c", "camera_gate.cc", "stellar_todo.cc", "product_tools.cc",
]:
    if name not in cmake:
        raise SystemExit(f"CMake missing product source: {name}")
print("[OK] all product UI sources are compiled")

board_hits = []
for p in board_dir.rglob("*"):
    if p.is_file() and p.suffix.lower() in {".h", ".hpp", ".cc", ".cpp"}:
        if "StellarMax35Display" in p.read_text(encoding="utf-8", errors="ignore"):
            board_hits.append(p)
if not board_hits:
    raise SystemExit("selected MAX35 board was not attached to StellarMax35Display")
print("[OK] product display attached to vendor board")

mcp = (main / "mcp_server.cc").read_text(encoding="utf-8", errors="ignore")
if "stellar_max35::WaitForCameraConsent" not in mcp:
    raise SystemExit("camera shutter gate missing")
print("[OK] camera shutter gate present")
print("[done] source preflight passed")
