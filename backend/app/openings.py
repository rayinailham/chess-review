import chess.pgn


ECO_LINES = [
    {"eco": "B20", "name": "Sicilian Defense", "moves": "1. e4 c5"},
    {"eco": "C20", "name": "King's Pawn Game", "moves": "1. e4 e5"},
    {"eco": "C50", "name": "Italian Game", "moves": "1. e4 e5 2. Nf3 Nc6 3. Bc4"},
    {"eco": "C60", "name": "Ruy Lopez", "moves": "1. e4 e5 2. Nf3 Nc6 3. Bb5"},
    {"eco": "D00", "name": "Queen's Pawn Game", "moves": "1. d4 d5"},
    {"eco": "D06", "name": "Queen's Gambit", "moves": "1. d4 d5 2. c4"},
    {"eco": "E00", "name": "Queen's Pawn Game", "moves": "1. d4 Nf6"},
    {"eco": "A40", "name": "Modern Defense", "moves": "1. d4 g6"},
    {"eco": "A00", "name": "Uncommon Opening", "moves": "1. g4"},
]


def _line_sans(line: str) -> list[str]:
    game = chess.pgn.read_game(__import__("io").StringIO(line))
    if game is None:
        return []
    board = game.board()
    sans: list[str] = []
    for move in game.mainline_moves():
        sans.append(board.san(move))
        board.push(move)
    return sans


OPENINGS = [{**entry, "sans": _line_sans(entry["moves"])} for entry in ECO_LINES]


def identify_opening(game_sans: list[str]) -> dict:
    best = None
    for opening in OPENINGS:
        sans = opening["sans"]
        if sans and game_sans[: len(sans)] == sans and (best is None or len(sans) > len(best["sans"])):
            best = opening
    if best is None:
        return {"eco": None, "name": "Unknown opening", "matched_plies": 0, "out_of_book": True, "continuations": []}
    continuations = []
    for opening in OPENINGS:
        sans = opening["sans"]
        if sans[: len(game_sans)] == game_sans and len(sans) > len(game_sans):
            continuations.append({"san": sans[len(game_sans)], "eco": opening["eco"], "name": opening["name"]})
    return {
        "eco": best["eco"],
        "name": best["name"],
        "matched_plies": len(best["sans"]),
        "out_of_book": len(game_sans) > len(best["sans"]),
        "continuations": continuations[:8],
    }
