"""Handle Pygments css.

inspired by the Furo theme
https://github.com/pradyunsg/furo/blob/main/src/furo/__init__.py
"""

from functools import partial
from pathlib import Path

from pygments.formatters import HtmlFormatter
from pygments.styles import get_all_styles
from sphinx.application import Sphinx

from .utils import get_theme_option, maybe_warn


def _get_styles(formatter: HtmlFormatter, prefix: str) -> None:
    """Get styles out of a formatter, where everything has the correct prefix."""
    for line in formatter.get_linenos_style_defs():
        yield f"{prefix} {line}"
    yield from formatter.get_background_style_defs(prefix)
    yield from formatter.get_token_style_defs(prefix)


def get_pygments_stylesheet(light_style: str, dark_style: str) -> str:
    """Generate the theme-specific pygments.css.

    There is no way to tell Sphinx how the theme handles modes.
    """
    light_formatter = HtmlFormatter(style=light_style)
    dark_formatter = HtmlFormatter(style=dark_style)

    lines = []

    light_prefix = 'html[data-theme="light"] .highlight'
    lines.extend(_get_styles(light_formatter, prefix=light_prefix))

    dark_prefix = 'html[data-theme="dark"] .highlight'
    lines.extend(_get_styles(dark_formatter, prefix=dark_prefix))

    return "\n".join(lines)


def overwrite_pygments_css(app: Sphinx, exception=None):
    """Overwrite pygments.css to allow dynamic light/dark switching.

    Sphinx natively supports config variables `pygments_style` and
    `pygments_dark_style`. However, quoting from
    www.sphinx-doc.org/en/master/development/theming.html#creating-themes

        The pygments_dark_style setting [...is used] when the CSS media query
        (prefers-color-scheme: dark) evaluates to true.

    This does not allow for dynamic switching by the user, so at build time we
    overwrite the pygment.css file so that it embeds 2 versions:

    - the light theme prefixed with "[data-theme="light"]"
    - the dark theme prefixed with "[data-theme="dark"]"

    If a site asks for a style that isn't available, the theme's default is used.
    """
    # Non-HTML builders (e.g. latex, linkcheck) don't use the theme
    if exception is not None or app.builder.format != "html":
        return

    assert app.builder
    warning = partial(maybe_warn, app)
    pygments_styles = list(get_all_styles())

    for light_or_dark in ("light", "dark"):
        option = f"pygments_{light_or_dark}_style"
        style_name = get_theme_option(app, option)

        # make sure we can load the style
        if style_name not in pygments_styles:
            fallback = app.builder.theme.get_options()[option]
            warning(
                f"Highlighting style {style_name} not found by pygments, "
                f"falling back to {fallback}."
            )
            style_name = fallback

        # assign to the appropriate variable
        if light_or_dark == "light":
            light_theme = style_name
        else:
            dark_theme = style_name

    # re-write pygments.css
    pygments_css = Path(app.builder.outdir) / "_static" / "pygments.css"
    # Ensure the _static folder exists for all builders
    pygments_css.parent.mkdir(exist_ok=True)
    pygments_css.write_text(get_pygments_stylesheet(light_theme, dark_theme))
