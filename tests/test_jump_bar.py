"""Unittests for gui.jump_bar"""
import pytest
from PyQt5.QtCore import QRect, QSize
from PyQt5.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLineEdit,
    QScrollArea,
    QSpacerItem,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from pymdwizard.gui import jump_bar
from pymdwizard.gui.card_columns import CardColumns
from pymdwizard.gui.jump_bar import FlowLayout, JumpBar

LABELS = ["Citation", "Description", "Keywords", "Contact", "Constraints"]


def _card(title, height):
    card = QGroupBox(title)
    layout = QVBoxLayout(card)
    field = QLineEdit(title)
    field.setFixedHeight(height)
    layout.addWidget(field)
    return card


class Page:
    """A page the way the real ones are built: the jump bar above a scroll
    area that holds the cards, and a filler at the end to set the length."""

    def __init__(self, qtbot, heights, filler=0, two_columns=False, height=500):
        self.cards = [_card(LABELS[i % len(LABELS)] + str(i), h) for i, h in enumerate(heights)]
        self.content = QWidget()
        content_layout = QVBoxLayout(self.content)
        if two_columns:
            self.columns = CardColumns(self.cards, two_column_min=100)
            self.columns.set_columns(2)
            content_layout.addWidget(self.columns)
        else:
            self.columns = None
            for card in self.cards:
                content_layout.addWidget(card)
        self.filler = QWidget()
        self.filler.setFixedHeight(filler)
        content_layout.addWidget(self.filler)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(self.content)

        self.page = QWidget()
        qtbot.addWidget(self.page)
        layout = QVBoxLayout(self.page)
        layout.setContentsMargins(0, 0, 0, 0)
        self.jump = JumpBar(
            self.scroll, [(card.title(), card) for card in self.cards]
        )
        layout.addWidget(self.jump)
        layout.addWidget(self.scroll)
        self.page.resize(700, height)
        self.page.show()
        qtbot.wait(60)

    @property
    def bar(self):
        return self.scroll.verticalScrollBar()

    def top(self, card):
        return card.mapTo(self.content, card.rect().topLeft()).y()

    def shown(self):
        return not self.jump.isHidden()


def _settle(qtbot, page):
    qtbot.wait(120)
    page.jump.refresh()


# ---------------------------------------------------------------------------
# The flow layout
# ---------------------------------------------------------------------------

def _flow(qtbot, labels, width):
    holder = QWidget()
    qtbot.addWidget(holder)
    layout = FlowLayout(holder, 8, 8)
    layout.setContentsMargins(0, 0, 0, 0)
    buttons = []
    for label in labels:
        button = QToolButton(holder)
        button.setText(label)
        layout.addWidget(button)
        buttons.append(button)
    holder.resize(width, layout.heightForWidth(width))
    holder.show()
    layout.setGeometry(QRect(0, 0, width, layout.heightForWidth(width)))
    return holder, layout, buttons


def test_flow_layout_keeps_buttons_on_one_row_when_there_is_room(qtbot):
    holder, _, buttons = _flow(qtbot, LABELS, 2000)
    assert len({button.y() for button in buttons}) == 1


def test_flow_layout_wraps_onto_more_rows_when_narrow(qtbot):
    # The width comes from the buttons, not a number of pixels, because their
    # size depends on the fonts of the machine the test runs on. Room for the
    # widest button and a little more is room for one button per row.
    probe_holder, _, probe = _flow(qtbot, LABELS, 2000)
    widest = max(button.sizeHint().width() for button in probe)
    width = widest + 10

    holder, _, buttons = _flow(qtbot, LABELS, width)

    assert len({button.y() for button in buttons}) > 1
    # No button sticks out of the layout on the right.
    assert all(button.x() + button.width() <= width for button in buttons)


def test_flow_layout_needs_more_height_when_narrower(qtbot):
    holder, layout, _ = _flow(qtbot, LABELS, 2000)
    assert layout.heightForWidth(150) > layout.heightForWidth(2000)


def test_flow_layout_never_asks_for_more_width_than_its_widest_button(qtbot):
    """This is why the bar cannot make the window wider than 1300 px."""
    holder, layout, buttons = _flow(qtbot, LABELS * 4, 3000)
    widest = max(button.sizeHint().width() for button in buttons)
    assert layout.minimumSize().width() <= widest


def test_flow_layout_skips_a_hidden_button(qtbot):
    holder, layout, buttons = _flow(qtbot, LABELS, 2000)
    buttons[1].hide()
    layout.setGeometry(QRect(0, 0, 2000, 40))
    assert buttons[2].x() == buttons[0].x() + buttons[0].width() + 8


# ---------------------------------------------------------------------------
# When the bar is shown
# ---------------------------------------------------------------------------

def test_a_long_page_with_many_cards_shows_the_bar(qtbot):
    page = Page(qtbot, [80] * 5, filler=1500)
    assert page.shown()


def test_a_short_page_hides_the_bar(qtbot):
    page = Page(qtbot, [20] * 5, filler=0, height=900)
    assert not page.shown()


def test_a_long_page_with_three_cards_hides_the_bar(qtbot):
    """More than three cards are needed, however long the page is."""
    page = Page(qtbot, [80] * 3, filler=2000)
    assert not page.shown()


def test_four_cards_are_enough(qtbot):
    page = Page(qtbot, [80] * 4, filler=2000)
    assert page.shown()


def test_hiding_a_card_can_take_the_bar_below_four_entries(qtbot):
    page = Page(qtbot, [80] * 4, filler=2000)
    assert page.shown()

    page.cards[1].hide()
    _settle(qtbot, page)

    assert not page.shown()
    assert page.jump.buttons[1].isHidden()


def test_a_hidden_card_has_no_button(qtbot):
    page = Page(qtbot, [80] * 5, filler=2000)
    page.cards[2].hide()
    _settle(qtbot, page)

    assert [i for i, b in enumerate(page.jump.buttons) if b.isHidden()] == [2]
    assert page.shown()


def test_the_bar_follows_the_length_of_the_page_in_both_directions(qtbot):
    page = Page(qtbot, [60] * 5, filler=0, height=500)
    assert not page.shown()

    page.filler.setFixedHeight(3000)
    _settle(qtbot, page)
    assert page.shown()

    page.filler.setFixedHeight(0)
    _settle(qtbot, page)
    assert not page.shown()


def test_the_bar_is_shown_from_one_and_a_half_times_the_visible_height(qtbot):
    """Just under the threshold the bar is hidden, just over it is shown."""
    page = Page(qtbot, [40] * 5, filler=0, height=500)
    page_step = page.bar.pageStep()
    assert page_step > 0
    used = page.content.layout().sizeHint().height()    # the cards, no filler

    def content_for_ratio(ratio):
        return max(0, int(ratio * page_step) - used)

    page.filler.setFixedHeight(content_for_ratio(1.4))
    _settle(qtbot, page)
    assert not page.shown()

    page.filler.setFixedHeight(content_for_ratio(1.7))
    _settle(qtbot, page)
    assert page.shown()


def test_the_bar_does_not_flicker_between_the_two_thresholds(qtbot):
    """Showing the bar makes the visible area shorter. A page in between must
    keep the state it is in, and not switch on every check."""
    page = Page(qtbot, [40] * 5, filler=3000, height=500)
    assert page.shown()

    states = []
    for _ in range(6):
        page.jump.update_visibility()
        qtbot.wait(30)
        states.append(page.shown())

    assert states == [True] * 6


def test_needs_a_bar_is_false_without_a_visible_area(qtbot):
    page = Page(qtbot, [40] * 5, filler=0)
    page.scroll.verticalScrollBar().setPageStep(0)
    assert not page.jump.needs_a_bar()


# ---------------------------------------------------------------------------
# Scrolling to a card
# ---------------------------------------------------------------------------

def test_a_button_scrolls_its_card_to_the_top(qtbot):
    page = Page(qtbot, [150] * 5, filler=3000)

    page.jump.buttons[2].click()

    wanted = page.top(page.cards[2]) - jump_bar.JUMP_MARGIN
    assert page.bar.value() == min(wanted, page.bar.maximum())
    assert page.jump.current_index() == 2


def test_the_first_button_scrolls_back_to_the_top(qtbot):
    page = Page(qtbot, [150] * 5, filler=3000)
    page.jump.buttons[3].click()

    page.jump.buttons[0].click()

    # The first card is at the top (less the margin kept above a card). Its own
    # distance from the top of the page depends on the style in use, which an
    # earlier test may have left applied.
    assert page.bar.value() == max(0, page.top(page.cards[0]) - jump_bar.JUMP_MARGIN)
    assert page.jump.current_index() == 0


def test_a_clicked_button_stays_highlighted_when_the_page_cannot_scroll_that_far(qtbot):
    """The last cards cannot reach the top when the page ends first."""
    page = Page(qtbot, [150] * 5, filler=0, height=400)
    page.filler.setFixedHeight(800)
    _settle(qtbot, page)

    page.jump.buttons[4].click()
    qtbot.wait(150)

    assert page.jump.current_index() == 4


def test_scrolling_by_hand_highlights_the_card_in_view(qtbot):
    page = Page(qtbot, [200] * 5, filler=3000)

    page.bar.setValue(page.top(page.cards[2]))
    qtbot.waitUntil(lambda: page.jump.current_index() == 2, timeout=2000)

    page.bar.setValue(page.top(page.cards[1]))
    qtbot.waitUntil(lambda: page.jump.current_index() == 1, timeout=2000)


def test_the_page_starts_with_the_first_card_highlighted(qtbot):
    page = Page(qtbot, [200] * 5, filler=3000)
    assert page.jump.current_index() == 0


def test_the_end_of_the_page_highlights_the_last_card(qtbot):
    page = Page(qtbot, [200] * 5, filler=0)
    page.filler.setFixedHeight(100)
    _settle(qtbot, page)

    page.bar.setValue(page.bar.maximum())
    qtbot.waitUntil(lambda: page.jump.current_index() == 4, timeout=2000)


def test_a_hidden_card_is_never_highlighted(qtbot):
    page = Page(qtbot, [200] * 5, filler=3000)
    page.cards[1].hide()
    _settle(qtbot, page)

    page.bar.setValue(page.top(page.cards[2]) - 5)
    qtbot.wait(150)

    assert page.jump.current_index() != 1


def test_the_bar_moves_and_hides_nothing_on_the_page(qtbot):
    page = Page(qtbot, [200] * 5, filler=3000)
    before = [(card.isVisible(), card.parentWidget()) for card in page.cards]

    page.jump.buttons[3].click()
    page.jump.buttons[0].click()

    assert [(card.isVisible(), card.parentWidget()) for card in page.cards] == before


# ---------------------------------------------------------------------------
# Two columns
# ---------------------------------------------------------------------------

def _two_column_page(qtbot):
    # Left column A and B, right column C and D: C is as high as A, D is
    # lower than B.
    page = Page(qtbot, [100, 300, 200, 200], filler=2500, two_columns=True)
    left = page.columns.cards_in_column(0)
    right = page.columns.cards_in_column(1)
    assert left == page.cards[:2] and right == page.cards[2:], "unexpected split"
    return page


def test_two_columns_highlight_the_earlier_card_when_tops_are_equal(qtbot):
    page = _two_column_page(qtbot)
    assert page.top(page.cards[0]) == page.top(page.cards[2])

    page.bar.setValue(0)
    page.jump.update_current()

    assert page.jump.current_index() == 0


def test_two_columns_highlight_the_card_with_the_lowest_top_above_the_view(qtbot):
    """With two columns the card tops are not in page order: the fourth card
    is further down than the second, and is the one in view when the page is
    scrolled to it."""
    page = _two_column_page(qtbot)
    assert page.top(page.cards[3]) > page.top(page.cards[1])

    page.bar.setValue(page.top(page.cards[3]))
    qtbot.waitUntil(lambda: page.jump.current_index() == 3, timeout=2000)

    page.bar.setValue(page.top(page.cards[1]))
    qtbot.waitUntil(lambda: page.jump.current_index() == 1, timeout=2000)


def test_two_columns_scroll_to_a_card_in_the_right_column(qtbot):
    page = _two_column_page(qtbot)

    page.jump.buttons[3].click()

    assert page.bar.value() == page.top(page.cards[3]) - jump_bar.JUMP_MARGIN
    assert page.jump.current_index() == 3


# ---------------------------------------------------------------------------
# The buttons
# ---------------------------------------------------------------------------

def test_buttons_are_checkable_and_named_for_screen_readers(qtbot):
    page = Page(qtbot, [80] * 5, filler=1500)

    for button, card in zip(page.jump.buttons, page.cards):
        assert button.isCheckable()
        assert button.text() == card.title()
        assert button.accessibleName() == "Go to " + card.title()
        assert button.property("class") == "jump"


def test_only_one_button_is_highlighted(qtbot):
    page = Page(qtbot, [80] * 5, filler=1500)
    page.jump.buttons[3].click()

    assert [b.isChecked() for b in page.jump.buttons] == [False, False, False, True, False]


def test_a_long_row_of_buttons_does_not_widen_the_page(qtbot):
    labels = ["A fairly long card title number %d" % n for n in range(14)]
    cards = [_card(label, 60) for label in labels]
    scroll = QScrollArea()
    qtbot.addWidget(scroll)
    bar = JumpBar(scroll, [(label, card) for label, card in zip(labels, cards)])

    widest = max(button.sizeHint().width() for button in bar.buttons)
    assert bar.minimumSizeHint().width() <= widest + 4

def _bar_in_a_stack(qtbot, width, height=700):
    """The bar above a scroll area, inside a stacked widget the way the pages
    are. A stacked widget passes no height for width on to its parent."""
    labels = ["A fairly long card title number %d" % n for n in range(14)]
    cards = [_card(label, 60) for label in labels]
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    content = QWidget()
    content_layout = QVBoxLayout(content)
    for card in cards:
        content_layout.addWidget(card)
    scroll.setWidget(content)
    bar = JumpBar(scroll, list(zip(labels, cards)))
    page = QWidget()
    layout = QVBoxLayout(page)
    layout.addWidget(bar)
    layout.addWidget(scroll)
    stack = QStackedWidget()
    stack.addWidget(page)
    qtbot.addWidget(stack)
    stack.resize(width, height)
    stack.show()
    qtbot.wait(60)
    return bar, scroll, stack


@pytest.mark.parametrize("width", [500, 900, 1500])
def test_the_bar_is_as_tall_as_its_rows_in_a_stacked_page(qtbot, width):
    """It must not take a share of the spare height (it did, 395 px for a
    two-row bar, when the layout used the size hint of one button per row)."""
    bar, scroll, stack = _bar_in_a_stack(qtbot, width)

    assert bar.height() == bar.heightForWidth(bar.width())
    # No height is left unused between the bar and the scroll area.
    assert scroll.height() >= stack.height() - bar.height() - 40


def test_the_bar_gets_shorter_when_the_window_gets_wider(qtbot):
    bar, _scroll, stack = _bar_in_a_stack(qtbot, 500)
    narrow = bar.height()

    stack.resize(1500, 700)
    qtbot.waitUntil(lambda: bar.height() < narrow, timeout=2000)

def _page_with_nested_scroll_area(qtbot):
    """A header, then a horizontal layout that holds the scroll area, the way
    the .ui pages are built."""
    page = QWidget()
    qtbot.addWidget(page)
    layout = QVBoxLayout(page)
    layout.addWidget(QLineEdit("header"))
    row = QHBoxLayout()
    scroll = QScrollArea()
    row.addWidget(scroll)
    layout.addLayout(row)
    card = _card("Card", 60)
    return page, layout, scroll, [("Card", card)]


def test_add_jump_bar_puts_the_bar_above_the_item_that_holds_the_scroll_area(qtbot):
    page, layout, scroll, entries = _page_with_nested_scroll_area(qtbot)

    bar = jump_bar.add_jump_bar(layout, scroll, entries, parent=page, margins=(1, 2, 3, 4))

    assert layout.indexOf(bar) == 1
    assert layout.itemAt(2).layout() is not None
    assert (bar.contentsMargins().left(), bar.contentsMargins().top()) == (1, 2)


def test_add_jump_bar_rejects_a_scroll_area_that_is_not_in_the_layout(qtbot):
    page, layout, _scroll, entries = _page_with_nested_scroll_area(qtbot)

    with pytest.raises(ValueError):
        jump_bar.add_jump_bar(layout, QScrollArea(), entries, parent=page)
