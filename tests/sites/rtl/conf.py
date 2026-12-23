"""Test conf file for right-to-left pages."""

# -- Project information -----------------------------------------------------

project = "PyData Tests"
copyright = "2020, Pydata community"
author = "Pydata community"

root_doc = "index"
language = "ar"

# -- General configuration ---------------------------------------------------

extensions = []
html_theme = "pydata_sphinx_theme"
html_theme_options = {"is_rtl": True}

# see https://github.com/sphinx-doc/sphinx/issues/13462
linkcheck_allowed_redirects = {}
