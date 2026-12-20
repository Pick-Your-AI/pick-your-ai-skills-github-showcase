# Pick Your AI brand kit (vendored)

Files copied **unchanged** from [Pick-Your-AI/pick-your-ai-brand-kit](https://github.com/Pick-Your-AI/pick-your-ai-brand-kit) at the release pinned in `references/brand.yaml` (`brand_kit`): **v1.0.1** (tag commit `4b841929631bec7aab19488b35b04468fbe83c32`). The layout mirrors the kit's, so every file here sits at its path in the kit.

| File | Use here | sha256 |
| --- | --- | --- |
| `tokens/tokens.flat.json` | Resolves `kit:` colours in `references/brand.yaml` at load time (`scripts/ctshowcase/kit.py`) | `sha256sum` it; it must match the kit tag byte for byte |
| `logo/checksums.txt`, `logo/retired-checksums.txt` | The kit's logo checksums; `tests/test_brand_kit_pin.py` checks every vendored logo file against them | — |
| `logo/png/mark-512.png` | The `Pick-Your-AI` org mark (`orgs.Pick-Your-AI.mark`) | `9d0f9485216a143f862a32eae06dd2a84e810e5557053f30bf5da645e1a7fe6d` |
| `LICENSE`, `NOTICE` | The kit's MIT licence (tokens) and its notice that the name, mark and lockups are **not** MIT-licensed | — |

Do not edit, re-export, optimise, recolour or crop anything here. A new colour, font or logo variant starts as a Decision issue in the brand kit repository. The Pick Your AI name and logo may be used unmodified to refer to Pick Your AI accurately ([kit `logo/README.md`, "Use of the name and logo"](https://github.com/Pick-Your-AI/pick-your-ai-brand-kit/blob/v1.0.1/logo/README.md#use-of-the-name-and-logo)); they are not covered by this repository's MIT licence or by `BRAND_ASSETS.md`'s CompleteTech reservation.

## Updating the pin

Use a release tag, never `main`. From the repository root, with the kit cloned at `$KIT`:

```sh
TAG=v1.0.1                                   # the release to pin
git -C "$KIT" fetch --tags && git -C "$KIT" checkout --quiet "$TAG"
(cd assets/brand-kit && git ls-files -- . ':!README.md' | while read -r f; do cp "$KIT/$f" "$f"; done)
# then set brand_kit.version and brand_kit.tag in references/brand.yaml to the new release, and:
python scripts/showcase.py config --write-lock
python -m pytest tests/test_brand_kit_pin.py tests/test_config.py
python scripts/run_ci_tests.py && python scripts/validate_quality.py && python scripts/validate_package.py
```

If the kit renamed or removed a file this folder uses, `cp` fails: read the kit's `CHANGELOG.md` first. A minor release can change colour values. Review the re-rendered Pick Your AI outputs on a contact sheet before merging. Other families never read this folder.
