"""Build the portable UDR skill from an explicit, minimal manifest."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_STORED
import argparse

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / ".claude" / "skills" / "udr"
OUTPUT = ROOT / "install" / "UDRTYai-Claude.zip"
FILES = ("SKILL.md", "LICENSE.txt", "references/evidence.md")


def build():
    stream = BytesIO()
    with ZipFile(stream, "w", compression=ZIP_STORED) as target:
        for name in FILES:
            path = SOURCE / name
            if not path.is_file() or path.resolve() != path:
                raise ValueError(f"Missing file or link: {name}")
            entry = ZipInfo("udr/" + name, (2026, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            target.writestr(entry, path.read_text(encoding="utf8").encode("utf8"))
    return stream.getvalue()


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--check", action="store_true")
    opts = args.parse_args()
    archive = build()
    if opts.check:
        if not OUTPUT.is_file() or OUTPUT.read_bytes() != archive:
            raise SystemExit("Build the skill again with python tools/package_skill.py")
    else:
        OUTPUT.parent.mkdir(exist_ok=True)
        OUTPUT.write_bytes(archive)
    print("Verified" if opts.check else "Created", OUTPUT.name)
