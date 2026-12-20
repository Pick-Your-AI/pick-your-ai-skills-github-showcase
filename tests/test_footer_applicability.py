"""Footer and doctor share the same repository applicability (#44)."""
import copy
import json

import pytest
import yaml

from conftest import run_cli


@pytest.mark.parametrize("owner,repo,fork,footer,expected", [
    ("Northwind-Trading-Co", "sample", False, False, "n/a"),
    ("Northwind-Trading-Co", "sample", False, "hold", "hold"),
    ("Northwind-Trading-Co", "sample", False, True, "fail"),
    ("romgenie-following-repos", "sample", True, False, "n/a"),
    ("romgenie-following-repos", "sample", False, False, "hold"),
    ("romgenie-following-repos", ".github", False, False, "fail"),
])
def test_footer_doctor_agreement(brand, tmp_path, owner, repo, fork, footer, expected):
    raw = copy.deepcopy(brand.raw)
    raw["orgs"][owner]["footer"] = footer
    cfg = tmp_path / "brand.yaml"
    cfg.write_text(yaml.safe_dump(raw), encoding="utf-8")
    meta = tmp_path / "meta.json"
    meta.write_text(json.dumps({"owner": owner, "repo": repo, "fork": fork, "visibility": "public",
                               "description": "Inspect synthetic records.", "license": "MIT"}), encoding="utf-8")
    readme = tmp_path / "README.md"
    readme.write_text("# Synthetic test\n", encoding="utf-8")
    common = ("--config", cfg, "--meta", meta, "--repo-dir", tmp_path)
    checked = run_cli(*common, "footer", "--check", readme)
    row = run_cli(*common, "doctor", "--format", "json")
    actual = json.loads(checked.stdout)
    cells = json.loads(row.stdout)["cells"]
    assert cells["footer"].split(":")[0] == expected
    assert actual["result"].split(":")[0] == {"n/a": "exempt"}.get(expected, expected)
    if expected == "n/a":
        assert checked.returncode == 0
    elif expected == "fail":
        assert checked.returncode == 1


def test_explicit_footer_owner_must_match_metadata(tmp_path):
    meta = tmp_path / "meta.json"
    meta.write_text(json.dumps({"owner": "Northwind-Trading-Co", "repo": "sample"}), encoding="utf-8")
    out = run_cli("--meta", meta, "--no-repo-dir", "footer", "--org", "LibreEvolve")
    assert out.returncode == 2 and "does not match" in out.stdout + out.stderr


@pytest.mark.parametrize("grant_scope,approved,expiry,expected", [
    (["sample"], True, "2099-12-31", 1),
    (["*"], True, "2099-12-31", 1),
    (["other"], True, "2099-12-31", 2),
    (["sample"], False, "2099-12-31", 2),
    (["sample"], True, "2000-01-01", 2),
])
def test_repository_footer_rechecks_scoped_consent(brand, tmp_path, grant_scope, approved, expiry, expected):
    """The footer path must use its repo, and cannot turn an invalid grant into an exemption."""
    raw = copy.deepcopy(brand.raw)
    raw["owners"]["t3"].append("Northwind-Trading-Co")
    raw["orgs"]["Northwind-Trading-Co"]["footer"] = True
    config = tmp_path / "brand.yaml"
    config.write_text(yaml.safe_dump(raw), encoding="utf-8")
    meta = tmp_path / "meta.json"
    meta.write_text(json.dumps({"owner": "Northwind-Trading-Co", "repo": "sample", "visibility": "public"}),
                    encoding="utf-8")
    signoff = tmp_path / "signoffs.yaml"
    signoff.write_text(yaml.safe_dump({"signoffs": [{"id": "synthetic-footer", "owner": "Northwind-Trading-Co",
                       "repos": grant_scope, "approved": approved, "approver": "synthetic-co-owner",
                       "approved_on": "1990-01-01", "expires": expiry}]}), encoding="utf-8")
    readme = tmp_path / "README.md"
    readme.write_text("# Synthetic fixture\n", encoding="utf-8")
    common = ("--config", config, "--meta", meta, "--repo-dir", tmp_path, "--allow-t3", "--t3-signoff-file", signoff)
    checked = run_cli(*common, "footer", "--check", readme)
    assert checked.returncode == expected, checked.stdout + checked.stderr
    if expected == 1:
        assert json.loads(checked.stdout)["result"] == "fail:missing"
        doctor = run_cli(*common, "doctor", "--format", "json")
        assert json.loads(doctor.stdout)["cells"]["footer"] == "fail"
    else:
        assert "t3-signoff" in checked.stdout + checked.stderr


@pytest.mark.parametrize("owner,repo,fork,footer,visibility,expected,check_result", [
    ("LibreEvolve", "sample", False, False, "public", "n/a", "exempt"),
    ("Northwind-Trading-Co", "sample", False, True, "private", "unknown", "fail"),
    ("Northwind-Trading-Co", "sample", False, "hold", "public", "hold", "hold"),
    ("romgenie-following-repos", "sample", True, False, "public", "n/a", "exempt"),
    ("romgenie-following-repos", "sample", False, False, "public", "hold", "hold"),
    ("romgenie-following-repos", ".github", False, False, "public", "unknown", "fail"),
    ("Northwind-Trading-Co", "sample", False, True, None, "unknown", "fail"),
])
def test_no_checkout_footer_applicability(brand, tmp_path, owner, repo, fork, footer, visibility, expected, check_result):
    raw = copy.deepcopy(brand.raw)
    raw["orgs"][owner]["footer"] = footer
    cfg = tmp_path / "brand.yaml"
    cfg.write_text(yaml.safe_dump(raw), encoding="utf-8")
    meta = tmp_path / "meta.json"
    data = {"owner": owner, "repo": repo, "fork": fork}
    if visibility is not None:
        data["visibility"] = visibility
    meta.write_text(json.dumps(data), encoding="utf-8")
    readme = tmp_path / "README.md"
    readme.write_text("# Synthetic test\n", encoding="utf-8")
    common = ("--config", cfg, "--meta", meta, "--no-repo-dir")
    checked = run_cli(*common, "footer", "--check", readme)
    row = run_cli(*common, "doctor", "--format", "json")
    assert json.loads(checked.stdout)["result"].split(":")[0] == check_result
    result = json.loads(row.stdout)
    assert result["cells"]["footer"] == expected
    if visibility is None:
        assert "needs-input:visibility" in result["logs"]


def test_no_checkout_refused_owner_and_scoped_consent(tmp_path):
    meta = tmp_path / "meta.json"
    readme = tmp_path / "README.md"
    readme.write_text("# Synthetic test\n", encoding="utf-8")
    meta.write_text(json.dumps({"owner": "BunsDev", "repo": "sample"}), encoding="utf-8")
    common = ("--meta", meta, "--no-repo-dir")
    for command in (("footer", "--check", readme), ("doctor", "--format", "json")):
        refused = run_cli(*common, *command)
        assert refused.returncode == 2
        assert "exempt" in refused.stdout + refused.stderr

    meta.write_text(json.dumps({"owner": "Pick-Your-AI", "repo": "sample"}), encoding="utf-8")
    signoff = tmp_path / "signoffs.yaml"
    signoff.write_text(yaml.safe_dump({"signoffs": [{"id": "synthetic", "owner": "Pick-Your-AI",
                       "repos": ["other"], "approved": True, "approver": "co-owner",
                       "approved_on": "1990-01-01", "expires": "2099-12-31"}]}), encoding="utf-8")
    common = ("--meta", meta, "--no-repo-dir", "--allow-t3", "--t3-signoff-file", signoff)
    checked = run_cli(*common, "footer", "--check", readme)
    assert checked.returncode == 2 and "t3-signoff" in checked.stdout + checked.stderr
    row = run_cli(*common, "doctor", "--format", "json")
    assert json.loads(row.stdout)["cells"]["footer"] == "hold"


def test_footer_check_infers_checkout_from_target_file_not_unrelated_cwd(tmp_path, monkeypatch, brand):
    """footer --check resolves implicit git ownership from the checked README's checkout, not an unrelated CWD."""
    import importlib.util
    import os
    import subprocess
    import sys

    from conftest import ROOT
    from ctshowcase import footer

    t3_repo = tmp_path / "t3-repo"
    subprocess.run(["git", "init", str(t3_repo)], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(t3_repo), "remote", "add", "origin", "https://github.com/Pick-Your-AI/sample.git"],
        check=True,
        capture_output=True,
    )
    t3_readme = t3_repo / "README.md"
    t3_readme.write_text("# T3 repo\n\n" + footer.block(brand) + "\n", encoding="utf-8")

    standalone_dir = tmp_path / "standalone"
    standalone_dir.mkdir()
    standalone_readme = standalone_dir / "README.md"
    standalone_readme.write_text("# Standalone\n\n" + footer.block(brand) + "\n", encoding="utf-8")

    monkeypatch.setenv("GITHUB_REPOSITORY", "Pick-Your-AI/pick-your-ai-skills-github-showcase")
    script = str(ROOT / "scripts" / "showcase.py")
    env = dict(os.environ)

    # 1. Checking an external file while CWD is a T3 checkout does not leak CWD's T3 refusal onto it.
    ext = subprocess.run(
        [sys.executable, script, "footer", "--check", str(standalone_readme)],
        cwd=t3_repo,
        capture_output=True,
        text=True,
        env=env,
    )
    assert ext.returncode == 0, ext.stdout + ext.stderr
    assert json.loads(ext.stdout)["result"] == "pass"

    # 2. Checking a README inside a T3 checkout STILL enforces T3 co-owner sign-off from inside AND outside CWD.
    for cwd in (t3_repo, standalone_dir):
        refused = subprocess.run(
            [sys.executable, script, "footer", "--check", str(t3_readme)],
            cwd=cwd,
            capture_output=True,
            text=True,
            env=env,
        )
        assert refused.returncode == 2, refused.stdout + refused.stderr
        assert "t3-signoff" in refused.stdout + refused.stderr

    # 3. Symlink outside T3 checkout pointing into T3 checkout still enforces T3 refusal (POSIX / symlink-enabled).
    link_readme = standalone_dir / "linked-README.md"
    try:
        link_readme.symlink_to(t3_readme)
    except OSError:
        link_readme = None
    if link_readme is not None:
        refused_link = subprocess.run(
            [sys.executable, script, "footer", "--check", str(link_readme)],
            cwd=standalone_dir,
            capture_output=True,
            text=True,
            env=env,
        )
        assert refused_link.returncode == 2, refused_link.stdout + refused_link.stderr
        assert "t3-signoff" in refused_link.stdout + refused_link.stderr

    # 4. Dogfood quality gate selects --no-repo-dir on a fork checkout and --repo-dir on upstream / non-git.
    spec = importlib.util.spec_from_file_location("validate_quality_fork_test", ROOT / "scripts" / "validate_quality.py")
    vq = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vq)
    meta = ROOT / "examples" / "meta" / "github-showcase-skill.json"

    assert "--no-repo-dir" in vq._dogfood_repo_flags(meta, root=t3_repo)
    assert "--repo-dir" in vq._dogfood_repo_flags(meta, root=standalone_dir)

    upstream_repo = tmp_path / "upstream-repo"
    subprocess.run(["git", "init", str(upstream_repo)], check=True, capture_output=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(upstream_repo),
            "remote",
            "add",
            "origin",
            "https://github.com/CompleteTech-Skills/github-showcase-skill.git",
        ],
        check=True,
        capture_output=True,
    )
    assert "--repo-dir" in vq._dogfood_repo_flags(meta, root=upstream_repo)
