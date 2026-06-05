from fastapi.testclient import TestClient

from backend.app import main


client = TestClient(main.app)


def test_health() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"ok": True}


def test_eval_rejects_invalid_fen() -> None:
    response = client.post("/eval", json={"fen": "not a fen"})

    assert response.status_code == 400
    assert response.json()["detail"]["error_code"] == "invalid_fen"


def test_eval_returns_mocked_lines(monkeypatch) -> None:
    class FakeStockfishAnalyzer:
        closed = False

        def analyse(self, board, pov):
            assert board.fen().startswith("rnbqkbnr")
            return [{"eval_cp": 12, "pv": ["e2e4"], "best_move": "e2e4"}]

        def close(self):
            self.closed = True

    monkeypatch.setattr(main, "StockfishAnalyzer", FakeStockfishAnalyzer)

    fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    response = client.post("/eval", json={"fen": fen})

    assert response.status_code == 200
    assert response.json() == {
        "fen": fen,
        "lines": [{"eval_cp": 12, "pv": ["e2e4"], "best_move": "e2e4"}],
    }


def test_create_review_rejects_invalid_pgn() -> None:
    response = client.post("/reviews", json={"pgn": "*", "pov": "white", "level": "intermediate"})

    assert response.status_code == 400
    assert response.json()["detail"]["error_code"] == "invalid_pgn"
