import uuid

import chess
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .analyzer import parse_game, run_review_sync
from .db import Base, SessionLocal, engine, ensure_database, get_db
from .models import MoveAnalysis, Review
from .schemas import BranchEvalRequest, ReviewCreate, ReviewCreated, ReviewStatus
from .stockfish import StockfishAnalyzer

app = FastAPI(title="Chess Review")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    ensure_database()
    Base.metadata.create_all(bind=engine)


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.post("/reviews", response_model=ReviewCreated)
def create_review(payload: ReviewCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)) -> ReviewCreated:
    try:
        parse_game(payload.pgn)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"error_code": "invalid_pgn", "message": str(exc)}) from exc
    review = Review(pgn=payload.pgn, pov=payload.pov, level=payload.level)
    db.add(review)
    db.commit()
    background_tasks.add_task(run_review_sync, review.id, SessionLocal)
    return ReviewCreated(review_id=str(review.id), status=review.status)


@app.get("/reviews/{review_id}/status", response_model=ReviewStatus)
def review_status(review_id: uuid.UUID, db: Session = Depends(get_db)) -> ReviewStatus:
    review = db.get(Review, review_id)
    if review is None:
        raise HTTPException(status_code=404, detail="Review not found")
    return ReviewStatus(id=str(review.id), status=review.status, progress=review.progress, error=review.error)


@app.get("/reviews/{review_id}")
def get_review(review_id: uuid.UUID, db: Session = Depends(get_db)) -> dict:
    review = db.get(Review, review_id)
    if review is None:
        raise HTTPException(status_code=404, detail="Review not found")
    moves = db.query(MoveAnalysis).filter(MoveAnalysis.review_id == review.id).order_by(MoveAnalysis.ply).all()
    return {
        "id": str(review.id),
        "status": review.status,
        "progress": review.progress,
        "pov": review.pov,
        "level": review.level,
        "opening": review.opening,
        "summary": review.summary,
        "error": review.error,
        "moves": [
            {
                "ply": move.ply,
                "move_number": move.move_number,
                "color": move.color,
                "san": move.san,
                "uci": move.uci,
                "fen_before": move.fen_before,
                "fen_after": move.fen_after,
                "phase": move.phase,
                "label": move.label,
                "eval_cp": move.eval_cp,
                "best_eval_cp": move.best_eval_cp,
                "loss_cp": move.loss_cp,
                "best_lines": move.best_lines,
                "explanation": move.explanation,
            }
            for move in moves
        ],
    }


@app.post("/eval")
def eval_position(payload: BranchEvalRequest) -> dict:
    try:
        board = chess.Board(payload.fen)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"error_code": "invalid_fen", "message": str(exc)}) from exc
    analyzer = StockfishAnalyzer()
    try:
        return {"fen": payload.fen, "lines": analyzer.analyse(board, board.turn)}
    finally:
        analyzer.close()
