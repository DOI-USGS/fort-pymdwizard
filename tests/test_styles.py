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

    assert "font-size: %dpt" % platform_font_pt(11) in sheet
    # Group box titles are 3 points bigger and bold.
    assert "font-size: %dpt;\n    font-weight: bold" % platform_font_pt(14) in sheet
    assert "$font" not in sheet


def test_stylesheet_does_not_set_a_font_family(isolated_settings):
    """The family comes from QApplication.setFont and is inherited, so no UI
    file or rule pins it. (It also means a family from the settings can never
    break out of a quoted string in the stylesheet.)"""
    utils.get_settings().setValue("fontfamily", 'A"B\\C')

    sheet = styles.build_stylesheet()

    assert "font-family" not in sheet
    assert not re.search(r"font:[^;]*\"", sheet)
    assert "A\"B" not in sheet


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

# 2. A label whose size is set in code, inside a bold group box, plus an
#    italic set in code and the italic and bold classes.
box = QGroupBox("Title")
layout = QVBoxLayout(box)
label = QLabel("text")
pinned = QFont()
pinned.setPointSize(20)
label.setFont(pinned)
layout.addWidget(label)
italic_in_code = QLabel("italic in code")
italic_font = QFont()
italic_font.setItalic(True)
italic_in_code.setFont(italic_font)
layout.addWidget(italic_in_code)
class_italic = QLabel("class italic")
class_italic.setProperty("class", "italic")
layout.addWidget(class_italic)
class_bold = QLabel("class bold")
class_bold.setProperty("class", "bold")
layout.addWidget(class_bold)
box.show()
settle()
result["default_label_pt"] = label.font().pointSize()
result["default_label_family"] = label.font().family()
result["default_box_pt"] = box.font().pointSize()
result["default_box_bold"] = box.font().bold()
result["label_in_box"] = [label.font().bold(), label.font().italic()]
result["italic_in_code"] = [italic_in_code.font().bold(),
                            italic_in_code.font().italic()]
result["class_italic"] = [class_italic.font().bold(),
                          class_italic.font().italic(),
                          class_italic.font().pointSize()]
result["class_bold"] = [class_bold.font().bold(),
                        class_bold.font().italic(),
                        class_bold.font().pointSize()]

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

def test_stylesheet_size_overrides_a_size_set_in_code(themed):
    """A size set with setFont (20 pt here) must not win over the Font Size
    setting, and the family is inherited from the application font."""
    assert themed["default_label_pt"] == platform_font_pt(
        styles.DEFAULT_FONT_SIZE)
    assert themed["default_label_family"] == styles.DEFAULT_FONT_FAMILY
    assert themed["default_box_bold"]
    assert themed["default_box_pt"] == platform_font_pt(
        styles.DEFAULT_FONT_SIZE + 3)


def test_a_label_in_a_bold_group_box_is_not_bold(themed):
    assert themed["label_in_box"] == [False, False]


def test_italic_set_in_code_is_reset_so_the_class_is_the_way(themed):
    """The theme sets font-style: normal on labels, as the old font shorthand
    did, so an italic set with setFont does not show on its own. A label is
    italic or bold through its "class" property."""
    assert themed["italic_in_code"] == [False, False]


def test_italic_and_bold_classes_style_a_label(themed):
    size = platform_font_pt(styles.DEFAULT_FONT_SIZE)
    assert themed["class_italic"] == [False, True, size]
    assert themed["class_bold"] == [True, False, size]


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
# The font reaches every section of the real window (4b)
# ---------------------------------------------------------------------------

_MAIN_WINDOW_FONT_SCENARIO = '''
import collections
from PyQt5.QtWidgets import (QComboBox, QGroupBox, QLabel, QLineEdit,
                             QPlainTextEdit, QPushButton, QRadioButton,
                             QTextEdit)
from pymdwizard.gui import MainWindow
from pymdwizard.gui.wiz_widget import platform_font_pt

styles.apply_theme(app)
window = MainWindow.PyMdWizardMainForm()
window.show()
app.processEvents()

# The user changes the font in Settings with the window open.
store = utils.get_settings()
store.setValue("fontfamily", "Courier New")
store.setValue("fontsize", 14)
styles.apply_font(app)
for _ in range(5):
    app.processEvents()

wanted = {"size": platform_font_pt(14), "box_size": platform_font_pt(17)}
total = collections.Counter()
wrong = collections.defaultdict(list)
for cls in (QLabel, QLineEdit, QPushButton, QGroupBox, QComboBox,
            QPlainTextEdit, QTextEdit, QRadioButton):
    for widget in window.findChildren(cls):
        if widget.objectName() == "sidebar_brand":
            continue    # the application name is 3 points larger, on purpose
        total[cls.__name__] += 1
        font = widget.font()
        size = wanted["box_size"] if cls is QGroupBox else wanted["size"]
        if widget.objectName() == "page_title":
            size = wanted["size"] + 7   # the page title is larger, on purpose
        if widget.property("class") == "subhead":
            size = platform_font_pt(15)  # a subheading is 1 point larger
        if font.family() != "Courier New" or font.pointSize() != size:
            wrong[cls.__name__].append("%s %s %s" % (
                widget.objectName() or "?", font.family(), font.pointSize()))
result["total"] = dict(total)
result["wrong"] = {name: items[:5] for name, items in wrong.items()}
'''


@pytest.fixture(scope="module")
def main_window_font(tmp_path_factory):
    return _run_in_fresh_app(_MAIN_WINDOW_FONT_SCENARIO,
                             tmp_path_factory.mktemp("window_font"),
                             timeout=600)


def test_font_change_reaches_every_widget_in_the_main_window(main_window_font):
    """Labels, fields, buttons, combo boxes, radio buttons and group boxes in
    every section follow the Font Family and Font Size settings. A pinned font
    in a UI file would show up here as a widget that does not follow."""
    assert main_window_font["wrong"] == {}


def test_the_main_window_font_test_looks_at_many_widgets(main_window_font):
    # Guards the test above against passing because it found nothing.
    total = main_window_font["total"]
    assert total["QLabel"] > 500
    assert total["QLineEdit"] > 100
    assert total["QGroupBox"] > 20
    assert total["QPushButton"] > 20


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

# ---------------------------------------------------------------------------
# Icons (styles/icons.py)
# ---------------------------------------------------------------------------

def _most_opaque_pixel(pixmap):
    """The color of the most opaque pixel of a pixmap (the stroke of an icon)."""
    image = pixmap.toImage()
    best = None
    for x in range(image.width()):
        for y in range(image.height()):
            color = image.pixelColor(x, y)
            if best is None or color.alpha() > best.alpha():
                best = color
    return best


def test_every_sidebar_icon_file_exists():
    from pymdwizard.gui import sidebar
    from pymdwizard.gui.styles import icons

    for _name, icon in sidebar.SECTIONS + [("", "check")]:
        assert os.path.exists(icons.icon_path(icon)), icon


@pytest.mark.parametrize("bad", ["../tokens", "Tag", "tag.svg", "a b", "", "-tag"])
def test_an_icon_name_cannot_point_outside_the_icon_folder(bad):
    from pymdwizard.gui.styles import icons

    with pytest.raises(ValueError):
        icons.icon_path(bad)


def test_an_icon_is_drawn_in_the_color_asked_for(qtbot):
    from pymdwizard.gui.styles import icons

    pixmap = icons.load_pixmap("tag", "#FF0000", 20)

    assert not pixmap.isNull()
    stroke = _most_opaque_pixel(pixmap)
    assert (stroke.red(), stroke.green(), stroke.blue()) == (255, 0, 0)
    assert stroke.alpha() > 200


def test_an_icon_has_the_size_asked_for_at_the_screen_ratio(qtbot):
    from PyQt5.QtGui import QGuiApplication
    from pymdwizard.gui.styles import icons

    ratio = QGuiApplication.primaryScreen().devicePixelRatio()
    pixmap = icons.load_pixmap("map", "#000000", 24)

    assert pixmap.width() == int(24 * ratio)
    assert pixmap.devicePixelRatio() == ratio


def test_an_icon_defaults_to_the_text_color(qtbot):
    from pymdwizard.gui.styles import icons

    stroke = _most_opaque_pixel(icons.load_pixmap("info"))

    assert stroke.name().upper() == tokens.TOKENS["text"]


def test_an_icon_is_drawn_once_per_color_and_size(qtbot):
    from pymdwizard.gui.styles import icons

    icons.clear_cache()
    first = icons.load_pixmap("table", "#112233", 20)

    assert icons.load_pixmap("table", "#112233", 20) is first
    assert icons.load_pixmap("table", "#112233", 24) is not first
    assert icons.load_pixmap("table", "#445566", 20) is not first


def test_a_missing_icon_is_logged_and_empty(qtbot, caplog):
    from pymdwizard.gui.styles import icons

    with caplog.at_level(logging.WARNING, logger=icons.__name__):
        pixmap = icons.load_pixmap("no-such-icon", "#000000", 20)

    assert pixmap.isNull()
    assert "Could not read the icon" in caplog.text


def test_an_icon_that_is_not_an_svg_is_logged_and_empty(qtbot, caplog, tmp_path,
                                                        monkeypatch):
    from pymdwizard.gui.styles import icons

    bad = tmp_path / "bad.svg"
    bad.write_text("this is not an image", encoding="utf-8")
    monkeypatch.setattr(icons, "icon_path", lambda name: str(bad))
    icons.clear_cache()

    with caplog.at_level(logging.WARNING, logger=icons.__name__):
        pixmap = icons.load_pixmap("bad", "#000000", 20)

    assert pixmap.isNull()
    assert "not a valid SVG" in caplog.text


def test_an_icon_has_a_disabled_look(qtbot):
    from PyQt5.QtCore import QSize
    from PyQt5.QtGui import QIcon
    from pymdwizard.gui.styles import icons

    icon = icons.load_icon("tag", "#FF0000", 20)

    normal = _most_opaque_pixel(icon.pixmap(QSize(20, 20), QIcon.Normal))
    disabled = _most_opaque_pixel(icon.pixmap(QSize(20, 20), QIcon.Disabled))
    assert (normal.red(), normal.green(), normal.blue()) == (255, 0, 0)
    assert disabled.name().upper() == tokens.TOKENS["disabled"]


# ---------------------------------------------------------------------------
# Cards (styles/cards.py)
# ---------------------------------------------------------------------------

def test_set_card_sets_and_clears_the_property(qtbot):
    from PyQt5.QtWidgets import QGroupBox
    from pymdwizard.gui.styles import cards

    box = QGroupBox("Title")
    qtbot.addWidget(box)
    assert not cards.is_card(box)

    cards.set_card(box)
    assert cards.is_card(box)
    assert box.property("card") == "true"

    cards.set_card(box, False)
    assert not cards.is_card(box)


def test_set_card_only_takes_a_group_box(qtbot):
    from PyQt5.QtWidgets import QLabel
    from pymdwizard.gui.styles import cards

    label = QLabel("not a group box")
    qtbot.addWidget(label)

    with pytest.raises(TypeError):
        cards.set_card(label)


def test_set_cards_marks_each_group_box_of_a_list(qtbot):
    from PyQt5.QtWidgets import QGroupBox
    from pymdwizard.gui.styles import cards

    boxes = [QGroupBox("one"), QGroupBox("two")]
    for box in boxes:
        qtbot.addWidget(box)

    cards.set_cards(boxes)

    assert all(cards.is_card(box) for box in boxes)


def test_top_level_group_boxes_skips_boxes_inside_boxes(qtbot):
    from PyQt5.QtWidgets import QGroupBox, QVBoxLayout, QWidget
    from pymdwizard.gui.styles import cards

    section = QWidget()
    qtbot.addWidget(section)
    layout = QVBoxLayout(section)
    outer = QGroupBox("Outer", section)
    layout.addWidget(outer)
    inner_layout = QVBoxLayout(outer)
    inner = QGroupBox("Inner", outer)
    inner_layout.addWidget(inner)
    second = QGroupBox("Second", section)
    layout.addWidget(second)

    found = cards.top_level_group_boxes(section)

    assert sorted(box.title() for box in found) == ["Outer", "Second"]


def test_top_level_group_boxes_of_a_group_box_is_the_box_itself(qtbot):
    from PyQt5.QtWidgets import QGroupBox
    from pymdwizard.gui.styles import cards

    box = QGroupBox("Only")
    qtbot.addWidget(box)

    assert cards.top_level_group_boxes(box) == [box]


def test_set_card_repolishes_the_widget(qtbot, mocker):
    from PyQt5.QtWidgets import QGroupBox
    from pymdwizard.gui.styles import cards

    box = QGroupBox("Title")
    qtbot.addWidget(box)
    unpolish = mocker.spy(box.style(), "unpolish")
    polish = mocker.spy(box.style(), "polish")

    cards.set_card(box)

    unpolish.assert_called_with(box)
    polish.assert_called_with(box)


def test_card_rules_are_in_the_stylesheet(isolated_settings):
    sheet = styles.build_stylesheet()

    assert 'QGroupBox[card="true"]' in sheet
    assert 'QGroupBox[card="true"] QGroupBox' in sheet
    assert 'QGroupBox[card="true"] QGroupBox[validation="error"]' in sheet


_CARD_SCENARIO = '''
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import QGroupBox, QLineEdit, QVBoxLayout, QWidget
from PyQt5.QtTest import QTest
from pymdwizard.gui.styles import cards
from pymdwizard.gui.styles.validation import set_validation

styles.apply_theme(app)


def settle():
    for _ in range(5):
        app.processEvents()
        QTest.qWait(20)


def make(title):
    box = QGroupBox(title)
    layout = QVBoxLayout(box)
    layout.addWidget(QLineEdit("text"))
    inner = QGroupBox("Inner")
    inner_layout = QVBoxLayout(inner)
    inner_layout.addWidget(QLineEdit("inside"))
    layout.addWidget(inner)
    return box, inner


def pixel(widget, x, y):
    return widget.grab().toImage().pixelColor(x, y).name().upper()


window = QWidget()
layout = QVBoxLayout(window)
plain, plain_inner = make("Plain")
card, card_inner = make("Card")
cards.set_card(card)
layout.addWidget(plain)
layout.addWidget(card)
window.resize(500, 500)
window.show()
settle()

middle = card.height() // 2
inner_middle = card_inner.height() // 2
result["card_background"] = pixel(card, card.width() - 8, card.height() - 6)
result["plain_background"] = pixel(plain, plain.width() - 8, plain.height() - 6)
result["card_left_border"] = pixel(card, 0, middle)
result["plain_left_border"] = pixel(plain, 0, plain.height() // 2)
result["card_inner_left"] = pixel(card_inner, 0, inner_middle)

set_validation(card, "error")
settle()
result["card_error_left"] = pixel(card, 0, middle)
result["card_error_background"] = pixel(card, card.width() - 8, card.height() - 6)
set_validation(card, None)
settle()
result["card_after_clear_left"] = pixel(card, 0, middle)

cards.set_card(card, False)
settle()
result["card_off_background"] = pixel(card, card.width() - 8, card.height() - 6)
'''


@pytest.fixture(scope="module")
def card_look(tmp_path_factory):
    return _run_in_fresh_app(_CARD_SCENARIO, tmp_path_factory.mktemp("cards"))


def test_a_card_has_a_white_background_and_a_plain_group_box_does_not(card_look):
    assert card_look["card_background"] == tokens.TOKENS["surface"]
    assert card_look["plain_background"] != tokens.TOKENS["surface"]


def test_a_card_has_its_own_border(card_look):
    assert card_look["card_left_border"] == tokens.TOKENS["border"]
    assert card_look["plain_left_border"] != tokens.TOKENS["border"]


def test_a_group_box_inside_a_card_has_no_border(card_look):
    assert card_look["card_inner_left"] != tokens.TOKENS["border"]
    assert card_look["card_inner_left"] != tokens.TOKENS["input_border"]


def test_a_validation_error_still_shows_on_a_card(card_look):
    assert card_look["card_error_left"] == tokens.TOKENS["error"]
    assert card_look["card_error_background"] == tokens.TOKENS["error_bg"]
    assert card_look["card_after_clear_left"] == tokens.TOKENS["border"]


def test_turning_a_card_off_gives_the_plain_look_back(card_look):
    assert card_look["card_off_background"] != tokens.TOKENS["surface"]


# ---------------------------------------------------------------------------
# The jump bar buttons
# ---------------------------------------------------------------------------

def test_jump_bar_rules_are_in_the_stylesheet(isolated_settings):
    sheet = styles.build_stylesheet()

    assert 'QToolButton[class="jump"]' in sheet
    assert 'QToolButton[class="jump"]:checked' in sheet
    assert 'QToolButton[class="jump"]:focus' in sheet


_JUMP_SCENARIO = '''
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QToolButton, QVBoxLayout, QWidget

styles.apply_theme(app)

window = QWidget()
layout = QVBoxLayout(window)
resting = QToolButton()
resting.setText("Citation")
resting.setCheckable(True)
resting.setProperty("class", "jump")
current = QToolButton()
current.setText("Keywords")
current.setCheckable(True)
current.setChecked(True)
current.setProperty("class", "jump")
layout.addWidget(resting)
layout.addWidget(current)
window.show()
for _ in range(5):
    app.processEvents()
    QTest.qWait(20)


def pixel(widget, x, y):
    return widget.grab().toImage().pixelColor(x, y).name().upper()


result["resting_background"] = pixel(resting, 12, resting.height() // 2)
result["current_background"] = pixel(current, 12, current.height() // 2)
result["resting_size"] = resting.font().pointSize()
'''


@pytest.fixture(scope="module")
def jump_look(tmp_path_factory):
    return _run_in_fresh_app(_JUMP_SCENARIO, tmp_path_factory.mktemp("jump"))


def test_the_jump_button_of_the_card_in_view_is_accent_colored(jump_look):
    assert jump_look["current_background"] == tokens.TOKENS["accent"]


def test_the_other_jump_buttons_are_plain(jump_look):
    assert jump_look["resting_background"] == tokens.TOKENS["surface"]


def test_jump_buttons_follow_the_font_size_setting(jump_look):
    assert jump_look["resting_size"] == platform_font_pt(styles.DEFAULT_FONT_SIZE)

# ---------------------------------------------------------------------------
# Field size and card spacing (the redesign)
# ---------------------------------------------------------------------------

def test_a_field_has_room_above_and_below_its_text(isolated_settings):
    sheet = styles.build_stylesheet()

    assert "padding: 5px 8px;" in sheet
    # the focus border is 1 px wider and the padding 1 px smaller
    assert "padding: 4px 7px;" in sheet


def test_a_card_title_has_room_before_the_first_line(qtbot, isolated_settings):
    from pymdwizard.gui.styles import spacing
    from pymdwizard.gui.wiz_widget import platform_font_pt

    sheet = styles.build_stylesheet()

    title = spacing.card_title_height(
        platform_font_pt(styles.DEFAULT_FONT_SIZE + 3),
        styles.DEFAULT_FONT_FAMILY)
    top = spacing.CARD_PAD_TOP + title + spacing.TITLE_TO_HELP
    side, bottom = spacing.CARD_PAD_SIDE, spacing.CARD_PAD_BOTTOM
    assert "padding: %dpx %dpx %dpx %dpx;" % (top, side, bottom, side) in sheet
    assert "top: %dpx;" % spacing.CARD_PAD_TOP in sheet


def test_the_space_above_card_content_follows_the_title_size(qtbot):
    from pymdwizard.gui.styles import spacing

    small = spacing.stylesheet_values(10)["card_pad_top"]
    large = spacing.stylesheet_values(20)["card_pad_top"]

    assert large > small


def test_the_link_style_is_in_the_stylesheet(isolated_settings):
    sheet = styles.build_stylesheet()

    assert 'QPushButton[class="link"]' in sheet
    assert 'QLabel[class="muted"]' in sheet
    assert 'QFrame[indent="true"]' in sheet

# ---------------------------------------------------------------------------
# The drop-down chevron
# ---------------------------------------------------------------------------

def test_the_drop_down_has_a_wide_button_and_a_chevron_image(qtbot, isolated_settings):
    from PyQt5.QtGui import QPixmap

    sheet = styles.build_stylesheet()

    assert "QComboBox::drop-down" in sheet
    assert "width: 28px;" in sheet
    paths = re.findall(r"image: url\(([^)]+chevron-down-[0-9a-f]+\.png)\)", sheet)
    assert len(paths) == 2      # normal and disabled
    for path in paths:
        assert not QPixmap(path).isNull(), path


def test_colored_icon_writes_the_color_into_the_file_name(qtbot):
    first = styles.colored_icon("chevron-down", "#123456")
    second = styles.colored_icon("chevron-down", "#654321")

    assert first.endswith("chevron-down-123456.png")
    assert second.endswith("chevron-down-654321.png")
    assert os.path.exists(first) and os.path.exists(second)


def test_colored_icon_returns_nothing_for_a_missing_icon(qtbot, caplog):
    assert styles.colored_icon("no-such-icon", "#123456") == ""


# ---------------------------------------------------------------------------
# Spacing inside a card (spacing.tidy_card)
# ---------------------------------------------------------------------------


def _card_with(*widgets):
    from PyQt5.QtWidgets import QGroupBox, QVBoxLayout

    card = QGroupBox("Card")
    layout = QVBoxLayout(card)
    for widget in widgets:
        layout.addWidget(widget)
    return card


def _label(text, cls):
    from PyQt5.QtWidgets import QLabel

    label = QLabel(text)
    label.setProperty("class", cls)
    return label


def _gaps(layout):
    """The fixed spacings between the widgets of a layout, in order."""
    return [layout.itemAt(i).spacerItem().sizeHint().height()
            for i in range(layout.count()) if layout.itemAt(i).spacerItem()]


def test_tidy_card_groups_a_label_its_help_and_its_field(qtbot):
    from PyQt5.QtWidgets import QLineEdit
    from pymdwizard.gui.styles import spacing

    label, help_line, field = (_label("Name", "bold"), _label("Help", "muted"),
                               QLineEdit())
    other_label, other_field = _label("Other", "bold"), QLineEdit()
    card = _card_with(label, help_line, field, other_label, other_field)
    qtbot.addWidget(card)

    spacing.tidy_card(card)

    groups = [card.layout().itemAt(i).widget() for i in range(card.layout().count())]
    assert len(groups) == 2
    assert card.layout().spacing() == spacing.BETWEEN_FIELDS
    assert _gaps(groups[0].layout()) == [spacing.LABEL_TO_HELP, spacing.HELP_TO_FIELD]
    assert _gaps(groups[1].layout()) == [spacing.LABEL_TO_FIELD]
    assert field.parentWidget() is groups[0]


def test_tidy_card_leaves_room_below_the_title_unless_a_help_line_is_first(qtbot):
    from PyQt5.QtWidgets import QLineEdit
    from pymdwizard.gui.styles import spacing

    plain = _card_with(_label("Name", "bold"), QLineEdit())
    helped = _card_with(_label("About the card", "muted"), QLineEdit())
    for card in (plain, helped):
        qtbot.addWidget(card)
        spacing.tidy_card(card)

    extra = spacing.TITLE_TO_CONTENT - spacing.TITLE_TO_HELP
    assert plain.layout().contentsMargins().top() == extra
    assert helped.layout().contentsMargins().top() == 0


def test_tidy_card_keeps_option_rows_touching(qtbot):
    from PyQt5.QtWidgets import QFrame
    from pymdwizard.gui.styles import spacing

    rows = []
    for _ in range(3):
        row = QFrame()
        row.setProperty("optionrow", "true")
        rows.append(row)
    card = _card_with(*rows)
    qtbot.addWidget(card)

    spacing.tidy_card(card)

    group = card.layout().itemAt(0).widget()
    assert card.layout().count() == 1
    assert all(row.parentWidget() is group for row in rows)
    assert _gaps(group.layout()) == [0, 0]


def test_tidy_card_twice_changes_nothing(qtbot):
    from PyQt5.QtWidgets import QLineEdit
    from pymdwizard.gui.styles import spacing

    card = _card_with(_label("Name", "bold"), QLineEdit())
    qtbot.addWidget(card)
    spacing.tidy_card(card)
    first = [card.layout().itemAt(i).widget() for i in range(card.layout().count())]

    spacing.tidy_card(card)

    assert [card.layout().itemAt(i).widget()
            for i in range(card.layout().count())] == first

def test_tidy_card_treats_a_label_with_an_asterisk_as_a_label(qtbot):
    from PyQt5.QtWidgets import QGroupBox, QHBoxLayout, QLineEdit, QVBoxLayout
    from pymdwizard.gui.styles import spacing

    card = QGroupBox("Card")
    layout = QVBoxLayout(card)
    row = QHBoxLayout()
    row.addWidget(_label("Name", "bold"))
    row.addWidget(_label("*", "req"))
    layout.addLayout(row)
    field = QLineEdit()
    layout.addWidget(field)
    qtbot.addWidget(card)

    spacing.tidy_card(card)

    group = card.layout().itemAt(0).widget()
    assert card.layout().count() == 1
    assert field.parentWidget() is group
    assert _gaps(group.layout()) == [spacing.LABEL_TO_FIELD]


def test_tidy_card_spaces_the_inside_of_a_help_container(qtbot):
    from PyQt5.QtWidgets import QComboBox, QVBoxLayout, QWidget
    from pymdwizard.gui.styles import spacing

    first, second = QWidget(), QWidget()
    for name, box in (("help_metstdn", first), ("help_metstdv", second)):
        box.setObjectName(name)
        inner = QVBoxLayout(box)
        inner.addWidget(_label("Label", "bold"))
        inner.addWidget(_label("Help", "muted"))
        inner.addWidget(QComboBox())
    card = _card_with(first, second)
    qtbot.addWidget(card)

    spacing.tidy_card(card)

    assert card.layout().spacing() == spacing.BETWEEN_FIELDS
    assert first.parentWidget() is card     # the help box keeps its name and place
    assert _gaps(first.layout()) == [spacing.LABEL_TO_HELP, spacing.HELP_TO_FIELD]