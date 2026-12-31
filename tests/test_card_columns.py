"""Unittests for gui.card_columns"""
import pytest
from PyQt5.QtWidgets import QGroupBox, QLineEdit, QVBoxLayout

from pymdwizard.gui import card_columns
from pymdwizard.gui.card_columns import CardColumns, split_point


def _make_cards(heights):
    """Cards in page order: a group box with a text field of a given height."""
    cards = []
    for number, height in enumerate(heights):
        card = QGroupBox("Card %d" % number)
        card.setObjectName("fgdc_card_%d" % number)
        layout = QVBoxLayout(card)
        field = QLineEdit("value %d" % number, card)
        field.setObjectName("field_%d" % number)
        field.setFixedHeight(height)
        layout.addWidget(field)
        cards.append(card)
    return cards


@pytest.fixture
def columns(qtbot):
    cards = _make_cards([60, 120, 80, 200, 90, 60])
    widget = CardColumns(cards)
    qtbot.addWidget(widget)
    widget.resize(800, 600)
    widget.show()
    return widget


def _resize_and_wait(qtbot, widget, width, expected):
    widget.resize(width, 600)
    qtbot.waitUntil(lambda: widget.column_count == expected, timeout=2000)


# ---------------------------------------------------------------------------
# Where the cards are split
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "heights, expected",
    [
        ([], 0),
        ([50], 1),
        ([50, 50], 1),
        ([10, 10, 10, 10], 2),
        ([100, 10, 10, 10], 1),
        ([10, 10, 10, 100], 3),
        ([30, 40, 50, 60, 70, 80], 4),
    ],
)
def test_split_point_balances_the_columns_in_page_order(heights, expected):
    assert split_point(heights) == expected


def test_split_point_always_leaves_a_card_for_each_column():
    for heights in ([1, 1000], [1000, 1], [5, 5, 5]):
        point = split_point(heights)
        assert 1 <= point <= len(heights) - 1


# ---------------------------------------------------------------------------
# The layout
# ---------------------------------------------------------------------------

def test_starts_in_one_column_with_every_card_in_page_order(columns):
    assert columns.column_count == 1
    assert columns.cards_in_column(0) == columns.cards
    assert columns.cards_in_column(1) == []
    assert columns.columns[1].isHidden()


def test_two_columns_keep_page_order(columns):
    columns.set_columns(2)

    left = columns.cards_in_column(0)
    right = columns.cards_in_column(1)

    assert left and right
    assert left + right == columns.cards
    assert not columns.columns[1].isHidden()


def test_a_page_with_one_card_keeps_it_in_the_left_column(qtbot):
    widget = CardColumns(_make_cards([80]))
    qtbot.addWidget(widget)

    widget.set_columns(2)

    assert len(widget.cards_in_column(0)) == 1
    assert widget.cards_in_column(1) == []


def test_set_columns_rejects_other_counts(columns):
    with pytest.raises(ValueError):
        columns.set_columns(3)
    with pytest.raises(ValueError):
        columns.set_columns(0)


def test_setting_the_same_count_changes_nothing(columns, mocker):
    columns.set_columns(2)
    moved = mocker.spy(columns.columns[0].layout(), "addWidget")

    columns.set_columns(2)

    moved.assert_not_called()


# ---------------------------------------------------------------------------
# Following the width
# ---------------------------------------------------------------------------

def test_a_wide_container_uses_two_columns(qtbot, columns):
    _resize_and_wait(qtbot, columns, 1200, 2)


def test_a_narrow_container_uses_one_column(qtbot, columns):
    _resize_and_wait(qtbot, columns, 1200, 2)
    _resize_and_wait(qtbot, columns, 900, 1)


def test_two_columns_start_at_exactly_the_minimum_width(qtbot, columns):
    _resize_and_wait(qtbot, columns, card_columns.TWO_COLUMN_MIN - 1, 1)
    _resize_and_wait(qtbot, columns, card_columns.TWO_COLUMN_MIN, 2)


def test_two_columns_do_not_flip_back_for_a_small_width_change(qtbot, columns):
    """A scroll bar appearing takes about 15 px. That must not move every
    card back and forth at the threshold."""
    _resize_and_wait(qtbot, columns, card_columns.TWO_COLUMN_MIN, 2)

    columns.resize(card_columns.TWO_COLUMN_MIN - 15, 600)
    qtbot.wait(100)
    assert columns.column_count == 2

    _resize_and_wait(qtbot, columns, card_columns.TWO_COLUMN_MIN - 40, 1)


def test_one_column_does_not_switch_early(qtbot, columns):
    columns.resize(card_columns.TWO_COLUMN_MIN - 10, 600)
    qtbot.wait(100)
    assert columns.column_count == 1


# ---------------------------------------------------------------------------
# A card that is too wide for half the width
# ---------------------------------------------------------------------------

def test_narrow_cards_leave_the_threshold_at_the_minimum(columns):
    assert columns.two_column_threshold() == card_columns.TWO_COLUMN_MIN


def test_a_wide_card_raises_the_threshold(columns):
    columns.cards[1].setMinimumWidth(700)

    assert columns.two_column_threshold() == 2 * 700 + card_columns.GAP


def test_a_wide_card_keeps_the_page_in_one_column_until_two_fit(qtbot, columns):
    columns.cards[1].setMinimumWidth(700)
    threshold = columns.two_column_threshold()

    _resize_and_wait(qtbot, columns, card_columns.TWO_COLUMN_MIN + 100, 1)
    qtbot.wait(100)
    assert columns.column_count == 1

    _resize_and_wait(qtbot, columns, threshold, 2)


def test_no_card_is_narrower_than_its_minimum_in_two_columns(qtbot, columns):
    columns.cards[1].setMinimumWidth(700)

    _resize_and_wait(qtbot, columns, columns.two_column_threshold(), 2)

    for card in columns.cards:
        assert card.width() >= card.minimumWidth()


def test_a_hidden_wide_card_is_not_counted(columns):
    columns.cards[1].setMinimumWidth(700)
    columns.cards[1].hide()

    assert columns.two_column_threshold() == card_columns.TWO_COLUMN_MIN


def test_a_card_that_grows_wide_moves_the_page_back_to_one_column(qtbot, columns):
    _resize_and_wait(qtbot, columns, 1200, 2)

    columns.cards[1].setMinimumWidth(700)

    qtbot.waitUntil(lambda: columns.column_count == 1, timeout=2000)


# ---------------------------------------------------------------------------
# Cards survive
# ---------------------------------------------------------------------------

def test_cards_are_the_same_objects_after_resizing_back_and_forth(qtbot, columns):
    before = list(columns.cards)
    names = [card.objectName() for card in before]

    for width, count in [(1300, 2), (800, 1), (1300, 2), (800, 1)]:
        _resize_and_wait(qtbot, columns, width, count)

    assert columns.cards == before
    assert [card.objectName() for card in columns.cards] == names
    assert all(card is not None for card in columns.cards)


def test_values_typed_in_cards_survive_a_resize(qtbot, columns):
    for number, card in enumerate(columns.cards):
        card.findChild(QLineEdit, "field_%d" % number).setText("typed %d" % number)

    _resize_and_wait(qtbot, columns, 1300, 2)
    _resize_and_wait(qtbot, columns, 800, 1)

    for number, card in enumerate(columns.cards):
        field = card.findChild(QLineEdit, "field_%d" % number)
        assert field.text() == "typed %d" % number


def test_every_card_is_in_exactly_one_column(qtbot, columns):
    for width, count in [(1300, 2), (800, 1)]:
        _resize_and_wait(qtbot, columns, width, count)
        shown = columns.cards_in_column(0) + columns.cards_in_column(1)
        assert sorted(card.objectName() for card in shown) == sorted(
            card.objectName() for card in columns.cards
        )


def test_the_tab_order_stays_in_page_order(qtbot, columns):
    """Moving a card between columns must not change the focus chain."""

    def chain():
        fields = [
            card.findChild(QLineEdit, "field_%d" % number)
            for number, card in enumerate(columns.cards)
        ]
        order = []
        widget = fields[0]
        for _ in range(200):
            if widget in fields and widget.objectName() not in order:
                order.append(widget.objectName())
            widget = widget.nextInFocusChain()
        return order

    before = chain()
    _resize_and_wait(qtbot, columns, 1300, 2)
    after = chain()

    assert before == after == ["field_%d" % n for n in range(6)]


# ---------------------------------------------------------------------------
# Full width cards
# ---------------------------------------------------------------------------


@pytest.fixture
def with_full_width(qtbot):
    cards = _make_cards([60, 120, 80, 200, 90, 60])
    widget = CardColumns(cards, full_width=[cards[-1]])
    qtbot.addWidget(widget)
    widget.resize(800, 600)
    widget.show()
    return widget


def test_a_full_width_card_is_in_neither_column(with_full_width):
    widget = with_full_width
    last = widget.cards[-1]
    widget.set_columns(2)
    assert last not in widget.cards_in_column(0) + widget.cards_in_column(1)
    assert widget.cards_in_column(0) + widget.cards_in_column(1) == widget.cards[:-1]
    assert widget.bottom.isAncestorOf(last)


def test_a_full_width_card_is_below_the_columns_and_as_wide_as_the_page(
        qtbot, with_full_width):
    widget = with_full_width
    _resize_and_wait(qtbot, widget, 1400, 2)
    qtbot.wait(50)
    last = widget.cards[-1]
    top_left = last.mapTo(widget, last.rect().topLeft())
    assert top_left.y() >= widget.flow.geometry().bottom()
    assert top_left.x() == 0
    assert last.width() == widget.width()


def test_a_full_width_card_is_after_the_other_cards_in_one_column(
        qtbot, with_full_width):
    widget = with_full_width
    qtbot.wait(50)
    ys = [card.mapTo(widget, card.rect().topLeft()).y() for card in widget.cards]
    assert ys == sorted(ys)


def test_a_wide_full_width_card_does_not_raise_the_two_column_threshold(
        with_full_width):
    widget = with_full_width
    widget.cards[-1].setMinimumWidth(1200)
    assert widget.two_column_threshold() == widget.two_column_min


def test_full_width_cards_must_be_the_first_or_the_last_cards(qtbot):
    cards = _make_cards([60, 60, 60, 60])
    with pytest.raises(ValueError):
        CardColumns(cards, full_width=[cards[1]])
    with pytest.raises(ValueError):
        CardColumns(cards, full_width=[cards[0], cards[2]])


@pytest.fixture
def with_first_full_width(qtbot):
    cards = _make_cards([300, 60, 120, 80])
    widget = CardColumns(cards, full_width=[cards[0]])
    qtbot.addWidget(widget)
    widget.resize(800, 600)
    widget.show()
    return widget


def test_a_first_full_width_card_is_in_neither_column(with_first_full_width):
    widget = with_first_full_width
    first = widget.cards[0]
    widget.set_columns(2)
    assert first not in widget.cards_in_column(0) + widget.cards_in_column(1)
    assert (widget.cards_in_column(0) + widget.cards_in_column(1)
            == widget.cards[1:])
    assert widget.top.isAncestorOf(first)
    assert widget.bottom.isHidden()


def test_a_first_full_width_card_is_above_the_columns_and_as_wide_as_the_page(
        qtbot, with_first_full_width):
    widget = with_first_full_width
    _resize_and_wait(qtbot, widget, 1400, 2)
    qtbot.wait(50)
    first = widget.cards[0]
    top_left = first.mapTo(widget, first.rect().topLeft())
    assert top_left.y() == 0
    assert top_left.x() == 0
    assert first.width() == widget.width()
    assert first.geometry().bottom() <= widget.flow.geometry().top()


def test_first_and_last_cards_can_both_be_full_width(qtbot):
    cards = _make_cards([60, 60, 60, 60])
    widget = CardColumns(cards, full_width=[cards[0], cards[-1]])
    qtbot.addWidget(widget)
    assert widget.top_cards == [cards[0]]
    assert widget.flow_cards == cards[1:3]
    assert widget.bottom_cards == [cards[-1]]


def test_without_full_width_cards_the_bottom_row_is_hidden(columns):
    assert columns.full_width == []
    assert columns.bottom.isHidden()