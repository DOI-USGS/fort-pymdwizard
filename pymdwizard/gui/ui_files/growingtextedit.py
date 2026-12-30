#!/usr/bin/python3

import math

from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

from pymdwizard.gui.ui_files.spellinghighlighter import Highlighter


class GrowingTextEdit(QPlainTextEdit):
    """
    Custom QPlainTextEdit Widget that resizes
    to fit the contents dynamically
    """

    def __init__(self, *args, **kwargs):
        super(GrowingTextEdit, self).__init__(*args, **kwargs)
        self.document().contentsChanged.connect(self.sizeChange)
        self.highlighter = Highlighter(self.document())
        self.heightMin = 45
        self.heightMax = 300

        self.setFixedHeight(self.heightMin)

    def resizeEvent(self, e):
        super(GrowingTextEdit, self).resizeEvent(e)
        self.sizeChange()

    def showEvent(self, e):
        """
        Recomputes the scroll range once the box is visible.

        A box filled before it is shown (a record loaded on a hidden page)
        gets its scroll range while Qt does not yet count it as visible, so
        QPlainTextEdit uses its fallback (every line but one scrollable) and
        shows a scroll bar on text that fits. QPlainTextEdit recomputes the
        range when the document layout reports a new size, so the size is
        reported again here.
        """
        super(GrowingTextEdit, self).showEvent(e)
        layout = self.document().documentLayout()
        layout.documentSizeChanged.emit(layout.documentSize())

    def sizeChange(self):
        """
        When the string in this widget is updated resize to contain the
        appropriate number of lines displayed.

        returns: None
        """
        self.setUpdatesEnabled(False)

        # The box is as tall as its text at the current width, so it does not
        # scroll until the text is taller than heightMax. The text height is
        # the pixel height of every block (wrapped lines included) plus the
        # document margin above and below.
        document = self.document()
        text_height = 2 * document.documentMargin()
        block = document.begin()
        while block.isValid():
            text_height += self.blockBoundingRect(block).height()
            block = block.next()
        # The border and padding from the stylesheet are the contents
        # margins; 2 px more absorbs rounding, which would otherwise leave a
        # 1 px scroll range on text that just fits.
        margins = self.contentsMargins()
        needed = math.ceil(text_height) + margins.top() + margins.bottom() + 2
        size_hint = min(max(needed, self.heightMin), self.heightMax)
        self.setFixedHeight(size_hint)

        try:
            self.item.setSizeHint(QSize(self.width(), size_hint + 100))
        except Exception:
            pass

        self.setUpdatesEnabled(True)


if __name__ == "__main__":

    import sys

    app = QApplication(sys.argv)
    led = GrowingTextEdit()
    led.show()
    sys.exit(app.exec_())
