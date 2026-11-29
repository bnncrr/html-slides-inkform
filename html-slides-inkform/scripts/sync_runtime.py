#!/usr/bin/env python3
"""Keep the standalone template and published deck in sync with the runtime."""
import argparse
import hashlib
import shutil
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
ASSETS = SKILL / "assets"
TEMPLATE = ASSETS / "template"
SHOWCASE = SKILL.parent / "showcase"
VENDOR = Path("vendor/katex")


def files():
    for name in ("deck.css", "deck.js", "charts.js"):
        yield ASSETS / name, Path("assets") / name
    yield ASSETS / "print.css", Path("print.css")
    for name in ("sum-segments.svg", "curve-placeholder.svg"):
        yield ASSETS / "sketch-library" / name, Path("assets") / name
    for source in sorted((SKILL / VENDOR).rglob("*")):
        if source.is_file():
            yield source, source.relative_to(SKILL)


def fingerprint(path):
    if path.is_file() and path.stat().st_size:
        return hashlib.sha256(path.read_bytes()).digest()
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--deck", type=Path, action="append", default=[],
                        help="另检查或同步指定放映目录，可重复")
    args = parser.parse_args()
    expected = dict((relative, src) for src, relative in files())
    vendor_set = {path for path in expected if path.is_relative_to(VENDOR)}
    required = {VENDOR / name for name in ("LICENSE", "katex.min.js", "katex.min.css", "contrib/auto-render.min.js")}
    fonts = {path for path in vendor_set if path.suffix == ".woff2" and path.parent == VENDOR / "fonts"}
    if vendor_set != required | fonts or len(fonts) != 20:
        parser.exit(1, "唯一源 KaTeX 应包含许可、三份运行文件及 20 个 WOFF2\n")
    decks = args.deck or ([SHOWCASE] if SHOWCASE.exists() else [])
    for deck in dict.fromkeys([TEMPLATE, *(path.resolve() for path in decks)]):
        label = "模板" if deck == TEMPLATE else deck.name
        runtime = expected if deck == TEMPLATE else {
            path: source for path, source in expected.items() if source.parent.name != "sketch-library"
        }
        errors = sync_deck(deck, runtime, vendor_set, check=args.check)
        if errors:
            parser.exit(1, "\n".join(f"{label}：{error}" for error in errors) + "\n")
        print(f"{label}运行时 {'SHA-256 一致' if args.check else '已同步'}："
              f"{len(runtime)} 个文件（含 24 个 KaTeX 文件）")


def sync_deck(deck, expected, vendor_set, *, check):
    actual_vendor = {p.relative_to(deck) for p in (deck / VENDOR).rglob("*") if p.is_file() or p.is_symlink()}
    errors = []
    for relative, source in expected.items():
        dest = deck / relative
        source_hash = fingerprint(source)
        if not source_hash:
            errors.append(f"源文件缺失或为空：{source}")
        elif dest.is_symlink() or fingerprint(dest) != source_hash:
            if check:
                errors.append(f"副本缺失或哈希不一致：{relative}")
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                if dest.is_symlink():
                    dest.unlink()
                shutil.copyfile(source, dest)
    for extra in sorted(actual_vendor - vendor_set):
        if check:
            errors.append(f"KaTeX 副本多出：{extra}")
        else:
            (deck / extra).unlink()
    return errors


if __name__ == "__main__":
    main()
