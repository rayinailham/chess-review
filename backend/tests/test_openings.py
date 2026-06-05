from backend.app.openings import identify_opening


def test_identify_ruy_lopez() -> None:
    opening = identify_opening(["e4", "e5", "Nf3", "Nc6", "Bb5"])
    assert opening["eco"] == "C60"


def test_identify_unknown_opening() -> None:
    opening = identify_opening(["a4", "h5"])

    assert opening == {
        "eco": None,
        "name": "Unknown opening",
        "matched_plies": 0,
        "out_of_book": True,
        "continuations": [],
    }


def test_identify_partial_line_returns_continuations() -> None:
    opening = identify_opening(["e4", "e5", "Nf3", "Nc6"])

    assert opening["eco"] == "C20"
    assert opening["out_of_book"] is True
    assert {item["name"] for item in opening["continuations"]} == {"Italian Game", "Ruy Lopez"}
