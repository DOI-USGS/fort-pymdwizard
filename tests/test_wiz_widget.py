"""Unittests for gui.wiz_widget"""

from PyQt5.QtWidgets import QWidget

from pymdwizard.gui import wiz_widget
from pymdwizard.gui.wiz_widget import WizardWidget


# ---------------------------------------------------------------------------
# Styling: the look comes from the application stylesheet
# ---------------------------------------------------------------------------

def test_wizard_widget_does_not_swap_stylesheets_on_hover():
    """The style used to be swapped on mouse enter and leave. The hover look
    is the :hover rule of the application stylesheet now."""
    assert "enterEvent" not in WizardWidget.__dict__
    assert "leaveEvent" not in WizardWidget.__dict__


def test_per_widget_style_strings_are_gone():
    for name in ("NORMAL_STYLE", "FOCUS_STYLE", "ERROR_STYLE",
                 "ERROR_FOCUS_STYLE", "BUTTON_PADDING"):
        assert not hasattr(wiz_widget, name), name


def test_set_stylesheet_clears_the_widgets_own_stylesheet(qtbot):
    """A widget's own stylesheet beats the application one, so a sheet set by
    a generated UI file must not stay on a WizardWidget."""
    widget = WizardWidget.__new__(WizardWidget)
    QWidget.__init__(widget)
    qtbot.addWidget(widget)
    widget.setStyleSheet("QLabel { color: red; }")

    widget.set_stylesheet()

    assert widget.styleSheet() == ""


def test_set_stylesheet_recursive_clears_child_wizard_widgets(qtbot):
    parent = WizardWidget.__new__(WizardWidget)
    QWidget.__init__(parent)
    child = WizardWidget.__new__(WizardWidget)
    QWidget.__init__(child, parent)
    qtbot.addWidget(parent)
    parent.setStyleSheet("QLabel { color: red; }")
    child.setStyleSheet("QLabel { color: blue; }")

    parent.set_stylesheet(recursive=True)

    assert parent.styleSheet() == ""
    assert child.styleSheet() == ""


# ---------------------------------------------------------------------------
# platform_font_pt
# ---------------------------------------------------------------------------

def test_platform_font_pt_is_unchanged_off_macos(monkeypatch):
    monkeypatch.setattr(wiz_widget.sys, "platform", "win32")
    assert wiz_widget.platform_font_pt(9) == 9
    assert wiz_widget.platform_font_pt("13") == 13


def test_platform_font_pt_scales_on_macos(monkeypatch):
    monkeypatch.setattr(wiz_widget.sys, "platform", "darwin")
    assert wiz_widget.platform_font_pt(9) == 12
    assert wiz_widget.platform_font_pt(13) == 17
