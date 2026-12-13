"""What we ask the AI, and how we read its answer. Pure functions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .const import SUBJECTS

LANGUAGE_NAMES = {
    "da": "Danish",
    "de": "German",
    "en": "English",
    "es": "Spanish",
    "fi": "Finnish",
    "fr": "French",
    "it": "Italian",
    "nb": "Norwegian Bokmål",
    "nl": "Dutch",
    "nn": "Norwegian Nynorsk",
    "no": "Norwegian Bokmål",
    "pl": "Polish",
    "pt": "Portuguese",
    "sv": "Swedish",
}

# The answer we ask for, in the format of `ai_task.generate_data`'s `structure`. The
# order matters: a model fills the fields in this order, and judging activity after
# describing what it sees makes small models far more consistent.
STRUCTURE: dict[str, Any] = {
    "description": {
        "description": "1 to 2 sentences about what is clearly visible.",
        "required": True,
        "selector": {"text": {}},
    },
    "title": {
        "description": "3 to 7 words naming the subject and what it does.",
        "required": True,
        "selector": {"text": {}},
    },
    "subject": {
        "description": "The main subject that is clearly visible.",
        "required": True,
        "selector": {"select": {"options": SUBJECTS}},
    },
    "activity": {
        "description": (
            "True only when a real person, vehicle, animal or delivery is clearly visible."
        ),
        "required": True,
        "selector": {"boolean": {}},
    },
}


def answer_structure(frame_count: int, pick_frame: bool) -> dict[str, Any]:
    """Keep the original schema for single images and cameras without frame selection."""
    if not pick_frame or frame_count < 2:
        return STRUCTURE
    return {
        **STRUCTURE,
        "best_frame": {
            "description": "Number of the frame showing the subject most clearly, starting at 1.",
            "required": True,
            "selector": {"select": {"options": [str(i) for i in range(1, frame_count + 1)]}},
        },
    }


DETECTOR_HINTS = {
    "person": "A detector reported a person.",
    "vehicle": "A detector reported a vehicle.",
    "animal": "A detector reported an animal.",
    "package": "A detector reported a package.",
    "motion": "A detector reported motion.",
    "sound": "A detector reported a sound.",
}
# A pressed button isn't a detector that can be wrong, and someone at a doorbell stands
# close to its camera.
RING_HINT = (
    "Someone pressed the doorbell, so a visitor is most likely there. A visitor can be so "
    "close to the camera that they are only partly in view or a little blurred; they still "
    "count."
)


def language_name(language: str) -> str:
    """'nb' or 'nb-NO' → 'Norwegian Bokmål'. A longer value is taken as a name already."""
    code = language.strip()
    base = code.split("-")[0].split("_")[0].lower()
    if base in LANGUAGE_NAMES:
        return LANGUAGE_NAMES[base]
    return code if len(code) > 3 else f"the language with code '{code}'"


def build_instructions(
    *,
    camera_name: str,
    frame_count: int,
    language: str,
    labels: list[str],
    extra: list[str],
    pick_frame: bool = False,
) -> str:
    """The instructions for one analysis."""
    frames = "one frame" if frame_count == 1 else f"{frame_count} frames, in time order,"
    lines = [
        f'You see {frames} from the camera "{camera_name}".',
        *_hints(labels),
        "Describe only what is actually visible. Don't guess.",
        "- description: 1 to 2 natural sentences (15 to 45 words) about the people, vehicles, "
        "animals or deliveries that are clearly visible: how many, visible clothes and colours, "
        "what they actually do, direction only when it is clear, and items they clearly carry. "
        "If none is clearly visible, say so. Shadows, reflections, plants, furniture, text, "
        "image noise and blurry shapes don't count.",
        "- title: 3 to 7 words naming the subject and what it does. Don't name the camera, "
        "and don't use generic titles such as 'Person detected'.",
        "- subject: the main subject, or other when none is clearly visible.",
        "- activity: true when your description names a person, vehicle, animal or delivery "
        "that is clearly visible; otherwise false.",
        "Don't say that something was detected or recorded. Don't mention images, frames "
        "or clips. Don't identify anyone. Ignore the background and fixed objects.",
        f"Write the title and the description in {language_name(language)}.",
        *(
            [f"- best_frame: choose the clearest subject view (1 to {frame_count}, in order)."]
            if pick_frame and frame_count > 1
            else []
        ),
        *[text.strip() for text in extra if text and text.strip()],
    ]
    return "\n".join(lines)


def _hints(labels: list[str]) -> list[str]:
    """What started the analysis. A ring outweighs any detector."""
    if "chime" in labels:
        return [RING_HINT]
    detected = " ".join(DETECTOR_HINTS[label] for label in labels if label in DETECTOR_HINTS)
    return [f"{detected} The detector can be wrong."] if detected else []


@dataclass(slots=True, frozen=True)
class Answer:
    """The AI's answer, cleaned up. `activity` is None when the answer didn't say."""

    activity: bool | None
    subject: str | None
    title: str
    description: str | None
    best_frame: int | None = None


def _text(value: Any) -> str:
    return " ".join(str(value).split()) if value is not None else ""


def parse_answer(data: Any) -> Answer:
    """Read the structured answer, tolerating missing or loosely typed fields."""
    if not isinstance(data, dict):
        text = _text(data)
        return Answer(activity=None, subject=None, title="", description=text or None)
    activity = data.get("activity")
    if isinstance(activity, str):
        activity = {"true": True, "false": False}.get(activity.strip().lower())
    elif not isinstance(activity, bool):
        activity = None
    subject = _text(data.get("subject")).lower() or None
    if subject not in SUBJECTS:
        subject = None
    description = _text(data.get("description"))
    frame = _text(data.get("best_frame"))
    return Answer(
        activity=activity,
        subject=subject,
        title=_text(data.get("title")),
        description=description or None,
        best_frame=int(frame)
        if len(frame) <= 2 and frame.isascii() and frame.isdecimal()
        else None,
    )


def category_for(answer: Answer | None, labels: list[str]) -> str:
    """The event category, in the names the card uses."""
    if "chime" in labels:
        return "doorbell"
    if answer and answer.subject and answer.subject != "other":
        return answer.subject
    # Without the AI's subject, what the detector looked for; a person first, as before.
    for subject in SUBJECTS:
        if subject in labels and subject != "other":
            return subject
    return "motion"
