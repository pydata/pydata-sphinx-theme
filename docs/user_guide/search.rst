
Search bar / search button
==========================

On narrow viewports, users can access search by clicking the magnifying glass
icon (:fas:`magnifying-glass`) in the :ref:`layout-header`. On wide viewports, the
magnifying glass icon, search input field, and keyboard shortcut for focusing
the search input field are all shown. The keyboard shortcut is:

* :kbd:`Ctrl` + :kbd:`K` (Linux, Windows)
* :kbd:`⌘` + :kbd:`K` (macOS)

You can also configure some aspects of the search button and search field, described below.

Configure the search field position
-----------------------------------

By default, ``html_theme_options["navbar_persistent"]`` contains
``search-button-field``, which displays the search button. You can move or
remove it. To display an inline search field, add ``search-field.html`` to a
layout setting such as ``html_sidebars`` or ``html_theme_options["footer_start"]``.

For example, if you'd like the search field to be in your sidebar, add it to
the sidebar templates like so:

.. code:: python

    html_sidebars = {
        "**": ["search-field.html", "sidebar-nav-bs.html", "sidebar-ethical-ads.html"]
    }

To replace the search button with an inline field in the top navbar,
configure both lists in ``conf.py``.

.. code:: python

   html_theme_options = {
       "navbar_persistent": [],
       "navbar_end": ["search-field", "theme-switcher", "navbar-icon-links"],
   }

Each list replaces its default. Clearing ``navbar_persistent`` removes the
search button. Include ``theme-switcher`` and ``navbar-icon-links`` in
``navbar_end`` to keep the theme switcher and any configured icon links.

.. warning::

    On narrow screens, ``navbar_end`` moves into the primary sidebar drawer.
    Open the drawer and select the field directly. The keyboard shortcut
    can target the hidden header copy even when the drawer is open.

    Use either the search button or an inline search field. If both are
    present, the shortcut targets the inline field even when it is hidden.


Configure the search bar text
-----------------------------

To modify the text that is in the search bar before people click on it, add the
following configuration to your ``conf.py`` file:

.. code:: python

   html_theme_options = {
       "search_bar_text": "Your text here..."
   }

Configure the inline search results (search-as-you-type) feature
----------------------------------------------------------------

Set the ``search_as_you_type`` HTML theme option to ``True``.

.. code:: python

   html_theme_options = {
       "search_as_you_type": True
   }

Disable the built-in search
---------------------------

If your site uses a third-party search backend (e.g. the `Read the Docs
server-side search addon <https://docs.readthedocs.com/platform/stable/addons.html>`_),
you may want to disable the built-in pydata search entirely. Set the
``disable_search`` HTML theme option to ``True``:

.. code:: python

   html_theme_options = {
       "disable_search": True
   }

This does two things automatically:

* The ``#pst-search-dialog`` overlay is omitted from the page, so the
  built-in search dialog never appears and keyboard shortcuts (:kbd:`Ctrl` +
  :kbd:`K` / :kbd:`⌘` + :kbd:`K`) do not open it.
* ``navbar_persistent`` is set to an empty list, so the default search button
  is no longer rendered in the navbar.

.. note::

   ``disable_search`` only controls ``search-button-field`` (the full navbar
   button showing the search label and keyboard shortcut) via
   ``navbar_persistent``. It does not remove ``search-button`` (the icon-only
   variant) or ``search-field.html`` if you have placed either of those
   explicitly elsewhere in your layout. Remove them manually if needed.

   If you set ``navbar_persistent`` explicitly in your ``html_theme_options``,
   that value takes precedence and ``disable_search`` will not modify it.
