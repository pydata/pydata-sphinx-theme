"""Test conf file, for themes that inherit from the PyData theme."""

project = "PyData Tests"
copyright = "2020, Pydata community"
author = "Pydata community"

html_theme_path = ["."]
html_context = {
    "github_user": "example",
    "github_repo": "docs",
    "github_version": "main",
}
