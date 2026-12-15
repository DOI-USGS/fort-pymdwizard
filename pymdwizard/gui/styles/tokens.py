#!/usr/bin/env python
# -*- coding: utf8 -*-
"""
The MetadataWizard (pymdwizard) software was developed by the U.S. Geological
Survey Fort Collins Science Center.

License:            CC0 1.0 Universal
                    https://creativecommons.org/publicdomain/zero/1.0/

PURPOSE
------------------------------------------------------------------------------
Named colors for the application theme, and the WCAG contrast pairs they must
satisfy. This is the one place a color is defined. Names say what a color is
for, not what it looks like, so changing the look is a change to a value here.


NOTES
------------------------------------------------------------------------------
The starting values come from the phase 1 prototype (ui-modernization spec,
design.md 3.1). The sidebar, success and warning colors are not used yet; they
are defined here so the contrast test covers them before the widgets that
use them are built.
"""

TOKENS = {
    # Page and surfaces.
    "bg": "#F3F5F7",  # window and page background
    "surface": "#FFFFFF",  # cards, inputs, menus
    "border": "#D3DAE1",  # card edges and dividers (decorative)
    "input_border": "#6F7F8E",  # edges of controls (needs 3:1)
    "text": "#17212B",
    "muted": "#4B5A68",  # hints and secondary text
    "disabled": "#8795A1",  # disabled text (exempt from contrast rules)
    # Accent and focus.
    "accent": "#0A6C80",  # primary actions, selected state
    "accent_hover": "#085A6B",
    "accent_soft": "#E0F1F4",  # hover and selected backgrounds
    "accent_soft_hover": "#C9E6EC",
    "on_accent": "#FFFFFF",  # text on an accent background
    "focus": "#0B5CD5",  # keyboard focus ring
    # States.
    "error": "#B42318",
    "error_bg": "#FEF0EE",
    "error_bg_active": "#FBDAD5",
    "warning": "#8A4B00",
    "warning_bg": "#FFF4DA",
    "success": "#1B6B3C",
    "success_bg": "#E6F4EA",
    "scroll_handle": "#7F8E9C",
    # Sidebar (dark).
    "sidebar": "#14222E",
    "sidebar_hover": "#1B2D3C",
    "sidebar_active_bg": "#223647",
    "sidebar_text": "#D6E0E8",
    "sidebar_accent": "#5CC8D7",
    "sidebar_ok": "#7DDBA3",
    "sidebar_warn": "#F2B84B",
    "sidebar_warn_text": "#14222E",
}

# (foreground token, background token, minimum ratio). 4.5 for text, 3 for
# control edges and graphics (WCAG 2.1 level AA).
CONTRAST_PAIRS = [
    ("text", "surface", 4.5),
    ("text", "bg", 4.5),
    ("muted", "surface", 4.5),
    ("muted", "bg", 4.5),
    ("on_accent", "accent", 4.5),
    ("on_accent", "accent_hover", 4.5),
    ("accent", "surface", 4.5),
    ("accent", "bg", 4.5),
    ("accent", "accent_soft", 4.5),
    ("text", "accent_soft", 4.5),
    ("error", "surface", 4.5),
    ("error", "error_bg", 4.5),
    ("error", "error_bg_active", 4.5),
    ("warning", "warning_bg", 4.5),
    ("success", "success_bg", 4.5),
    ("on_accent", "error", 4.5),
    ("sidebar_text", "sidebar", 4.5),
    ("sidebar_text", "sidebar_active_bg", 4.5),
    ("sidebar_text", "sidebar_hover", 4.5),
    ("on_accent", "sidebar_active_bg", 4.5),
    ("sidebar_warn_text", "sidebar_warn", 4.5),
    ("accent", "accent_soft_hover", 4.5),
    ("sidebar_accent", "sidebar", 3.0),
    ("sidebar_ok", "sidebar", 3.0),
    ("sidebar_warn", "sidebar", 3.0),
    ("sidebar_accent", "sidebar_active_bg", 3.0),
    ("input_border", "surface", 3.0),
    ("input_border", "bg", 3.0),
    ("focus", "surface", 3.0),
    ("focus", "bg", 3.0),
    ("focus", "accent_soft", 3.0),
    ("accent", "surface", 3.0),
    ("error", "error_bg", 3.0),
    ("scroll_handle", "bg", 3.0),
]


def luminance(hex_color):
    """
    Description:
        Relative luminance of a color, as defined by WCAG 2.1.

    Passed arguments:
        hex_color (str): A color such as "#17212B".

    Returned objects:
        float: 0 (black) to 1 (white).
    """

    hex_color = hex_color.lstrip("#")
    red, green, blue = (int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4))

    def linear(channel):
        if channel <= 0.03928:
            return channel / 12.92
        return ((channel + 0.055) / 1.055) ** 2.4

    return 0.2126 * linear(red) + 0.7152 * linear(green) + 0.0722 * linear(blue)


def contrast_ratio(color_a, color_b):
    """
    Description:
        WCAG contrast ratio between two colors.

    Passed arguments:
        color_a (str): A color such as "#17212B".
        color_b (str): A second color.

    Returned objects:
        float: 1 (no contrast) to 21 (black on white).
    """

    lighter, darker = sorted((luminance(color_a), luminance(color_b)),
                             reverse=True)
    return (lighter + 0.05) / (darker + 0.05)
