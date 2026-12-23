"""Turn AudioSet tag scores and transcribed lines into a short timed report.

Pure standard library, so it can be tested without ComfyUI or the models.
Scores come as one {label: probability} dict per window; window i starts at
i * HOP seconds and is WINDOW seconds long.
"""
import re

WINDOW = 2.0
HOP = 1.0
BRIDGE = 2.0  # seconds a sound may dip below the threshold and still count as one

# Labels that mean a voice is producing words: they decide which parts
# Whisper transcribes, and are not listed as sounds.
VOICE = {
    "Speech", "Male speech, man speaking", "Female speech, woman speaking",
    "Child speech, kid speaking", "Conversation", "Narration, monologue", "Babbling",
    "Speech synthesizer", "Shout", "Bellow", "Yell", "Children shouting", "Whispering",
    "Singing", "Male singing", "Female singing", "Child singing", "Synthetic singing",
    "Rapping", "Choir", "Chant", "Humming", "Hubbub, speech noise, speech babble",
}
# Voices worth reporting as a sound too, since a transcript does not show them.
VOICE_AS_SOUND = {"Shout", "Yell", "Whispering", "Singing", "Male singing", "Female singing",
                  "Child singing", "Rapping", "Choir", "Chant", "Humming",
                  "Hubbub, speech noise, speech babble"}
# Labels about the recording rather than an audible event.
IGNORED = {"Silence", "Inside, small room", "Inside, large room or hall", "Inside, public space",
           "Outside, urban or manmade", "Outside, rural or natural", "Sound effect", "Noise",
           "Field recording", "Single-lens reflex camera"}
# Labels for one and the same sound; the first is the name used.
SAME_SOUND = [
    ("Dog", "Bark", "Bow-wow", "Yip", "Howl", "Growling", "Whimper (dog)"),
    ("Cat", "Meow", "Purr", "Hiss", "Caterwaul"),
    ("Crow", "Caw"),
    ("Chicken, rooster", "Cluck", "Crowing, cock-a-doodle-doo", "Fowl"),
    ("Cattle, bovinae", "Moo"), ("Sheep", "Bleat"), ("Pig", "Oink"), ("Duck", "Quack"),
    ("Horse", "Clip-clop", "Neigh, whinny"), ("Owl", "Hoot"), ("Pigeon, dove", "Coo"),
    ("Bird", "Bird vocalization, bird call, bird song", "Chirp, tweet", "Squawk"),
]
_GROUP = {label: group[0] for group in SAME_SOUND for label in group}
# A parent label is dropped where one of its children is heard.
PARENTS = {
    "Animal": ("dog", "bark", "bow-wow", "howl", "growl", "cat", "meow", "purr", "bird", "chirp",
               "horse", "cattle", "moo", "sheep", "goat", "pig", "chicken", "duck", "insect",
               "cricket", "frog", "roar", "domestic animals", "livestock", "wild animals"),
    "Domestic animals, pets": ("dog", "bark", "bow-wow", "howl", "growl", "cat", "meow", "purr"),
    "Vehicle": ("car", "truck", "bus", "motorcycle", "train", "aircraft", "boat", "engine",
                "bicycle", "traffic", "helicopter"),
    "Music": ("guitar", "piano", "drum", "violin", "orchestra", "synthesizer", "flute", "trumpet",
              "saxophone", "cello", "organ", "harp", "electronic music", "rock", "pop music",
              "jazz", "hip hop", "classical", "ambient music", "techno", "singing"),
    "Water": ("rain", "stream", "ocean", "waves", "waterfall", "splash", "faucet", "pour", "drip"),
}


def window_starts(duration):
    """Start times covering the clip; a clip shorter than a window gets one."""
    starts, t = [0.0], HOP
    while t + WINDOW <= duration + HOP / 2:
        starts.append(t)
        t += HOP
    return starts


def _stems(label):
    return [w for w in re.findall(r"[a-z]+", label.lower()) if len(w) > 3]


def _related(a, b):
    """True for near-duplicates such as 'Rain', 'Raindrop' and 'Rain on surface'."""
    if a in _GROUP or b in _GROUP:
        return _GROUP.get(a, a) == _GROUP.get(b, b)
    return any(x.startswith(y) or y.startswith(x) for x in _stems(a) for y in _stems(b))


def _merge(times, duration, bridge=BRIDGE):
    """Window starts -> [start, end] spans, joining windows up to `bridge` apart."""
    spans = []
    for t in times:
        end = min(t + WINDOW, duration)
        if spans and t <= spans[-1][1] + bridge:
            spans[-1][1] = end
        else:
            spans.append([t, end])
    return spans


def _confirmed(peaks, i, threshold):
    """Windows overlap by half, so a real sound is heard again close by. A lone hit
    counts only if it is strong, or at the clip's edge where it has no neighbour."""
    nearby = peaks[max(0, i - 2):i] + peaks[i + 1:i + 3]
    return i in (0, len(peaks) - 1) or max(nearby) >= threshold or peaks[i] >= 2 * threshold


def sound_spans(scores, duration, threshold):
    """[(start, end, label)] for every sound that passes `threshold`, in time order."""
    starts = window_starts(duration)
    totals = {}
    for window in scores:
        for label, p in window.items():
            if p >= threshold and label not in IGNORED and (label not in VOICE or label in VOICE_AS_SOUND):
                totals[label] = totals.get(label, 0.0) + p
    families = []  # strongest label first; near-duplicates join it
    for label in sorted(totals, key=totals.get, reverse=True):
        home = next((f for f in families if _related(f[0], label)), None)
        home.append(label) if home else families.append([label])
    heard = {}
    for family in families:
        peaks = [max(w.get(x, 0.0) for x in family) for w in scores]
        heard[_GROUP.get(family[0], family[0])] = [
            t for i, (t, p) in enumerate(zip(starts, peaks)) if p >= threshold and _confirmed(peaks, i, threshold)]
    for parent, children in PARENTS.items():
        if parent in heard:
            covered = {t for label, times in heard.items() if label != parent
                       and any(c in label.lower() for c in children) for t in times}
            heard[parent] = [t for t in heard[parent] if t not in covered]
    spans = [(a, b, label) for label, times in heard.items() for a, b in _merge(times, duration)]
    return sorted(spans)


def voice_spans(scores, duration, threshold, pad=0.5):
    """[(start, end)] stretches where a voice is heard, for Whisper to transcribe.

    Whisper writes things like 'Thank you.' over rain or silence, so it is only
    given these parts. A threshold of 0 gives it the whole clip.
    """
    if threshold <= 0:
        return [(0.0, duration)]
    times = [t for t, w in zip(window_starts(duration), scores)
             if max((w.get(v, 0.0) for v in VOICE), default=0.0) >= threshold]
    return [(max(0.0, a - pad), min(duration, b + pad)) for a, b in _merge(times, duration, pad * 2)]


def format_report(lines, sounds):
    """-> (dialogue, sounds, both) as text."""
    dialogue = "\n".join(f'[{a:.1f}-{b:.1f}s] "{text}"' for a, b, text in lines)
    heard = "\n".join(f"[{a:.1f}-{b:.1f}s] {label.lower()}" for a, b, label in sounds)
    both = f"Dialogue:\n{dialogue or 'none'}\n\nSounds:\n{heard or 'none detected'}"
    return dialogue, heard, both
