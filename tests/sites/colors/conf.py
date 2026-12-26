"""Test conf file."""

from docutils import nodes


def _wrapped_code_link_role(
    name, rawtext, text, lineno, inliner, options=None, content=None
):
    """Emulate nested ``<a><span><code>...</code></span></a>`` markup."""
    ref = nodes.reference("", "", refuri="https://pydata.org", internal=False)
    span = nodes.inline("", "", classes=["std", "std-doc"])
    code = nodes.literal(text, text, classes=["docutils", "literal", "notranslate"])
    span += code
    ref += span
    return [ref], []


def setup(app):
    """Register custom test roles."""
    app.add_role("wrapped-code-link", _wrapped_code_link_role)


# -- Project information -----------------------------------------------------

project = "PyData Tests"
copyright = "2020, Pydata community"
author = "Pydata community"

root_doc = "index"

# -- General configuration ---------------------------------------------------

# Add any Sphinx extension module names here, as strings. They can be
# extensions coming with Sphinx (named 'sphinx.ext.*') or your custom
# ones.
extensions = []
html_theme = "pydata_sphinx_theme"
html_copy_source = True
html_sourcelink_suffix = ""

# see https://github.com/sphinx-doc/sphinx/issues/13462
linkcheck_allowed_redirects = {}
