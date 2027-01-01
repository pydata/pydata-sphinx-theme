"""
Build minimal test sites with sphinx_build_factory and test them with Playwright.
When adding new tests to this file, remember to also add the corresponding test site
to `tests/sites/` or use an existing one.
"""

import re

from collections.abc import Callable
from pathlib import Path
from urllib.parse import urljoin

import pytest


try:
    from pathlib import UnsupportedOperation  # added in Py 3.13
except ImportError:
    UnsupportedOperation = NotImplementedError

# Using importorskip to ensure these tests are only loaded if Playwright is installed.
playwright = pytest.importorskip("playwright")
from playwright.sync_api import ConsoleMessage, Page, expect  # noqa: E402


repo_path = Path(__file__).parents[1]
test_sites_dir = repo_path / "docs" / "_build" / "html" / "playwright_tests"


# ------------------------- Helper functions -------------------------
def _is_overflowing(element):
    """Check if an element is being shortened via CSS due to text-overflow property.

    We can't check the rendered text because we can't easily get that; all we can get
    is the text as it exists in the DOM (prior to its truncation/elision). Thus we must
    directly compare the rendered clientWidth to the scrollWidth required to display the
    text.
    """
    return element.evaluate("e => e.clientWidth < e.scrollWidth")


def _build_test_site(site_name: str, sphinx_build_factory: Callable) -> None:
    """Helper function for building simple test sites (with no `confoverrides`)."""
    sphinx_build = sphinx_build_factory(site_name)
    sphinx_build.build()
    assert (sphinx_build.outdir / "index.html").exists(), sphinx_build.outdir.glob("*")
    return sphinx_build.outdir


def _check_test_site(site_name: str, site_path: Path, test_func: Callable):
    """Make the built test site available to Playwright, then run `test_func` on it."""
    # Need to ensure parent directories exist in CI
    test_sites_dir.mkdir(exist_ok=True, parents=True)
    symlink_path = test_sites_dir / site_name
    try:
        symlink_path.symlink_to(site_path, True)
    except UnsupportedOperation:
        pytest.xfail("filesystem doesn't support symlinking")
    else:
        test_func()
    finally:
        symlink_path.unlink()
        test_sites_dir.rmdir()


# ------------------------- Test functions: style -------------------------
def test_api_parameter_name_selection(
    sphinx_build_factory: Callable, page: Page
) -> None:
    """Double-clicking a parameter name must not select its type as well."""
    site_path = _build_test_site("api_types", sphinx_build_factory)
    page.goto((site_path / "index.html").as_uri())
    page.locator("#named-parameter strong").dblclick()
    assert page.evaluate("window.getSelection().toString()") == "value"


def test_theme_dropdown_follows_system_color_scheme(
    sphinx_build_factory: Callable, page: Page, serve_directory: Callable
) -> None:
    """Keep the dropdown and page theme in sync when the system theme changes."""
    site_path = _build_test_site("colors", sphinx_build_factory)
    page.emulate_media(color_scheme="light")
    page.goto(urljoin(serve_directory(site_path), "index.html"))

    root = page.locator("html")
    dropdown = (
        page.locator(".dropdown-menu")
        .filter(has=page.locator('.theme-change-button[data-mode="auto"]'))
        .first
    )
    dark_menu = re.compile(r"\bdropdown-menu-dark\b")

    expect(root).to_have_attribute("data-mode", "auto")
    expect(root).to_have_attribute("data-theme", "light")
    expect(dropdown).not_to_have_class(dark_menu)

    page.emulate_media(color_scheme="dark")
    expect(root).to_have_attribute("data-theme", "dark")
    expect(dropdown).to_have_class(dark_menu)

    page.emulate_media(color_scheme="light")
    expect(root).to_have_attribute("data-theme", "light")
    expect(dropdown).not_to_have_class(dark_menu)


def test_version_switcher_highlighting(
    sphinx_build_factory: Callable, page: Page, url_base: str
) -> None:
    """
    In sidebar and topbar - version switcher should apply highlight color to currently
    selected version.
    """
    site_name = "version_switcher"
    site_path = _build_test_site(site_name, sphinx_build_factory=sphinx_build_factory)

    def check_version_switcher_highlighting():
        page.goto(urljoin(url_base, f"playwright_tests/{site_name}/index.html"))
        # no need to include_hidden here ↓↓↓, we just need to get the active
        # version name
        button = page.get_by_role("button").filter(has_text="dev")
        active_version_name = button.get_attribute("data-active-version-name")
        expect(button).to_have_attribute(
            "aria-label", f"Documentation version: {active_version_name}"
        )

        # here we do include_hidden, since we are not adding this in the sidebar
        # we should only get one entry
        entries = page.get_by_role("option", include_hidden=True).filter(
            has_text=active_version_name
        )
        assert entries.count() == 1
        expect(entries).to_have_attribute("aria-selected", "true")
        inactive = page.get_by_role("option", include_hidden=True, selected=False)
        expect(inactive).to_have_attribute("aria-selected", "false")
        # make sure they're highlighted
        for entry in entries.all():
            light_mode = "rgb(10, 125, 145)"  # pst-color-primary
            # dark_mode = "rgb(63, 177, 197)"
            expect(entry).to_have_css("color", light_mode)

    _check_test_site(site_name, site_path, check_version_switcher_highlighting)


def test_version_switcher_dirhtml_homepage(
    sphinx_build_factory: Callable, page: Page, url_base: str
) -> None:
    """#2434: relative json_url + dirhtml builder resolves the switcher url on home."""
    site_name = "version_switcher_dirhtml"
    sphinx_build = sphinx_build_factory("version_switcher", buildername="dirhtml")
    sphinx_build.build()

    def check_switcher_populated():
        page.goto(urljoin(url_base, f"playwright_tests/{site_name}/"))
        expect(page.get_by_role("option", include_hidden=True)).to_have_count(2)

    _check_test_site(site_name, sphinx_build.outdir, check_switcher_populated)


def test_colors(sphinx_build_factory: Callable, page: Page, url_base: str) -> None:
    """Test that things get colored the way we expect them to.

    Note: this is not comprehensive! Please feel free to add to this test by editing
    `../sites/colors/` and adding more `expect` statements below.
    """
    site_name = "colors"
    site_path = _build_test_site(site_name, sphinx_build_factory=sphinx_build_factory)

    def check_colors():
        page.set_viewport_size(WIDE_VIEWPORT)
        page.goto(urljoin(url_base, f"playwright_tests/{site_name}/index.html"))
        primary_color = "rgb(10, 125, 145)"  # teal-500, --pst-color-primary
        higher_contrast_color = (
            "rgb(8, 93, 108)"  # teal-600, --pst-color-link-higher-contrast
        )
        hover_color = "rgb(128, 69, 229)"  # violet-500, --pst-color-link-hover
        muted_color = "rgb(72, 86, 107)"  # gray-600, --pst-color-text-muted
        spans = {
            "text link": primary_color,
            "cross reference link": primary_color,
            "inline code": "rgb(145, 37, 131)",
            "code link": higher_contrast_color,
        }
        for text, color in spans.items():
            el = page.get_by_text(text).first
            expect(el).to_have_css("color", color)
            if "link" in text:
                el.hover()
                expect(el).to_have_css("color", hover_color)

        # Check sidebar links (both primary and secondary) containing inline code
        # across current vs non-current and resting / hover / active states.
        page.goto(urljoin(url_base, f"playwright_tests/{site_name}/sidebar/page1.html"))

        # Make the first secondary sidebar TOC link current/active via click
        secondary_sidebar = page.locator("#pst-secondary-sidebar")
        secondary_current = secondary_sidebar.get_by_role(
            "link", name="Heading with code one"
        )
        secondary_other = secondary_sidebar.get_by_role(
            "link", name="Heading with code two"
        )
        secondary_current.click()
        expect(secondary_current).to_have_class(re.compile("active"))
        expect(secondary_current).to_have_attribute("aria-current", "true")
        expect(secondary_other).not_to_have_class(re.compile("active"))

        primary_sidebar = page.locator("#pst-primary-sidebar")
        primary_current = primary_sidebar.locator("nav.bd-links li.current > a").filter(
            has_text="Current code page"
        )
        primary_other = primary_sidebar.locator(
            "nav.bd-links li:not(.current) > a"
        ).filter(has_text="Other code page")

        cases = [
            # (label, link, resting_link, resting_code, hover, active)
            (
                "primary current",
                primary_current,
                primary_color,
                higher_contrast_color,
                hover_color,
                hover_color,
            ),
            (
                "primary other",
                primary_other,
                muted_color,
                muted_color,
                hover_color,
                hover_color,
            ),
            (
                "secondary current",
                secondary_current,
                primary_color,
                higher_contrast_color,
                hover_color,
                hover_color,
            ),
            (
                "secondary other",
                secondary_other,
                muted_color,
                muted_color,
                hover_color,
                hover_color,
            ),
        ]
        for label, link, resting_link, resting_code, hover, active in cases:
            code = link.locator("code")
            # Resting
            page.mouse.move(0, 0)
            expect(link, f"{label} resting link").to_have_css("color", resting_link)
            expect(code, f"{label} resting code").to_have_css("color", resting_code)
            # Hover
            link.hover()
            expect(link, f"{label} hover link").to_have_css("color", hover)
            expect(code, f"{label} hover code").to_have_css("color", hover)
            # Active (both while hovered and without hover)
            page.mouse.down()
            try:
                assert link.evaluate(
                    "el => el.matches(':hover') && el.matches(':active')"
                )
                expect(link, f"{label} hover+active link").to_have_css("color", active)
                expect(code, f"{label} hover+active code").to_have_css("color", active)
                page.mouse.move(0, 0)
                assert link.evaluate(
                    "el => !el.matches(':hover') && el.matches(':active')"
                )
                expect(link, f"{label} active-only link").to_have_css("color", active)
                expect(code, f"{label} active-only code").to_have_css("color", active)
            finally:
                page.mouse.up()

    _check_test_site(site_name, site_path, check_colors)


def test_notebook_cell_focus_ring(sphinx_build_factory: Callable, page: Page) -> None:
    """The focus ring is inside notebook cells, as their containers cut off the rest."""
    site_path = _build_test_site("notebook_cells", sphinx_build_factory)
    page.goto((site_path / "index.html").as_uri())
    for text in ("nbsphinx code", "nbsphinx output", "MyST-NB output"):
        cell = page.get_by_text(text)
        cell.focus()
        expect(cell).to_have_css("outline-style", "solid")
        expect(cell).to_have_css("outline-offset", "-3px")  # as wide as the ring


# ------------------------- Test functions: layout & components -----------------------


def test_breadcrumb_expansion(
    sphinx_build_factory: Callable, page: Page, url_base: str
) -> None:
    """Test breadcrumb text-overflow."""
    site_name = "breadcrumbs"
    site_path = _build_test_site(site_name, sphinx_build_factory=sphinx_build_factory)

    def check_breadcrumb_expansion():
        # wide viewport width → no truncation
        page.set_viewport_size({"width": 1440, "height": 720})
        page.goto(urljoin(url_base, "community/topics/config.html"))
        expect(page.get_by_label("Breadcrumb").get_by_role("list")).to_contain_text(
            "Update Sphinx configuration during the build"
        )
        el = page.get_by_text("Update Sphinx configuration during the build").nth(1)
        expect(el).to_have_css("overflow-x", "hidden")
        expect(el).to_have_css("text-overflow", "ellipsis")
        assert not _is_overflowing(el)
        # narrow viewport width → truncation
        page.set_viewport_size({"width": 150, "height": 720})
        assert _is_overflowing(el)

        _check_test_site(site_name, site_path, check_breadcrumb_expansion)


def test_search_shortcut_handler_can_be_removed(
    sphinx_build_factory: Callable, page: Page, url_base: str
) -> None:
    """Sites can remove the theme's search shortcut when using their own search."""
    site_name = "base"
    site_path = _build_test_site(site_name, sphinx_build_factory=sphinx_build_factory)

    def check_search_shortcut():
        page.goto(urljoin(url_base, f"playwright_tests/{site_name}/index.html"))
        dialog = page.locator("#pst-search-dialog")

        page.keyboard.press("ControlOrMeta+k")
        expect(dialog).to_be_visible()
        dialog.evaluate("dialog => dialog.close()")

        page.evaluate(
            'window.removeEventListener("keydown", window.pyDataCtrlKHandler, true)'
        )
        page.keyboard.press("ControlOrMeta+k")
        expect(dialog).not_to_be_visible()

    _check_test_site(site_name, site_path, check_search_shortcut)


def test_search_shortcut_is_left_alone_when_search_is_disabled(
    sphinx_build_factory: Callable, page: Page
) -> None:
    """Without the theme's search, Ctrl+K should do what it normally does."""
    confoverrides = {"html_theme_options": {"disable_search": True}}
    sphinx_build = sphinx_build_factory("base", confoverrides=confoverrides).build()
    page.goto((sphinx_build.outdir / "index.html").as_uri())
    page.evaluate(
        """window.addEventListener("keydown", (event) => {
            window.lastKey = [event.key, event.defaultPrevented];
        })"""
    )

    page.keyboard.press("ControlOrMeta+k")
    assert page.evaluate("window.lastKey") == ["k", False]


@pytest.mark.parametrize(
    ("platform", "expected_shortcut", "expected_modifier"),
    [
        ("Linux x86_64", "Control+K", "Ctrl"),
        ("MacIntel", "Meta+K", "⌘"),
    ],
)
def test_search_button_accessibility(
    sphinx_build_factory: Callable,
    page: Page,
    serve_directory: Callable,
    platform: str,
    expected_shortcut: str,
    expected_modifier: str,
) -> None:
    """Search button exposes Search as its accessible name and aria-keyshortcuts."""
    site_path = _build_test_site("base", sphinx_build_factory)
    page.set_viewport_size({"width": 1440, "height": 900})
    page.add_init_script(
        f'Object.defineProperty(navigator, "platform", {{get: () => "{platform}"}});'
    )
    page.goto(urljoin(serve_directory(site_path), "index.html"))

    button = page.locator(".navbar-header-items .search-button-field")
    shortcut = button.locator(".search-button__kbd-shortcut")
    modifier = shortcut.locator("kbd.kbd-shortcut__modifier").first

    expect(button).to_have_accessible_name("Search")
    expect(button).to_have_attribute("aria-keyshortcuts", expected_shortcut)
    expect(shortcut).to_have_attribute("aria-hidden", "true")
    expect(modifier).to_have_text(expected_modifier)


def test_breadcrumbs_everywhere(
    sphinx_build_factory: Callable, page: Page, url_base: str
) -> None:
    """Test breadcrumbs truncate properly when placed in various parts of the layout."""
    site_name = "breadcrumbs"
    site_path = _build_test_site(site_name, sphinx_build_factory=sphinx_build_factory)

    def check_breadcrumb_truncation():
        page.goto(
            urljoin(url_base, f"playwright_tests/{site_name}/hansel/gretel/house.html")
        )
        # sidebar should overflow
        text = "In the oven with my sister, so hot right now. Soooo. Hotttt."
        el = page.locator("#main-content").get_by_text(text).last
        assert _is_overflowing(el)
        # footer containers never trigger ellipsis overflow because min-width is content
        el = page.locator(".footer-items__center > .footer-item")
        assert not _is_overflowing(el)

    _check_test_site(site_name, site_path, check_breadcrumb_truncation)


def test_article_toc_syncing(
    sphinx_build_factory: Callable,
    page: Page,
    url_base: str,
) -> None:
    """Test that the secondary sidebar TOC highlights the correct entry."""
    site_name = "version_switcher"
    site_path = _build_test_site(site_name, sphinx_build_factory=sphinx_build_factory)
    assert site_path

    def check_toc_syncing():
        page.goto(
            urljoin(url_base, f"playwright_tests/{site_name}/fixture_blocks.html")
        )

        # Define locators and other variables
        toc = page.locator("#pst-page-toc-nav")
        first_toc_link = toc.get_by_role("link", name="Block Quotes")
        some_toc_link_with_active = toc.locator("a.active")
        some_toc_link_with_aria_current = toc.locator("a[aria-current]")
        first_heading = page.locator(str(first_toc_link.get_attribute("href")))
        active_re = re.compile("active")

        # Click the first TOC link, check that it gets highlighted and that the
        # associated heading is in the viewport
        first_toc_link.click()
        expect(first_toc_link).to_have_class(active_re)
        expect(first_toc_link).to_have_attribute("aria-current", "true")
        expect(first_heading).to_be_in_viewport()

        # Verify that one and only one TOC link is active/highlighted/current
        expect(some_toc_link_with_active).to_have_count(1)
        expect(some_toc_link_with_aria_current).to_have_count(1)

        # Scroll down about one viewport right away, and check that the TOC
        # follows instead of staying on the clicked link
        for _ in range(10):
            page.mouse.wheel(0, page.viewport_size["height"] / 10)
        expect(first_toc_link).not_to_have_class(active_re)

        # Scroll to the bottom of the page, check that the first TOC entry
        # becomes un-highlighted. For some reason, we have to use page.mouse
        # rather than:
        #
        #     page.locator("p.copyright").scroll_into_view_if_needed()
        #
        # Apparently the Playwright scroll function does not trigger the
        # IntersectionObserver callback.
        page_height = page.evaluate("document.body.offsetHeight")
        # If we scroll 1 pixel per turn of the loop, the test can take a long
        # time to run, so we limit the number of loops
        num_loops = 200
        delta_y = int(page_height / num_loops)
        for _ in range(num_loops + 1):  # add +1 because int() always rounds down
            page.mouse.wheel(0, delta_y)

        # Verify that the active state is removed from the first TOC link
        expect(first_toc_link).not_to_have_class(active_re)
        expect(first_toc_link).not_to_have_attribute("aria-current", re.compile("."))

        # Verify that one and only one TOC link is active/highlighted/current
        expect(some_toc_link_with_active).to_have_count(1)
        expect(some_toc_link_with_aria_current).to_have_count(1)

    _check_test_site(site_name, site_path, check_toc_syncing)


# ----------------- Test functions: collapse primary sidebar button --------------------
class TestCollapseSidebarButton:
    """Group the tests for the collapse sidebar button."""

    site_name = "sidebars"

    def test_collapse_sidebar_button(
        self, sphinx_build_factory: Callable, page: Page, url_base: str
    ) -> None:
        """Test basic functionality of the collapse sidebar button.

        Clicking the button should collapse the sidebar. Clicking again should expand.
        """
        site_path = _build_test_site(
            self.site_name, sphinx_build_factory=sphinx_build_factory
        )
        assert site_path is not None

        def get_width(locator):
            bbox = locator.bounding_box()
            assert bbox is not None
            return bbox["width"]

        def check_collapse_expand():
            page.goto(
                urljoin(
                    url_base, f"playwright_tests/{self.site_name}/section1/index.html"
                )
            )
            sidebar = page.locator("#pst-primary-sidebar")
            expanded_sidebar_width = get_width(sidebar)

            # Before collapsing the sidebar, a link to another page should be visible
            toc_link = sidebar.get_by_role("link", name="Section 1 page 1")
            expect(toc_link).to_be_visible()

            button = page.locator("#pst-collapse-sidebar-button")
            expect(button).to_have_attribute("aria-expanded", "true")
            expanded_button_width = get_width(button)

            # Collapse the sidebar
            button.click()

            # Wait for the button have aria-expanded=false so we know the CSS
            # transitions have finished
            expect(button).to_have_attribute("aria-expanded", "false")

            # After collapsing sidebar, the link to another page should NOT be visible
            expect(toc_link).not_to_be_visible()

            # But the button should still be visible though smaller
            expect(button).to_be_visible()
            assert get_width(button) < expanded_button_width

            # After collapsing the sidebar, its width should be smaller than it
            # was before collapse
            assert get_width(sidebar) < expanded_sidebar_width

            # Expand the sidebar
            button.click()

            # Wait for aria-expanded=true so we know CSS transitions have finished
            expect(button).to_have_attribute("aria-expanded", "true")
            expect(toc_link).to_be_visible()
            assert get_width(sidebar) == expanded_sidebar_width
            assert get_width(button) == expanded_button_width

        _check_test_site(self.site_name, site_path, check_collapse_expand)

    def test_collapsed_sidebar_opens_as_a_full_drawer(
        self, sphinx_build_factory: Callable, page: Page, url_base: str
    ) -> None:
        """A sidebar collapsed on a wide window must still open as a full drawer."""
        site_path = _build_test_site(
            self.site_name, sphinx_build_factory=sphinx_build_factory
        )
        assert site_path is not None

        def check_drawer_is_not_squeezed():
            page.set_viewport_size({"width": 1200, "height": 900})
            page.goto(
                urljoin(
                    url_base, f"playwright_tests/{self.site_name}/section1/index.html"
                )
            )
            page.wait_for_load_state("load")

            button = page.locator("#pst-collapse-sidebar-button")
            button.click()
            expect(button).to_have_attribute("aria-expanded", "false")

            page.set_viewport_size({"width": 800, "height": 900})
            page.get_by_role("button", name="Site navigation").click()

            dialog = page.locator("#pst-primary-sidebar-modal")
            expect(dialog).to_be_visible()
            expect(dialog).to_have_class(re.compile(r"\bpst-squeeze\b"))

            box = dialog.bounding_box()
            assert box is not None
            # 75% of the viewport, capped at 350px: the drawer width, not 4rem
            assert box["width"] == pytest.approx(350, abs=1)

            # The navigation is readable, not hidden as it is in the squeezed column
            nav_link = dialog.locator(".bd-links a").first
            expect(nav_link).to_be_visible()
            assert (
                nav_link.evaluate("el => getComputedStyle(el).visibility") == "visible"
            )

        _check_test_site(self.site_name, site_path, check_drawer_is_not_squeezed)

    def test_collapse_sidebar_button_not_in_mobile(
        self, sphinx_build_factory: Callable, page: Page, url_base: str
    ) -> None:
        """Collapse button should not appear in mobile sidebar."""
        # Size viewport to mobile phone
        page.set_viewport_size({"width": 400, "height": 900})

        site_path = _build_test_site(
            self.site_name, sphinx_build_factory=sphinx_build_factory
        )
        assert site_path is not None

        def check_not_in_mobile():
            page.goto(
                urljoin(
                    url_base, f"playwright_tests/{self.site_name}/section1/index.html"
                )
            )

            dialog = page.locator("#pst-primary-sidebar-modal")
            hamburger = page.get_by_role("button", name="Site navigation")
            collapse_button = page.locator("#pst-collapse-sidebar-button")

            expect(dialog).not_to_be_visible()
            expect(collapse_button).not_to_be_visible()

            # open the mobile menu
            hamburger.click()

            expect(dialog).to_be_visible()
            expect(collapse_button).not_to_be_visible()

        _check_test_site(self.site_name, site_path, check_not_in_mobile)

    def test_no_collapse_sidebar_button(
        self, sphinx_build_factory: Callable, page: Page, url_base: str
    ) -> None:
        """No sidebar -> no collapse button."""
        site_path = _build_test_site(
            self.site_name, sphinx_build_factory=sphinx_build_factory
        )
        assert site_path is not None

        def check_console_msg(msg: ConsoleMessage):
            if msg.text == "[PST] Error setting up collapse sidebar button":
                pytest.fail("Error setting up collapse sidebar button")

        page.on("console", check_console_msg)

        def check_no_collapse_sidebar_button():
            response = page.goto(
                urljoin(
                    url_base,
                    f"playwright_tests/{self.site_name}/section2/no-sidebar.html",
                )
            )

            # Need to check that the response is 200 and need to wait for the
            # JavaScript to finish executing. Otherwise, if the page is a 404 or
            # if the JavaScript hasn't finished loading, then the test will
            # check for the button, not find it, and pass.
            assert response is not None and response.status == 200
            page.wait_for_load_state("load")

            button = page.locator("#pst-collapse-sidebar-button")
            expect(button).not_to_be_attached()

        _check_test_site(self.site_name, site_path, check_no_collapse_sidebar_button)


@pytest.mark.parametrize(
    ("toggle_name", "dialog_id"),
    [
        ("Site navigation", "pst-primary-sidebar-modal"),
        ("On this page", "pst-secondary-sidebar-modal"),
    ],
)
def test_drawer_opens_with_focus_on_the_drawer_itself(
    sphinx_build_factory: Callable,
    page: Page,
    url_base: str,
    toggle_name: str,
    dialog_id: str,
) -> None:
    """Opening a drawer must not land focus on one of its controls.

    WebKit draws a focus ring on the control that showModal() focuses, even
    after a click. Chromium does not, so this checks where focus lands rather
    than whether a ring is drawn.
    """
    site_name = "sidebars"
    site_path = _build_test_site(site_name, sphinx_build_factory=sphinx_build_factory)
    assert site_path is not None

    def check_focus_on_dialog():
        page.set_viewport_size({"width": 800, "height": 900})
        page.goto(
            urljoin(url_base, f"playwright_tests/{site_name}/section1/index.html")
        )
        page.wait_for_load_state("load")

        dialog = page.locator(f"#{dialog_id}")
        toggle = page.get_by_role("button", name=toggle_name)

        toggle.click()
        expect(dialog).to_be_visible()
        expect(dialog).to_be_focused()
        assert dialog.evaluate("el => getComputedStyle(el).outlineStyle") == "none"

        # A keyboard user still gets into the drawer with one Tab
        page.keyboard.press("Tab")
        assert dialog.evaluate(
            "el => el.contains(document.activeElement) && el !== document.activeElement"
        )

        page.keyboard.press("Escape")
        expect(dialog).not_to_be_visible()
        expect(toggle).to_be_focused()

    _check_test_site(site_name, site_path, check_focus_on_dialog)


# ----------------- Test functions: mobile sidebar drawers -----------------------------
# Below both breakpoints both sidebars are drawers; between them, only the secondary.
NARROW_VIEWPORT = {"width": 800, "height": 900}
MEDIUM_VIEWPORT = {"width": 1100, "height": 900}
WIDE_VIEWPORT = {"width": 1300, "height": 900}


class TestSidebarDrawers:
    """Group the tests for the narrow-screen sidebar drawers."""

    site_name = "sidebars"
    page_path = "section1/index.html"

    def _open(self, page: Page, url_base: str, viewport: dict) -> None:
        """Load the test page at `viewport`, with both sidebars present."""
        page.set_viewport_size(viewport)
        page.goto(
            urljoin(url_base, f"playwright_tests/{self.site_name}/{self.page_path}")
        )
        page.wait_for_load_state("load")

    @pytest.mark.parametrize(
        ("sidebar_id", "toggle_name", "parked"),
        [
            ("pst-primary-sidebar", "Site navigation", "-100%"),
            ("pst-secondary-sidebar", "On this page", "100%"),
        ],
    )
    def test_drawer_slides_and_holds_the_page(
        self,
        sphinx_build_factory: Callable,
        page: Page,
        url_base: str,
        sidebar_id: str,
        toggle_name: str,
        parked: str,
    ) -> None:
        """The dialog the reader sees is what slides; the page behind holds still."""
        site_path = _build_test_site(
            self.site_name, sphinx_build_factory=sphinx_build_factory
        )
        assert site_path is not None

        def check_dialog_slides():
            self._open(page, url_base, NARROW_VIEWPORT)

            sidebar = page.locator(f"#{sidebar_id}")
            dialog = page.locator(f"#{sidebar_id}-modal")

            # Parked off its own edge, and it is the dialog that moves
            assert dialog.evaluate("el => getComputedStyle(el).translate") == parked
            assert "translate" in dialog.evaluate(
                "el => getComputedStyle(el).transitionProperty"
            )
            assert "margin" not in sidebar.evaluate(
                "el => getComputedStyle(el).transitionProperty"
            )

            def wait_for_translate(value: str) -> None:
                page.wait_for_function(
                    "([id, value]) => getComputedStyle(document.getElementById(id))"
                    ".translate === value",
                    arg=[f"{sidebar_id}-modal", value],
                )

            page.get_by_role("button", name=toggle_name).click()
            expect(dialog).to_be_visible()
            wait_for_translate("0px")

            # The page behind does not scroll while the drawer is open
            assert (
                page.evaluate(
                    "() => getComputedStyle(document.documentElement).overflow"
                )
                == "hidden"
            )

            page.keyboard.press("Escape")

            # The content stays in the drawer until it has finished leaving
            expect(dialog).not_to_be_visible()
            expect(sidebar.locator("> *").first).to_be_attached()
            assert dialog.locator("> *").count() == 0
            wait_for_translate(parked)
            assert (
                page.evaluate(
                    "() => getComputedStyle(document.documentElement).overflow"
                )
                != "hidden"
            )

        _check_test_site(self.site_name, site_path, check_dialog_slides)

    @pytest.mark.parametrize(
        ("sidebar_id", "toggle_name", "parked", "crossed_viewport"),
        [
            ("pst-primary-sidebar", "Site navigation", "-100%", MEDIUM_VIEWPORT),
            ("pst-secondary-sidebar", "On this page", "100%", WIDE_VIEWPORT),
        ],
    )
    def test_drawer_closes_when_its_breakpoint_is_crossed(
        self,
        sphinx_build_factory: Callable,
        page: Page,
        url_base: str,
        sidebar_id: str,
        toggle_name: str,
        parked: str,
        crossed_viewport: dict,
    ) -> None:
        """Widening past a sidebar's breakpoint must close its open drawer."""
        site_path = _build_test_site(
            self.site_name, sphinx_build_factory=sphinx_build_factory
        )
        assert site_path is not None

        def check_drawer_closed_after_flip():
            self._open(page, url_base, NARROW_VIEWPORT)

            sidebar = page.locator(f"#{sidebar_id}")
            dialog = page.locator(f"#{sidebar_id}-modal")

            page.get_by_role("button", name=toggle_name).click()
            expect(dialog).to_be_visible()
            assert sidebar.locator("> *").count() == 0

            page.set_viewport_size(crossed_viewport)

            # This close is not animated: the drawer must already be parked
            page.wait_for_function(
                f"""() => !document.getElementById("{sidebar_id}-modal").open"""
            )

            # Filtered to what a reader can see: Chromium reports a display
            # transition as the dialog leaves the top layer, drawing nothing
            visible_animations = dialog.evaluate(
                """el => el.getAnimations({ subtree: true })
                    .map((a) => a.transitionProperty)
                    .filter((name) => ["translate", "opacity"].includes(name))"""
            )
            assert visible_animations == []

            assert dialog.evaluate("el => getComputedStyle(el).translate") == parked

            # The drawer has left the top layer, so no backdrop remains
            assert dialog.evaluate("el => el.matches(':modal')") is False

            # Wait on the sidebar filling up: the nodes move back on `close`
            expect(sidebar.locator("> *").first).to_be_attached()
            expect(sidebar).to_be_visible()

            # The page is no longer inert behind a modal
            header_link = page.locator(".bd-header a[href]").first
            header_link.focus()
            expect(header_link).to_be_focused()

        _check_test_site(self.site_name, site_path, check_drawer_closed_after_flip)

    def test_drawer_toggles_report_their_state(
        self, sphinx_build_factory: Callable, page: Page, url_base: str
    ) -> None:
        """Each toggle must name the drawer it controls and say whether it is open."""
        site_path = _build_test_site(
            self.site_name, sphinx_build_factory=sphinx_build_factory
        )
        assert site_path is not None

        def check_toggle_state():
            self._open(page, url_base, NARROW_VIEWPORT)

            for toggle_name, sidebar_id in [
                ("Site navigation", "pst-primary-sidebar"),
                ("On this page", "pst-secondary-sidebar"),
            ]:
                toggle = page.get_by_role("button", name=toggle_name)
                expect(toggle).to_have_attribute("aria-controls", f"{sidebar_id}-modal")
                expect(toggle).to_have_attribute("aria-expanded", "false")

                toggle.click()
                expect(toggle).to_have_attribute("aria-expanded", "true")

                page.keyboard.press("Escape")
                expect(toggle).to_have_attribute("aria-expanded", "false")

            # By class: above the breakpoint the button is hidden and has no role
            primary_toggle = page.locator("button.primary-toggle")
            primary_toggle.click()
            expect(primary_toggle).to_have_attribute("aria-expanded", "true")
            page.set_viewport_size(MEDIUM_VIEWPORT)
            expect(primary_toggle).to_have_attribute("aria-expanded", "false")

        _check_test_site(self.site_name, site_path, check_toggle_state)
