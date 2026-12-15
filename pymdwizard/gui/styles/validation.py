#!/usr/bin/env python
# -*- coding: utf8 -*-
"""
The MetadataWizard (pymdwizard) software was developed by the U.S. Geological
Survey Fort Collins Science Center.

License:            CC0 1.0 Universal
                    https://creativecommons.org/publicdomain/zero/1.0/

PURPOSE
------------------------------------------------------------------------------
Show the validation state of a widget (a problem found by validation, or a
keyword the USGS Thesaurus does not know) as a widget property, not as a
stylesheet set on the widget.

    set_validation(widget, "error")   mark a field
    set_validation(widget, None)      back to the normal look
    get_validation(widget)            the current state, or None


NOTES
------------------------------------------------------------------------------
What each state looks like is defined only in the application stylesheet
(light.qss), through rules such as QLineEdit[validation="error"]. Setting a
stylesheet on a widget replaces any stylesheet the widget had and wins over
the application stylesheet, which is what the old highlighting did.

Qt does not re-evaluate a property selector when the property changes, so the
widget is unpolished and polished again after each change.
"""

# Non-standard python libraries.
try:
    from PyQt5.QtWidgets import QTabWidget
except ImportError as err:
    raise ImportError(err, __file__)

PROPERTY = "validation"

# The states the stylesheet has rules for.
#   error         a problem found by validation
#   warning       a problem that does not make the record invalid
#   active-error  the error the user last went to from the error list
STATES = ("error", "warning", "active-error")


def get_validation(widget):
    """
    Description:
        Returns the validation state of a widget.

    Passed arguments:
        widget (QWidget): The widget.

    Returned objects:
        str or None: One of STATES, or None if the widget is not marked.
    """

    return widget.property(PROPERTY) or None


def set_validation(widget, state):
    """
    Description:
        Sets the validation state of a widget and re-applies its style.

    Passed arguments:
        widget (QWidget): The widget to mark.
        state (str or None): One of STATES, or None to clear the state.

    Returned objects:
        None

    Raises:
        ValueError: If state is not None and not one of STATES. A misspelled
            state would otherwise leave the widget looking normal.

    Notes:
        A QTabWidget also re-applies its tab bar, because the stylesheet
        styles the tab bar by the property of the tab widget.
    """

    if state is not None and state not in STATES:
        raise ValueError("validation state must be one of %r or None, not %r"
                         % (STATES, state))

    # An empty string, not None: Qt removes a dynamic property that is set to
    # an invalid value, and nothing then matches [validation="..."].
    widget.setProperty(PROPERTY, state or "")

    _repolish(widget)
    if isinstance(widget, QTabWidget):
        _repolish(widget.tabBar())


def _repolish(widget):
    """Makes Qt evaluate the stylesheet rules for a widget again."""

    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)
    widget.update()
