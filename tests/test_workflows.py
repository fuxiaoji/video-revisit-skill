from jointhd.workflows import evidence_candidates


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

