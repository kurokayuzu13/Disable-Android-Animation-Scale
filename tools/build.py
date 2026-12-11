#!/usr/bin/env python3
"""Build a deterministic KernelSU/Magisk module ZIP from the repository."""
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
OUTPUT = DIST / "Animation-Scale-Off-v1.0.3.zip"
MODULE_FILES = (
    "module.prop",
    "service.sh",
    "action.sh",
    "uninstall.sh",
    "lib.sh",
    "skip_mount",
    "README.md",
)


def main() -> None:
    DIST.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUTPUT, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for relative_path in MODULE_FILES:
            source = ROOT / relative_path
            if not source.is_file():
                raise FileNotFoundError(f"required module file is missing: {source}")
            archive.write(source, arcname=relative_path)

    with zipfile.ZipFile(OUTPUT) as archive:
        names = set(archive.namelist())
        required = set(MODULE_FILES)
        missing = required - names
        if missing:
            raise RuntimeError(f"ZIP missing module files: {sorted(missing)}")
        if archive.testzip() is not None:
            raise RuntimeError("ZIP CRC verification failed")

    print(f"Built {OUTPUT} ({OUTPUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
