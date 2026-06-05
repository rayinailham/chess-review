import asyncio
import io
import uuid

import chess
import chess.pgn
from sqlalchemy.orm import Session

from .coach import explain_move
from .models import MoveAnalysis, Review
from .openings import identify_opening
from .stockfish import StockfishAnalyzer


LABELS = [(10, "best"), (25, "excellent"), (50, "good"), (100, "inaccuracy"), (250, "mistake")]


def label_for_loss(loss: int | None) -> str | None:
    if loss is None:
        return None
    if loss >= 5000:
        return "blunder"
    for max_loss, label in LABELS:
        if loss <= max_loss:
            return label
    return "blunder"


def phase_for(board: chess.Board, ply: int, out_of_book_ply: int) -> str:
    pieces = len(board.piece_map())
    queens = bool(board.pieces(chess.QUEEN, chess.WHITE) or board.pieces(chess.QUEEN, chess.BLACK))
    if ply <= min(20, max(out_of_book_ply, 0) + 2):
        return "opening"
    if pieces <= 10 or (not queens and pieces <= 14):
        return "endgame"
    return "middlegame"


def parse_game(pgn: str) -> tuple[chess.pgn.Game, list[str]]:
    game = chess.pgn.read_game(io.StringIO(pgn))
    if game is None:
        raise ValueError("Invalid PGN: no game found")
    board = game.board()
    sans = []
    for move in game.mainline_moves():
        if move not in board.legal_moves:
            raise ValueError(f"Invalid move at ply {len(sans) + 1}")
        sans.append(board.san(move))
        board.push(move)
    if not sans:
        raise ValueError("Invalid PGN: no moves found")
    return game, sans


async def run_review(review_id: uuid.UUID, db_factory) -> None:
    db: Session = db_factory()
    engine: StockfishAnalyzer | None = None
    try:
        review = db.get(Review, review_id)
        if review is None:
            return
        review.status = "running"
        db.commit()

        game, sans = parse_game(review.pgn)
        opening = identify_opening(sans)
        review.opening = opening
        db.commit()

        pov = chess.WHITE if review.pov == "white" else chess.BLACK
        board = game.board()
        moves = list(game.mainline_moves())
        engine = StockfishAnalyzer()
        selected_losses: list[int] = []
        critical_payloads: list[tuple[int, dict]] = []

        for index, move in enumerate(moves, start=1):
            color = board.turn
            san = board.san(move)
            fen_before = board.fen()
            best_lines = engine.analyse(board, pov)
            best_eval = best_lines[0]["eval_cp"] if best_lines else None
            played_eval = engine.eval_after_move(board, move, pov)
            loss = None
            label = None
            if color == pov and best_eval is not None:
                loss = max(0, best_eval - played_eval)
                label = label_for_loss(loss)
                selected_losses.append(loss)
            board.push(move)
            phase = phase_for(board, index, opening.get("matched_plies", 0))
            row = MoveAnalysis(
                review_id=review.id,
                ply=index,
                move_number=(index + 1) // 2,
                color="white" if color == chess.WHITE else "black",
                san=san,
                uci=move.uci(),
                fen_before=fen_before,
                fen_after=board.fen(),
                phase=phase,
                label=label,
                eval_cp=played_eval,
                best_eval_cp=best_eval,
                loss_cp=loss,
                best_lines=best_lines,
            )
            db.add(row)
            db.flush()
            if label in {"inaccuracy", "mistake", "blunder"} and len(critical_payloads) < 8:
                critical_payloads.append(
                    (
                        row.id,
                        {
                            "pov": review.pov,
                            "level": review.level,
                            "move": san,
                            "ply": index,
                            "phase": phase,
                            "label": label,
                            "loss_cp": loss,
                            "fen_before": fen_before,
                            "best_lines": best_lines,
                        },
                    )
                )
            review.progress = round(index / len(moves) * 90)
            db.commit()

        for row_id, payload in critical_payloads:
            row = db.get(MoveAnalysis, row_id)
            if row is not None:
                try:
                    row.explanation = await explain_move(payload)
                except Exception as exc:
                    row.explanation = f"LLM explanation unavailable: {exc}"
                db.commit()

        avg_loss = round(sum(selected_losses) / len(selected_losses)) if selected_losses else 0
        accuracy = max(0, min(100, round(100 - avg_loss / 3)))
        review.summary = {
            "accuracy": accuracy,
            "average_loss_cp": avg_loss,
            "opening_principle_score": opening_principle_score(db, review.id, review.pov),
            "critical_count": len(critical_payloads),
        }
        review.progress = 100
        review.status = "completed"
        db.commit()
    except Exception as exc:
        review = db.get(Review, review_id)
        if review is not None:
            review.status = "failed"
            review.error = str(exc)
            db.commit()
    finally:
        if engine is not None:
            engine.close()
        db.close()


def opening_principle_score(db: Session, review_id: uuid.UUID, pov: str) -> int:
    rows = (
        db.query(MoveAnalysis)
        .filter(MoveAnalysis.review_id == review_id, MoveAnalysis.color == pov, MoveAnalysis.phase == "opening")
        .order_by(MoveAnalysis.ply)
        .all()
    )
    score = 100
    score -= sum(15 for row in rows if row.label in {"mistake", "blunder"})
    score -= sum(8 for row in rows if row.label == "inaccuracy")
    return max(0, score)


def run_review_sync(review_id: uuid.UUID, db_factory) -> None:
    asyncio.run(run_review(review_id, db_factory))
