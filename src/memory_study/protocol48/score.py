"""Primary benchmark score adapters and controlled exact-match scoring."""
import re
import sys
import unicodedata

from .store import ROOT


def normalize(text):
    return unicodedata.normalize("NFC", text).lower().strip().rstrip(".!?").strip()


def exact(prediction, answer):
    return normalize(prediction) == normalize(answer)


def letter(output):
    line = next((s for s in output.splitlines() if s.strip()), "")
    match = re.fullmatch(r"\s*([A-D])(?:[.)])?\s*", line, re.IGNORECASE)
    return "ABCD".index(match[1].upper()) if match else None


def longbench_f1(prediction, answers):
    sys.path.insert(0, str(ROOT / "third_party/longbench/LongBench"))
    try:
        from metrics import qa_f1_score
    finally:
        sys.path.pop(0)
    return max(qa_f1_score(prediction, a) for a in answers)


def normalized_em(prediction, answers):
    sys.path.insert(0, str(ROOT / "third_party/longbench/LongBench"))
    try:
        from metrics import normalize_answer
    finally:
        sys.path.pop(0)
    return int(any(normalize_answer(prediction) == normalize_answer(a) for a in answers))
