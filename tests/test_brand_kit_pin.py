"""The pinned Pick Your AI brand kit (assets/brand-kit/): version and checksum pins, and kit: colour resolution."""
import copy
import hashlib
import json
from pathlib import Path

import pytest

from ctshowcase import kit
from ctshowcase.config import Brand, load_brand
from ctshowcase.errors import ConfigError

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "assets" / "brand-kit"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _checksums() -> dict[str, str]:
    out = {}
    for line in (KIT / "logo" / "checksums.txt").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            digest, name = line.split(maxsplit=1)
            out[name.strip()] = digest
    return out


def test_vendored_tokens_match_the_pin(brand):
    pin = brand.raw["brand_kit"]
    data = json.loads((ROOT / pin["tokens"]).read_text(encoding="utf-8"))
    assert data["kit"] == "pick-your-ai-brand-kit"
    assert data["version"] == pin["version"]
    assert pin["tag"] == f"v{pin['version']}"


def test_lock_carries_the_same_pin(brand):
    lock = json.loads((ROOT / "references" / "brand.lock.json").read_text(encoding="utf-8"))
    assert lock["brand_kit"] == brand.raw["brand_kit"]


def test_every_vendored_logo_file_matches_the_kit_checksums():
    sums = _checksums()
    files = [p for p in (KIT / "logo").rglob("*") if p.is_file() and p.suffix in (".png", ".svg", ".ico")]
    assert files, "no logo files vendored"
    for p in files:
        rel = p.relative_to(KIT / "logo").as_posix()
        assert sums.get(rel) == _sha(p), f"{rel} is not byte-identical to the kit release"


def test_pick_your_ai_mark_is_an_unmodified_kit_file(brand):
    mark = ROOT / brand.raw["orgs"]["Pick-Your-AI"]["mark"]
    rel = mark.relative_to(KIT / "logo").as_posix()
    assert _checksums()[rel] == _sha(mark)


def test_yaml_and_lock_resolve_alike():
    a, b = load_brand(), load_brand(prefer_lock=True)
    for name in a.raw["families"]:
        if (a.raw["families"][name] or {}).get("identity_pending"):
            continue
        assert a.family(name) == b.family(name)


def test_pickyourai_keeps_no_local_copy_of_kit_colours(brand):
    """Every colour the family sets itself is a kit: reference, except the one value still waiting on its role (#108)."""
    pending = {("tokens", "muted")}

    def walk(node, path=()):
        if isinstance(node, dict):
            for k, v in node.items():
                yield from walk(v, (*path, k))
        elif isinstance(node, str) and (node.startswith("#") or len(node) == 6 and all(c in "0123456789ABCDEFabcdef" for c in node)):
            yield path, node

    literals = {p: v for p, v in walk(brand.raw["families"]["pickyourai"]) if p not in pending}
    assert literals == {}


@pytest.mark.xfail(strict=True, reason="tokens.muted #99F6E4 is not in kit v1.0.1; its role mapping is .github#108")
def test_every_pickyourai_colour_is_in_the_vendored_palette(brand):
    data = json.loads((ROOT / brand.raw["brand_kit"]["tokens"]).read_text(encoding="utf-8"))
    palette = {v.upper() for v in data["palette"].values()}
    fam = brand.family("pickyourai")
    own = brand.raw["families"]["pickyourai"]

    def colours(node, ref):
        if isinstance(node, dict):
            for k, v in node.items():
                if k in ref:
                    yield from colours(v, ref[k])
        elif isinstance(node, str) and node[:1] == "#":
            yield node.upper()

    badges = {f"#{fam[k].upper()}" for k in ("badge_brand", "badge_accent")}
    assert set(colours(fam, own)) | badges <= palette


def _raw_with(brand, **changes):
    raw = copy.deepcopy(brand.raw)
    for key, value in changes.items():
        raw[key] = value
    return raw


def test_version_drift_fails(brand):
    raw = _raw_with(brand, brand_kit={**brand.raw["brand_kit"], "version": "9.9.9"})
    with pytest.raises(ConfigError, match="version drift"):
        Brand(raw, brand.path).family("pickyourai")


def test_unknown_kit_colour_fails(brand):
    raw = copy.deepcopy(brand.raw)
    raw["families"]["pickyourai"]["tokens"]["title"] = "kit:palette.teal.999"
    with pytest.raises(ConfigError, match="unknown brand kit colour"):
        Brand(raw, brand.path).family("pickyourai")


def test_kit_reference_without_pin_fails(brand):
    raw = copy.deepcopy(brand.raw)
    raw.pop("brand_kit")
    with pytest.raises(ConfigError, match="no brand_kit pin"):
        Brand(raw, brand.path).family("pickyourai")


def test_theme_reference_resolves():
    data = json.loads((KIT / "tokens" / "tokens.flat.json").read_text(encoding="utf-8"))
    assert kit.lookup(data, "kit:themes.dark.--color-accent") == data["themes"]["dark"]["--color-accent"].upper()
    assert kit.lookup(data, "kit:palette.teal.950") == "#042F2E"


def test_families_without_references_never_read_the_kit(brand, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("kit loaded for a family with no kit: colours")

    monkeypatch.setattr(kit, "load", boom)
    for name, own in brand.raw["families"].items():
        if name != "pickyourai" and not (own or {}).get("identity_pending"):
            brand.family(name)
