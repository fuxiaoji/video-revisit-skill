"""User workflows built from the shared sample index and original frame reader."""
from collections import Counter
from hashlib import sha256
import math

from .media import contact_page, publish_file, read_at, seconds
from .reader import build_pack, terms, text_notes


LECTURE_QUESTION = (
    "Write chronological lecture notes with 6–8 main facts. Identify specific worked examples, "
    "formulas, measurements, or results when legible. Cite observed times, and mark uncertain details."
)
FIND_PROMPT = (
    "Find evidence for the query. Treat the suggested times as leads. "
    "Verify the requested fact from the original frames and describe any remaining uncertainty."
)
STOP_WORDS = set(("what how why the and which when where who does did shown with from this that in of is was it to or "
                  "讲师 画面 什么 哪个 那个").split())


def lecture_notes(path, root, info, profile="atlas16", context=""):
    pack, _ = build_pack(path, root, info, "overview", profile=profile, context=context)
    duration = info["duration_s"]
    excerpts = []
    chapters = min(8, max(1, math.ceil(duration / 600)))
    for i in range(chapters):
        start = duration * i / chapters
        end = duration * (i + 1) / chapters
        available = [row for row in info["notes"] if start <= row["start"] < end]
        if available:
            excerpt = text_notes(available, LECTURE_QUESTION, duration, 34)
            if excerpt:
                excerpts.append(excerpt)
    pack["question"] = LECTURE_QUESTION
    pack["command"] = "lecture-notes"
    if excerpts:
        pack["text"] += "\nTimed OCR or transcript observations, spread across the video:\n" + "\n".join(excerpts)
    return pack


def evidence_candidates(info, query, limit=3):
    """Return diverse, ranked OCR/caption hits; common words get less weight."""
    keywords = terms(query) - STOP_WORDS
    notes = [(row, terms(row['text']) & keywords) for row in info['notes']
             if 0 <= row['start'] < info['duration_s']]
    counts = Counter(word for _, hits in notes for word in hits)
    ranked = sorted(((sum(counts[word] ** -0.5 for word in hits),
                      row["kind"] == "ocr", row["start"], row) for row, hits in notes if hits),
                    key=lambda row: (-row[0], -row[1], row[2]))
    selected = []
    for strength, _, point, row in ranked:
        if any(abs(point - hit["seconds"]) < 15 for hit in selected):
            continue
        selected.append({"seconds":point, "kind":row["kind"], "excerpt":row["text"][:200], "score":round(strength, 5)})
        if len(selected) >= limit:
            break
    return selected


def original_points(path, root, info, points):
    duration = info["duration_s"]
    if not points or any(not isinstance(s, (int, float)) or not math.isfinite(s) or not 0 <= s < duration
                         for s in points):
        raise ValueError("Use one or more times within the video")
    handle = sha256(repr((info['sha256'], tuple(points))).encode()).hexdigest()[:20]
    folder = root / "workflows" / handle
    folder.mkdir(parents=True, exist_ok=True)
    evidence = []
    tiles = []
    for pts, image in dict(read_at(path, info, points)).items():
        actual = seconds(pts, info)
        original = folder / f"pts-{pts}.png"
        if not original.is_file():
            with publish_file(original) as temporary:
                image.save(temporary, "PNG")
        evidence.append({"pts":pts, "seconds":actual, "original":str(original),
                         "width":image.width, "height":image.height})
        tiles.append((image, f"{actual:.3f}s", None))
    if not tiles:
        raise ValueError("None of the requested original observations could be decoded")
    decoded_key = sha256(repr([r["pts"] for r in evidence]).encode()).hexdigest()[:12]
    sheet = folder / f"evidence-{decoded_key}.jpg"
    if not sheet.is_file():
        contact_page(tiles, sheet)
    return {"images":[str(sheet)], "evidence":evidence}


def find_evidence(path, root, info, query, profile="atlas16", context=""):
    if not query.strip():
        raise ValueError("Provide a question or keyword")
    found = evidence_candidates(info, query)
    pack, _ = build_pack(path, root, info, "overview", profile=profile, context=context)
    pack.update(command="find-evidence", question=query, leads=found)
    pack["text"] += "\n" + FIND_PROMPT
    if found:
        local = original_points(path, root, info, [item["seconds"] for item in found])
        pack["images"].extend(local["images"])
        pack["evidence"].extend(local["evidence"])
        pack["text"] += "\nCaption/OCR leads:\n" + "\n".join(
            f'{row["seconds"]:.3f}s {row["kind"]}: {row["excerpt"]}' for row in found
        )
    return pack

