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
stylesheet only where it can not (shapes, borders, states).

The font family comes from QApplication.setFont (apply_font) and is inherited
by every widget; no UI file pins a family. The stylesheet carries the font size
from the user's settings, with the weight and the style, so a widget inside a
bold group box is not bold and a size set in code does not win over the Font
Size setting. That is why apply_font() sets the stylesheet again after a font
change. Qt warns that changing an application stylesheet while the program
runs can leave parts of the previous one behind; that happens when rules are
removed, and here the same rules are set again with only the font size
different. Italic and bold text are the "class" property of a label, styled in
light.qss.

Widgets that carry their own stylesheet (generated UI files, the highlights
added by validation) still win over the application stylesheet for any
property both set.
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


def get_font_settings():
    """
    Description:
        Reads the Font Family and Font Size settings.

    Returned objects:
        tuple: (family, size) where family is a str and size is an int in
            Windows points, the unit the setting is saved in. An unusable
            size gives DEFAULT_FONT_SIZE.
    """

    family = str(utils.get_setting("fontfamily", DEFAULT_FONT_FAMILY))
    try:
        size = int(utils.get_setting("fontsize", DEFAULT_FONT_SIZE))
    except (TypeError, ValueError):
        size = DEFAULT_FONT_SIZE

    return family, size


def build_stylesheet(fname=None):
    """
    Description:
        Reads the stylesheet template and fills in the color tokens and the
        font from the settings.

    Passed arguments:
        fname (str, optional): Template to read. Defaults to light.qss.

    Returned objects:
        str: The stylesheet, or an empty string if the file is missing or
            cannot be read. A warning is logged in that case.

    Notes:
        The template can use $font_pt (the font size), $font_pt_plus (the
        size plus 3, for group box titles) and $font_pt_title (the size plus
        7, for the page title). Sizes go through
        platform_font_pt(), so they are scaled on macOS. The font family is
        not in the stylesheet; apply_font sets it on the application.
    """

    fname = fname or STYLESHEET_FNAME

    try:
        with open(fname, encoding="utf-8") as stylesheet_file:
            template = stylesheet_file.read()
    except (OSError, UnicodeDecodeError) as err:
        logger.warning("Could not read the stylesheet %s (%s); using the "
                       "Fusion style without it.", fname, err)
        return ""

    # Imported here to keep importing this package light: wiz_widget pulls
    # in most of the GUI.
    from pymdwizard.gui.wiz_widget import platform_font_pt

    size = get_font_settings()[1]
    values = dict(TOKENS)
    values["font_pt"] = platform_font_pt(size)
    values["font_pt_plus"] = platform_font_pt(size + 3)
    values["font_pt_title"] = platform_font_pt(size + 7)

    return Template(template).safe_substitute(values)


def apply_font(app):
    """
    Description:
        Applies the Font Family and Font Size settings: sets the application
        font and sets the application stylesheet again, because the
        stylesheet carries the font size too.

    Passed arguments:
        app (QApplication): The application.

    Returned objects:
        None

    Notes:
        The size in the settings is in Windows points. platform_font_pt()
        scales it on macOS so the text is the same size there. Call it after
        the user changes the font in Settings.
    """

    # See build_stylesheet for why this is imported here.
    from pymdwizard.gui.wiz_widget import platform_font_pt

    family, size = get_font_settings()
    app.setFont(QFont(family, platform_font_pt(size)))
    app.setStyleSheet(build_stylesheet())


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
        3. Applies the font and the stylesheet (apply_font). If the
           stylesheet cannot be read, a warning is logged and the rest of
           the theme still applies.

    Notes:
        Call once at startup, after the settings are migrated and before
        the first window is built. Use apply_font() for a font change.
    """

    # The style comes first because setting a style resets the palette.
    app.setStyle(STYLE_NAME)
    app.setPalette(build_palette())
    apply_font(app)
