"""Helpers for right-to-left (RTL) pages, used when ``is_rtl`` is enabled."""

from docutils import nodes
from sphinx.transforms.post_transforms import SphinxPostTransform


def _is_kbd(node: nodes.Node) -> bool:
    return isinstance(node, nodes.literal) and "kbd" in node.get("classes", [])


class KbdGroupTransform(SphinxPostTransform):
    """Keep multi-key ``:kbd:`` shortcuts in left-to-right order on RTL pages.

    Sphinx renders ``:kbd:`Ctrl+C``` as separate ``<kbd>`` elements with the
    separators as plain text between them. In a right-to-left paragraph the
    browser then shows the keys in reverse order ("C+Ctrl"). This wraps each
    run of keys and separators in one ``<span class="kbd-group">`` so that it
    can be kept left-to-right in CSS.
    """

    default_priority = 400
    formats = ("html",)

    def run(self, **kwargs) -> None:
        """Run the Transform object."""
        for parent in list(self.document.findall(nodes.TextElement)):
            children = list(parent.children)
            index = 0
            while index < len(children):
                if not _is_kbd(children[index]):
                    index += 1
                    continue
                end = index
                # extend over "separator, key" pairs
                while (
                    end + 2 < len(children)
                    and isinstance(children[end + 1], nodes.Text)
                    and children[end + 1].astext().strip() in {"+", "-", "^", ""}
                    and _is_kbd(children[end + 2])
                ):
                    end += 2
                if end > index:
                    position = parent.index(children[index])
                    group = nodes.inline(classes=["kbd-group"])
                    for child in children[index : end + 1]:
                        parent.remove(child)
                        group += child
                    parent.insert(position, group)
                index = end + 1
