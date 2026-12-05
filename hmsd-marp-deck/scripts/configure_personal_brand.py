#!/usr/bin/env python3
"""Set one deck's personal brand palette, footer, and optional decorative image.

The personal brand is deliberately not a logo: it is a set of colours, a font,
and an optional decorative image. The shipped defaults in
assets/brands/personal/brand.css are never changed. Instead, this script
writes the settings for one deck beside that deck, so decks never share or
overwrite each other's palette:

  <deck folder>/brand/personal/<deck name>.brand.css
  <deck folder>/brand/personal/<safe deck name>-decor.<ext>   (only with a decorative image)

new_deck.sh personal <deck.md> uses that file when it exists, both for a new
deck and with --restyle. If the deck already exists and uses the personal
brand, this script restyles it straight away, so the deck and its settings
never disagree, and then removes decorative images the deck no longer uses.

Usage:
  configure_personal_brand.py --deck <deck.md> [--primary '#2E3230']
      [--heading '#9A6516'] [--paper '#FFFDF7'] [--accent '#C8892B']
      [--font 'Arial, Helvetica, sans-serif'] [--footer-label 'Study group']
      [--decor-image /path/to/image.svg | --decor-image none]
      [--reset] [--allow-low-contrast]
  configure_personal_brand.py --deck <deck.md> --show
  configure_personal_brand.py --deck <deck.md> --from-deck

Flags left out keep the deck's current settings, or the shipped defaults if
the deck has none yet. --reset starts from the shipped defaults instead.
--footer-label '' gives a footer with the page number only.

--show prints the colours the deck itself uses (read from the deck's own
stylesheet), and warns if they differ from its saved settings. Before the
deck exists, it prints the settings the deck will use.

--from-deck migrates a personal deck made before settings were stored per
deck: it reads the colours, footer, and decorative image from the deck's own
stylesheet into a per-deck settings file, so a restyle keeps them.
new_deck.sh runs it automatically when it restyles such a deck.

Contrast: every text colour the brand sets is checked against WCAG AA, 4.5:1
for normal text and 3:1 for the large bold highlights on statement and
closing slides. Derived colours (body text, grey text, bold text, text on
dark slides) are darkened or lightened automatically until they pass. The
script refuses (exit 2) only when a colour you chose cannot pass: the heading
colour on the paper or tint, or the accent on the dark slide colour. Pass
--allow-low-contrast to write it anyway.

Exit codes: 0 done, 1 the automatic restyle failed, 2 usage error or a chosen
colour below the contrast threshold, 4 refused to overwrite a file this skill
did not create.
"""
import argparse
import math
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHIPPED = HERE.parent / "assets" / "brands" / "personal" / "brand.css"
NEW_DECK = HERE / "new_deck.sh"
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
MANIFEST = ".render-manifest"
NORMAL, LARGE = 4.5, 3.0
OVERLAY = "linear-gradient(color-mix(in srgb, var(--primary) 85%, transparent), color-mix(in srgb, var(--primary) 85%, transparent))"
SHOWN = ("--primary", "--heading", "--paper", "--accent", "--ink", "--muted",
         "--ink-strong", "--on-primary", "--font", "--footer-label", "--decor-image")


def rgb(value: str) -> tuple[int, int, int]:
    return tuple(int(value[i : i + 2], 16) for i in (1, 3, 5))


def hexof(value) -> str:
    return "#" + "".join(f"{int(round(max(0, min(255, c)))):02X}" for c in value)


def mix(a: str, b: str, weight_b: float) -> str:
    """Blend a towards b: weight_b=0 gives a, 1 gives b."""
    x, y = rgb(a), rgb(b)
    return hexof(x[i] * (1 - weight_b) + y[i] * weight_b for i in range(3))


def rel_luminance(value: str) -> float:
    def channel(c: int) -> float:
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(c) for c in rgb(value))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    la, lb = sorted((rel_luminance(a), rel_luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def ratio_text(r: float) -> str:
    # Round down, so a ratio just below the threshold never prints as equal to it.
    return f"{math.floor(r * 10) / 10:.1f}:1"


def readable(colour: str, bg: str, need: float = NORMAL) -> str:
    """Move colour towards black or white (whichever contrasts more with bg)
    in small steps until it reaches the needed contrast against bg."""
    target = "#000000" if contrast("#000000", bg) >= contrast("#FFFFFF", bg) else "#FFFFFF"
    for step in range(21):
        candidate = mix(colour, target, step / 20)
        if contrast(candidate, bg) >= need:
            return candidate
    return target


def text_on(bg: str, preferred: str) -> str:
    """The preferred text colour if it is readable on bg, else near-black or white."""
    if contrast(preferred, bg) >= NORMAL:
        return preferred
    return "#1A1A1A" if contrast("#1A1A1A", bg) >= contrast("#FFFFFF", bg) else "#FFFFFF"


def header_field(text: str, name: str) -> str:
    m = re.search(rf"^[\s/*]*{re.escape(name)}:\s*(.*?)\s*$", text, re.M)
    return m.group(1) if m else ""


def token(text: str, name: str) -> str | None:
    m = re.search(rf"^\s*{re.escape(name)}:\s*(.*?);\s*$", text, re.M)
    return m.group(1).strip() if m else None


def deck_style(deck: Path) -> str:
    """The deck's own generated <style> block, or '' if there is none."""
    if not deck.exists():
        return ""
    m = re.search(r"^<style>$(.*?)^</style>$", deck.read_text(), re.S | re.M)
    return m.group(1) if m else ""


def deck_brand(style: str) -> str:
    m = re.search(r"^/\* Brand: .*\((.*?)\)\. Generated by new_deck\.sh", style, re.M)
    return m.group(1) if m else ""


def manifest_lines(deck_dir: Path) -> list[str]:
    m = deck_dir / MANIFEST
    return m.read_text().splitlines() if m.exists() else []


def record(deck_dir: Path, rel: str) -> None:
    if rel not in manifest_lines(deck_dir):
        with open(deck_dir / MANIFEST, "a") as f:
            f.write(rel + "\n")


def unrecord(deck_dir: Path, rel: str) -> None:
    lines = [line for line in manifest_lines(deck_dir) if line != rel]
    (deck_dir / MANIFEST).write_text("".join(line + "\n" for line in lines))


def show(deck: Path, own_css: Path) -> None:
    style = deck_style(deck)
    saved = own_css.read_text() if own_css.exists() else SHIPPED.read_text()
    if style:
        brand = deck_brand(style) or "unknown"
        print(f"{deck.name} uses the {brand} brand, with these values from its own stylesheet:")
        for name in SHOWN:
            print(f"  {name[2:]}: {token(style, name)}")
        if brand == "personal":
            if not own_css.exists():
                print("  It has no per-deck settings file yet. A restyle will migrate these values first.")
            else:
                differ = [n[2:] for n in SHOWN if token(style, n) != token(saved, n)]
                if differ:
                    print(f"warning: the deck does not match its saved settings ({', '.join(differ)}).")
                    print(f"  Apply them with: {shlex.quote(str(NEW_DECK))} personal {shlex.quote(str(deck))} --restyle")
        return
    source = own_css if own_css.exists() else SHIPPED
    print(f"{deck.name} does not exist yet. It will use these settings (from {source}):")
    for name in SHOWN:
        print(f"  {name[2:]}: {token(saved, name)}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--deck", required=True, help="the deck these settings belong to (need not exist yet)")
    p.add_argument("--primary", help="dark slide background and table headers, #RRGGBB")
    p.add_argument("--heading", help="headings and links, #RRGGBB")
    p.add_argument("--paper", help="ordinary slide background, #RRGGBB")
    p.add_argument("--accent", help="rules and highlights, #RRGGBB")
    p.add_argument("--font", help="CSS font stack")
    p.add_argument("--footer-label", help="footer text, without quotes, or '' for none")
    p.add_argument("--decor-image", help="optional decorative image (NOT a logo), or 'none' to remove it")
    p.add_argument("--reset", action="store_true", help="start from the shipped defaults, not the deck's current settings")
    p.add_argument("--show", action="store_true", help="print the colours the deck uses and change nothing")
    p.add_argument("--from-deck", action="store_true", help="migrate an older personal deck's own colours into a settings file")
    p.add_argument("--no-restyle", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--allow-low-contrast", action="store_true", help="write the palette even if a chosen colour is below the threshold")
    args = p.parse_args()

    deck = Path(args.deck).expanduser()
    if deck.suffix != ".md":
        p.error(f"the deck path must end in .md: {deck}")
    deck_dir = deck.parent.resolve()
    stem = deck.stem
    safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip("-") or "deck"
    rel_css = f"brand/personal/{stem}.brand.css"
    own_css = deck_dir / rel_css

    if args.show:
        show(deck, own_css)
        return

    shipped = SHIPPED.read_text()
    migrated_decor = None
    if args.from_deck:
        style = deck_style(deck)
        if deck_brand(style) != "personal":
            p.error(f"--from-deck needs an existing deck that uses the personal brand: {deck}")
        base = style
        m = re.search(r"url\(['\"]?(brand/personal/[^'\")]+)['\"]?\)", token(style, "--decor-image") or "")
        if m:
            old = deck_dir / m.group(1)
            if old.is_file():
                migrated_decor = old
            else:
                print(f"warning: the deck's decorative image is missing ({m.group(1)}), so it is left out", file=sys.stderr)
    elif args.reset or not own_css.exists():
        base = shipped
    else:
        base = own_css.read_text()

    get = lambda name, default: token(base, name) or default
    primary = args.primary or get("--primary", "#2E3230")
    heading = args.heading or get("--heading", "#9A6516")
    paper = args.paper or get("--paper", "#FFFDF7")
    accent = args.accent or get("--accent", "#C8892B")
    font = args.font or get("--font", "Arial, Helvetica, sans-serif")
    if args.footer_label is not None:
        footer = args.footer_label
    else:
        footer = get("--footer-label", '"Study group"').strip('"')
    if re.search(r'["\\\x00-\x1f\x7f]', footer) or "</" in footer:
        p.error("the footer label cannot contain double quotes, backslashes, line breaks, or '</'")

    for name, value in (("primary", primary), ("heading", heading), ("paper", paper), ("accent", accent)):
        if not HEX.match(value):
            p.error(f"--{name} must be #RRGGBB, got {value!r}")

    # Derived colours are adjusted until they are readable, so only the
    # colours the user chose can fail the check.
    tint = mix(accent, paper, 0.82)
    ink = readable(mix(primary, paper, 0.20), paper)
    ink_strong = readable(primary, paper)
    muted = readable(mix(primary, paper, 0.48), mix(paper, primary, 0.035))
    on_primary = text_on(primary, paper)
    on_primary_muted = readable(mix(on_primary, primary, 0.20), primary)
    tint_ink = readable(ink_strong, tint)
    neutral_head = readable(mix(primary, paper, 0.30), "#FFFFFF")
    chosen = [
        ("the heading colour on the paper colour", heading, paper, NORMAL),
        ("the heading colour on separator slides (the tint)", heading, tint, LARGE),
        ("the accent on dark slides (statement and closing highlights)", accent, primary, LARGE),
    ]
    weak = [(label, contrast(a, b), need) for label, a, b, need in chosen if contrast(a, b) < need]
    if weak and not (args.allow_low_contrast or args.from_deck):
        for label, ratio, need in weak:
            print(f"low contrast: {label} is {ratio_text(ratio)}, below {need}:1", file=sys.stderr)
        print("choose a darker or lighter colour, or pass --allow-low-contrast if the user accepts it", file=sys.stderr)
        sys.exit(2)

    # The decorative image: keep the deck's current one unless told otherwise.
    current_extra = "" if (args.reset or args.from_deck) else header_field(base, "extra")
    extra = current_extra
    new_decor_src = migrated_decor
    if args.decor_image is not None:
        if args.decor_image.lower() == "none":
            extra, new_decor_src = "", None
        else:
            new_decor_src = Path(args.decor_image).expanduser().resolve()
            if not new_decor_src.is_file():
                p.error(f"decorative image not found: {new_decor_src}")
    if new_decor_src:
        extra = f"{safe_stem}-decor{new_decor_src.suffix.lower()}"

    # Never overwrite a file this skill did not create.
    listed = manifest_lines(deck_dir)
    targets = [rel_css] + ([f"brand/personal/{extra}"] if new_decor_src else [])
    conflicts = [t for t in targets if (deck_dir / t).exists() and t not in listed]
    if conflicts:
        print("refusing to overwrite files that this skill did not create:", file=sys.stderr)
        for c in conflicts:
            print(f"  {c}", file=sys.stderr)
        sys.exit(4)

    own_css.parent.mkdir(parents=True, exist_ok=True)
    if new_decor_src:
        dest = deck_dir / "brand/personal" / extra
        if new_decor_src.resolve() != dest.resolve():
            shutil.copy2(new_decor_src, dest)
        record(deck_dir, f"brand/personal/{extra}")
    if extra and not (deck_dir / "brand/personal" / extra).exists():
        p.error(f"the deck's decorative image is missing: brand/personal/{extra}. "
                "Pass --decor-image <path> or --decor-image none")

    decor = f"url('brand/personal/{extra}')" if extra else "none"
    lines = [
        "/* brand-id: personal",
        "   name: Personal revision",
        f"   description: Personal brand settings for {deck.name}",
        "   meta-line: Personal revision",
        "   logo: none",
    ]
    if extra:
        lines.append(f"   extra: {extra}")
    lines += [
        " */",
        ":root {",
        f"  --font: {font};",
        f"  --paper: {paper};",
        f"  --ink: {ink};",
        f"  --ink-strong: {ink_strong};",
        f"  --muted: {muted};",
        f"  --heading: {heading};",
        f"  --primary: {primary};",
        f"  --on-primary: {on_primary};",
        f"  --on-primary-muted: {on_primary_muted};",
        f"  --accent: {accent};",
        f"  --tint: {tint};",
        f"  --tint-ink: {tint_ink};",
        f"  --rule: {mix(primary, paper, 0.85)};",
        f"  --zebra: {mix(paper, primary, 0.035)};",
        f"  --title-rule: {accent};",
        "  --title-rule-width: 3px;",
        f"  --neutral-head: {neutral_head};",
        "  --logo: none;",
        "  --logo-on-dark: none;",
        "  --logo-width: 0px;",
        f"  --decor-image: {decor};",
        f"  --decor-overlay: {OVERLAY};",
        f'  --footer-label: "{footer}";',
        f'  --footer-sep: "{"  |  " if footer else ""}";',
        "}",
        "",
    ]
    own_css.write_text("\n".join(lines))
    record(deck_dir, rel_css)
    print(f"configured personal brand for {deck.name}: {own_css}")
    print(f"palette: primary {primary}, heading {heading}, paper {paper}, accent {accent}")
    print(f"footer: {footer or '(page number only)'}, logo: none, decorative image: {extra or 'none'}")
    for label, ratio, need in weak:
        print(f"warning: {label} is {ratio_text(ratio)}, below {need}:1 (kept as the user chose)")

    # Keep the deck and its settings in step: restyle a personal deck now.
    restyled = False
    style = deck_style(deck)
    if style and not args.no_restyle:
        if deck_brand(style) == "personal":
            result = subprocess.run([str(NEW_DECK), "personal", str(deck), "--restyle"])
            if result.returncode != 0:
                print("the automatic restyle failed, so the deck still has its old colours", file=sys.stderr)
                sys.exit(1)
            restyled = True
        else:
            print(f"{deck.name} uses the {deck_brand(style) or 'unknown'} brand. To apply these settings, run:")
            print(f"  {shlex.quote(str(NEW_DECK))} personal {shlex.quote(str(deck))} --restyle")
    elif not style and not args.no_restyle:
        print(f"next: {shlex.quote(str(NEW_DECK))} personal {shlex.quote(str(deck))}")

    # Remove this deck's earlier decorative images once nothing points at them.
    deck_text = deck.read_text() if deck.exists() else ""
    if restyled or not deck_text:
        for rel in manifest_lines(deck_dir):
            name = rel.rsplit("/", 1)[-1]
            if rel.startswith("brand/personal/") and name.startswith(f"{safe_stem}-decor.") \
                    and name != extra and name not in deck_text:
                (deck_dir / rel).unlink(missing_ok=True)
                unrecord(deck_dir, rel)
                print(f"removed unused decorative image: {rel}")


if __name__ == "__main__":
    main()
