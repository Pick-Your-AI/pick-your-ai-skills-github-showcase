"""Every shipped image has a provenance block, and image-model blocks name Codex (Pick-Your-AI/.github#111).

Each image file under the folders listed in tests/fixtures/brand_regression.yaml needs a `## <path>` block in
assets/PROMPTS.md, unless the data file lists it as a reserved asset of another brand, a vendored kit file, or a
pending gap pinned to its current sha256 (all with reasons). A block that records an image-model call must name
the generator (Codex) in its Tool field; every other block must name the `showcase.py` command that rendered it.
"""
import hashlib
import re
from fnmatch import fnmatchcase
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
RULES = yaml.safe_load((ROOT / "tests" / "fixtures" / "brand_regression.yaml").read_text(encoding="utf-8"))[
    "image_provenance"]
SUFFIXES = {s.lower() for s in RULES["suffixes"]}
TOOL = RULES["image_model_tool"]
# Fields of the art-direction.md "Provenance record" that only an image-model call has.
MODEL_FIELD = re.compile(r"^- (?:Tool|Tool and model|Seed|Prompt|Reference images|Images requested|Candidates)\b",
                         re.M)
TOOL_FIELD = re.compile(r"^- Tool(?: and model)?:(.*)$", re.M)
RENDERER = re.compile(r"\bshowcase\.py [a-z]")


def images(root: Path) -> list[str]:
    found = []
    for folder in RULES["folders"]:
        base = root / folder
        if base.is_dir():
            found += [p.relative_to(root).as_posix() for p in base.rglob("*")
                      if p.is_file() and p.suffix.lower() in SUFFIXES]
    return sorted(found)


def blocks(text: str) -> dict[str, str]:
    """`## <path>` heading -> block body, up to the next level-2 heading (fenced code is skipped)."""
    out, current, fenced = {}, None, False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        if not fenced and line.startswith("## "):
            current = line[3:].strip().strip("`")
            out[current] = ""
        elif current is not None:
            out[current] += line + "\n"
    return out


def block_problems(path: str, body: str) -> list[str]:
    if MODEL_FIELD.search(body):
        tools = TOOL_FIELD.findall(body)
        if not tools:
            return [f"{path}: records an image-model call but has no Tool field naming {TOOL}"]
        if not any(TOOL in tool for tool in tools):
            return [f"{path}: image-model block's Tool field does not name {TOOL}: {tools[0].strip()!r}"]
        return []
    if not RENDERER.search(body):
        return [f"{path}: block names neither an image-model Tool ({TOOL}) nor the showcase.py command that rendered it"]
    return []


def problems(root: Path, rules=RULES) -> list[str]:
    prompts = root / rules["prompts"]
    recorded = blocks(prompts.read_text(encoding="utf-8")) if prompts.is_file() else {}
    pending = {entry["path"]: entry for entry in rules["pending"]}
    out = []
    for path, entry in pending.items():
        file = root / path
        if not file.is_file() or path in recorded:
            reason = "file is gone" if not file.is_file() else "the file now has a block"
            out.append(f"{path}: pending entry is stale ({reason}); remove it from brand_regression.yaml")
        elif hashlib.sha256(file.read_bytes()).hexdigest() != entry["sha256"]:
            out.append(f"{path}: pending entry is stale (file changed); add a `## {path}` block to "
                       f"{rules['prompts']} or a reserved entry with a reason")
    for path in images(root):
        if path in recorded or path in pending:
            continue
        if any(fnmatchcase(path, entry["pattern"]) for entry in rules["reserved"]):
            continue
        out.append(f"{path}: no `## {path}` provenance block in {rules['prompts']}")
    for path, body in recorded.items():
        out += block_problems(path, body)
    return out


def test_every_exception_has_a_reason():
    for entry in RULES["reserved"] + RULES["pending"]:
        assert str(entry.get("reason", "")).strip(), entry
    for entry in RULES["pending"]:
        assert re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]), entry


def test_repository_images_have_provenance():
    assert images(ROOT), "no images found; the folders in brand_regression.yaml are wrong"
    assert problems(ROOT) == []


def test_existing_blocks_are_classified():
    recorded = blocks((ROOT / RULES["prompts"]).read_text(encoding="utf-8"))
    assert {"assets/icon.png", "docs/images/banner.png", "docs/images/card.svg",
            "assets/social-preview.png"} <= set(recorded)
    assert MODEL_FIELD.search(recorded["assets/icon.png"])  # the Codex icon is checked as an image-model block


def _tree(tmp_path, prompts):
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "PROMPTS.md").write_text(prompts, encoding="utf-8")
    return tmp_path


def test_planted_image_without_a_block_fails(tmp_path):
    root = _tree(tmp_path, "# Image provenance\n")
    (root / "docs" / "images").mkdir(parents=True)
    (root / "docs" / "images" / "hero.png").write_bytes(b"\x89PNG")
    (root / "assets" / "brand").mkdir()
    (root / "assets" / "brand" / "logo.png").write_bytes(b"\x89PNG")  # reserved: no block needed
    rules = dict(RULES, pending=[])
    assert problems(root, rules) == ["docs/images/hero.png: no `## docs/images/hero.png` provenance block in "
                                     "assets/PROMPTS.md"]


def test_image_model_block_must_name_codex(tmp_path):
    root = _tree(tmp_path, "## assets/icon.png\n- Date: 2026-12-17\n- Tool and model: Another image model / v2\n"
                           "- Prompt: (verbatim, fenced)\n\n```text\n## not a heading\n```\n")
    (root / "assets" / "icon.png").write_bytes(b"\x89PNG")
    found = problems(root, dict(RULES, pending=[]))
    assert found == ["assets/icon.png: image-model block's Tool field does not name Codex: "
                     "'Another image model / v2'"]
    (root / "assets" / "PROMPTS.md").write_text("## assets/icon.png\n- Seed: 7\n- Prompt: x\n", encoding="utf-8")
    assert problems(root, dict(RULES, pending=[])) == [
        "assets/icon.png: records an image-model call but has no Tool field naming Codex"]
    (root / "assets" / "PROMPTS.md").write_text(
        "## assets/icon.png\n- Tool and model: OpenAI image generation invoked by Codex / not exposed\n",
        encoding="utf-8")
    assert problems(root, dict(RULES, pending=[])) == []


def test_block_without_tool_or_renderer_fails(tmp_path):
    root = _tree(tmp_path, "## assets/social-preview.png\n- Date: 2026-12-17\n- Drawn by hand.\n")
    (root / "assets" / "social-preview.png").write_bytes(b"\x89PNG")
    assert problems(root, dict(RULES, pending=[])) == [
        "assets/social-preview.png: block names neither an image-model Tool (Codex) nor the showcase.py command "
        "that rendered it"]


def test_pending_entry_goes_stale_when_the_file_changes(tmp_path):
    root = _tree(tmp_path, "# Image provenance\n")
    mark = root / "assets" / "orgs" / "Pick-Your-AI" / "mark.png"
    mark.parent.mkdir(parents=True)
    mark.write_bytes(b"old")
    rules = dict(RULES, pending=[{"path": "assets/orgs/Pick-Your-AI/mark.png",
                                  "sha256": hashlib.sha256(b"old").hexdigest(), "reason": "test"}])
    assert problems(root, rules) == []
    mark.write_bytes(b"new")
    assert problems(root, rules) == ["assets/orgs/Pick-Your-AI/mark.png: pending entry is stale (file changed); add a "
                                     "`## assets/orgs/Pick-Your-AI/mark.png` block to assets/PROMPTS.md or a reserved "
                                     "entry with a reason"]
