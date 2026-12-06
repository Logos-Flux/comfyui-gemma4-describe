"""Gemma4 Describe preset tests. Pure stdlib: loads presets.py by path and
runs md2presets.py as a script, so neither ComfyUI nor torch is needed.
Run: python3 -m pytest tests -q"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
PACK_DIR = os.path.join(ROOT, "nodes", "gemma4_describe")
FAMILY_JS = os.path.join(ROOT, "web", "gemma4_family.js")


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(PACK_DIR, filename))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


presets = _load("gemma4_presets", "presets.py")

GI, GT = "General Image i2t it2t", "General Text t2t"
IMAGE_PRESETS = [
    f"{GI} / short caption", f"{GI} / tags", f"{GI} / detailed description",
    f"{GI} / ultra detailed description", f"{GI} / cinematic description",
    f"{GI} / detailed analysis", f"{GI} / subject only", f"{GI} / background only",
    f"{GI} / style and medium", f"{GI} / interior background (exhaustive)",
    "Krea-2 / i2i detail prompt", "Krea-2 / identity edit",
    "Krea-2 / subject lora caption", "Krea-2 / style lora caption",
    "LTX2-5 / i2v prompt",
    "H3-video / i2va prompt", "H3-video / ref prompt", "H3-video / fl2va prompt",
    "H3-video / l2va",
]
TEXT_PRESETS = [
    f"{GT} / refine (text)", f"{GT} / enhance (text)", f"{GT} / creative rewrite (text)",
    f"{GT} / highly creative rewrite (text)", f"{GT} / artistic style (text)",
    f"{GT} / technical specs (text)", f"{GT} / detailed visual (text)",
    "Krea-2 / t2i prompt", "Krea-2 / t2i layout", "Krea-2 / polish",
    "LTX2-5 / t2v prompt", "LTX2-5 / multi-shot", "LTX2-5 / camera-movement",
    "LTX2-5 / lighting", "LTX2-5 / anime", "LTX2-5 / layout2render",
    "LTX2-5 / union-control-restyle", "LTX2-5 / video-upscaling",
    "H3-video / t2v prompt",
    "H3-image / t2i-h3-general", "H3-image / t2i cinematic-photography",
    "H3-image / t2i video-keyframe", "H3-image / t2i design-layout",
]
BOTH_PRESETS = [
    "Krea-2 / general edit", "Krea-2 / background replacement", "Krea-2 / relighting",
    "Krea-2 / restyle",
    "H3-image / i2i single-image-edit", "H3-image / i2i id-preserve",
    "H3-image / i2i add-text", "H3-image / ref2va-style multi-image-ref",
]
ANY_PRESETS = ["H3-video / full-ref-edit", "H3-video / full-ref-video-continue",
               "H3-video / audio-ref"]


def test_every_expected_preset_loads_with_text_and_systems():
    table = presets.load_presets()
    assert presets._presets_cache["error"] is None
    assert presets.DEFAULT_PRESET in table
    for name in IMAGE_PRESETS + TEXT_PRESETS + BOTH_PRESETS:
        p = table[name]
        assert p["text"].strip() and p["system"].strip() and p["system_text"].strip(), name
    assert {table[n]["input"] for n in IMAGE_PRESETS} == {"image"}
    assert {table[n]["input"] for n in TEXT_PRESETS} == {"text"}
    assert {table[n]["input"] for n in BOTH_PRESETS} == {"both"}
    assert {table[n]["input"] for n in ANY_PRESETS} == {"any"}
    # every compiled preset is in exactly one of the lists above
    listed = IMAGE_PRESETS + TEXT_PRESETS + BOTH_PRESETS + ANY_PRESETS
    assert sorted(listed) == sorted(table)


def test_legacy_names_resolve_and_unknown_is_none():
    for legacy, grouped in presets.LEGACY_PRESETS.items():
        assert presets.resolve_preset(legacy) == presets.resolve_preset(grouped) is not None
    assert presets.resolve_preset("no such preset") is None
    assert presets.resolve_preset("custom")["input"] == "any"


def test_group_system_covers_both_modes_shared_does_not():
    table = presets.load_presets()
    h3 = table["H3-video / i2va prompt"]
    assert h3["system"] == h3["system_text"]
    assert "&lt;" not in h3["system"] and "<Picture 1>" in h3["system"]
    assert table["LTX2-5 / i2v prompt"]["system"].startswith("You write prompts for the LTX-2.5")
    general = table[f"{GI} / tags"]
    assert general["system"] != general["system_text"]
    assert general["system"] != h3["system"]


def test_min_tokens_raises_max_tokens_but_never_lowers_it():
    req = presets.build_request("H3-video / ref prompt", has_image=True, max_tokens=512)
    assert req["max_tokens"] == 3000
    req = presets.build_request("H3-video / ref prompt", has_image=True, max_tokens=8192)
    assert req["max_tokens"] == 8192
    req = presets.build_request(f"{GI} / tags", has_image=True, max_tokens=64)
    assert req["max_tokens"] == 64


def test_any_presets_work_from_text_alone_or_with_an_image():
    name = "H3-video / full-ref-edit"
    assert presets.build_request(name, text="make the car blue")["use_image"] is False
    assert presets.build_request(name, text="make the car blue", has_image=True)["use_image"]


def test_image_mode_appends_custom_then_text_as_intent():
    table = presets.load_presets()
    plain = presets.build_request(f"{GI} / short caption", has_image=True)
    assert plain["use_image"] and plain["instruction"] == table[f"{GI} / short caption"]["text"]
    assert plain["system"] == table[f"{GI} / short caption"]["system"]
    req = presets.build_request(f"{GI} / short caption", custom_instruction="mention the rain",
                                text="she walks away", has_image=True)
    i = req["instruction"]
    assert i.index("Additional constraint: mention the rain") < i.index(
        "User's intent for the result:\nshe walks away")


def test_text_mode_uses_text_system_and_ignores_a_connected_image():
    table = presets.load_presets()
    name = f"{GT} / enhance (text)"
    for has_image in (False, True):
        req = presets.build_request(name, text="a cat on a roof", has_image=has_image)
        assert req["use_image"] is False
        assert req["system"] == table[name]["system_text"]
        assert req["instruction"].endswith("User prompt:\na cat on a roof")


def test_missing_inputs_raise_clear_errors():
    with pytest.raises(RuntimeError, match="no image is connected"):
        presets.build_request(f"{GI} / tags", text="x", has_image=False)
    with pytest.raises(RuntimeError, match="`text` is empty"):
        presets.build_request(f"{GT} / enhance (text)", has_image=True)
    with pytest.raises(RuntimeError, match="as well as the image"):
        presets.build_request("Krea-2 / general edit", has_image=True)
    with pytest.raises(RuntimeError, match="Unknown preset"):
        presets.build_request("no such preset", has_image=True)


def test_custom_preset():
    with pytest.raises(RuntimeError, match="custom_instruction is empty"):
        presets.build_request("custom", has_image=True)
    with pytest.raises(RuntimeError, match="Nothing to work from"):
        presets.build_request("custom", custom_instruction="do that", has_image=False)
    req = presets.build_request("custom", custom_instruction="do that", has_image=True)
    assert req["instruction"] == "do that" and req["use_image"]
    req = presets.build_request("custom", text="do this", has_image=False)
    assert req["instruction"] == "User prompt:\ndo this" and not req["use_image"]


def test_clean_caption_strips_lead_ins_and_quotes():
    assert presets.clean_caption('Here is a description: "a cat" ') == "a cat"
    assert presets.clean_caption("a cat") == "a cat"


def test_bad_presets_file_keeps_last_good_copy(tmp_path, monkeypatch):
    good = dict(presets.load_presets())
    bad = tmp_path / "presets.json"
    monkeypatch.setattr(presets, "PRESETS_FILE", str(bad))
    for broken in ("{not json", '{"groups": {"G": {"presets": {"p": {"min_tokens": [1]}}}}}'):
        bad.write_text(broken)
        presets._presets_cache["mtime"] = None
        assert presets.load_presets() == good
        assert presets._presets_cache["error"]
    monkeypatch.undo()
    presets._presets_cache["mtime"] = None  # force a clean re-read for later tests
    assert presets.load_presets() == good and presets._presets_cache["error"] is None


def _md2presets(workdir, *args):
    return subprocess.run([sys.executable, os.path.join(workdir, "md2presets.py"), *args],
                          capture_output=True, text=True)


def _scratch_pack(tmp_path):
    """md2presets.py works on the presets.json/prompts next to it, so test a copy."""
    work = tmp_path / "pack"
    work.mkdir()
    shutil.copy(os.path.join(PACK_DIR, "md2presets.py"), work)
    (work / "presets.json").write_text("{}\n")
    prompts = work / "prompts"
    (prompts / "General").mkdir(parents=True)
    (prompts / "_system.md").write_text("Shared system.\n")
    (prompts / "_system_text.md").write_text("Shared text system.\n")
    (prompts / "General" / "_system.md").write_text("General system.\n")
    (prompts / "General" / "tags.md").write_text("Tag it.\n")
    (prompts / "General" / "long.md").write_text(
        "---\ninput: text\nmin_tokens: 2000\n---\nLong text.\n")
    (prompts / "General" / "README.md").write_text("Notes for people, not a preset.\n")
    (prompts / "old" / "General").mkdir(parents=True)
    (prompts / "old" / "General" / "parked.md").write_text("Parked draft.\n")
    (tmp_path / "loose.md").write_text(
        "---\ngroup: Elsewhere\nname: loose preset\n---\nLoose text.\n")
    return work


def test_md2presets_add_update_frontmatter_and_prune(tmp_path):
    work = _scratch_pack(tmp_path)
    out = work / "presets.json"

    r = _md2presets(str(work), "--dry-run")
    assert r.returncode == 0 and "added    General / tags" in r.stdout
    assert json.loads(out.read_text()) == {}

    assert _md2presets(str(work)).returncode == 0
    data = json.loads(out.read_text())
    assert data["system"] == "Shared system."
    assert data["system_text"] == "Shared text system."
    assert data["groups"]["General"]["system"] == "General system."
    assert data["groups"]["General"]["presets"]["tags"] == "Tag it."
    assert set(data["groups"]) == {"General"}  # old/ is skipped
    assert "README" not in data["groups"]["General"]["presets"]
    assert data["groups"]["General"]["presets"]["long"] == {
        "text": "Long text.", "min_tokens": 2000, "input": "text"}
    assert "already up to date" in _md2presets(str(work)).stdout

    # a file outside prompts/ is placed by its front matter
    r = _md2presets(str(work), str(tmp_path / "loose.md"))
    assert "added    Elsewhere / loose preset" in r.stdout
    # ... and one with no group is refused
    (tmp_path / "nogroup.md").write_text("x")
    assert _md2presets(str(work), str(tmp_path / "nogroup.md")).returncode != 0

    # deleting a .md keeps the preset (with a note) until --prune
    (work / "prompts" / "General" / "tags.md").unlink()
    r = _md2presets(str(work))
    assert "note: General / tags is only in presets.json" in r.stdout
    assert "tags" in json.loads(out.read_text())["groups"]["General"]["presets"]
    r = _md2presets(str(work), "--prune")
    assert "removed  General / tags" in r.stdout
    data = json.loads(out.read_text())
    assert "tags" not in data["groups"]["General"]["presets"]
    assert "Elsewhere" not in data["groups"]  # loose.md is not under prompts/


def test_committed_presets_json_matches_prompts(tmp_path):
    """presets.json is generated: it must be exactly what prompts/ compiles to."""
    work = tmp_path / "pack"
    work.mkdir()
    for name in ("md2presets.py", "presets.json"):
        shutil.copy(os.path.join(PACK_DIR, name), work)
    shutil.copytree(os.path.join(PACK_DIR, "prompts"), work / "prompts")
    r = _md2presets(str(work), "--prune")
    assert r.returncode == 0 and "already up to date" in r.stdout, r.stdout + r.stderr


def test_family_filter_js_is_shipped_and_targets_the_node():
    js = open(FAMILY_JS).read()
    assert 'node.comfyClass !== "Gemma4Describe"' in js
    assert "serialize: false" in js  # must never enter widgets_values


def test_example_workflow_uses_current_presets_and_public_defaults():
    doc = json.loads(open(os.path.join(ROOT, "example_workflows",
                                       "Gemma4_Describe_Example.json")).read())
    gemma = [n for n in doc["nodes"] if n["type"] == "Gemma4Describe"]
    assert len(gemma) == 3
    table = presets.load_presets()
    for n in gemma:
        w = n["widgets_values"]
        assert w[0] in table, w[0]  # a current name, not a legacy alias
        assert w[10] == "http://127.0.0.1:8000/v1" and w[11] == "" and w[12] == ""
