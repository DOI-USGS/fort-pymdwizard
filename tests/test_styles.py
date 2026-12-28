"""Unittests for gui.styles (the application theme)

Tests that change the application's style, palette, font or stylesheet run in
a fresh Python process (see _run_in_fresh_app). QApplication.setStyle and
QApplication.setStyleSheet re-polish every widget that exists, and by the time
these tests run in a full session the earlier tests have left thousands of
widgets alive (2,600 were counted, including eight main windows). Re-polishing
them takes many minutes and ended in a native crash on the GitLab runner. The
application applies the theme once at startup, before any widget exists, which
is what the fresh process does too.
"""

import json
import logging
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from pymdwizard.core import utils
from pymdwizard.gui import styles
from pymdwizard.gui.styles import tokens
from pymdwizard.gui.wiz_widget import platform_font_pt

REPO_ROOT = Path(__file__).resolve().parent.parent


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
# Building the stylesheet (no application needed)
# ---------------------------------------------------------------------------

def test_stylesheet_has_every_placeholder_filled(isolated_settings):
    sheet = styles.build_stylesheet()
    assert sheet.strip()
    assert "$" not in sheet
    assert tokens.TOKENS["input_border"] in sheet


def test_stylesheet_carries_the_font_settings(isolated_settings):
    settings = utils.get_settings()
    settings.setValue("fontfamily", "Courier New")
    settings.setValue("fontsize", 11)

    sheet = styles.build_stylesheet()

    assert 'font: %dpt "Courier New"' % platform_font_pt(11) in sheet
    # Group box titles are 3 points bigger and bold.
    assert 'font: bold %dpt "Courier New"' % platform_font_pt(14) in sheet
    assert "$font" not in sheet


def test_font_family_cannot_break_out_of_its_quotes(isolated_settings):
    utils.get_settings().setValue("fontfamily", 'A"B\\C')

    sheet = styles.build_stylesheet()

    assert '"ABC"' in sheet
    assert 'A"B' not in sheet


def test_get_font_settings_defaults_and_bad_size(isolated_settings):
    assert styles.get_font_settings() == (styles.DEFAULT_FONT_FAMILY,
                                          styles.DEFAULT_FONT_SIZE)

    utils.get_settings().setValue("fontsize", "not a number")
    assert styles.get_font_settings()[1] == styles.DEFAULT_FONT_SIZE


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
# Running in a fresh process
# ---------------------------------------------------------------------------

_CHILD_PREAMBLE = '''
import json, os, sys
sys.path.insert(0, os.getcwd())
from PyQt5 import QtWebEngineWidgets  # noqa: F401  (before QApplication)
from PyQt5.QtCore import QSettings
QSettings.setDefaultFormat(QSettings.IniFormat)
for _scope in (QSettings.UserScope, QSettings.SystemScope):
    QSettings.setPath(QSettings.IniFormat, _scope,
                      os.environ["MDWIZ_TEST_SETTINGS_DIR"])
from PyQt5.QtWidgets import QApplication
app = QApplication([])
from pymdwizard.core import utils
from pymdwizard.gui import styles
result = {}
'''

_CHILD_EPILOGUE = '''
print("RESULT " + json.dumps(result))
sys.stdout.flush()
os._exit(0)
'''


def _run_in_fresh_app(body, settings_dir, timeout=240):
    """
    Runs `body` (Python code) in a new process with a new QApplication, empty
    temporary settings, and the offscreen platform. The code fills the dict
    `result`, which is returned. Fails the test with the process output if the
    process does not report a result.
    """

    code = _CHILD_PREAMBLE + textwrap.dedent(body) + _CHILD_EPILOGUE
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen",
               MDWIZ_TEST_SETTINGS_DIR=str(settings_dir))
    completed = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True,
        env=env, cwd=str(REPO_ROOT), timeout=timeout,
    )
    lines = [line for line in completed.stdout.splitlines()
             if line.startswith("RESULT ")]
    assert lines, ("the child process reported no result (exit code %s)\n"
                   "stdout:\n%s\nstderr:\n%s" % (
                       completed.returncode, completed.stdout[-2000:],
                       completed.stderr[-4000:]))
    return json.loads(lines[-1][len("RESULT "):])


_THEME_SCENARIO = '''
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QPalette
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import (QGroupBox, QLabel, QLineEdit, QVBoxLayout,
                             QWidget)


def settle():
    for _ in range(5):
        app.processEvents()
        QTest.qWait(20)


def focus(edit):
    edit.setFocus(Qt.OtherFocusReason)
    for _ in range(60):
        app.processEvents()
        QTest.qWait(20)
        if edit.hasFocus():
            break
    return edit.hasFocus()


def font_of(widget):
    return [widget.font().family(), widget.font().pointSize()]


# 1. The theme, applied once, with no widget existing yet.
styles.apply_theme(app)
palette = app.palette()
result["window_color"] = palette.color(QPalette.Window).name().upper()
result["base_color"] = palette.color(QPalette.Base).name().upper()
result["disabled_text_color"] = (
    palette.color(QPalette.Disabled, QPalette.Text).name().upper())
result["stylesheet"] = app.styleSheet()
result["expected_stylesheet"] = styles.build_stylesheet()
result["app_font"] = font_of(app)

# 2. A label whose font is set in code, the way the generated UI files pin
#    fonts, inside a group box.
box = QGroupBox("Title")
layout = QVBoxLayout(box)
label = QLabel("text")
label.setFont(QFont("Arial", 20))
layout.addWidget(label)
box.show()
settle()
result["default_label_pt"] = label.font().pointSize()
result["default_box_pt"] = box.font().pointSize()
result["default_box_bold"] = box.font().bold()

# 3. A text field keeps its size when it gets the focus.
window = QWidget()
window_layout = QVBoxLayout(window)
first = QLineEdit("first")
second = QLineEdit("second")
window_layout.addWidget(first)
window_layout.addWidget(second)
window.show()
window.activateWindow()
QTest.qWaitForWindowActive(window, 3000)
result["second_focused"] = focus(second)
result["resting_height"] = first.sizeHint().height()
result["first_focused"] = focus(first)
result["focused_height"] = first.sizeHint().height()

# 4. The user changes the font in Settings, with the widgets above open.
store = utils.get_settings()
store.setValue("fontfamily", "Courier New")
store.setValue("fontsize", 14)
styles.apply_font(app)
settle()
fresh = QLabel("fresh")
fresh.show()
settle()
result["changed"] = {
    "app_font": font_of(app),
    "label": font_of(label),
    "box": font_of(box),
    "fresh_label": font_of(fresh),
    "stylesheet_is_current": app.styleSheet() == styles.build_stylesheet(),
}

# 5. And back to the default size.
store.setValue("fontsize", 9)
styles.apply_font(app)
settle()
result["back"] = {"label": label.font().pointSize(),
                  "box": box.font().pointSize()}

# 6. A size that is not a number, then nothing saved at all.
store.setValue("fontsize", "not a number")
styles.apply_font(app)
result["bad_size_font"] = font_of(app)
store.remove("fontsize")
store.remove("fontfamily")
styles.apply_font(app)
result["nothing_saved_font"] = font_of(app)
'''


@pytest.fixture(scope="module")
def themed(tmp_path_factory):
    """The results of the theme scenario, run once in a fresh process."""
    return _run_in_fresh_app(_THEME_SCENARIO, tmp_path_factory.mktemp("theme"))


_MISSING_STYLESHEET_SCENARIO = '''
import logging
from PyQt5.QtGui import QPalette

messages = []


class Collect(logging.Handler):
    def emit(self, record):
        messages.append(record.getMessage())


logging.getLogger(styles.__name__).addHandler(Collect())
styles.STYLESHEET_FNAME = os.path.join(
    os.environ["MDWIZ_TEST_SETTINGS_DIR"], "gone.qss")

styles.apply_theme(app)

result["style_name"] = app.style().objectName()
result["stylesheet"] = app.styleSheet()
result["warnings"] = messages
result["window_color"] = app.palette().color(QPalette.Window).name().upper()
result["app_font"] = [app.font().family(), app.font().pointSize()]
'''


@pytest.fixture(scope="module")
def without_stylesheet(tmp_path_factory):
    return _run_in_fresh_app(_MISSING_STYLESHEET_SCENARIO,
                             tmp_path_factory.mktemp("missing"))


# ---------------------------------------------------------------------------
# apply_theme
# ---------------------------------------------------------------------------

def test_apply_theme_sets_palette_and_stylesheet(themed):
    assert themed["window_color"] == tokens.TOKENS["bg"]
    assert themed["base_color"] == tokens.TOKENS["surface"]
    assert themed["disabled_text_color"] == tokens.TOKENS["disabled"]
    assert themed["stylesheet"] == themed["expected_stylesheet"]
    assert tokens.TOKENS["focus"] in themed["stylesheet"]


def test_apply_theme_sets_the_default_font(themed):
    assert themed["app_font"] == [
        styles.DEFAULT_FONT_FAMILY,
        platform_font_pt(styles.DEFAULT_FONT_SIZE),
    ]


def test_apply_theme_without_stylesheet_still_sets_fusion(without_stylesheet):
    """A missing stylesheet must not stop the theme or the application. (The
    style can only be read back by name when there is no stylesheet, because
    a stylesheet wraps the style.)"""
    assert without_stylesheet["style_name"].lower() == "fusion"
    assert without_stylesheet["stylesheet"] == ""
    assert without_stylesheet["window_color"] == tokens.TOKENS["bg"]
    assert without_stylesheet["app_font"][0] == styles.DEFAULT_FONT_FAMILY
    assert any("Could not read the stylesheet" in message
               for message in without_stylesheet["warnings"])


# ---------------------------------------------------------------------------
# The font
# ---------------------------------------------------------------------------

def test_stylesheet_font_overrides_a_font_set_in_code(themed):
    """The generated UI files pin fonts with setFont (20 pt here). The Font
    Size setting must still reach those widgets."""
    assert themed["default_label_pt"] == platform_font_pt(
        styles.DEFAULT_FONT_SIZE)
    assert themed["default_box_bold"]
    assert themed["default_box_pt"] == platform_font_pt(
        styles.DEFAULT_FONT_SIZE + 3)


def test_apply_font_uses_the_settings(themed):
    assert themed["changed"]["app_font"] == ["Courier New",
                                             platform_font_pt(14)]


def test_font_change_reaches_open_widgets(themed):
    """Saving a new font in Settings sets the application stylesheet again.
    Widgets that are already open must follow, with no stale rules left."""
    changed = themed["changed"]
    assert changed["label"] == ["Courier New", platform_font_pt(14)]
    assert changed["box"] == ["Courier New", platform_font_pt(17)]
    assert changed["stylesheet_is_current"]

    # And back again.
    assert themed["back"]["label"] == platform_font_pt(9)
    assert themed["back"]["box"] == platform_font_pt(12)


def test_font_change_reaches_new_widgets(themed):
    assert themed["changed"]["fresh_label"] == ["Courier New",
                                                platform_font_pt(14)]


def test_apply_font_ignores_an_unusable_size(themed):
    assert themed["bad_size_font"] == ["Courier New", platform_font_pt(
        styles.DEFAULT_FONT_SIZE)]


def test_apply_font_defaults_when_nothing_is_saved(themed):
    assert themed["nothing_saved_font"] == [
        styles.DEFAULT_FONT_FAMILY,
        platform_font_pt(styles.DEFAULT_FONT_SIZE),
    ]


# ---------------------------------------------------------------------------
# Text fields
# ---------------------------------------------------------------------------

def test_text_field_keeps_its_height_when_focused(themed):
    """The focus border is 1 px wider and the padding 1 px smaller, so the
    field must not change size when it gets the focus."""
    assert themed["second_focused"] and themed["first_focused"]
    assert themed["focused_height"] == themed["resting_height"]


# ---------------------------------------------------------------------------
# Colors live in tokens.py (3d)
# ---------------------------------------------------------------------------

_COLOR_LITERAL = re.compile(
    r"#[0-9a-fA-F]{6}\b|rgba?\s*\(|QColor\(\s*[\"'0-9]"
    r"|Qt\.(red|green|blue|yellow|gray|black|white)\b"
)


def test_gui_code_has_no_hard_coded_colors():
    """Every color the GUI code uses is a token in gui/styles/tokens.py. The
    generated ui_files/UI_*.py are not checked here; their colors are moved in
    phases 4 and 6."""
    gui = REPO_ROOT / "pymdwizard" / "gui"
    offenders = []
    for path in sorted(gui.glob("*.py")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if _COLOR_LITERAL.search(line):
                offenders.append("%s:%d: %s" % (path.name, number, line.strip()))
    assert offenders == []


# ---------------------------------------------------------------------------
# Validation state: the property (no theme needed)
# ---------------------------------------------------------------------------

def test_set_validation_sets_and_clears_the_property(qtbot):
    from PyQt5.QtWidgets import QLineEdit

    from pymdwizard.gui.styles import validation

    edit = QLineEdit()
    qtbot.addWidget(edit)
    assert validation.get_validation(edit) is None

    for state in validation.STATES:
        validation.set_validation(edit, state)
        assert validation.get_validation(edit) == state

    validation.set_validation(edit, None)
    assert validation.get_validation(edit) is None
    assert edit.styleSheet() == ""


def test_set_validation_rejects_an_unknown_state(qtbot):
    from PyQt5.QtWidgets import QLineEdit

    from pymdwizard.gui.styles import validation

    edit = QLineEdit()
    qtbot.addWidget(edit)
    validation.set_validation(edit, "error")

    with pytest.raises(ValueError):
        validation.set_validation(edit, "eror")

    # A misspelled state must not change what is already shown.
    assert validation.get_validation(edit) == "error"


def test_set_validation_repolishes_the_widget_and_a_tab_bar(qtbot, mocker):
    from PyQt5.QtWidgets import QLineEdit, QTabWidget

    from pymdwizard.gui.styles import validation

    repolish = mocker.spy(validation, "_repolish")

    edit = QLineEdit()
    tabs = QTabWidget()
    qtbot.addWidget(edit)
    qtbot.addWidget(tabs)

    validation.set_validation(edit, "error")
    assert [call.args[0] for call in repolish.call_args_list] == [edit]

    repolish.reset_mock()
    validation.set_validation(tabs, "error")
    # The stylesheet colors the tab bar through the tab widget's property.
    assert [call.args[0] for call in repolish.call_args_list] == [
        tabs, tabs.tabBar()]


def test_validation_is_not_shown_with_a_stylesheet_on_the_widget():
    """Requirement 4.4: no setStyleSheet to show validation state. The look of
    each state is in light.qss only."""
    import inspect

    from pymdwizard.gui import MainWindow, spdom, theme

    functions = [
        MainWindow.PyMdWizardMainForm.highlight_error,
        MainWindow.PyMdWizardMainForm.highlight_attr,
        MainWindow.PyMdWizardMainForm.highlight_tab,
        MainWindow.PyMdWizardMainForm.clear_validation,
        spdom.Spdom._set_ns_cue,
        theme.Theme.flag_unknown_term,
        theme.Theme.clear_unknown_term,
    ]
    for function in functions:
        assert "setStyleSheet" not in inspect.getsource(function), (
            function.__qualname__)


def test_every_validation_state_has_a_rule_in_the_stylesheet(isolated_settings):
    from pymdwizard.gui.styles import validation

    sheet = styles.build_stylesheet()
    for state in validation.STATES:
        assert '[validation="%s"]' % state in sheet, state


# ---------------------------------------------------------------------------
# Validation state: the look (fresh process, real rendered pixels)
# ---------------------------------------------------------------------------

_VALIDATION_SCENARIO = '''
from PyQt5.QtCore import QEvent, QPointF, Qt
from PyQt5.QtGui import QEnterEvent
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import (QComboBox, QFrame, QGroupBox, QLineEdit,
                             QPlainTextEdit, QVBoxLayout, QWidget)
from pymdwizard.gui.styles.validation import set_validation
from pymdwizard.gui.wiz_widget import WizardWidget


def settle():
    for _ in range(5):
        app.processEvents()
        QTest.qWait(20)


def focus(edit):
    edit.setFocus(Qt.OtherFocusReason)
    for _ in range(60):
        app.processEvents()
        QTest.qWait(20)
        if edit.hasFocus():
            break
    return edit.hasFocus()


def sample(widget):
    """Colors at fixed places in the rendered widget, and its size."""
    image = widget.grab().toImage()
    h, w = image.height(), image.width()
    return {
        "left": image.pixelColor(1, h // 2).name().upper(),
        "inside": image.pixelColor(w // 2, h // 2).name().upper(),
        "top": image.pixelColor(w // 2, 0).name().upper(),
        "height": widget.sizeHint().height(),
    }


styles.apply_theme(app)

# A WizardWidget (the base class of every section) holding the fields.
holder = WizardWidget.__new__(WizardWidget)
QWidget.__init__(holder)
layout = QVBoxLayout(holder)
line = QLineEdit("some text")
plain = QPlainTextEdit("some text")
combo = QComboBox()
combo.addItems(["one", "two"])
box = QGroupBox("Title")
frame = QFrame()
frame.setFrameShape(QFrame.Panel)
frame.setMinimumHeight(40)
other = QLineEdit("other")
for widget in (line, plain, combo, box, frame, other):
    layout.addWidget(widget)
holder.resize(420, 520)
holder.show()
holder.activateWindow()
QTest.qWaitForWindowActive(holder, 3000)
settle()
focus(other)

fields = {"line": line, "plain": plain, "combo": combo}
result["fields"] = {}
for name, widget in fields.items():
    result["fields"][name] = {}
    for state in (None, "error", "warning", "active-error"):
        set_validation(widget, state)
        settle()
        result["fields"][name][str(state)] = sample(widget)
    set_validation(widget, None)

# The error the user clicked: field with the focus keeps the bar.
set_validation(line, "error")
focus(line)
settle()
result["focused_error"] = sample(line)
focus(other)
settle()

# Hovering a WizardWidget used to swap its stylesheet and wipe the state.
set_validation(line, "error")
settle()
before = sample(line)
app.sendEvent(holder, QEnterEvent(QPointF(5, 5), QPointF(5, 5), QPointF(5, 5)))
settle()
app.sendEvent(holder, QEvent(QEvent.Leave))
settle()
result["after_hover"] = sample(line)
result["after_hover_before"] = before
result["after_hover_property"] = line.property("validation")
result["holder_stylesheet"] = holder.styleSheet()
set_validation(line, None)
settle()
result["cleared"] = sample(line)

# Group box and frame (the attribute frame).
set_validation(box, "error")
set_validation(frame, "error")
settle()
result["box_error"] = sample(box)
result["frame_error"] = sample(frame)
'''


@pytest.fixture(scope="module")
def validation_look(tmp_path_factory):
    return _run_in_fresh_app(_VALIDATION_SCENARIO,
                             tmp_path_factory.mktemp("validation"))


_BAR_COLOR = {"error": "error", "warning": "warning",
              "active-error": "error"}
_TINT_COLOR = {"error": "error_bg", "warning": "warning_bg",
               "active-error": "error_bg_active"}


@pytest.mark.parametrize("field", ["line", "plain", "combo"])
@pytest.mark.parametrize("state", ["error", "warning", "active-error"])
def test_validation_state_has_an_accent_bar_and_a_tint(validation_look,
                                                       field, state):
    """The state is not shown by color alone: a thick left edge in the
    state's color, and a tint inside."""
    shown = validation_look["fields"][field][state]
    resting = validation_look["fields"][field]["None"]

    assert shown["left"] == tokens.TOKENS[_BAR_COLOR[state]]
    assert shown["inside"] == tokens.TOKENS[_TINT_COLOR[state]]
    assert resting["left"] != shown["left"]
    assert resting["inside"] != shown["inside"]


@pytest.mark.parametrize("field", ["line", "plain"])
def test_validation_does_not_change_the_size_of_a_text_field(validation_look,
                                                             field):
    heights = {state: sample["height"] for state, sample
               in validation_look["fields"][field].items()}
    assert len(set(heights.values())) == 1, heights


def test_a_field_with_an_error_and_the_focus_shows_both(validation_look):
    focused = validation_look["focused_error"]

    assert focused["left"] == tokens.TOKENS["error"]
    assert focused["top"] == tokens.TOKENS["focus"]
    assert focused["height"] == validation_look["fields"]["line"]["None"][
        "height"]


def test_validation_survives_the_mouse_entering_and_leaving(validation_look):
    """The look used to be wiped when the mouse entered or left a section,
    because the section's own stylesheet was swapped."""
    assert validation_look["after_hover_property"] == "error"
    assert validation_look["holder_stylesheet"] == ""
    assert (validation_look["after_hover"]
            == validation_look["after_hover_before"])
    assert validation_look["after_hover"]["left"] == tokens.TOKENS["error"]


def test_clearing_validation_returns_to_the_normal_look(validation_look):
    assert (validation_look["cleared"]
            == validation_look["fields"]["line"]["None"])


def test_group_box_and_frame_get_the_error_border(validation_look):
    assert validation_look["box_error"]["left"] == tokens.TOKENS["error"]
    assert validation_look["frame_error"]["left"] == tokens.TOKENS["error"]
