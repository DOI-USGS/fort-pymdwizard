"""Unittests for gui.theme (the theme keyword widget)

Only the unknown-keyword highlight is tested here. flag_unknown_term and
clear_unknown_term use nothing of the widget but the keyword row they are
given, so they are called without building a Theme (which needs the web
services for the thesaurus lists).
"""

from types import SimpleNamespace

import pytest
from PyQt5.QtWidgets import QPlainTextEdit

from pymdwizard.gui import theme
from pymdwizard.gui.styles.validation import get_validation, set_validation


@pytest.fixture
def keyword_row(qtbot):
    line = QPlainTextEdit()
    qtbot.addWidget(line)
    line.setToolTip("original tooltip")
    return SimpleNamespace(added_line=line)


def test_unknown_term_is_marked_with_the_error_state(keyword_row):
    theme.Theme.flag_unknown_term(None, keyword_row, "notaterm")

    line = keyword_row.added_line
    assert get_validation(line) == "error"
    assert "notaterm" in line.toolTip()
    # The look is the application stylesheet's; nothing is set on the field.
    assert line.styleSheet() == ""


def test_clearing_an_unknown_term_restores_the_field(keyword_row):
    theme.Theme.flag_unknown_term(None, keyword_row, "notaterm")

    theme.Theme.clear_unknown_term(None, keyword_row)

    line = keyword_row.added_line
    assert get_validation(line) is None
    assert line.toolTip() == "original tooltip"


def test_clearing_keeps_a_validation_error_set_before_the_flag(keyword_row):
    """An FGDC validation error on the same field must survive: flag the
    term, clear it, and the earlier error is still there."""
    line = keyword_row.added_line
    set_validation(line, "error")

    theme.Theme.flag_unknown_term(None, keyword_row, "notaterm")
    theme.Theme.clear_unknown_term(None, keyword_row)

    assert get_validation(line) == "error"


def test_clearing_a_field_that_was_not_flagged_changes_nothing(keyword_row):
    line = keyword_row.added_line
    set_validation(line, "error")

    theme.Theme.clear_unknown_term(None, keyword_row)

    assert get_validation(line) == "error"
    assert line.toolTip() == "original tooltip"
