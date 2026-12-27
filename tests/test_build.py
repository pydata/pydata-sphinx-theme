"""All the tests performed in the pydata-sphinx-theme test suite."""

import importlib
import re
import sys

from pathlib import Path

import pytest
import sphinx.errors

from bs4 import BeautifulSoup

from pydata_sphinx_theme.utils import escape_ansi


COMMON_CONF_OVERRIDES = dict(
    surface_warnings=True,
)


def test_theme_loaded_as_extension(sphinx_build_factory) -> None:
    """Theme must not crash when loaded via extensions= instead of html_theme=."""
    sphinx_build = sphinx_build_factory(
        "base", confoverrides={"extensions": ["pydata_sphinx_theme"]}
    )
    sphinx_build.build(no_warning=False)


def test_gettext_builder(sphinx_build_factory) -> None:
    """Non-HTML builders (gettext) have no builder.theme, #2402."""
    sphinx_build = sphinx_build_factory(
        "base",
        buildername="gettext",
        confoverrides={
            "extensions": ["pydata_sphinx_theme"],
            "html_theme_options": {"shorten_urls": True},
        },
    )
    sphinx_build.build(no_warning=False)
    assert (sphinx_build.outdir / "index.pot").exists()


def test_build_html(sphinx_build_factory, file_regression) -> None:
    """Test building the base html template and config."""
    sphinx_build = sphinx_build_factory("base")

    # Basic build with defaults
    sphinx_build.build()
    assert (sphinx_build.outdir / "index.html").exists(), sphinx_build.outdir.glob("*")

    index_html = sphinx_build.html_tree("index.html")
    subpage_html = sphinx_build.html_tree("section1/index.html")

    # Navbar structure
    navbar = index_html.select("div.navbar-header-items__center")[0]
    file_regression.check(navbar.prettify(), basename="navbar_ix", extension=".html")

    # Sidebar subpage
    sidebar = subpage_html.select(".bd-sidebar")[0]
    file_regression.check(
        sidebar.prettify(), basename="sidebar_subpage", extension=".html"
    )

    # Secondary sidebar should not have in-page TOC if it is empty
    assert not sphinx_build.html_tree("page1.html").select("div.onthispage")

    # Secondary sidebar should not be present if page-level metadata given
    assert not sphinx_build.html_tree("page2.html").select("div.bd-sidebar-secondary")


def test_toc_visibility(sphinx_build_factory) -> None:
    """Test that setting TOC level visibility works as expected."""
    confoverrides = {
        "html_theme_options.show_toc_level": 2,
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    index_html = sphinx_build.html_tree("index.html")

    # The 3rd level headers should be visible, but not the fourth-level
    assert "pst-show_toc_level" in index_html.select(".toc-h2 ul")[0].attrs["class"]
    assert "pst-show_toc_level" not in index_html.select(".toc-h3 ul")[0].attrs["class"]


def test_icon_links(sphinx_build_factory, file_regression) -> None:
    """Test that setting icon links are rendered in the documentation."""
    html_theme_options_icon_links = {
        "icon_links": [
            {
                "name": "FONTAWESOME",
                "url": "https://site1.org",
                "icon": "FACLASS",
                "type": "fontawesome",
            },
            {
                "name": "FONTAWESOME DEFAULT",
                "url": "https://site2.org",
                "icon": "FADEFAULTCLASS",
                # No type so we can test that the default is fontawesome
            },
            {
                "name": "LOCAL FILE",
                "url": "https://site3.org",
                "icon": "emptylogo.png",  # Logo is our only test site img
                "type": "local",
            },
            {
                "name": "WRONG TYPE",
                "url": "https://site4.org",
                "icon": "WRONG TYPE",
                # Because the type is inccorect, this should output an error `span`
                "type": "incorrecttype",
            },
            {
                "name": "URL",
                "url": "https://site5.org",
                "icon": "https://site5.org/image.svg",
                "type": "url",
            },
            {
                "name": "FONTAWESOME",
                "url": "https://site1.org",
                "icon": "FACLASS",
                "type": "fontawesome",
                "attributes": {
                    # This should over-ride the href above
                    "href": "https://override.com",
                    # This should add a new icon link attribute
                    "foo": "bar",
                    # CSS classes should be totally overwritten
                    "class": "overridden classes",
                },
            },
        ],
    }
    confoverrides = {"html_theme_options": html_theme_options_icon_links}

    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    # Navbar should have the right icons
    icon_links = sphinx_build.html_tree("index.html").select(".navbar-icon-links")[0]
    file_regression.check(
        icon_links.prettify(), basename="navbar_icon_links", extension=".html"
    )


@pytest.mark.parametrize(
    "confoverrides,expected_alt_text",
    (
        [dict(), "PyData Tests  documentation - Home"],
        [dict(html_theme_options=dict(logo=dict(text="Foo"))), ""],
        [dict(html_theme_options=dict(logo=dict(text="Foo", alt_text="Bar"))), "Bar"],
    ),
)
def test_logo_alt_text(sphinx_build_factory, confoverrides, expected_alt_text) -> None:
    """Test our alt-text fallback mechanism."""
    confoverrides["html_theme_options"] = (
        confoverrides.get("html_theme_options", False) or dict()
    )
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    index_html = sphinx_build.html_tree("index.html")
    logo_image = index_html.select(".navbar-brand img")[0]
    assert logo_image.attrs["alt"] == expected_alt_text


def test_logo_basic(sphinx_build_factory) -> None:
    """Test that the logo is shown by default, project title if no logo."""
    sphinx_build = sphinx_build_factory("base").build()

    # By default logo is shown
    index_html = sphinx_build.html_tree("index.html")
    assert index_html.select(".navbar-brand img")
    assert "emptylogo" in str(index_html.select(".navbar-brand")[0])
    assert not index_html.select(".navbar-brand")[0].text.strip()


def test_logo_no_image(sphinx_build_factory) -> None:
    """Test that the text is shown if no image specified."""
    confoverrides = {
        "html_logo": "",
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    index_html = sphinx_build.html_tree("index.html")
    assert "PyData Tests" in index_html.select(".navbar-brand")[0].text.strip()
    assert "emptylogo" not in str(index_html.select(".navbar-brand")[0])


def test_logo_two_images(sphinx_build_factory) -> None:
    """Test that the logo image / text is correct when both dark / light given."""
    # Test with a specified title and a dark logo
    confoverrides = {
        "html_theme_options": {
            "logo": {
                "text": "Foo Title",
                "image_dark": "_static/emptydarklogo.png",
            },
        },
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    index_html = sphinx_build.html_tree("index.html")
    index_str = str(index_html.select(".navbar-brand")[0])
    assert "emptylogo" in index_str
    assert "emptydarklogo" in index_str
    assert "Foo Title" in index_str


def test_primary_logo_is_light_when_no_default_mode(sphinx_build_factory) -> None:
    """Test that the primary logo image is light when no default mode is set."""
    # Ensure no default mode is set
    confoverrides = {
        "html_context": {},
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    index_html = sphinx_build.html_tree("index.html")
    navbar_brand = index_html.select(".navbar-brand")[0]
    assert navbar_brand.find("img", class_="only-light") is not None
    assert navbar_brand.find("img", class_="only-dark") is not None


def test_primary_logo_is_light_when_default_mode_is_set_to_auto(
    sphinx_build_factory,
) -> None:
    """Test that the primary logo image is light when default is set to auto."""
    # Ensure no default mode is set
    confoverrides = {
        "html_context": {"default_mode": "auto"},
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    index_html = sphinx_build.html_tree("index.html")
    navbar_brand = index_html.select(".navbar-brand")[0]
    assert navbar_brand.find("img", class_="only-light") is not None
    assert navbar_brand.find("img", class_="only-dark") is not None


def test_primary_logo_is_light_when_default_mode_is_light(sphinx_build_factory) -> None:
    """Test that the primary logo image is light when default mode is set to light."""
    # Ensure no default mode is set
    confoverrides = {
        "html_context": {"default_mode": "light"},
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    index_html = sphinx_build.html_tree("index.html")
    navbar_brand = index_html.select(".navbar-brand")[0]
    assert navbar_brand.find("img", class_="only-light") is not None
    assert navbar_brand.find("img", class_="only-dark") is not None


def test_primary_logo_is_dark_when_default_mode_is_dark(sphinx_build_factory) -> None:
    """Test that the primary logo image is dark when default mode is set to dark."""
    # Ensure no default mode is set
    confoverrides = {
        "html_context": {"default_mode": "dark"},
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    index_html = sphinx_build.html_tree("index.html")
    navbar_brand = index_html.select(".navbar-brand")[0]
    assert navbar_brand.find("img", class_="only-dark") is not None
    assert navbar_brand.find("img", class_="only-light") is not None


def test_color_scheme_meta_tag(sphinx_build_factory) -> None:
    """Test that the page declares support for both light and dark color schemes."""
    sphinx_build = sphinx_build_factory("base").build()
    index_html = sphinx_build.html_tree("index.html")
    meta = index_html.select('head meta[name="color-scheme"]')
    assert len(meta) == 1
    assert meta[0]["content"] == "light dark"


def test_logo_missing_image(sphinx_build_factory) -> None:
    """Test that a missing image will raise a warning."""
    # Test with a specified title and a dark logo
    confoverrides = {
        "html_theme_options": {
            **COMMON_CONF_OVERRIDES,
            "logo": {
                # The logo is actually in _static
                "image_dark": "emptydarklogo.png",
            },
        },
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build(
        no_warning=False
    )
    assert "image logo does not exist" in escape_ansi(sphinx_build.warnings).strip()


def test_logo_external_link(sphinx_build_factory) -> None:
    """Test that the logo link is correct for external URLs."""
    # Test with a specified external logo link
    test_url = "https://secure.example.com"
    confoverrides = {
        "html_theme_options": {
            "logo": {
                "link": test_url,
            },
        },
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    index_html = sphinx_build.html_tree("index.html")
    index_str = str(index_html.select(".navbar-brand")[0])
    assert f'href="{test_url}"' in index_str


def test_logo_external_image(sphinx_build_factory) -> None:
    """Test that the logo link is correct for external URLs."""
    # Test with a specified external logo image source
    test_url = "https://pydata.org/wp-content/uploads/2019/06/pydata-logo-final.png"
    confoverrides = {
        "html_theme_options": {
            "logo": {
                "image_dark": test_url,
            },
        },
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    index_html = sphinx_build.html_tree("index.html")
    index_str = str(index_html.select(".navbar-brand")[0])
    assert f'src="{test_url}"' in index_str


def test_logo_template_rejected(sphinx_build_factory) -> None:
    """Test that dynamic Sphinx templates are not accepted as logo files."""
    # Test with a specified external logo image source
    confoverrides = {
        "html_theme_options": {
            "logo": {
                "image_dark": "image_dark_t",
            },
        },
    }
    with pytest.raises(sphinx.errors.ExtensionError, match="static logo image"):
        sphinx_build_factory("base", confoverrides=confoverrides).build()


def test_sticky_header(sphinx_build_factory):
    """Regression test, see #1630. Sticky header should be direct descendant of body."""
    sphinx_build = sphinx_build_factory("test_navbar_no_in_page_headers").build()
    index_html = sphinx_build.html_tree("index.html")
    assert index_html.select_one("body > .bd-header")


def test_local_announcement_banner(sphinx_build_factory) -> None:
    """If announcement is not a URL, it should be rendered at build time."""
    confoverrides = {
        "html_theme_options.announcement": "Hello, world!",
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    index_html = sphinx_build.html_tree("index.html")
    results = index_html.find_all(class_="bd-header-announcement")

    # Template should only render one announcement banner
    assert len(results) == 1
    banner = results[0]

    # Announcement banner should contain the value from the config
    assert banner.text.strip() == "Hello, world!"


def test_remote_announcement_banner(sphinx_build_factory) -> None:
    """If announcement is a URL, it should not be rendered at build time."""
    confoverrides = {
        "html_theme_options.announcement": "http://example.com/announcement",
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    index_html = sphinx_build.html_tree("index.html")
    results = index_html.find_all(class_="bd-header-announcement")

    # Template should only render one announcement banner
    assert len(results) == 1
    banner = results[0]

    # Remote announcement banner URL should be stored as data attribute
    assert banner["data-pst-announcement-url"] == "http://example.com/announcement"

    # Remote announcement should be empty at build time (filled at run time)
    assert not banner.find_all()

    # Remote announcement banner should be inside the async banner revealer
    assert "pst-async-banner-revealer" in banner.parent["class"]


def test_sticky_banners_on(sphinx_build_factory) -> None:
    """When the option is True, the banner and the navbar are wrapped in a
    sticky container.
    """
    confoverrides = {
        "html_theme_options.sticky_banners": True,
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    index_html = sphinx_build.html_tree("index.html")
    wrappers = index_html.find_all(class_="pst-sticky-header")

    assert len(wrappers) == 1
    wrapper = wrappers[0]
    assert wrapper.find(class_="pst-async-banner-revealer") is not None
    assert wrapper.find(id="pst-header") is not None


def test_sticky_banners_default_off(sphinx_build_factory) -> None:
    """The sticky class is absent by default (no behavior change for existing users)."""
    sphinx_build = sphinx_build_factory("base").build()
    index_html = sphinx_build.html_tree("index.html")

    assert not index_html.find_all(class_="pst-sticky-header")
    assert len(index_html.find_all(class_="pst-async-banner-revealer")) == 1


@pytest.mark.parametrize(
    "align,klass",
    [
        ("content", ("col-lg-3", "col-lg-9", "me-auto")),
        ("left", ("", "", "me-auto")),
        ("right", ("", "", "ms-auto")),
    ],
)
def test_navbar_align(align, klass, sphinx_build_factory) -> None:
    """The navbar items align with the proper part of the page."""
    confoverrides = {
        "html_theme_options.navbar_align": align,
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    index_html = sphinx_build.html_tree("index.html")
    if klass[0]:
        header_start = index_html.select(".navbar-header-items__start")[0]
        assert klass[0] in header_start.attrs["class"]
    if klass[1]:
        header_items = index_html.select(".navbar-header-items")[0]
        assert klass[1] in header_items.attrs["class"]
    header_center = index_html.select(".navbar-header-items__center")[0]
    assert klass[2] in header_center.attrs["class"]


def test_navbar_no_in_page_headers(sphinx_build_factory, file_regression) -> None:
    """Test navbar elements did not change (regression test)."""
    # https://github.com/pydata/pydata-sphinx-theme/issues/302
    sphinx_build = sphinx_build_factory("test_navbar_no_in_page_headers").build()

    index_html = sphinx_build.html_tree("index.html")
    navbar = index_html.select("ul.bd-navbar-elements")[0]
    file_regression.check(navbar.prettify(), extension=".html")


@pytest.mark.parametrize("n_links", (0, 4, 8))  # 0 = only dropdown, 8 = no dropdown
def test_navbar_header_dropdown(sphinx_build_factory, n_links) -> None:
    """Test whether dropdown appears based on number of header links + config."""
    extra_links = [{"url": f"https://{ii}.org", "name": ii} for ii in range(3)]

    confoverrides = {
        "html_theme_options": {
            "external_links": extra_links,
            "header_links_before_dropdown": n_links,
        }
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    index_html = sphinx_build.html_tree("index.html")

    # classic navbar:
    navbar = index_html.select("ul.bd-navbar-elements")[0]
    dropdowns = navbar.select("li.dropdown")
    standalone_links = navbar.select(".navbar-nav > li.nav-item:not(.dropdown)")
    if n_links == 0:
        # There should be *only* a dropdown and no standalone links
        assert len(dropdowns) == 1 and not standalone_links
    if n_links == 4:
        # There should be `n_links` standalone links, and a dropdown
        assert len(standalone_links) == n_links and len(dropdowns) == 1
    if n_links == 8:
        # There should be no dropdown and only standalone links
        assert standalone_links and not dropdowns

    # sidebar nav should never have dropdown
    navbar = index_html.select("ul.bd-navbar-elements")[1]
    dropdowns = navbar.select("li.dropdown")
    standalone_links = navbar.select(".navbar-nav > li.nav-item:not(.dropdown)")
    assert len(standalone_links) == 7
    assert len(dropdowns) == 0


@pytest.mark.parametrize("dropdown_text", (None, "Other"))  # None -> default "More"
def test_navbar_header_dropdown_button(sphinx_build_factory, dropdown_text) -> None:
    """Test whether dropdown button text is configurable."""
    if dropdown_text:
        confoverrides = {
            "html_theme_options": {
                "header_links_before_dropdown": 2,
                "header_dropdown_text": dropdown_text,
            }
        }
    else:
        confoverrides = {
            "html_theme_options": {
                "header_links_before_dropdown": 2,
            }
        }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    index_html = sphinx_build.html_tree("index.html")
    navbar = index_html.select("ul.bd-navbar-elements")[0]
    button_text = str(navbar.select("button")[0])
    if dropdown_text:
        # The dropdown text should be "Other"
        assert dropdown_text in button_text
    else:
        # The dropdown text should be "More"
        assert "More" in button_text


def test_sidebars_captions(sphinx_build_factory, file_regression) -> None:
    """Test that the captions are rendered."""
    sphinx_build = sphinx_build_factory("sidebars").build()

    subindex_html = sphinx_build.html_tree("section1/index.html")

    # Sidebar structure with caption
    sidebar = subindex_html.select("nav.bd-docs-nav")[0]
    file_regression.check(sidebar.prettify(), extension=".html")


def test_sidebars_nested_page(sphinx_build_factory, file_regression) -> None:
    """Test that nested pages are shown in the sidebar."""
    sphinx_build = sphinx_build_factory("sidebars").build()

    subindex_html = sphinx_build.html_tree("section1/subsection1/page1.html")

    # For nested (uncollapsed) page, the disclosure widget should be open
    sidebar = subindex_html.select("nav.bd-docs-nav")[0]
    file_regression.check(sidebar.prettify(), extension=".html")


def test_aria_current_marks_only_the_current_page(sphinx_build_factory) -> None:
    """The current page is marked in the accessibility tree, not just visually.

    Sphinx marks the reader's position with a ``current`` class, which is
    invisible to assistive technology. ``aria-current="page"`` has to say the
    same thing, and it has to be narrower than the class: the class highlights
    the whole section the reader is inside, while ``aria-current="page"`` may
    only ever be on the one page being viewed.
    """
    sphinx_build = sphinx_build_factory("sidebars").build()

    page_html = sphinx_build.html_tree("section1/subsection1/page1.html")
    sidebar = page_html.select("nav.bd-docs-nav")[0]

    marked = sidebar.select('a[aria-current="page"]')
    assert len(marked) == 1, "exactly one sidebar entry may be the current page"
    # A toctree renders the current page's own entry as a self-link
    assert marked[0]["href"] == "#"
    assert "current" in marked[0]["class"]

    # The ancestors of the current page are highlighted with the `current`
    # class, and must not claim to be the current page themselves.
    for li in sidebar.select("li.current"):
        for ancestor_link in li.select("a"):
            if ancestor_link is marked[0]:
                continue
            assert ancestor_link.get("aria-current") is None

    # The header nav marks a top-level entry only when that page is the one
    # being viewed, not when the reader is merely somewhere beneath it.
    navbar = page_html.select("ul.bd-navbar-elements")[0]
    assert not navbar.select("a[aria-current]"), (
        "a section the reader is inside is not the current page"
    )

    landing_html = sphinx_build.html_tree("section1/index.html")
    landing_navbar = landing_html.select("ul.bd-navbar-elements")[0]
    assert len(landing_navbar.select('a[aria-current="page"]')) == 1


def test_sidebars_level2(sphinx_build_factory, file_regression) -> None:
    """Test sidebars in a second-level page w/ children."""
    confoverrides = {
        "templates_path": ["_templates_sidebar_level2"],
    }
    sphinx_build = sphinx_build_factory("sidebars", confoverrides=confoverrides).build()

    subindex_html = sphinx_build.html_tree("section1/subsection1/index.html")

    # Sidebar structure
    sidebar = subindex_html.select("nav.bd-docs-nav")[0]
    file_regression.check(sidebar.prettify(), extension=".html")


def test_sidebars_show_nav_level0(sphinx_build_factory) -> None:
    """Regression test for show_nav_level:0 when the toc is divided into parts.

    Testing both home page and a subsection page for correct elements.
    """
    confoverrides = {
        "html_theme_options.show_nav_level": 0,
    }
    sphinx_build = sphinx_build_factory("sidebars", confoverrides=confoverrides).build()

    # 1. Home Page
    index_html = sphinx_build.html_tree("section1/index.html")
    sidebar = index_html.select("nav.bd-docs-nav")[0]

    # check if top-level ul is present
    ul = sidebar.find("ul")
    assert "list-caption" in ul.attrs["class"]

    # get all li elements
    li = ul.select("li")

    # part li
    assert "toctree-l0 has-children" in " ".join(li[0].attrs["class"])
    assert "caption-text" in li[0].select("p span")[0].attrs["class"]

    # basic checks on other levels
    assert "toctree-l1 has-children" in " ".join(li[1].attrs["class"])
    assert "toctree-l2" in li[2].attrs["class"]

    # 2. Subsection Page
    subsection_html = sphinx_build.html_tree("section1/subsection1/index.html")
    sidebar = subsection_html.select("nav.bd-docs-nav")[0]

    # get all <details> elements
    details_elem = sidebar.select("details")
    assert len(details_elem) > 0, "There must be at least one details element"

    # all <details> elements should be open in this page
    for ii in details_elem:
        assert "open" in ii.attrs


@pytest.mark.parametrize("buildername", ["html", "dirhtml"])
@pytest.mark.parametrize("show_nav_level", [0, 1, 2])
def test_sidebar_toctree_cache(
    sphinx_build_factory, make_app, monkeypatch, show_nav_level, buildername
):
    """Sidebars patched from the cache must be identical to freshly built ones.

    With collapse_navigation=False (the default), the sidebar of the second,
    third, ... page written in a given directory is produced by moving the
    "current" markers within a cached soup of a sibling page's sidebar instead
    of being resolved from scratch (see generate_toctree_html). "dirhtml" is
    covered too: it gives every page its own output directory, so no two pages
    can share a sidebar and the cache has to stay out of the way.
    """
    from pydata_sphinx_theme import toctree

    # spy on the cache-hit helper so we know the fast path was really exercised
    hits = []
    orig = toctree._move_current_markers

    def spy(*args, **kwargs):
        result = orig(*args, **kwargs)
        hits.append(result)
        return result

    monkeypatch.setattr(toctree, "_move_current_markers", spy)
    confoverrides = {"html_theme_options.show_nav_level": show_nav_level}
    build = sphinx_build_factory(
        "sidebars", confoverrides=confoverrides, buildername=buildername
    ).build()
    if buildername == "html":
        assert any(hits), "no sidebar was served from the cache"
    else:
        assert not hits, "sidebars must not be shared when page URIs are not flat"
    with_cache = {
        path: path.read_text("utf8") for path in sorted(build.outdir.rglob("*.html"))
    }
    # every sidebar link must point at a page that actually exists
    for path, html in with_cache.items():
        nav = BeautifulSoup(html, "html.parser").select_one("nav.bd-docs-nav")
        if nav is None:
            continue
        for anchor in nav.select("a.reference.internal"):
            href = anchor["href"]
            if href == "#":
                continue
            target = (path.parent / href).resolve()
            if target.is_dir():
                target = target / "index.html"
            assert target.exists(), f"{path}: dangling sidebar link {href!r}"

    # build again from scratch with every cache lookup missing (so each page's
    # sidebar is built the slow way) and check that all pages come out identical
    monkeypatch.setattr(toctree, "_move_current_markers", lambda *a, **kw: False)
    app = make_app(
        srcdir=build.src,
        confoverrides=confoverrides,
        buildername=buildername,
        freshenv=True,
    )
    app.build()
    for path, cached_html in with_cache.items():
        assert path.read_text("utf8") == cached_html, path


@pytest.mark.parametrize("buildername", ["html", "dirhtml"])
@pytest.mark.parametrize("show_nav_level", [0, 1, 2])
def test_sidebar_toctree_cache_startdepth0(
    sphinx_build_factory, make_app, monkeypatch, show_nav_level, buildername
) -> None:
    """A whole-site (startdepth=0) sidebar is served from the cache too.

    sunpy-sphinx-theme and similar themes render the sidebar from the site root
    (startdepth=0) rather than from the current top-level section (startdepth=1).
    Such a sidebar has no ancestor page, but with collapse_navigation=False every
    page shares one resolved tree, so it must still be cached across pages.
    """
    from pydata_sphinx_theme import toctree

    hits = []
    orig = toctree._move_current_markers

    def spy(*args, **kwargs):
        result = orig(*args, **kwargs)
        hits.append(result)
        return result

    monkeypatch.setattr(toctree, "_move_current_markers", spy)
    confoverrides = {
        "templates_path": ["_templates_sidebar_startdepth0"],
        "html_theme_options.show_nav_level": show_nav_level,
    }
    build = sphinx_build_factory(
        "sidebars", confoverrides=confoverrides, buildername=buildername
    ).build()
    if buildername == "html":
        assert any(hits), "whole-site sidebar was never served from the cache"
    else:
        assert not hits, "sidebars must not be shared when page URIs are not flat"

    with_cache = {
        path: path.read_text("utf8") for path in sorted(build.outdir.rglob("*.html"))
    }
    # rebuild with every cache lookup missing (each sidebar built the slow way)
    # and check that all pages come out identical
    monkeypatch.setattr(toctree, "_move_current_markers", lambda *a, **kw: False)
    app = make_app(
        srcdir=build.src,
        confoverrides=confoverrides,
        buildername=buildername,
        freshenv=True,
    )
    app.build()
    for path, cached_html in with_cache.items():
        assert path.read_text("utf8") == cached_html, path


def test_included_toc(sphinx_build_factory) -> None:
    """
    Test that Sphinx project containing TOC (.. toctree::) included via .. include::
    can be successfully built.
    """
    # Regression test for bug resolved in #347.
    # Tests mainly makes sure that the sphinx_build.build() does not raise exception.
    # https://github.com/pydata/pydata-sphinx-theme/pull/347

    sphinx_build = sphinx_build_factory("test_included_toc").build()
    included_page_html = sphinx_build.html_tree("included-page.html")
    assert included_page_html is not None


@pytest.mark.parametrize("root", ["default", "custom"])
def test_toc_special_docnames(sphinx_build_factory, file_regression, root) -> None:
    """
    Test that Sphinx project with TOC (.. toctree::) referencing genindex, modindex or
    search virtual docnames can be successfully built.
    """
    # Regression test for #2446.
    root_doc = f"index-{root}"
    sphinx_build = sphinx_build_factory(
        "test_toc_special_docnames", confoverrides={"root_doc": root_doc}
    ).build()
    index_html = sphinx_build.html_tree(f"{root_doc}.html")
    navbar = index_html.select("ul.bd-navbar-elements")[0]
    file_regression.check(
        navbar.prettify(),
        basename=f"test_toc_special_docnames_{root}",
        extension=".html",
    )


def test_footer(sphinx_build_factory) -> None:
    """Test for expected footer contents."""
    overrides = {
        "html_theme_options.footer_start": ["copyright.html"],
        "html_theme_options.footer_center": ["sphinx-version.html"],
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=overrides).build()
    index_html = sphinx_build.html_tree("index.html")
    footer_sta = index_html.select("div.footer-items__start")[0]
    footer_ctr = index_html.select("div.footer-items__center")[0]
    footer_end = index_html.select("div.footer-items__end")[0]
    assert "Pydata community" in footer_sta.text
    assert "Created using" in footer_ctr.text
    assert "Built with the" in footer_end.text


# html contexts for `show_edit_button`

# these are "good" context fragments that should yield a working link
good_edits = [
    [
        {
            "github_user": "foo",
            "github_repo": "bar",
            "github_version": "HEAD",
            "doc_path": "docs",
        },
        ("Edit on GitHub", "https://github.com/foo/bar/edit/HEAD/docs/index.rst"),
    ],
    [
        {
            "gitlab_user": "foo",
            "gitlab_repo": "bar",
            "gitlab_version": "HEAD",
            "doc_path": "docs",
        },
        ("Edit on GitLab", "https://gitlab.com/foo/bar/-/edit/HEAD/docs/index.rst"),
    ],
    [
        {
            "bitbucket_user": "foo",
            "bitbucket_repo": "bar",
            "bitbucket_version": "HEAD",
            "doc_path": "docs",
        },
        (
            "Edit on Bitbucket",
            "https://bitbucket.org/foo/bar/src/HEAD/docs/index.rst?mode=edit",
        ),
    ],
]


# copy the "good" ones, ensure `doc_path` is agnostic to trailing slashes
slash_edits = [
    [
        {
            # add slashes to doc_path:
            key: f"{value}/" if key == "doc_path" else value
            for key, value in html_context.items()
        },
        # the text and URL do not change
        text_and_url,
    ]
    for html_context, text_and_url in good_edits
]

# copy the "good" ones, provide a `<whatever>_url` based off the default
providers = [
    [
        dict(
            # copy all the values
            **html_context,
            # add a provider url
            **{f"{provider}_url": f"https://{provider}.example.com"},
        ),
        (
            text,
            f"""https://{provider}.example.com/foo/{url.split("/foo/")[1]}""",
        ),
    ]
    for html_context, (text, url) in good_edits
    for provider in ["github", "gitlab", "bitbucket"]
    if provider in text.lower()
]

# missing any of the values should fail
bad_edits = [
    [
        {
            # copy all the values
            key: value
            for key, value in html_context.items()
            # but not `<provider>_version`
            if "_version" not in key
        },
        None,
    ]
    for html_context, _ in good_edits
]

# a good custom URL template
good_custom = [
    [
        {
            "edit_page_url_template": (
                "https://dvcs.example.com/foo/bar/edit/HEAD/{{ file_name }}"
            )
        },
        ("Edit", "https://dvcs.example.com/foo/bar/edit/HEAD/index.rst"),
    ]
]

# a good custom URL template with an additional provider name
good_custom_with_provider = [
    [
        {
            "edit_page_url_template": (
                "https://dvcs.example.com/foo/bar/edit/HEAD/{{ file_name }}"
            ),
            "edit_page_provider_name": "FooProvider",
        },
        ("Edit on FooProvider", "https://dvcs.example.com/foo/bar/edit/HEAD/index.rst"),
    ]
]

# a bad custom URL template
bad_custom = [
    [
        # it's missing a reference to {{ file_name }}
        {"edit_page_url_template": "http://has-no-file-name"},
        None,
    ]
]

all_edits = [
    *good_edits,
    *slash_edits,
    *bad_edits,
    *good_custom,
    *bad_custom,
    *providers,
]


@pytest.mark.parametrize("html_context,edit_text_and_url", all_edits)
def test_edit_page_url(sphinx_build_factory, html_context, edit_text_and_url) -> None:
    """Test the edit this page generated link."""
    confoverrides = {
        "html_theme_options.use_edit_page_button": True,
        "html_context": html_context,
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides)

    if edit_text_and_url is None:
        with pytest.raises(
            sphinx.errors.ExtensionError, match="Missing required value"
        ):
            sphinx_build.build()
        return

    edit_text, edit_url = edit_text_and_url
    sphinx_build.build()
    index_html = sphinx_build.html_tree("index.html")
    edit_link = index_html.select(".editthispage a")
    assert edit_link, "no edit link found"
    assert edit_link[0].attrs["href"] == edit_url, f"edit link didn't match {edit_link}"
    # First child is the icon
    assert list(edit_link[0].strings)[1].strip() == edit_text, (
        f"edit text didn't match {edit_text}"
    )


@pytest.mark.parametrize(
    "provider,tags",
    [
        # google analytics
        (
            {"html_theme_options.analytics": {"google_analytics_id": "G-XXXXX"}},
            ["gtag", "G-XXXXX"],
        ),
        # google and plausible
        (
            {
                "html_theme_options.analytics": {
                    "google_analytics_id": "G-XXXXX",
                    "plausible_analytics_domain": "toto",
                    "plausible_analytics_url": "http://.../script.js",
                }
            },
            ["gtag", "G-XXXXX"],
        ),
    ],
)
def test_analytics(sphinx_build_factory, provider, tags) -> None:
    """Check the Google analytics."""
    confoverrides = provider
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides)
    sphinx_build.build()
    index_html = sphinx_build.html_tree("index.html")

    # Search all the scripts and make sure the Google tag in there.
    # To match
    # https://developers.google.com/tag-platform/security/guides/consent?consentmode=advanced#implementation_example
    # there are three script tags:
    #   1. Set consent (first gtag).
    #   2. Load the library.
    #   3. Initialize the library (second gtag).

    inline_scripts = [s.string for s in index_html.select("script") if s.string]

    # 1. Set consent (first gtag)
    consent_scripts = [s for s in inline_scripts if f"{tags[0]}('consent'" in s]
    assert len(consent_scripts) == 1, (
        "Expected exactly 1 consent script, "
        f"but found {len(consent_scripts)}: {consent_scripts}"
    )
    consent_script = consent_scripts[0]
    assert "window.dataLayer = window.dataLayer || [];" in consent_script
    assert (
        f"function {tags[0]}(){{ dataLayer.push(arguments); }}" in consent_script
        or f"function {tags[0]}(){{dataLayer.push(arguments);}}" in consent_script
    )
    assert f"{tags[0]}('consent', 'default', {{" in consent_script
    assert "'ad_storage': 'denied'," in consent_script
    assert "'ad_user_data': 'denied'," in consent_script
    assert "'ad_personalization': 'denied'," in consent_script
    assert "'analytics_storage': 'denied'" in consent_script

    # 2. Load the library (external script)
    external_scripts = [s for s in index_html.select("script") if s.attrs.get("src")]
    expected_src = f"https://www.googletagmanager.com/gtag/js?id={tags[1]}"
    matching_external = [
        s for s in external_scripts if s.attrs.get("src") == expected_src
    ]
    assert len(matching_external) == 1, (
        f"Expected exactly 1 external script loading {expected_src}, "
        f"but found {len(matching_external)}"
    )
    assert matching_external[0].attrs.get("async") == "async"

    # 3. Initialize the library (second gtag)
    init_scripts = [
        s for s in inline_scripts if f"{tags[0]}('config', '{tags[1]}')" in s
    ]
    assert len(init_scripts) == 1, (
        f"Expected exactly 1 init script, found {len(init_scripts)}: {init_scripts}"
    )
    init_script = init_scripts[0]
    assert "window.dataLayer = window.dataLayer || [];" in init_script
    assert (
        f"function {tags[0]}(){{ dataLayer.push(arguments); }}" in init_script
        or f"function {tags[0]}(){{dataLayer.push(arguments);}}" in init_script
    )
    assert f"{tags[0]}('js', new Date());" in init_script


def test_plausible(sphinx_build_factory) -> None:
    """Test the Plausible analytics."""
    provider = {
        "html_theme_options.analytics": {
            "plausible_analytics_domain": "toto",
            "plausible_analytics_url": "http://.../script.js",
        },
    }
    confoverrides = provider
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides)
    sphinx_build.build()
    index_html = sphinx_build.html_tree("index.html")

    # Search all the scripts and make sure one of them has the Google tag in there
    attr_found = False
    for script in index_html.select("script"):
        if script.attrs.get("data-domain") == "toto":
            attr_found = True
    assert attr_found is True


def test_show_nav_level(sphinx_build_factory) -> None:
    """The navbar items align with the proper part of the page."""
    confoverrides = {
        "html_theme_options.show_nav_level": 2,
    }
    sphinx_build = sphinx_build_factory("sidebars", confoverrides=confoverrides).build()

    # Both the column alignment and the margin should be changed
    index_html = sphinx_build.html_tree("section1/index.html")

    for details_elem in index_html.select("li.toctree-l1.has-children > details"):
        assert "open" in details_elem.attrs


# the switcher files tested in test_version_switcher_error_states, not all of them exist
switcher_files = ["switcher.json", "http://a.b/switcher.json", "missing_url.json"]


@pytest.mark.parametrize("url", switcher_files)
def test_version_switcher_error_states(
    sphinx_build_factory, file_regression, url
) -> None:
    """Regression test the version switcher dropdown HTML.

    Note that a lot of the switcher HTML gets populated by JavaScript,
    so we will not test the final behavior. This just tests for the basic
    structure.

    TODO: Find a way to test Javascript's behavior in populating the HTML.
    """
    confoverrides = {
        "html_theme_options": {
            **COMMON_CONF_OVERRIDES,
            "navbar_end": ["version-switcher"],
            "switcher": {
                "json_url": url,
                "version_match": "0.7.1",
            },
        }
    }
    factory = sphinx_build_factory("base", confoverrides=confoverrides)
    sphinx_build = factory.build(no_warning=False)

    if url == "switcher.json":  # this should work
        index = sphinx_build.html_tree("index.html")
        switcher = index.select(".navbar-header-items")[0].find(
            "div", class_="version-switcher__container"
        )
        assert switcher is not None
        file_regression.check(
            switcher.prettify(), basename="navbar_switcher", extension=".html"
        )

    elif url == "http://a.b/switcher.json":  # this file doesn't exist"
        not_read = (
            'WARNING: The version switcher "http://a.b/switcher.json"'
            " file cannot be read due to the following error:\n"
        )
        assert not_read in escape_ansi(sphinx_build.warnings).strip()

    elif url == "missing_url.json":  # this file is missing the url key for one version
        missing_url = (
            'WARNING: The version switcher "missing_url.json" file is malformed; '
            'at least one of the items is missing the "url" or "version" key'
        )
        assert escape_ansi(sphinx_build.warnings).strip() == missing_url


def test_theme_switcher(sphinx_build_factory, file_regression) -> None:
    """Regression test for the theme switcher button."""
    sphinx_build = sphinx_build_factory("base").build()
    switcher = sphinx_build.html_tree("index.html").find(
        class_="theme-switch-container"
    )
    file_regression.check(
        switcher.prettify(), basename="navbar_theme", extension=".html"
    )


def test_shorten_link(sphinx_build_factory, file_regression) -> None:
    """Regression test for "edit on <provider>" link shortening."""
    confoverrides = {
        "html_theme_options": {"shorten_urls": True},
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()

    github = sphinx_build.html_tree("page1.html").select(".github-container")[0]
    file_regression.check(github.prettify(), basename="github_links", extension=".html")

    gitlab = sphinx_build.html_tree("page1.html").select(".gitlab-container")[0]
    file_regression.check(gitlab.prettify(), basename="gitlab_links", extension=".html")


def test_dont_shorten_link(sphinx_build_factory, file_regression) -> None:
    """Regression test for setting shorten_urls to false ."""
    confoverrides = {
        "html_theme_options": {"shorten_urls": False},
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()

    github = sphinx_build.html_tree("page1.html").select(".github-container")[0]
    file_regression.check(
        github.prettify(), basename="github_links_not_shortened", extension=".html"
    )

    gitlab = sphinx_build.html_tree("page1.html").select(".gitlab-container")[0]
    file_regression.check(
        gitlab.prettify(), basename="gitlab_links_not_shortened", extension=".html"
    )


def test_math_header_item(sphinx_build_factory, file_regression) -> None:
    """Regression test for math items in a header title."""
    sphinx_build = sphinx_build_factory("base").build()
    li = sphinx_build.html_tree("page2.html").select(".bd-navbar-elements li")[1]
    file_regression.check(li.prettify(), basename="math_header_item", extension=".html")


@pytest.mark.parametrize(
    ("style_names", "keyword_colors"),
    (
        pytest.param(("fake_foo", "fake_bar"), ("#204a87", "#66d9ef"), id="fake"),
        pytest.param(
            ("a11y-high-contrast-light", "a11y-high-contrast-dark"),
            ("#6730c5", "#dcc6e0"),
            id="real",
        ),
    ),
)
def test_pygments_fallbacks(sphinx_build_factory, style_names, keyword_colors) -> None:
    """Test that setting color themes works.

    NOTE: the expected keyword colors for fake_foo and fake_bar are the colors
    from the fallback styles (tango and monokai, respectively).
    """
    confoverrides = {
        "html_theme_options": {
            **COMMON_CONF_OVERRIDES,
            "pygments_light_style": style_names[0],
            "pygments_dark_style": style_names[1],
        },
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build(
        no_warning=False
    )
    warnings = sphinx_build.warnings.strip().split("\n")
    # see if our warnings worked
    if style_names[0].startswith("fake"):
        assert len(warnings) == 2
        assert re.search(r"Highlighting style fake_foo.*tango", warnings[0])
        assert re.search(r"Highlighting style fake_bar.*monokai", warnings[1])
    else:
        assert warnings == [""]
    # test that the rendered HTML has highlighting spans
    page_two = sphinx_build.html_tree("page2.html")
    keyword = (
        page_two.select(".highlight-python")[0].select(".highlight")[0].select(".k")[0]
    )
    assert str(keyword) == '<span class="k">as</span>'
    # test that the pygments CSS file specifies the expected colors
    css = Path(sphinx_build.outdir) / "_static" / "pygments.css"
    with open(css) as css_file:
        lines = css_file.readlines()
    assert lines[0].startswith('html[data-theme="light"]')
    for mode, color in dict(zip(["light", "dark"], keyword_colors)).items():
        regexp = re.compile(
            r'html\[data-theme="' + mode + r'"\].*\.k .*color:\s?' + color,
            re.IGNORECASE,
        )
        matches = [regexp.search(line) is not None for line in lines]
        assert sum(matches) == 1, f"expected {mode}: {color}\n" + "\n".join(lines)


@pytest.mark.parametrize(
    ("style_names", "keyword_colors", "expect_warnings"),
    (
        pytest.param(
            (
                "pygments.styles.monokai.MonokaiStyle",
                "pygments.styles.tango.TangoStyle",
            ),
            ("#66d9ef", "#204a87"),
            False,
            id="builtin-module-class",
        ),
        pytest.param(
            ("custom_pst_style.CustomLightStyle", "custom_pst_style.CustomDarkStyle"),
            ("#123456", "#654321"),
            False,
            id="custom-module-class",
        ),
        pytest.param(
            (
                "nonexistent_module.MissingStyle",
                "pygments.styles.monokai.NonexistentStyle",
            ),
            ("#204a87", "#66d9ef"),
            True,
            id="missing-module-class",
        ),
        pytest.param(
            (".BadStyle", "math.pi"),
            ("#204a87", "#66d9ef"),
            True,
            id="invalid-module-class",
        ),
        pytest.param(
            (".custom.MyStyle", "..BadStyle"),
            ("#204a87", "#66d9ef"),
            True,
            id="relative-module-class",
        ),
    ),
)
def test_pygments_module_class(
    sphinx_build_factory,
    tmp_path: Path,
    monkeypatch,
    style_names,
    keyword_colors,
    expect_warnings,
) -> None:
    """Test specifying Pygments styles with ``module.Class`` syntax."""
    custom_module = "custom_pst_style"
    if style_names[0].startswith(f"{custom_module}."):
        mod_dir = tmp_path / "custom_style_mod"
        mod_dir.mkdir()
        (mod_dir / f"{custom_module}.py").write_text(
            "from pygments.style import Style\n"
            "from pygments.token import Keyword\n\n"
            "class CustomLightStyle(Style):\n"
            "    styles = {Keyword: '#123456'}\n\n"
            "class CustomDarkStyle(Style):\n"
            "    styles = {Keyword: '#654321'}\n",
            encoding="utf-8",
        )
        monkeypatch.syspath_prepend(str(mod_dir))
        sys.modules.pop(custom_module, None)
        importlib.invalidate_caches()

    confoverrides = {
        "html_theme_options": {
            **COMMON_CONF_OVERRIDES,
            "pygments_light_style": style_names[0],
            "pygments_dark_style": style_names[1],
        },
    }
    try:
        sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build(
            no_warning=False
        )
    finally:
        sys.modules.pop(custom_module, None)

    warnings = sphinx_build.warnings.strip().split("\n")
    if expect_warnings:
        assert len(warnings) == 2
        assert re.search(
            rf"Highlighting style {re.escape(style_names[0])}.*tango", warnings[0]
        )
        assert re.search(
            rf"Highlighting style {re.escape(style_names[1])}.*monokai", warnings[1]
        )
    else:
        assert warnings == [""]

    css = Path(sphinx_build.outdir) / "_static" / "pygments.css"
    lines = css.read_text(encoding="utf-8").splitlines()
    for mode, color in dict(zip(["light", "dark"], keyword_colors)).items():
        regexp = re.compile(
            r'html\[data-theme="' + mode + r'"\].*\.k .*color:\s?' + color,
            re.IGNORECASE,
        )
        matches = [regexp.search(line) is not None for line in lines]
        assert sum(matches) == 1, f"expected {mode}: {color}\n" + "\n".join(lines)


def test_deprecated_build_html(sphinx_build_factory, file_regression) -> None:
    """Test building the base html template with all the deprecated configs."""
    sphinx_build = sphinx_build_factory("deprecated")

    # Basic build with defaults
    sphinx_build.build(no_warning=False)
    assert (sphinx_build.outdir / "index.html").exists(), sphinx_build.outdir.glob("*")

    # check the deprecation warnings
    warnings = sphinx_build.warnings.strip("\n").split("\n")
    warnings = [w.lstrip("\x1b[91m").rstrip("\x1b[39;49;00m\n") for w in warnings]
    expected_warnings = (
        'The parameter "pygment_dark_style" was renamed to',
        'The parameter "pygment_light_style" was renamed to',
    )
    assert len(warnings) == len(expected_warnings)
    for exp_warn in expected_warnings:
        assert exp_warn in sphinx_build.warnings

    index_html = sphinx_build.html_tree("index.html")
    subpage_html = sphinx_build.html_tree("section1/index.html")

    # Navbar structure
    navbar = index_html.select("div.navbar-header-items__center")[0]
    file_regression.check(navbar.prettify(), basename="navbar_ix", extension=".html")

    # Sidebar subpage
    # This re-uses the same HTML template used above (w/o deprecated config)
    # because they should still be the same.
    sidebar = subpage_html.select(".bd-sidebar")[0]
    file_regression.check(
        sidebar.prettify(), basename="sidebar_subpage", extension=".html"
    )

    # Secondary sidebar should not have in-page TOC if it is empty
    assert not sphinx_build.html_tree("page1.html").select("div.onthispage")

    # Secondary sidebar should not be present if page-level metadata given
    assert not sphinx_build.html_tree("page2.html").select("div.bd-sidebar-secondary")


def test_empty_templates(sphinx_build_factory) -> None:
    """If a template is empty (e.g., via a config), it should be removed."""
    # When configured to be gone, the template should be removed w/ its parent.
    # ABlog needs to be added so we can test that template rendering works w/ it.
    confoverrides = {
        "html_show_sourcelink": False,
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    html = sphinx_build.html_tree("page1.html")

    # We've set this to false in the config so the template shouldn't show up at all
    assert not html.select(".tocsection.sourcelink")

    # Should not be any icon link wrapper because none are given in conf
    assert not html.select(".navbar-icon-links")


@pytest.mark.parametrize(
    ("skip_empty_check", "navbar_center_rendered"),
    [
        # With no user config the default (from theme.conf) skips navbar-nav.html
        pytest.param(None, True, id="default"),
        # An explicitly empty list opts out of skipping navbar-nav.html
        pytest.param([], False, id="empty-list"),
        # navbar-nav.html is skipped if listed w/ its .html suffix
        pytest.param(["navbar-nav.html"], True, id="list"),
        # A suffix-less skip entry doesn't match; entries must include the
        # suffix (or be a suffix of the full template name)
        pytest.param(["navbar-nav"], False, id="list-no-suffix"),
        # A list that doesn't contain navbar-nav.html does not skip it
        pytest.param(["sidebar-nav-bs.html"], False, id="list-other-template"),
        # Strings are parsed as comma-separated lists, like theme.conf options
        pytest.param("navbar-nav.html", True, id="string"),
        pytest.param("sidebar-nav-bs.html, navbar-nav.html", True, id="string-comma"),
    ],
)
def test_templates_skip_empty_check(
    skip_empty_check, navbar_center_rendered, sphinx_build_factory
) -> None:
    """Templates in templates_skip_empty_check are kept even if they render empty."""
    confoverrides = {
        # Override navbar-nav.html with a template that renders empty, so the
        # empty check removes it (w/ its whole navbar section) unless it is skipped.
        "templates_path": ["_templates_empty_navbar"],
        # The default sidebars are turned off because opting sidebar-nav-bs.html
        # out of the skip list makes the empty check render it w/o the guard in
        # layout.html, which raises on pages w/o a toctree ancestor (e.g. the root)
        "html_sidebars": {"**": []},
        "html_theme_options": (
            {"templates_skip_empty_check": skip_empty_check}
            if skip_empty_check is not None
            else {}
        ),
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    html = sphinx_build.html_tree("page1.html")

    navbar_center = html.select(".navbar-header-items__center")
    if navbar_center_rendered:
        # The empty template was kept, so the section and its (empty) item render
        assert len(navbar_center) == 1
        navbar_items = navbar_center[0].select(".navbar-item")
        assert len(navbar_items) == 1
        assert navbar_items[0].get_text(strip=True) == ""
    else:
        # The empty template was removed along w/ its parent section
        assert not navbar_center


def test_translations(sphinx_build_factory) -> None:
    """Test that basic translation functionality works.

    This will build our test site with the French language, and test
    that a few phrases are in French.

    We use this test to catch regressions if we change wording without
    changing the translation files.
    """
    confoverrides = {
        "language": "fr",
        "html_context": {
            "github_user": "pydata",
            "github_repo": "pydata-sphinx-theme",
            "github_version": "main",
        },
        "html_theme_options": {
            "use_edit_page_button": True,
        },
    }
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()

    # Use a section page so that we have section navigation in the sidebar
    index = sphinx_build.html_tree("section1/index.html")

    sidebar_primary = index.select(".bd-sidebar-primary")[0]
    assert "Navigation dans la section" in str(sidebar_primary)

    sidebar_secondary = index.select(".bd-sidebar-secondary")[0]
    assert "Montrer le code source" in str(sidebar_secondary)
    assert "Modifier sur GitHub" in str(sidebar_secondary)

    header = index.select(".bd-header")[0]
    assert "Thème" in str(header)

    footer = index.select(".bd-footer")[0]
    assert "Copyright" in str(footer)
    assert "Créé en utilisant" in str(footer)
    assert "Construit avec le" in str(footer)

    footer_article = index.select(".prev-next-area")[0]
    assert "précédent" in str(footer_article)
    assert "page suivante" in str(footer_article)

    # Search bar
    # TODO: Add translations where there are english phrases below
    assert "Search the docs" in str(index.select(".bd-search")[0])


def test_render_secondary_sidebar_list(sphinx_build_factory) -> None:
    """Test that the secondary sidebar can be built with a list of templates."""
    confoverrides = {
        "html_context": {
            "github_user": "pydata",
            "github_repo": "pydata-sphinx-theme",
            "github_version": "main",
        },
        "html_theme_options": {
            "use_edit_page_button": True,
            "secondary_sidebar_items": ["page-toc", "edit-this-page"],
        },
    }
    sphinx_build = sphinx_build_factory("sidebars", confoverrides=confoverrides)
    # Basic build with defaults
    sphinx_build.build()

    # Check that the page-toc template gets rendered
    assert sphinx_build.html_tree("index.html").select("div.page-toc")
    assert sphinx_build.html_tree("section1/index.html").select("div.page-toc")
    assert sphinx_build.html_tree("section2/index.html").select("div.page-toc")

    # Check that the edit-this-page template gets rendered
    assert sphinx_build.html_tree("index.html").select("div.editthispage")
    assert sphinx_build.html_tree("section1/index.html").select("div.editthispage")
    assert sphinx_build.html_tree("section2/index.html").select("div.editthispage")

    # Check that sourcelink is not rendered
    assert not sphinx_build.html_tree("index.html").select("div.sourcelink")
    assert not sphinx_build.html_tree("section1/index.html").select("div.sourcelink")
    assert not sphinx_build.html_tree("section2/index.html").select("div.sourcelink")


def test_render_secondary_sidebar_dict(sphinx_build_factory) -> None:
    """Test that the secondary sidebar can be built with a dict of templates."""
    confoverrides = {
        "html_context": {
            "github_user": "pydata",
            "github_repo": "pydata-sphinx-theme",
            "github_version": "main",
        },
        "html_theme_options": {
            **COMMON_CONF_OVERRIDES,
            "use_edit_page_button": True,
            "secondary_sidebar_items": {
                "**": ["page-toc", "edit-this-page"],
                "section1/index": [],
                "section2/index": ["sourcelink"],
            },
        },
    }
    sphinx_build = sphinx_build_factory("sidebars", confoverrides=confoverrides)
    # Basic build with defaults
    sphinx_build.build()

    # Check that the page-toc template gets rendered
    # (but not for section1/index or section2/*)
    assert sphinx_build.html_tree("index.html").select("div.page-toc")
    assert not sphinx_build.html_tree("section1/index.html").select("div.page-toc")
    assert not sphinx_build.html_tree("section2/index.html").select("div.page-toc")

    # Check that the edit-this-page template gets rendered
    # (but not for section1/index or section2/*)
    assert sphinx_build.html_tree("index.html").select("div.editthispage")
    assert not sphinx_build.html_tree("section1/index.html").select("div.editthispage")
    assert not sphinx_build.html_tree("section2/index.html").select("div.editthispage")

    # Check that sourcelink is only rendered for section2/*
    assert not sphinx_build.html_tree("index.html").select("div.sourcelink")
    assert not sphinx_build.html_tree("section1/index.html").select("div.sourcelink")
    assert sphinx_build.html_tree("section2/index.html").select("div.sourcelink")


def test_render_secondary_sidebar_dict_glob_subdir(sphinx_build_factory) -> None:
    """
    Test that the secondary sidebar can be built with a dict of templates that globs a
    subdir.
    """
    confoverrides = {
        "html_context": {
            "github_user": "pydata",
            "github_repo": "pydata-sphinx-theme",
            "github_version": "main",
        },
        "html_theme_options": {
            **COMMON_CONF_OVERRIDES,
            "use_edit_page_button": True,
            "secondary_sidebar_items": {
                "section1/index": [],
                "section2/*": ["sourcelink"],
            },
        },
    }
    sphinx_build = sphinx_build_factory("sidebars", confoverrides=confoverrides)
    # Basic build with defaults
    sphinx_build.build()

    # Check that the no page-toc template gets rendered
    assert not sphinx_build.html_tree("section1/index.html").select("div.page-toc")
    assert not sphinx_build.html_tree("section2/index.html").select("div.page-toc")
    assert not sphinx_build.html_tree("section2/page1.html").select("div.page-toc")

    # Check that no edit-this-page template gets rendered
    assert not sphinx_build.html_tree("section1/index.html").select("div.editthispage")
    assert not sphinx_build.html_tree("section2/index.html").select("div.editthispage")
    assert not sphinx_build.html_tree("section2/page1.html").select("div.editthispage")

    # Check that sourcelink is only rendered for section2/*
    assert not sphinx_build.html_tree("section1/index.html").select("div.sourcelink")
    assert sphinx_build.html_tree("section2/index.html").select("div.sourcelink")
    assert sphinx_build.html_tree("section2/page1.html").select("div.sourcelink")


def test_render_secondary_sidebar_dict_multiple_glob_matches(
    sphinx_build_factory,
) -> None:
    """
    Test that the secondary sidebar builds with a template dict with two conflicting
    globs.

    The last specified glob pattern should win, but a warning should be emitted with the
    offending pattern and affected pagenames.
    """
    confoverrides = {
        "html_context": {
            "github_user": "pydata",
            "github_repo": "pydata-sphinx-theme",
            "github_version": "main",
        },
        "html_theme_options": {
            **COMMON_CONF_OVERRIDES,
            "use_edit_page_button": True,
            "secondary_sidebar_items": {
                "**": [
                    "page-toc",
                    "edit-this-page",
                ],  # <-- Some pages match both patterns
                "section1/index": [],
                "section2/*": ["sourcelink"],  # <-- Some pages match both patterns
            },
        },
    }
    sphinx_build = sphinx_build_factory(
        "sidebars",
        confoverrides=confoverrides,
    )
    # Basic build with defaults
    sphinx_build.build(no_warning=False)

    # Check that the proper warnings are emitted for the affected pages
    for page in ["section2/index", "section2/page1"]:
        assert (
            f"WARNING: Page {page} matches two wildcard patterns "
            "in secondary_sidebar_items: ** and section2/*"
        ) in sphinx_build.warnings

    # Check that the page-toc template gets rendered
    # (but not for section1/index or section2/*)
    assert sphinx_build.html_tree("index.html").select("div.page-toc")
    assert not sphinx_build.html_tree("section1/index.html").select("div.page-toc")
    assert not sphinx_build.html_tree("section2/index.html").select("div.page-toc")
    assert not sphinx_build.html_tree("section2/page1.html").select("div.page-toc")

    # Check that the edit-this-page template gets rendered
    # (but not for section1/index or section2/*)
    assert sphinx_build.html_tree("index.html").select("div.editthispage")
    assert not sphinx_build.html_tree("section1/index.html").select("div.editthispage")
    assert not sphinx_build.html_tree("section2/index.html").select("div.editthispage")
    assert not sphinx_build.html_tree("section2/page1.html").select("div.editthispage")

    # Check that sourcelink is only rendered for section2/*
    assert not sphinx_build.html_tree("index.html").select("div.sourcelink")
    assert not sphinx_build.html_tree("section1/index.html").select("div.sourcelink")
    assert sphinx_build.html_tree("section2/index.html").select("div.sourcelink")
    assert sphinx_build.html_tree("section2/page1.html").select("div.sourcelink")


def test_role_main_for_search_highlights(sphinx_build_factory):
    """Sphinx searchtools.js looks for [role="main"], so make sure it's there.

    This is a regression test. See #1676.
    """
    sphinx_build = sphinx_build_factory("base").build()
    assert sphinx_build.html_tree("index.html").select_one('[role="main"]')


def test_sidebar_secondary_templates_all_empty(sphinx_build_factory) -> None:
    """Test that the secondary sidebar is removed if all templates are empty."""
    confoverrides = {
        "html_theme_options": {
            **COMMON_CONF_OVERRIDES,
            "secondary_sidebar_items": ["page-toc", "sourcelink"],
        },
        "html_show_sourcelink": False,
    }

    # The page-toc component is empty because there is no in-page toc for page1
    # The sourcelink component is empty because we disabled it in configuration
    # Hence the secondary sidebar has all its templates empty and should be removed
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    assert not sphinx_build.html_tree("page1.html").select("div.bd-sidebar-secondary")


def test_tables_wrapped_in_scrollable_container(sphinx_build_factory) -> None:
    """Tables get the bootstrap class and a scrollable wrapper, not docutils classes."""
    sphinx_build = sphinx_build_factory("translator").build()
    tables = sphinx_build.html_tree("index.html").select("main table")
    assert len(tables) == 2

    for table in tables:
        assert "table" in table["class"]
        assert "docutils" not in table["class"]
        assert "align-default" not in table["class"]
        assert "pst-scrollable-table-container" in table.parent["class"]

    plain, aligned = tables
    assert "table-right" not in plain["class"]
    assert "style" not in plain.attrs
    assert "table-right" in aligned["class"]
    assert aligned["style"] == "width: 50%"


def test_toctree_caption_has_aria_level(sphinx_build_factory) -> None:
    """Captions are rendered with role="heading", so they need an aria-level."""
    sphinx_build = sphinx_build_factory("translator").build()
    caption = sphinx_build.html_tree("index.html").select_one("main p.caption")
    assert caption["role"] == "heading"
    assert caption["aria-level"] == "2"


def test_dark_mode_images(sphinx_build_factory) -> None:
    """Images with a ``-dark`` variant get a dark mode copy."""
    sphinx_build = sphinx_build_factory("dark_mode_images").build()
    index_html = sphinx_build.html_tree("index.html")
    body = index_html.select("article")[0]
    images = {img["alt"]: img for img in body.select("img")}
    # 2 images and the figure get a dark copy, 3 images are left alone
    assert len(body.select("img")) == 2 * 3 + 3

    def classes(img) -> list[str]:
        return [c for c in img.get("class", []) if c.startswith("only-")]

    # a plain image and its copy
    plain = body.select('img[alt="plain"]')
    assert [classes(img) for img in plain] == [["only-light"], ["only-dark"]]
    assert plain[0]["src"] == "_images/plot.svg"
    assert plain[1]["src"] == "_images/plot-dark.svg"
    assert (sphinx_build.outdir / "_images" / "plot-dark.svg").exists()

    # the link is duplicated with the image
    links = [img.parent for img in body.select('img[alt="linked"]')]
    assert [link.name for link in links] == ["a", "a"]
    assert [classes(link) for link in links] == [["only-light"], ["only-dark"]]

    # images without a variant, already themed or already dark are left alone
    for alt in ["no variant", "themed", "already dark"]:
        assert classes(images[alt]) == []
        assert len(body.select(f'img[alt="{alt}"]')) == 1

    # the labelled figure is wrapped, both copies keep the caption and number
    wrapper = body.select("#fig-plot")[0]
    assert "dark-mode-image" in wrapper["class"]
    figures = wrapper.select("figure")
    assert [fig["id"] for fig in figures] == ["fig-plot-light", "fig-plot-dark"]
    assert [classes(fig) for fig in figures] == [["only-light"], ["only-dark"]]
    for fig in figures:
        caption = fig.select("figcaption")[0].get_text(" ", strip=True)
        assert caption.startswith("Fig. 1 The caption")

    # links point to the wrapper, so they work in both modes
    refs = body.select('a[href="#fig-plot"]')
    assert [ref.get_text(strip=True) for ref in refs] == ["Fig. 1", "The caption"]


def test_dark_mode_images_disabled(sphinx_build_factory) -> None:
    """The dark mode images are opt-in."""
    confoverrides = {"html_theme_options": {}}
    sphinx_build = sphinx_build_factory(
        "dark_mode_images", confoverrides=confoverrides
    ).build()
    body = sphinx_build.html_tree("index.html").select("article")[0]
    assert len(body.select("img")) == 6
    assert not body.select(".only-dark")


@pytest.mark.parametrize("buildername", ["latex", "singlehtml"])
def test_dark_mode_images_other_builders(sphinx_build_factory, buildername) -> None:
    """Non-HTML output is unchanged, singlehtml keeps the figure number."""
    sphinx_build = sphinx_build_factory(
        "dark_mode_images", buildername=buildername
    ).build()
    if buildername == "latex":
        tex = next(sphinx_build.outdir.glob("*.tex")).read_text()
        assert "plot-dark" in tex  # only the image that is already dark
        assert tex.count("plot.svg") + tex.count("{plot}") >= 4
        return
    body = sphinx_build.html_tree("index.html").select("article")[0]
    figures = body.select("figure")
    assert [fig["id"] for fig in figures] == ["fig-plot-light", "fig-plot-dark"]
    for fig in figures:
        assert fig.select("figcaption")[0].get_text(strip=True).startswith("Fig. 1")


@pytest.mark.parametrize(
    ("navbar_persistent", "button_selector"),
    [
        (None, ".navbar-header-items button.search-button-field"),
        (["search-button"], ".navbar-header-items button.search-button"),
    ],
)
def test_search_button_aria_attributes(
    sphinx_build_factory, navbar_persistent, button_selector
) -> None:
    """Search buttons expose aria-keyshortcuts and hide shortcut text from AT."""
    confoverrides = (
        {"html_theme_options": {"navbar_persistent": navbar_persistent}}
        if navbar_persistent is not None
        else {}
    )
    index_html = (
        sphinx_build_factory("base", confoverrides=confoverrides)
        .build()
        .html_tree("index.html")
    )
    button = index_html.select_one(button_selector)
    assert button is not None
    assert button["aria-keyshortcuts"] == "Control+K"
    shortcut = button.select_one(".search-button__kbd-shortcut")
    if shortcut is not None:
        assert shortcut["aria-hidden"] == "true"

    dialog_shortcut = index_html.select_one(
        "#pst-search-dialog .search-button__kbd-shortcut"
    )
    assert dialog_shortcut is not None
    assert dialog_shortcut["aria-hidden"] == "true"
