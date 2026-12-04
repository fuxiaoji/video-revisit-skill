from jointhd.reader import requested_time


def test_single_clock_time():
    assert requested_time('What happens at 40:20?', 6054) == 2420
    assert requested_time('1:20:30.25 时发生了什么？', 6054) == 4830.25
    assert requested_time('What is shown at 00:00?', 6054) == 0


def test_only_one_valid_time_inside_source():
    assert requested_time('What changes from 40:20 to 40:26?', 6054) is None
    assert requested_time('What is shown at 2:00:00?', 6054) is None
    assert requested_time('What is shown at 1:77:15?', 6054) is None
