from app import database
from tests.samples import ANSWERS, RESULT


def test_save_and_get():
    saved = database.save("지원서", ANSWERS, RESULT)
    assert database.get(saved.id) == saved
    assert (saved.answers, saved.result) == (ANSWERS, RESULT)
    assert (saved.counts[0].with_spaces, saved.counts[0].without_spaces) == (17, 14)


def test_list_is_newest_first():
    first = database.save("첫째", ANSWERS, RESULT)
    second = database.save("둘째", ANSWERS, RESULT)
    assert [item.id for item in database.list_all()] == [second.id, first.id]


def test_delete():
    saved = database.save("지원서", ANSWERS, RESULT)
    assert database.delete(saved.id) is True
    assert database.get(saved.id) is None
    assert database.delete(saved.id) is False
