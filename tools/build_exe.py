from __future__ import annotations

import argparse
import shutil
import struct
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
BUILD_DIR = ROOT_DIR / "build" / "exe"
DIST_DIR = ROOT_DIR / "dist" / "exe"
ENTRY_SCRIPT = ROOT_DIR / "run_psd2csd.py"


def detect_python_arch() -> str:
    return "x64" if struct.calcsize("P") * 8 == 64 else "x86"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build a standalone psd2csd executable with PyInstaller.")
    parser.add_argument(
        "--arch",
        choices=("auto", "x86", "x64"),
        default="auto",
        help="Target architecture label for the output. 'auto' uses the current Python interpreter architecture.",
    )
    parser.add_argument(
        "--onedir",
        action="store_true",
        help="Build a directory-based bundle instead of a single-file executable.",
    )
    return parser


def resolve_target_arch(requested_arch: str) -> str:
    python_arch = detect_python_arch()
    if requested_arch == "auto":
        return python_arch
    if requested_arch != python_arch:
        raise SystemExit(
            f"Requested --arch={requested_arch}, but the current Python interpreter is {python_arch}. "
            "Use a matching x86/x64 Python to build that executable."
        )
    return requested_arch


def build_output_name(target_arch: str) -> str:
    return f"psd2csd.{target_arch}"


def clean_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def main() -> int:
    args = build_parser().parse_args()
    target_arch = resolve_target_arch(args.arch)

    try:
        from PyInstaller.__main__ import run as pyinstaller_run
    except ImportError as exc:
        raise SystemExit(
            "PyInstaller is not installed in this Python environment. "
            "Run: python -m pip install -e .[exe]"
        ) from exc

    work_dir = BUILD_DIR / target_arch / "work"
    spec_dir = BUILD_DIR / target_arch / "spec"
    dist_dir = DIST_DIR / target_arch
    clean_dir(work_dir)
    clean_dir(spec_dir)
    clean_dir(dist_dir)

    pyinstaller_args = [
        str(ENTRY_SCRIPT),
        "--noconfirm",
        "--clean",
        f"--name={build_output_name(target_arch)}",
        f"--workpath={work_dir}",
        f"--specpath={spec_dir}",
        f"--distpath={dist_dir}",
        f"--paths={ROOT_DIR / 'src'}",
        "--collect-all=psd_tools",
        "--collect-all=PIL",
        "--collect-submodules=psd2csd",
        "--hidden-import=aggdraw",
    ]

    if args.onedir:
        pyinstaller_args.append("--onedir")
    else:
        pyinstaller_args.append("--onefile")

    print(f"Building executable for architecture: {target_arch}")
    print(f"Output directory: {dist_dir}")
    pyinstaller_run(pyinstaller_args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
