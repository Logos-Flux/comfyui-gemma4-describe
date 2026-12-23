"""Describe Audio report tests. Pure stdlib: loads report.py by path."""

import importlib.util
import os

PATH = os.path.join(os.path.dirname(__file__), "..", "..", "nodes", "describe_audio", "report.py")
spec = importlib.util.spec_from_file_location("describe_audio_report", PATH)
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)


def test_windows_cover_the_clip_and_short_clips_get_one():
    assert report.window_starts(0.5) == [0.0]
    assert report.window_starts(5.0) == [0.0, 1.0, 2.0, 3.0]


def test_near_duplicate_labels_become_one_continuous_sound():
    scores = [{"Rain": 0.4, "Raindrop": 0.3}, {"Rain on surface": 0.5}, {"Raindrop": 0.3}, {"Rain": 0.3}]
    assert report.sound_spans(scores, 5.0, 0.15) == [(0.0, 5.0, "Rain")]


def test_parent_label_is_dropped_only_where_a_child_is_heard():
    both = [{"Animal": 0.4, "Bark": 0.3}]
    assert report.sound_spans(both, 2.0, 0.15) == [(0.0, 2.0, "Dog")]
    assert report.sound_spans([{"Animal": 0.4, "Rain": 0.5}], 2.0, 0.15) == [
        (0.0, 2.0, "Animal"), (0.0, 2.0, "Rain")]


def test_synonyms_share_one_name_and_lookalikes_do_not():
    assert report.sound_spans([{"Bark": 0.5, "Bow-wow": 0.3, "Dog": 0.2}], 2.0, 0.15) == [(0.0, 2.0, "Dog")]
    assert not report._related("Crow", "Crowing, cock-a-doodle-doo")


def test_weak_lone_hit_is_ignored_but_a_strong_one_is_kept():
    def scores(p):
        return [{}, {}, {"Crow": p}, {}, {}]
    assert report.sound_spans(scores(0.2), 6.0, 0.15) == []
    assert report.sound_spans(scores(0.4), 6.0, 0.15) == [(2.0, 4.0, "Crow")]


def test_short_dip_does_not_split_a_steady_sound():
    rain = [{"Rain": 0.4}] * 2 + [{}] * 3 + [{"Rain": 0.4}] * 2
    assert report.sound_spans(rain, 8.0, 0.15) == [(0.0, 8.0, "Rain")]


def test_speech_and_room_labels_are_not_listed_but_singing_is():
    scores = [{"Speech": 0.9, "Silence": 0.5, "Singing": 0.4, "Music": 0.02}]
    assert report.sound_spans(scores, 2.0, 0.15) == [(0.0, 2.0, "Singing")]


def test_only_voiced_parts_are_transcribed():
    scores = [{"Speech": 0.8}, {"Speech": 0.6}, {}, {}, {}, {}, {"Speech": 0.07}, {"Whispering": 0.3}]
    assert report.voice_spans(scores, 9.0, 0.15) == [(0.0, 3.5), (6.5, 9.0)]
    assert report.voice_spans([{"Rain": 0.5, "Speech": 0.07}], 2.0, 0.15) == []
    assert report.voice_spans(scores, 9.0, 0.0) == [(0.0, 9.0)]


def test_report_text():
    dialogue, sounds, both = report.format_report([(0, 1.25, "Hi.")], [(0.0, 3.0, "Rain")])
    assert dialogue == '[0.0-1.2s] "Hi."' and sounds == "[0.0-3.0s] rain"
    assert both == 'Dialogue:\n[0.0-1.2s] "Hi."\n\nSounds:\n[0.0-3.0s] rain'
    assert report.format_report([], [])[2] == "Dialogue:\nnone\n\nSounds:\nnone detected"
