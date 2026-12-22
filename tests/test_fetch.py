import pytest

from study import fetch


@pytest.fixture
def raw(tmp_path, monkeypatch):
    monkeypatch.setattr(fetch, "RAW", tmp_path)
    return tmp_path


def test_skips_file_already_saved(raw):
    (raw / "a.txt").write_bytes(b"old")
    fetch.save("a.txt", lambda: pytest.fail("downloaded again"))
    assert (raw / "a.txt").read_bytes() == b"old"


def test_failed_download_leaves_no_partial_file(raw):
    def broken():
        yield b"half a file"
        raise OSError("connection lost")

    with pytest.raises(OSError):
        fetch.save("a.txt", broken)
    assert not (raw / "a.txt").exists()


def test_saves_new_file(raw):
    fetch.save("a.txt", lambda: iter([b"one", b"two"]))
    assert (raw / "a.txt").read_bytes() == b"onetwo"


def test_missing_price_file_names_the_link(raw):
    with pytest.raises(FileNotFoundError, match="dol.gov/agencies/wb/topics/featured-childcare"):
        fetch.check_prices()


def test_short_list_is_rejected(monkeypatch):
    monkeypatch.setattr(fetch, "get_json", lambda url: {"count": 3, "results": [{"ncessch": "1"}]})
    with pytest.raises(ValueError, match="expected 3"):
        fetch.schools(2024, 1)


def test_open_schools_asks_state_by_state(monkeypatch):
    urls = []

    def fake(url):
        urls.append(url)
        return {"count": 1, "results": [{"ncessch": url}]}

    monkeypatch.setattr(fetch, "get_json", fake)
    assert len(fetch.open_schools()) == 51 + 4
    assert sum("&fips=" in u for u in urls) == 51


def test_open_schools_include_new_and_reopened_ones(monkeypatch):
    urls = []
    monkeypatch.setattr(fetch, "get_json", lambda url: urls.append(url) or {"count": 0, "results": []})
    fetch.open_schools()
    # 3 new, 4 added, 5 changed district, 8 reopened: all have children in them
    assert all(any(f"school_status={n}&" in u for u in urls) for n in (1, 3, 4, 5, 8))


def test_follows_next_page(monkeypatch):
    pages = {"a": {"count": 2, "results": [{"ncessch": "1"}], "next": "b"},
             "b": {"count": 2, "results": [{"ncessch": "2"}], "next": None}}
    monkeypatch.setattr(fetch, "get_json", lambda url: pages.get(url, pages["a"]))
    assert [r["ncessch"] for r in fetch.schools(2024, 1)] == ["1", "2"]
