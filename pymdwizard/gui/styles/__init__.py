#!/usr/bin/env python
# -*- coding: utf8 -*-
"""
The MetadataWizard (pymdwizard) software was developed by the U.S. Geological
Survey Fort Collins Science Center.

License:            CC0 1.0 Universal
                    https://creativecommons.org/publicdomain/zero/1.0/

PURPOSE
------------------------------------------------------------------------------
The application theme: the Fusion style, a color palette and a stylesheet
built from the named colors in tokens.py, and the application font from the
user's settings.

    apply_theme(app)  once at startup, after the settings are migrated
    apply_font(app)   again whenever the user changes the font in Settings


NOTES
------------------------------------------------------------------------------
This package is named "styles" because "theme" is already the keyword widget.

Colors come from the palette wherever Fusion can use one, and from the
stylesheet only where it can not (shapes, borders, states). The stylesheet is
set once: Qt warns that changing an application stylesheet at runtime can
leave parts of the previous one behind. So nothing in it depends on a user
setting; the font is applied through QApplication.setFont instead.

Widgets that carry their own stylesheet (WizardWidget, generated UI files)
keep winning over the application stylesheet for any property both set, until
those are removed in later phases of the UI modernization.
"""

# Standard python libraries.
import logging
import os
from string import Template

# Non-standard python libraries.
try:
    from PyQt5.QtGui import QColor, QFont, QPalette
except ImportError as err:
    raise ImportError(err, __file__)

# Custom import/libraries.
try:
    from pymdwizard.core import utils
    from pymdwizard.gui.styles.tokens import TOKENS
except ImportError as err:
    raise ImportError(err, __file__)

logger = logging.getLogger(__name__)

STYLE_NAME = "Fusion"
STYLESHEET_FNAME = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "light.qss")

# Used when the settings hold no (or an unusable) font.
DEFAULT_FONT_FAMILY = "Arial"
DEFAULT_FONT_SIZE = 9


def build_palette():
    """
    Description:
        Builds the application palette from the color tokens.

    Returned objects:
        QPalette: Light colors for windows, fields, buttons, text, the
            selection and tooltips, with the disabled text color set.

    Notes:
        Setting the palette explicitly keeps the look the same whatever
        color scheme the operating system uses.
    """

    palette = QPalette()
    roles = {
        QPalette.Window: "bg",
        QPalette.WindowText: "text",
        QPalette.Base: "surface",
        QPalette.AlternateBase: "bg",
        QPalette.Text: "text",
        QPalette.Button: "surface",
        QPalette.ButtonText: "text",
        QPalette.Highlight: "accent",
        QPalette.HighlightedText: "on_accent",
        QPalette.ToolTipBase: "text",
        QPalette.ToolTipText: "surface",
        QPalette.PlaceholderText: "muted",
        QPalette.Link: "accent",
    }
    for role, token in roles.items():
        palette.setColor(role, QColor(TOKENS[token]))

    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        palette.setColor(QPalette.Disabled, role, QColor(TOKENS["disabled"]))

    return palette


def build_stylesheet(fname=None):
    """
    Description:
        Reads the stylesheet template and fills in the color tokens.

    Passed arguments:
        fname (str, optional): Template to read. Defaults to light.qss.

    Returned objects:
        str: The stylesheet, or an empty string if the file is missing or
            cannot be read. A warning is logged in that case.
    """

    fname = fname or STYLESHEET_FNAME

    try:
        with open(fname, encoding="utf-8") as stylesheet_file:
            template = stylesheet_file.read()
    except (OSError, UnicodeDecodeError) as err:
        logger.warning("Could not read the stylesheet %s (%s); using the "
                       "Fusion style without it.", fname, err)
        return ""

    return Template(template).safe_substitute(TOKENS)


def apply_font(app):
    """
    Description:
        Sets the application font from the Font Family and Font Size settings.

    Passed arguments:
        app (QApplication): The application.

    Returned objects:
        None

    Notes:
        The size in the settings is in Windows points. platform_font_pt()
        scales it on macOS so the text is the same size there. Widgets that
        set their own font in a stylesheet keep it.
    """

    # Imported here because wiz_widget will import this package when the
    # per-widget stylesheets are removed.
    from pymdwizard.gui.wiz_widget import platform_font_pt

    family = str(utils.get_setting("fontfamily", DEFAULT_FONT_FAMILY))
    try:
        size = int(utils.get_setting("fontsize", DEFAULT_FONT_SIZE))
    except (TypeError, ValueError):
        size = DEFAULT_FONT_SIZE

    app.setFont(QFont(family, platform_font_pt(size)))


def apply_theme(app):
    """
    Description:
        Applies the Fusion style, the palette, the font and the application
        stylesheet.

    Passed arguments:
        app (QApplication): The application.

    Returned objects:
        None

    Workflow:
        1. Sets the Fusion style, which draws the same on every platform.
        2. Sets the palette from the color tokens.
        3. Sets the font from the settings.
        4. Sets the stylesheet. If it cannot be read, a warning is logged
           and the rest of the theme still applies.

    Notes:
        Call once at startup, after the settings are migrated and before
        the first window is built. Use apply_font() for a font change.
    """

    # The style comes first because setting a style resets the palette.
    app.setStyle(STYLE_NAME)
    app.setPalette(build_palette())
    apply_font(app)
    app.setStyleSheet(build_stylesheet())
