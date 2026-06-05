import chess
import chess.engine

from .config import settings


MATE_CP = 100000


def score_to_cp(score: chess.engine.PovScore, pov: chess.Color) -> int:
    pov_score = score.pov(pov)
    mate = pov_score.mate()
    if mate is not None:
        return MATE_CP if mate > 0 else -MATE_CP
    return pov_score.score(mate_score=MATE_CP) or 0


class StockfishAnalyzer:
    def __init__(self) -> None:
        self.engine = chess.engine.SimpleEngine.popen_uci(settings.stockfish_path)
        self.engine.configure({"Threads": settings.stockfish_threads, "Hash": settings.stockfish_hash_mb})

    def close(self) -> None:
        self.engine.quit()

    def analyse(self, board: chess.Board, pov: chess.Color, movetime_ms: int | None = None) -> list[dict]:
        limit = chess.engine.Limit(time=(movetime_ms or settings.stockfish_movetime_ms) / 1000)
        infos = self.engine.analyse(board, limit, multipv=settings.stockfish_multipv)
        if isinstance(infos, dict):
            infos = [infos]
        lines = []
        for info in infos:
            pv = info.get("pv", [])
            lines.append(
                {
                    "eval_cp": score_to_cp(info["score"], pov),
                    "pv": [move.uci() for move in pv[:6]],
                    "best_move": pv[0].uci() if pv else None,
                }
            )
        return lines

    def eval_after_move(self, board: chess.Board, move: chess.Move, pov: chess.Color) -> int:
        next_board = board.copy(stack=False)
        next_board.push(move)
        # Side-to-move eval after played move is enough for practical loss estimate.
        return self.analyse(next_board, pov, settings.stockfish_movetime_ms)[0]["eval_cp"]
