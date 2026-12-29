#!/usr/bin/env python
# -*- coding: utf8 -*-
"""
The MetadataWizard (pymdwizard) software was developed by the U.S. Geological
Survey Fort Collins Science Center.

License:            CC0 1.0 Universal
                    https://creativecommons.org/publicdomain/zero/1.0/

PURPOSE
------------------------------------------------------------------------------
Load an icon from the Lucide SVG files in resources/icons/lucide, drawn in a
color of the theme.

    load_pixmap("tag", color, size)   a QPixmap, for painting
    load_icon("tag")                  a QIcon with a normal and a disabled look

NOTES
------------------------------------------------------------------------------
The SVG files draw with the color "currentColor". It is replaced by the color
asked for before the file is rendered, so one file serves every color and no
image has to be committed for each state. Pixmaps are drawn at the device
pixel ratio of the screen, so they stay sharp on a high resolution display,
and are kept by (name, color, size, ratio).

Only QtSvg is used, which the installer environment already has. A missing or
unreadable icon is logged and gives an empty pixmap, so a missing file can not
stop the application.

The icons are by Lucide (https://lucide.dev), ISC license; the license is in
resources/icons/lucide/LICENSE.txt.
"""

# Standard python libraries.
import logging
import os
import re

# Non-standard python libraries.
try:
    from PyQt5.QtCore import QByteArray, QRectF, Qt
    from PyQt5.QtGui import QGuiApplication, QIcon, QPainter, QPixmap
    from PyQt5.QtSvg import QSvgRenderer
except ImportError as err:
    raise ImportError(err, __file__)

# Custom import/libraries.
try:
    from pymdwizard.core import utils
    from pymdwizard.gui.styles.tokens import TOKENS
except ImportError as err:
    raise ImportError(err, __file__)

logger = logging.getLogger(__name__)

ICON_FOLDER = "icons/lucide"
DEFAULT_SIZE = 20

# An icon name is the file name without ".svg": lower case letters, digits and
# hyphens, so a name can never point outside the icon folder.
_NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")

_cache = {}


def icon_path(name):
    """
    Description:
        Gives the path of the SVG file of an icon.

    Passed arguments:
        name (str): The icon name, such as "tag" or "shield-check".

    Returned objects:
        str: The path of the file. The file may not exist.

    Notes:
        Raises ValueError for a name that is not lower case letters, digits
        and hyphens.
    """

    if not _NAME.fullmatch(str(name)):
        raise ValueError("Not an icon name: %r" % (name,))
    return utils.get_resource_path("%s/%s.svg" % (ICON_FOLDER, name))


def _pixel_ratio():
    screen = QGuiApplication.primaryScreen()
    return screen.devicePixelRatio() if screen is not None else 1.0


def load_pixmap(name, color=None, size=DEFAULT_SIZE):
    """
    Description:
        Renders an icon in one color at one size.

    Passed arguments:
        name (str): The icon name, such as "tag".
        color (str, optional): A color such as "#14222E". Defaults to the
            text color of the theme.
        size (int, optional): Width and height in device independent pixels.

    Returned objects:
        QPixmap: The icon, drawn at the pixel ratio of the screen. An empty
            pixmap if the file is missing or unreadable (a warning is
            logged).

    Notes:
        A QApplication must exist.
    """

    color = color or TOKENS["text"]
    ratio = _pixel_ratio()
    key = (name, color, size, ratio)
    if key in _cache:
        return _cache[key]

    fname = icon_path(name)
    try:
        with open(fname, encoding="utf-8") as svg_file:
            svg = svg_file.read().replace("currentColor", color)
    except (OSError, UnicodeDecodeError) as err:
        logger.warning("Could not read the icon %s (%s).", fname, err)
        return QPixmap()

    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    if not renderer.isValid():
        logger.warning("The icon %s is not a valid SVG file.", fname)
        return QPixmap()

    pixmap = QPixmap(int(size * ratio), int(size * ratio))
    pixmap.fill(Qt.transparent)
    pixmap.setDevicePixelRatio(ratio)
    painter = QPainter(pixmap)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()

    _cache[key] = pixmap
    return pixmap


def load_icon(name, color=None, size=DEFAULT_SIZE):
    """
    Description:
        Makes a QIcon of an icon with a normal and a disabled look.

    Passed arguments:
        name (str): The icon name, such as "tag".
        color (str, optional): The color of the normal look. Defaults to the
            text color of the theme.
        size (int, optional): Width and height in device independent pixels.

    Returned objects:
        QIcon: Drawn in the given color, and in the disabled color of the
            theme when the control is disabled.
    """

    icon = QIcon()
    icon.addPixmap(load_pixmap(name, color, size), QIcon.Normal)
    icon.addPixmap(load_pixmap(name, TOKENS["disabled"], size), QIcon.Disabled)
    return icon


def clear_cache():
    """Forgets the rendered pixmaps (used by tests, and after a screen change)."""

    _cache.clear()
