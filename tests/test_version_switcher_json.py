"""versions.json may be a list of entries or a dictionary of them."""

from pydata_sphinx_theme import normalize_switcher_versions


ENTRIES = [
    {"version": "dev", "url": "https://example.org/en/latest/"},
    {
        "name": "0.10.0 (stable)",
        "version": "stable",
        "url": "https://example.org/en/stable/",
        "preferred": True,
    },
]


def test_list_of_versions_is_unchanged():
    assert normalize_switcher_versions(ENTRIES) == ENTRIES


def test_dictionary_uses_its_versions_list():
    content = {"versions": ENTRIES, "something_else": True}

    assert normalize_switcher_versions(content) == ENTRIES


def test_top_level_preferred_marks_one_version():
    content = {
        "preferred": "stable",
        "versions": [
            {"version": "dev", "url": "https://example.org/dev/", "preferred": True},
            {"version": "stable", "url": "https://example.org/stable/"},
            {"version": "0.9", "url": "https://example.org/0.9/", "preferred": True},
        ],
    }

    normalized = normalize_switcher_versions(content)

    assert [entry.get("preferred", False) for entry in normalized] == [
        False,
        True,
        False,
    ]
    assert normalized[0]["url"] == "https://example.org/dev/"
    # The caller's entries are not rewritten.
    assert content["versions"][0]["preferred"] is True


def test_dictionary_without_versions_is_left_for_the_malformed_check():
    content = {"preferred": "stable"}

    assert normalize_switcher_versions(content) is content
