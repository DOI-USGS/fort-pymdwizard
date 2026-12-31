"""Unittests for gui.info_icon"""

from PyQt5.QtWidgets import QHBoxLayout, QLabel, QSpacerItem, QVBoxLayout, QWidget

from pymdwizard.gui import info_icon
from pymdwizard.gui.info_icon import InfoIcon, attach_info, fit_to_text


def _row(qtbot, help_text="Explains the field."):
    """A container like the ones of the citation form: a label row (a label,
    a "*", a spacer), a help line and a field."""
    box = QWidget()
    qtbot.addWidget(box)
    column = QVBoxLayout(box)
    head = QHBoxLayout()
    head.addWidget(QLabel("Title", box))
    head.addWidget(QLabel("*", box))
    head.addItem(QSpacerItem(10, 10))
    column.addLayout(head)
    note = QLabel(help_text, box)
    column.addWidget(note)
    return box, head, note


def test_the_icon_shows_the_help_as_a_tooltip(qtbot):
    icon = InfoIcon("Who made it? <b>Not</b> bold & plain")
    qtbot.addWidget(icon)
    assert icon.objectName() == "info_icon"
    assert icon.help_text == "Who made it? <b>Not</b> bold & plain"
    # The text is escaped, so a "<" in the help is shown as it is.
    assert "&lt;b&gt;Not&lt;/b&gt;" in icon.toolTip()
    assert "&amp;" in icon.toolTip()


def test_the_icon_has_a_pixmap_and_no_tab_stop(qtbot):
    icon = InfoIcon("help")
    qtbot.addWidget(icon)
    assert not icon.pixmap().isNull()
    assert icon.focusPolicy() == 0      # Qt.NoFocus


def test_set_help_changes_the_tooltip(qtbot):
    icon = InfoIcon("old")
    qtbot.addWidget(icon)
    icon.set_help("new")
    assert icon.help_text == "new"
    assert "new" in icon.toolTip() and "old" not in icon.toolTip()


def test_attach_info_puts_the_icon_before_the_spacer(qtbot):
    box, head, note = _row(qtbot)
    icon = attach_info(head, note)
    assert head.count() == 4
    assert head.itemAt(2).widget() is icon
    assert head.itemAt(3).spacerItem() is not None


def test_attach_info_takes_the_help_line_out_but_keeps_the_label(qtbot):
    box, head, note = _row(qtbot, "A good title includes 'What'.")
    layout = box.layout()
    icon = attach_info(head, note)
    assert icon.help_text == "A good title includes 'What'."
    assert layout.indexOf(note) == -1
    assert note.isHidden()
    # The label is still a live widget, so code that names it keeps working.
    note.setText("changed")
    assert note.text() == "changed"


def test_fit_to_text_limits_a_wrapped_label_to_its_text(qtbot):
    label = QLabel("Is this dataset part of a series?")
    qtbot.addWidget(label)
    label.setWordWrap(True)
    fit_to_text(label)
    width = label.fontMetrics().horizontalAdvance(label.text())
    assert label.maximumWidth() == width + info_icon.TEXT_SLACK
    label.setText("A much longer question than the one before it")
    fit_to_text(label)
    assert label.maximumWidth() > width + info_icon.TEXT_SLACK


def test_the_limit_follows_the_font_of_the_label(qtbot):
    """The style sheet sets the final font when the label is shown."""
    label = QLabel("Is this dataset part of a series?")
    qtbot.addWidget(label)
    label.setWordWrap(True)
    fit_to_text(label)
    small = label.maximumWidth()
    font = label.font()
    font.setPointSize(font.pointSize() + 6)
    label.setFont(font)
    qtbot.waitUntil(lambda: label.maximumWidth() > small, timeout=2000)
