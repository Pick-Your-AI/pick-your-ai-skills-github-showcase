"""The Pick Your AI name is never written in a retired form (Pick-Your-AI/.github#111).

Brand kit v1.0.1 `name-and-usage.md` retires the run-together spellings of the name. This checks every tracked
or new, non-ignored file in the repository (as bytes, so PNG text chunks count too) and the text the generators
take from `references/brand.yaml`: resolved family values, organization rows and the README credit and footer
block. SVG text is outlined to paths, so the source strings are what can be checked.

The retired spellings are assembled at run time so this file does not contain them. Exceptions live in
tests/fixtures/brand_regression.yaml with a reason each.
"""
import json
import os
import re
import subprocess
from pathlib import Path

import pytest
import yaml

from ctshowcase import footer
from ctshowcase.config import Brand, load_brand

ROOT = Path(__file__).resolve().parents[1]
DATA = yaml.safe_load((ROOT / "tests" / "fixtures" / "brand_regression.yaml").read_text(encoding="utf-8"))
RULES = DATA["name_spelling"]
ALLOWED = {entry["token"] for entry in RULES["allowed_tokens"]}
IGNORED = {entry["path"] for entry in RULES["ignore_paths"]}
SKIP_DIRS = {".git", ".venv", "venv", "env", "ENV", "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache",
             "output", "preview", ".showcase-cache"}
# "pick" + "your" + optional "." + "ai" with no space or hyphen between the words, in any capitalisation,
# not inside a longer word. "Pick Your AI", `Pick-Your-AI` and `pick-your-ai` never match.
RETIRED = re.compile(r"(?<![A-Za-z0-9])pick" r"your\.?ai(?![A-Za-z0-9])", re.IGNORECASE)
NAME = "Pick Your AI"
PLANTED = ("Pick" "Your.AI", "Pick" "YourAI", "Pick" "yourai", "PICK" "YOURAI", "Pick" "Your.ai")


def retired_forms(text: str) -> list[str]:
    """Every retired spelling of the name in `text`; the allowed lowercase key and domain are not counted."""
    return [m.group(0) for m in RETIRED.finditer(text) if m.group(0) not in ALLOWED]


def repository_files(root: Path = ROOT) -> list[str]:
    """Tracked files plus new files git does not ignore; a walk of the tree when git is unavailable."""
    try:
        out = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root,
                             capture_output=True, check=True).stdout
        return sorted({p for p in out.decode("utf-8").split("\0") if p and (root / p).is_file()})
    except (OSError, subprocess.CalledProcessError):
        found = []
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            found += [(Path(dirpath) / name).relative_to(root).as_posix() for name in filenames]
        return sorted(found)


def scan_files(root: Path, paths) -> dict[str, list[str]]:
    hits = {}
    for rel in paths:
        if rel in IGNORED:
            continue
        found = retired_forms((root / rel).read_bytes().decode("latin-1"))
        if found:
            hits[rel] = sorted(set(found))
    return hits


def strings_in(value, where="brand"):
    if isinstance(value, str):
        yield where, value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from strings_in(str(key), f"{where}.{key} (key)")
            yield from strings_in(item, f"{where}.{key}")
    elif isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            yield from strings_in(item, f"{where}[{index}]")


def generator_text(brand: Brand):
    """The strings generators place in outputs: raw config, every resolved family and org row, the credit and footer."""
    yield from strings_in(brand.raw, "brand.yaml")
    for name, own in (brand.raw.get("families") or {}).items():
        if not (own or {}).get("identity_pending"):
            yield from strings_in(brand.family(name), f"family({name})")
    for owner in brand.raw.get("orgs") or {}:
        yield from strings_in(brand.org(owner), f"org({owner})")
    yield "footer.block", footer.block(brand)


def scan_generator_text(brand: Brand) -> list[str]:
    return [f"{where}: {found}" for where, text in generator_text(brand) for found in retired_forms(text)]


@pytest.mark.parametrize("bad", PLANTED)
def test_pattern_flags_each_retired_form(bad):
    assert retired_forms(f"Made by {bad} volunteers.") == [bad]


@pytest.mark.parametrize("good", [NAME, "Pick-Your-AI", "pick-your-ai", "pickyourai", "pickyour.ai",
                                  "https://pickyour.ai", "families.pickyourai", "mail@pickyour.ai",
                                  "Pick Your AI's", "Pick Your AI — Build a compatible AI stack"])
def test_pattern_allows_name_org_domain_and_family_key(good):
    assert retired_forms(good) == []


@pytest.mark.parametrize("bad", PLANTED)
def test_planted_file_fails_the_file_scan(tmp_path, bad):
    (tmp_path / "README.md").write_text(f"# Tools\n\nBuilt with {NAME}.\n", encoding="utf-8")
    (tmp_path / "banner.svg").write_text(f'<svg><desc>{bad}</desc></svg>', encoding="utf-8")
    (tmp_path / "icon.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"tEXtComment\x00" + bad.encode())
    assert scan_files(tmp_path, ["README.md", "banner.svg", "icon.png"]) == {"banner.svg": [bad], "icon.png": [bad]}


def test_repository_files_have_no_retired_name_forms():
    files = repository_files()
    assert "references/brand.yaml" in files and "README.md" in files
    assert scan_files(ROOT, files) == {}


def test_planted_brand_value_fails_the_generator_scan():
    brand = load_brand()
    raw = json.loads(json.dumps(brand.raw))
    raw["families"]["pickyourai"]["company_label"] = PLANTED[0]
    raw["footer"]["alt"] = PLANTED[1]
    hits = scan_generator_text(Brand(raw, brand.path))
    assert any(h.startswith("family(pickyourai).company_label: ") for h in hits)
    assert any(h.startswith("footer.block: ") for h in hits)


def test_generator_text_has_no_retired_name_forms():
    assert scan_generator_text(load_brand()) == []


def test_pick_your_ai_display_strings_use_the_name():
    brand = load_brand()
    org = brand.org("Pick-Your-AI")
    assert org["known"] and org["display_name"] == NAME and org["nav_name"] == NAME
    assert brand.family(org["family"])["company_label"] == NAME
