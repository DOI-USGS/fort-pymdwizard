"""Unittests for gui.settings (the Settings dialog)"""

from PyQt5.QtWidgets import QApplication

from pymdwizard.core import utils
from pymdwizard.gui import settings as settings_gui


def test_save_settings_applies_the_font(qtbot, mocker, isolated_settings):
    """Saving a new font size must reach the application font (apply_font) and
    the per-widget stylesheets of the main form, and be stored."""
    mainform = mocker.MagicMock()
    apply_font = mocker.patch.object(settings_gui, "apply_font")
    # The dialog deletes and closes itself after saving; keep the test's
    # widget alive so qtbot can clean it up.
    mocker.patch.object(settings_gui.Settings, "deleteLater")
    mocker.patch.object(settings_gui.Settings, "close")

    dialog = settings_gui.Settings(mainform=mainform)
    qtbot.addWidget(dialog)
    dialog.ui.font_size.setValue(12)

    dialog.save_settings()

    assert int(utils.get_setting("fontsize")) == 12
    apply_font.assert_called_once_with(QApplication.instance())
    mainform.metadata_root.set_stylesheet.assert_called_once_with(recursive=True)


def test_save_settings_keeps_the_font_when_input_is_invalid(
        qtbot, mocker, isolated_settings):
    """A rejected save (here: max rows is not a number) must not change the
    font or restyle anything."""
    mainform = mocker.MagicMock()
    apply_font = mocker.patch.object(settings_gui, "apply_font")
    mocker.patch.object(settings_gui.QMessageBox, "warning")

    dialog = settings_gui.Settings(mainform=mainform)
    qtbot.addWidget(dialog)
    dialog.ui.maxrows.setText("not a number")
    dialog.ui.font_size.setValue(14)

    dialog.save_settings()

    assert utils.get_setting("fontsize") is None
    apply_font.assert_not_called()
    mainform.metadata_root.set_stylesheet.assert_not_called()
