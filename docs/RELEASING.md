# Releasing Gemma4 Describe

Forgejo (`agents/comfyui-gemma4-describe`) is the working repo. Public releases
are mirrored to GitHub under Logos Flux:
<https://github.com/Logos-Flux/comfyui-gemma4-describe>. The Registry identity
is node id `gemma4-describe`, publisher `logos-flux`; both are immutable once
published, so do not change them casually.

## Already in place

- Standalone node pack layout (root `__init__.py` + `WEB_DIRECTORY`).
- `pyproject.toml` with node id `gemma4-describe`, semantic version,
  `PublisherId = "logos-flux"`, `DisplayName = "Gemma4 Describe"`, icon,
  GitHub repository URLs.
- MIT `LICENSE` held by Logos Flux, README with install + wiring, no
  third-party dependencies beyond ComfyUI core.
- `.comfyignore` excluding `docs/` and `tests/` from the Registry archive.
- GitHub Actions for tests and for publishing to the Comfy Registry
  (`.github/workflows/`, the publish action needs the
  `REGISTRY_ACCESS_TOKEN` secret on the GitHub repo).
- Tests runnable without ComfyUI: `python3 -m pytest tests -q`.

## Cutting a release

1. Land work on Forgejo `main` through the usual PR flow and run the tests.
2. Bump `version` in `pyproject.toml` (semver; published versions are
   immutable) and merge that bump.
3. Push `main` and a matching `vX.Y.Z` tag to the GitHub remote, then cut
   the GitHub release from the tag with brief notes.
4. Publish to the Comfy Registry from the GitHub copy: the publish action
   runs when `pyproject.toml` changes on `main` (or trigger it manually),
   or run `comfy node publish` locally with the publisher API key. The key
   lives in OpenBao at `secret/agents/claude-code/comfy-registry-logos-flux`
   and as the GitHub repo secret `REGISTRY_ACCESS_TOKEN`. Never commit it.
5. Verify the new version on registry.comfy.org and by installing it into
   a clean ComfyUI custom_nodes folder.

## Before a release

- Run the tests and one real run against a served Gemma 4 (see CLAUDE.md).
- Check that every preset is original text: no vendor prompt guide or system
  prompt pasted in.

## Never change

Node class names (`Gemma4Describe`, `Gemma4ServiceControl`), input names or
their order (new inputs go at the end of `optional`), or a preset or group
name without adding the old name to `LEGACY_PRESETS` in `presets.py`: saved
user workflows depend on them.
