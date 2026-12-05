from jointhd.workflows import evidence_candidates
from jointhd.index import read_notes


def test_evidence_candidates_use_valid_and_separated_original_times():
    notes = [
        {'start':-1, 'kind':'ocr', 'text':'scope trace'},
        {'start':20, 'kind':'transcript', 'text':'scope trace'},
        {'start':23, 'kind':'ocr', 'text':'scope trace'},
        {'start':42, 'kind':'transcript', 'text':'scope'},
        {'start':81, 'kind':'transcript', 'text':'unrelated'},
        {'start':100, 'kind':'ocr', 'text':'scope trace'},
    ]
    chosen = evidence_candidates({'notes':notes, 'duration_s':100}, 'What is the scope trace?')
    assert [row['seconds'] for row in chosen] == [23, 42]
    assert not evidence_candidates({'notes':notes, 'duration_s':100}, 'What is the?')


def test_public_webvtt_captions_preserve_short_clock_and_cue_settings(tmp_path):
    captions = tmp_path / 'captions.vtt'
    captions.write_text('WEBVTT\n\n01:02.345 --> 01:03.456 align:start\nA matrix.\n\n'
                        '00:02:00.000 --> 00:02:01.000\nThe next step.\n', encoding='utf-8')
    digest, rows = read_notes(captions, tmp_path / 'lecture.mp4')
    assert digest and [r['start'] for r in rows] == [62.345, 120.]
    assert [r['text'] for r in rows] == ['A matrix.', 'The next step.']

