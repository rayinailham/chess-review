import chess
import chess.engine

from backend.app.stockfish import MATE_CP, score_to_cp


def test_score_to_cp_centipawn_score_from_pov() -> None:
    score = chess.engine.PovScore(chess.engine.Cp(42), chess.WHITE)

    assert score_to_cp(score, chess.WHITE) == 42
    assert score_to_cp(score, chess.BLACK) == -42


def test_score_to_cp_mate_score() -> None:
    score = chess.engine.PovScore(chess.engine.Mate(2), chess.WHITE)

    assert score_to_cp(score, chess.WHITE) == MATE_CP
    assert score_to_cp(score, chess.BLACK) == -MATE_CP
