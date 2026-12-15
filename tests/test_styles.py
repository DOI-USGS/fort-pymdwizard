"""Unittests for gui.styles (the application theme)"""

import logging
import re

import pytest
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPalette
from PyQt5.QtWidgets import QLabel, QLineEdit, QWidget, QVBoxLayout

from pymdwizard.core import utils
from pymdwizard.gui import styles
from pymdwizard.gui.styles import tokens
from pymdwizard.gui.wiz_widget import platform_font_pt


# ---------------------------------------------------------------------------
# Tokens and contrast
# ---------------------------------------------------------------------------

def test_every_token_is_a_hex_color():
    for name, value in tokens.TOKENS.items():
        assert re.fullmatch(r"#[0-9A-Fa-f]{6}", value), name


def test_contrast_pairs_meet_their_targets():
    """4.5:1 for text and 3:1 for control edges (WCAG 2.1 AA)."""
    failures = []
    for foreground, background, needed in tokens.CONTRAST_PAIRS:
        ratio = tokens.contrast_ratio(tokens.TOKENS[foreground],
                                      tokens.TOKENS[background])
        if ratio < needed:
            failures.append(
                "%s on %s is %.2f:1, needs %.1f:1"
                % (foreground, background, ratio, needed)
            )
    assert failures == []


def test_contrast_ratio_known_values():
    assert tokens.contrast_ratio("#000000", "#FFFFFF") == pytest.approx(21)
    assert tokens.contrast_ratio("#FFFFFF", "#FFFFFF") == pytest.approx(1)


# ---------------------------------------------------------------------------
# Stylesheet
# ---------------------------------------------------------------------------

def test_stylesheet_has_every_placeholder_filled():
    sheet = styles.build_stylesheet()
    assert sheet.strip()
    assert "$" not in sheet
    assert tokens.TOKENS["input_border"] in sheet


def test_missing_stylesheet_is_logged_and_empty(tmp_path, caplog):
    with caplog.at_level(logging.WARNING, logger=styles.__name__):
        sheet = styles.build_stylesheet(str(tmp_path / "missing.qss"))
    assert sheet == ""
    assert "Could not read the stylesheet" in caplog.text


def test_unreadable_stylesheet_is_logged_and_empty(tmp_path, caplog):
    bad = tmp_path / "bad.qss"
    bad.write_bytes(b"\xff\xfe\xfa not utf-8 \x80\x81")
    with caplog.at_level(logging.WARNING, logger=styles.__name__):
        sheet = styles.build_stylesheet(str(bad))
    assert sheet == ""
    assert "Could not read the stylesheet" in caplog.text


# ---------------------------------------------------------------------------
# apply_theme and apply_font
# ---------------------------------------------------------------------------

def test_apply_theme_sets_palette_and_stylesheet(themed_app):
    # The style is not checked here: once an application stylesheet is set,
    # QApplication.style() is Qt's stylesheet wrapper, which has no name.
    # test_apply_theme_without_stylesheet_still_sets_fusion checks the style.
    palette = themed_app.palette()
    assert palette.color(QPalette.Window).name().upper() == tokens.TOKENS["bg"]
    assert palette.color(QPalette.Base).name().upper() == tokens.TOKENS["surface"]
    assert (palette.color(QPalette.Disabled, QPalette.Text).name().upper()
            == tokens.TOKENS["disabled"])
    assert tokens.TOKENS["focus"] in themed_app.styleSheet()


def test_apply_theme_without_stylesheet_still_sets_fusion(
        app_look_restored, isolated_settings, monkeypatch, tmp_path, caplog):
    """A missing stylesheet must not stop the theme or the application."""
    monkeypatch.setattr(styles, "STYLESHEET_FNAME", str(tmp_path / "gone.qss"))

    with caplog.at_level(logging.WARNING, logger=styles.__name__):
        styles.apply_theme(app_look_restored)

    assert app_look_restored.style().objectName().lower() == "fusion"
    assert app_look_restored.styleSheet() == ""
    assert "Could not read the stylesheet" in caplog.text


def test_apply_font_uses_the_settings(app_look_restored, isolated_settings):
    settings = utils.get_settings()
    settings.setValue("fontfamily", "Courier New")
    settings.setValue("fontsize", 11)

    styles.apply_font(app_look_restored)

    assert app_look_restored.font().family() == "Courier New"
    assert app_look_restored.font().pointSize() == platform_font_pt(11)


def test_apply_font_defaults_when_nothing_is_saved(app_look_restored,
                                                   isolated_settings):
    styles.apply_font(app_look_restored)

    assert app_look_restored.font().family() == styles.DEFAULT_FONT_FAMILY
    assert (app_look_restored.font().pointSize()
            == platform_font_pt(styles.DEFAULT_FONT_SIZE))


def test_apply_font_ignores_an_unusable_size(app_look_restored,
                                             isolated_settings):
    utils.get_settings().setValue("fontsize", "not a number")

    styles.apply_font(app_look_restored)

    assert (app_look_restored.font().pointSize()
            == platform_font_pt(styles.DEFAULT_FONT_SIZE))


def test_font_reaches_new_widgets(themed_app, qtbot):
    utils.get_settings().setValue("fontfamily", "Courier New")
    utils.get_settings().setValue("fontsize", 12)
    styles.apply_font(themed_app)

    label = QLabel("text")
    qtbot.addWidget(label)

    assert label.font().family() == "Courier New"
    assert label.font().pointSize() == platform_font_pt(12)


# ---------------------------------------------------------------------------
# Text fields
# ---------------------------------------------------------------------------

def test_text_field_keeps_its_height_when_focused(themed_app, qtbot):
    """The focus border is 1 px wider and the padding 1 px smaller, so the
    field must not change size when it gets the focus."""
    window = QWidget()
    layout = QVBoxLayout(window)
    first = QLineEdit("first")
    second = QLineEdit("second")
    layout.addWidget(first)
    layout.addWidget(second)
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    window.activateWindow()

    second.setFocus(Qt.OtherFocusReason)
    qtbot.waitUntil(second.hasFocus, timeout=3000)
    resting = first.sizeHint().height()

    first.setFocus(Qt.OtherFocusReason)
    qtbot.waitUntil(first.hasFocus, timeout=3000)
    focused = first.sizeHint().height()

    assert focused == resting
