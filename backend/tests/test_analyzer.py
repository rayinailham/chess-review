import pytest

from backend.app.analyzer import label_for_loss, parse_game, phase_for


@pytest.mark.parametrize(
    ("loss", "expected"),
    [
        (None, None),
        (0, "best"),
        (10, "best"),
        (11, "excellent"),
        (25, "excellent"),
        (26, "good"),
        (50, "good"),
        (51, "inaccuracy"),
        (100, "inaccuracy"),
        (101, "mistake"),
        (250, "mistake"),
        (251, "blunder"),
        (5000, "blunder"),
    ],
)
def test_label_for_loss_boundaries(loss: int | None, expected: str | None) -> None:
    assert label_for_loss(loss) == expected


def test_parse_game_returns_sans() -> None:
    _, sans = parse_game("1. e4 e5 2. Nf3 Nc6 3. Bb5 *")

    assert sans == ["e4", "e5", "Nf3", "Nc6", "Bb5"]


@pytest.mark.parametrize("pgn", ["", "[Event 'Empty']\n\n*", "not pgn"])
def test_parse_game_rejects_invalid_or_empty_pgn(pgn: str) -> None:
    with pytest.raises(ValueError):
        parse_game(pgn)


def test_phase_for_opening_middlegame_endgame() -> None:
    game, _ = parse_game("1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 4. Ba4 Nf6 5. O-O Be7 *")
    board = game.board()
    moves = list(game.mainline_moves())

    board.push(moves[0])
    assert phase_for(board, ply=1, out_of_book_ply=5) == "opening"

    assert phase_for(board, ply=25, out_of_book_ply=5) == "middlegame"


def test_phase_for_endgame() -> None:
    import chess

    board = chess.Board("8/8/8/8/8/8/4K3/4k3 w - - 0 1")

    assert phase_for(board, ply=30, out_of_book_ply=0) == "endgame"
