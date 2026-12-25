import base64
import html
import inspect
import math
import random
import re
import time
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

import chess
import chess.pgn
import chess.svg
import streamlit as st

try:
    from groq import Groq
    HAS_GROQ = True
except ImportError:
    HAS_GROQ = False

HAS_COMPONENTS_V2 = (
    hasattr(st, "components")
    and hasattr(st.components, "v2")
    and hasattr(st.components.v2, "component")
)

# -----------------------------------------------------------------------------
# Page Configuration
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="ChessPulse AI — Play, Analyze & Learn",
    page_icon="♟️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -----------------------------------------------------------------------------
# Custom Dark-Glassmorphic CSS
# -----------------------------------------------------------------------------
st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(135deg, #070d1d 0%, #0f172a 48%, #131c38 100%);
        color: #f1f5f9;
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0b1224 0%, #111b33 100%);
    }

    /* Hero Banner */
    .cp-hero {
        background: linear-gradient(118deg, #0ea5e9 0%, #6366f1 44%, #ec4899 82%, #f59e0b 100%);
        padding: 1.3rem 1.8rem;
        border-radius: 18px;
        box-shadow: 0 10px 28px rgba(99, 102, 241, 0.28);
        margin-bottom: 1.1rem;
        color: #ffffff;
    }
    .cp-hero h1 {
        margin: 0;
        font-size: 1.9rem;
        font-weight: 800;
        letter-spacing: -0.4px;
        color: #ffffff;
    }
    .cp-hero p {
        margin: 0.3rem 0 0 0;
        font-size: 0.95rem;
        opacity: 0.96;
        color: #ffffff;
    }
    .cp-badges {
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
        margin-top: 0.68rem;
    }
    .cp-pill {
        background: rgba(255, 255, 255, 0.22);
        border: 1px solid rgba(255, 255, 255, 0.35);
        padding: 0.18rem 0.65rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 700;
        color: #ffffff;
    }

    /* Glass Cards */
    .cp-card {
        background: rgba(15, 23, 42, 0.78);
        border: 1px solid rgba(148, 163, 184, 0.24);
        border-radius: 15px;
        padding: 0.92rem 1.12rem;
        margin-bottom: 0.72rem;
        backdrop-filter: blur(10px);
    }
    .cp-status-turn { border-left: 4px solid #38bdf8; }
    .cp-status-check {
        background: rgba(244, 63, 94, 0.16);
        border: 1px solid rgba(251, 113, 133, 0.5);
        border-left: 4px solid #f43f5e;
    }
    .cp-status-over {
        background: rgba(16, 185, 129, 0.16);
        border: 1px solid rgba(52, 211, 153, 0.48);
        border-left: 4px solid #10b981;
    }
    .cp-label {
        font-size: 0.73rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94a3b8;
        font-weight: 700;
    }
    .cp-status-text {
        font-size: 1.14rem;
        font-weight: 800;
        color: #f8fafc;
        margin-top: 0.18rem;
    }
    .cp-mat-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-size: 0.91rem;
        margin: 0.16rem 0;
        color: #e2e8f0;
    }
    .cp-mat-pieces {
        font-size: 1.06rem;
        letter-spacing: 1px;
        min-height: 1.25rem;
    }
    .cp-adv-badge {
        background: rgba(56, 189, 248, 0.22);
        color: #7dd3fc;
        padding: 0.08rem 0.45rem;
        border-radius: 6px;
        font-size: 0.78rem;
        font-weight: 800;
    }

    /* Evaluation Bar */
    .cp-eval-wrap {
        width: 100%;
        height: 20px;
        border-radius: 999px;
        overflow: hidden;
        background: #1e293b;
        border: 1px solid rgba(148, 163, 184, 0.35);
        display: flex;
        margin-top: 0.35rem;
    }
    .cp-eval-white {
        background: linear-gradient(90deg, #f8fafc 0%, #cbd5e1 100%);
        height: 100%;
        transition: width 0.25s ease;
    }
    .cp-eval-black {
        background: linear-gradient(90deg, #334155 0%, #0f172a 100%);
        height: 100%;
        flex: 1;
    }
    .cp-eval-meta {
        display: flex;
        justify-content: space-between;
        font-size: 0.79rem;
        color: #cbd5e1;
        margin-top: 0.26rem;
        font-weight: 600;
    }

    /* Move List */
    .cp-moves-box {
        max-height: 215px;
        overflow-y: auto;
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
        font-size: 0.88rem;
        line-height: 1.55;
        color: #e2e8f0;
    }
    .cp-move-row {
        display: grid;
        grid-template-columns: 38px 1fr 1fr;
        padding: 2px 6px;
        border-radius: 6px;
    }
    .cp-move-row:nth-child(even) { background: rgba(255, 255, 255, 0.04); }
    .cp-move-num { color: #64748b; font-weight: 700; }
    .cp-move-last {
        background: rgba(56, 189, 248, 0.28);
        color: #ffffff;
        font-weight: 800;
        border-radius: 4px;
        padding: 0 5px;
        display: inline-block;
    }

    /* Buttons & Tabs */
    div.stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #0ea5e9 0%, #6366f1 55%, #ec4899 100%);
        color: #ffffff;
        border: none;
        border-radius: 11px;
        font-weight: 700;
        box-shadow: 0 5px 16px rgba(99, 102, 241, 0.32);
    }
    div.stButton > button[kind="primary"]:hover {
        transform: translateY(-1px);
        box-shadow: 0 8px 22px rgba(236, 72, 153, 0.42);
    }
    .stTabs [data-baseweb="tab-list"] { gap: 6px; flex-wrap: wrap; }
    .stTabs [data-baseweb="tab"] {
        background-color: rgba(255, 255, 255, 0.06);
        border-radius: 10px;
        padding: 7px 14px;
        color: #cbd5e1;
        font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(90deg, #0ea5e9 0%, #6366f1 60%, #ec4899 100%) !important;
        color: #ffffff !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# -----------------------------------------------------------------------------
# Constants, Board Themes & Vector Staunton Piece SVGs
# -----------------------------------------------------------------------------
DEFAULT_GROQ_MODELS = ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]
EXCLUDED_MODEL_KEYWORDS = ("whisper", "orpheus", "guard", "safeguard")

BOARD_THEMES: Dict[str, Dict[str, str]] = {
    "Classic Wood": {
        "light": "#f0d9b5", "dark": "#b58863",
        "last": "rgba(245, 198, 56, 0.48)", "border": "#5c3d22",
        "coord_light": "#8a5a36", "coord_dark": "#f5e6cf",
    },
    "Tournament Green": {
        "light": "#eeeed2", "dark": "#769656",
        "last": "rgba(246, 246, 105, 0.56)", "border": "#364f24",
        "coord_light": "#557239", "coord_dark": "#eeeed2",
    },
    "Ocean Ice": {
        "light": "#e2ecf5", "dark": "#4e79a7",
        "last": "rgba(56, 189, 248, 0.46)", "border": "#1e3a5f",
        "coord_light": "#365a80", "coord_dark": "#e2ecf5",
    },
    "Midnight Slate": {
        "light": "#94a3b8", "dark": "#334155",
        "last": "rgba(129, 140, 248, 0.48)", "border": "#0f172a",
        "coord_light": "#1e293b", "coord_dark": "#cbd5e1",
    },
}

PRESET_POSITIONS: Dict[str, str] = {
    "Starting Position": chess.STARTING_FEN,
    "Scholar's Mate Threat (Demo)": "r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4",
    "Back-Rank Mate-in-1": "6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1",
    "Pawn Promotion Race": "8/4P3/8/8/8/3k4/1p6/4K3 w - - 0 1",
    "Italian Game Opening": "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3",
}


def build_piece_svgs() -> Dict[str, str]:
    svgs: Dict[str, str] = {}
    for sym in "PNBRQKpnbrqk":
        raw = chess.svg.piece(chess.Piece.from_symbol(sym), size=100)
        svgs[sym] = re.sub(r'\s(?:width|height)="[^"]*"', "", raw, count=2)
    return svgs


PIECE_SVGS = build_piece_svgs()

# -----------------------------------------------------------------------------
# Pure-Python Alpha-Beta Chess Engine (PST + Quiescence + Iterative Deepening)
# -----------------------------------------------------------------------------
MATE_SCORE = 100000
PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000,
}

# Rank 8 (top) -> Rank 1 (bottom). Indexed via square_mirror(sq) for White, sq for Black.
PST_PAWN = [
    0,  0,  0,  0,  0,  0,  0,  0,
   50, 50, 50, 50, 50, 50, 50, 50,
   10, 10, 20, 30, 30, 20, 10, 10,
    5,  5, 10, 27, 27, 10,  5,  5,
    0,  0,  0, 24, 24,  0,  0,  0,
    5, -5,-10,  0,  0,-10, -5,  5,
    5, 10, 10,-20,-20, 10, 10,  5,
    0,  0,  0,  0,  0,  0,  0,  0,
]
PST_KNIGHT = [
  -50,-40,-30,-30,-30,-30,-40,-50,
  -40,-20,  0,  0,  0,  0,-20,-40,
  -30,  0, 10, 15, 15, 10,  0,-30,
  -30,  5, 15, 20, 20, 15,  5,-30,
  -30,  0, 15, 20, 20, 15,  0,-30,
  -30,  5, 10, 15, 15, 10,  5,-30,
  -40,-20,  0,  5,  5,  0,-20,-40,
  -50,-40,-30,-30,-30,-30,-40,-50,
]
PST_BISHOP = [
  -20,-10,-10,-10,-10,-10,-10,-20,
  -10,  0,  0,  0,  0,  0,  0,-10,
  -10,  0,  5, 10, 10,  5,  0,-10,
  -10,  5,  5, 10, 10,  5,  5,-10,
  -10,  0, 10, 10, 10, 10,  0,-10,
  -10, 10, 10, 10, 10, 10, 10,-10,
  -10,  5,  0,  0,  0,  0,  5,-10,
  -20,-10,-10,-10,-10,-10,-10,-20,
]
PST_ROOK = [
    0,  0,  0,  0,  0,  0,  0,  0,
    5, 10, 10, 10, 10, 10, 10,  5,
   -5,  0,  0,  0,  0,  0,  0, -5,
   -5,  0,  0,  0,  0,  0,  0, -5,
   -5,  0,  0,  0,  0,  0,  0, -5,
   -5,  0,  0,  0,  0,  0,  0, -5,
   -5,  0,  0,  0,  0,  0,  0, -5,
    0,  0,  0,  5,  5,  0,  0,  0,
]
PST_QUEEN = [
  -20,-10,-10, -5, -5,-10,-10,-20,
  -10,  0,  0,  0,  0,  0,  0,-10,
  -10,  0,  5,  5,  5,  5,  0,-10,
   -5,  0,  5,  5,  5,  5,  0, -5,
    0,  0,  5,  5,  5,  5,  0, -5,
  -10,  5,  5,  5,  5,  5,  0,-10,
  -10,  0,  5,  0,  0,  0,  0,-10,
  -20,-10,-10, -5, -5,-10,-10,-20,
]
PST_KING_MG = [
  -30,-40,-40,-50,-50,-40,-40,-30,
  -30,-40,-40,-50,-50,-40,-40,-30,
  -30,-40,-40,-50,-50,-40,-40,-30,
  -30,-40,-40,-50,-50,-40,-40,-30,
  -20,-30,-30,-40,-40,-30,-30,-20,
  -10,-20,-20,-20,-20,-20,-20,-10,
   20, 20,  0,  0,  0,  0, 20, 20,
   20, 30, 10,  0,  0, 10, 30, 20,
]
PST_KING_EG = [
  -50,-40,-30,-20,-20,-30,-40,-50,
  -30,-20,-10,  0,  0,-10,-20,-30,
  -30,-10, 20, 30, 30, 20,-10,-30,
  -30,-10, 30, 40, 40, 30,-10,-30,
  -30,-10, 30, 40, 40, 30,-10,-30,
  -30,-10, 20, 30, 30, 20,-10,-30,
  -30,-30,  0,  0,  0,  0,-30,-30,
  -50,-30,-30,-30,-30,-30,-30,-50,
]
PSTS = {
    chess.PAWN: PST_PAWN,
    chess.KNIGHT: PST_KNIGHT,
    chess.BISHOP: PST_BISHOP,
    chess.ROOK: PST_ROOK,
    chess.QUEEN: PST_QUEEN,
}
CENTER_SQUARES = {chess.E4, chess.D4, chess.E5, chess.D5}


def evaluate_board_white(board: chess.Board) -> int:
    if board.is_checkmate():
        return -MATE_SCORE if board.turn == chess.WHITE else MATE_SCORE
    if (
        board.is_stalemate()
        or board.is_insufficient_material()
        or board.is_seventyfive_moves()
        or board.is_fivefold_repetition()
    ):
        return 0

    score = 0
    piece_map = board.piece_map()
    non_pawn_mat = sum(
        PIECE_VALUES[p.piece_type]
        for p in piece_map.values()
        if p.piece_type not in (chess.PAWN, chess.KING)
    )
    phase = min(1.0, non_pawn_mat / 5200.0)

    for sq, piece in piece_map.items():
        pt = piece.piece_type
        idx = chess.square_mirror(sq) if piece.color == chess.WHITE else sq
        val = PIECE_VALUES[pt]
        if pt == chess.KING:
            pst_val = int(phase * PST_KING_MG[idx] + (1.0 - phase) * PST_KING_EG[idx])
        else:
            pst_val = PSTS[pt][idx]
        if piece.color == chess.WHITE:
            score += val + pst_val
        else:
            score -= val + pst_val
    return score


def score_move_order(board: chess.Board, move: chess.Move) -> int:
    s = 0
    if move.promotion:
        s += 900 + PIECE_VALUES.get(move.promotion, 0)
    if board.is_capture(move):
        if board.is_en_passant(move):
            victim_val = PIECE_VALUES[chess.PAWN]
        else:
            victim = board.piece_at(move.to_square)
            victim_val = PIECE_VALUES[victim.piece_type] if victim else 0
        attacker = board.piece_at(move.from_square)
        attacker_val = PIECE_VALUES[attacker.piece_type] if attacker else 0
        s += 1000 + (victim_val * 10 - attacker_val)
    if move.to_square in CENTER_SQUARES:
        s += 25
    if board.is_castling(move):
        s += 60
    return s


def _negamax_quiescence(board: chess.Board, alpha: int, beta: int, q_depth: int, deadline: float) -> int:
    if time.monotonic() >= deadline:
        raise TimeoutError()
    side_mult = 1 if board.turn == chess.WHITE else -1
    stand_pat = side_mult * evaluate_board_white(board)
    if stand_pat >= beta:
        return beta
    if alpha < stand_pat:
        alpha = stand_pat
    if q_depth <= 0 or board.is_game_over():
        return stand_pat

    tactical = [m for m in board.legal_moves if board.is_capture(m) or m.promotion]
    tactical.sort(key=lambda m: score_move_order(board, m), reverse=True)
    for move in tactical:
        board.push(move)
        try:
            sc = -_negamax_quiescence(board, -beta, -alpha, q_depth - 1, deadline)
        finally:
            board.pop()
        if sc >= beta:
            return beta
        if sc > alpha:
            alpha = sc
    return alpha


def _negamax(board: chess.Board, depth: int, alpha: int, beta: int, ply: int, deadline: float, q_depth: int) -> int:
    if time.monotonic() >= deadline:
        raise TimeoutError()
    if board.is_checkmate():
        return -(MATE_SCORE - ply)
    if (
        board.is_stalemate()
        or board.is_insufficient_material()
        or board.is_seventyfive_moves()
        or board.is_fivefold_repetition()
    ):
        return 0
    if ply > 0 and board.is_repetition(2):
        return 0
    if depth <= 0:
        return _negamax_quiescence(board, alpha, beta, q_depth, deadline)

    moves = sorted(board.legal_moves, key=lambda m: score_move_order(board, m), reverse=True)
    best = -MATE_SCORE - 100
    for move in moves:
        board.push(move)
        try:
            sc = -_negamax(board, depth - 1, -beta, -alpha, ply + 1, deadline, q_depth)
        finally:
            board.pop()
        if sc > best:
            best = sc
        if sc > alpha:
            alpha = sc
        if alpha >= beta:
            break
    return best


def compute_best_move(
    board: chess.Board,
    depth: int = 2,
    time_limit_s: float = 1.6,
    jitter_cp: int = 0,
) -> Tuple[Optional[chess.Move], int]:
    legal_moves = list(board.legal_moves)
    if not legal_moves:
        return None, evaluate_board_white(board)

    work = board.copy(stack=True)
    deadline = time.monotonic() + max(0.2, time_limit_s)
    side_mult = 1 if work.turn == chess.WHITE else -1
    q_depth = 0 if depth <= 1 else (2 if depth == 2 else 3)
    ordered = sorted(legal_moves, key=lambda m: score_move_order(work, m), reverse=True)
    best_move = ordered[0]
    best_score_side = -MATE_SCORE - 100

    for cur_depth in range(1, depth + 1):
        try:
            scored: List[Tuple[chess.Move, int]] = []
            alpha, beta = -MATE_SCORE - 100, MATE_SCORE + 100
            for move in ordered:
                work.push(move)
                try:
                    sc = -_negamax(work, cur_depth - 1, -beta, -alpha, 1, deadline, q_depth)
                finally:
                    work.pop()
                scored.append((move, sc))
                if sc > alpha:
                    alpha = sc
            scored.sort(key=lambda pair: pair[1], reverse=True)
            ordered = [m for m, _ in scored]
            best_move, best_score_side = scored[0]
            if best_score_side >= MATE_SCORE - 20:
                break
        except TimeoutError:
            break

    if jitter_cp > 0 and depth == 1 and best_score_side < MATE_SCORE - 50 and len(ordered) > 1:
        top_pool = ordered[: min(4, len(ordered))]
        jittered: List[Tuple[chess.Move, float]] = []
        dl2 = time.monotonic() + 0.35
        for m in top_pool:
            work.push(m)
            try:
                sc = -_negamax(work, 0, -MATE_SCORE, MATE_SCORE, 1, dl2, 0)
            except TimeoutError:
                sc = 0
            finally:
                work.pop()
            jittered.append((m, sc + random.randint(-jitter_cp, jitter_cp)))
        jittered.sort(key=lambda x: x[1], reverse=True)
        best_move = jittered[0][0]

    return best_move, side_mult * best_score_side


def format_eval(eval_white_cp: int) -> Tuple[str, float]:
    if abs(eval_white_cp) >= MATE_SCORE - 50:
        plies_to_mate = MATE_SCORE - abs(eval_white_cp)
        m_num = max(1, (plies_to_mate + 1) // 2)
        sign = "" if eval_white_cp > 0 else "-"
        return f"{sign}M{m_num}", (98.0 if eval_white_cp > 0 else 2.0)
    pawns = eval_white_cp / 100.0
    label = f"+{pawns:.1f}" if pawns > 0.05 else (f"{pawns:.1f}" if pawns < -0.05 else "0.0")
    pct = 50.0 + 46.0 * math.tanh(eval_white_cp / 420.0)
    return label, round(pct, 1)


def get_material_info(board: chess.Board) -> Dict[str, Any]:
    starting = {chess.PAWN: 8, chess.KNIGHT: 2, chess.BISHOP: 2, chess.ROOK: 2, chess.QUEEN: 1}
    vals = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9}
    w_glyphs = {chess.PAWN: "♙", chess.KNIGHT: "♘", chess.BISHOP: "♗", chess.ROOK: "♖", chess.QUEEN: "♕"}
    b_glyphs = {chess.PAWN: "♟", chess.KNIGHT: "♞", chess.BISHOP: "♝", chess.ROOK: "♜", chess.QUEEN: "♛"}

    w_counts = {pt: len(board.pieces(pt, chess.WHITE)) for pt in starting}
    b_counts = {pt: len(board.pieces(pt, chess.BLACK)) for pt in starting}
    cap_by_w, cap_by_b = "", ""
    for pt in (chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT, chess.PAWN):
        cap_by_w += b_glyphs[pt] * max(0, starting[pt] - b_counts[pt])
        cap_by_b += w_glyphs[pt] * max(0, starting[pt] - w_counts[pt])

    w_mat = sum(w_counts[pt] * vals[pt] for pt in starting)
    b_mat = sum(b_counts[pt] * vals[pt] for pt in starting)
    return {
        "captured_by_white": cap_by_w,
        "captured_by_black": cap_by_b,
        "white_adv": w_mat - b_mat,
    }


def build_pgn_string(
    initial_fen: str,
    uci_history: List[str],
    result_str: str,
    white_name: str,
    black_name: str,
) -> str:
    game = chess.pgn.Game()
    game.headers["Event"] = "ChessPulse AI Game"
    game.headers["Site"] = "Streamlit Community Cloud"
    game.headers["Date"] = date.today().strftime("%Y.%m.%d")
    game.headers["White"] = white_name
    game.headers["Black"] = black_name
    game.headers["Result"] = result_str
    if initial_fen != chess.STARTING_FEN:
        game.headers["SetUp"] = "1"
        game.headers["FEN"] = initial_fen
    node = game
    b = chess.Board(initial_fen)
    for u in uci_history:
        try:
            mv = chess.Move.from_uci(u)
            if mv in b.legal_moves:
                node = node.add_variation(mv)
                b.push(mv)
        except Exception:
            break
    exporter = chess.pgn.StringExporter(headers=True, variations=False, comments=False)
    return game.accept(exporter)


def get_game_status(board: chess.Board, resigned_by: Optional[str]) -> Tuple[str, str, bool, str]:
    if resigned_by:
        winner = "Black" if resigned_by == "White" else "White"
        return f"{resigned_by} resigned — {winner} wins!", "cp-status-over", True, ("0-1" if winner == "Black" else "1-0")
    if board.is_checkmate():
        winner = "Black" if board.turn == chess.WHITE else "White"
        return f"Checkmate! {winner} wins!", "cp-status-over", True, ("0-1" if winner == "Black" else "1-0")
    if board.is_stalemate():
        return "Draw by Stalemate!", "cp-status-over", True, "1/2-1/2"
    if board.is_insufficient_material():
        return "Draw — Insufficient Material", "cp-status-over", True, "1/2-1/2"
    if board.is_seventyfive_moves():
        return "Draw — 75-Move Rule", "cp-status-over", True, "1/2-1/2"
    if board.is_fivefold_repetition():
        return "Draw — Fivefold Repetition", "cp-status-over", True, "1/2-1/2"
    side = "White" if board.turn == chess.WHITE else "Black"
    if board.can_claim_threefold_repetition():
        return f"{side} to move (3-fold draw claimable)", "cp-status-turn", False, "*"
    if board.can_claim_fifty_moves():
        return f"{side} to move (50-move draw claimable)", "cp-status-turn", False, "*"
    if board.is_check():
        return f"Check! {side} to move", "cp-status-check", False, "*"
    return f"{side} to move", "cp-status-turn", False, "*"


# -----------------------------------------------------------------------------
# Groq AI Chess Coach Helpers (Explains — Never Invents Moves)
# -----------------------------------------------------------------------------
def get_groq_api_key() -> Tuple[Optional[str], bool]:
    try:
        key = st.secrets.get("GROQ_API_KEY")
        if key and str(key).strip():
            return str(key).strip(), True
    except Exception:
        pass
    return None, False


@st.cache_data(ttl=300, show_spinner=False)
def fetch_groq_models(api_key: str) -> List[str]:
    if not (HAS_GROQ and api_key):
        return DEFAULT_GROQ_MODELS
    try:
        client = Groq(api_key=api_key)
        resp = client.models.list()
        models = [
            m.id for m in getattr(resp, "data", [])
            if getattr(m, "id", None) and not any(kw in m.id.lower() for kw in EXCLUDED_MODEL_KEYWORDS)
        ]
        if not models:
            return DEFAULT_GROQ_MODELS
        pref = [m for m in DEFAULT_GROQ_MODELS if m in models]
        return pref + sorted([m for m in models if m not in pref])
    except Exception:
        return DEFAULT_GROQ_MODELS


def stream_groq_reply(api_key: str, model: str, messages: List[Dict[str, str]]):
    client = Groq(api_key=api_key)
    try:
        stream = client.chat.completions.create(
            model=model, messages=messages, temperature=0.35, max_tokens=500, stream=True
        )
        for chunk in stream:
            delta = chunk.choices[0].delta
            content = getattr(delta, "content", None)
            if content:
                yield content
    except Exception:
        comp = client.chat.completions.create(
            model=model, messages=messages, temperature=0.35, max_tokens=500
        )
        txt = comp.choices[0].message.content or ""
        if txt:
            yield txt


def build_coach_context(
    board: chess.Board,
    san_history: List[str],
    eval_label: str,
    best_move_san: Optional[str],
    best_move_uci: Optional[str],
) -> str:
    side_str = "White" if board.turn == chess.WHITE else "Black"
    mat = get_material_info(board)
    moves_line = " ".join(
        f"{(i // 2) + 1}. {san_history[i]}" if i % 2 == 0 else san_history[i]
        for i in range(len(san_history))
    ) or "(starting position — no moves played yet)"
    last_move = san_history[-1] if san_history else "None"
    legal_sample = ", ".join(sorted(board.san(m) for m in board.legal_moves)[:25])
    return (
        f"Position FEN: {board.fen()}\n"
        f"Side to move: {side_str}\n"
        f"In check: {'Yes' if board.is_check() else 'No'}\n"
        f"Moves played: {moves_line}\n"
        f"Last move: {last_move}\n"
        f"Material balance (White minus Black): {mat['white_adv']:+d}\n"
        f"Python engine eval (White perspective): {eval_label}\n"
        f"Python engine recommended best move for {side_str}: {best_move_san or 'None'} ({best_move_uci or '—'})\n"
        f"Sample legal moves for {side_str}: {legal_sample}"
    )


# -----------------------------------------------------------------------------
# Interactive Frameless Chessboard (Streamlit Custom Components v2)
# -----------------------------------------------------------------------------
BOARD_CSS = """
.cp-board-shell {
    width: 100%;
    max-width: 560px;
    margin: 0 auto;
    user-select: none;
    -webkit-user-select: none;
    position: relative;
}
.cp-board-frame {
    width: 100%;
    aspect-ratio: 1 / 1;
    border-radius: 14px;
    overflow: hidden;
    display: grid;
    grid-template-columns: repeat(8, 1fr);
    grid-template-rows: repeat(8, 1fr);
    box-shadow: 0 18px 42px rgba(0, 0, 0, 0.55), 0 0 0 4px var(--frame-border, #5c3d22);
    position: relative;
    background: var(--frame-border, #5c3d22);
}
.cp-sq {
    position: relative;
    width: 100%;
    height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: default;
    box-sizing: border-box;
    touch-action: manipulation;
}
.cp-sq.cp-interactive { cursor: pointer; }
.cp-sq.cp-selected::before {
    content: "";
    position: absolute;
    inset: 0;
    background: rgba(56, 189, 248, 0.44);
    box-shadow: inset 0 0 0 3px rgba(14, 165, 233, 0.92);
    pointer-events: none;
    z-index: 1;
}
.cp-sq.cp-last::before {
    content: "";
    position: absolute;
    inset: 0;
    background: var(--last-hl, rgba(245, 198, 56, 0.48));
    pointer-events: none;
    z-index: 1;
}
.cp-sq.cp-last.cp-selected::before {
    background: rgba(56, 189, 248, 0.50);
    box-shadow: inset 0 0 0 3px rgba(14, 165, 233, 0.95);
}
.cp-sq.cp-check::after {
    content: "";
    position: absolute;
    inset: 0;
    background: radial-gradient(circle, rgba(255, 0, 64, 0.85) 0%, rgba(239, 68, 68, 0.42) 55%, transparent 80%);
    pointer-events: none;
    z-index: 1;
}
.cp-sq.cp-dragover { box-shadow: inset 0 0 0 4px #38bdf8; }
.cp-piece {
    position: relative;
    z-index: 3;
    width: 88%;
    height: 88%;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: transform 0.08s ease;
}
.cp-piece[draggable="true"] { cursor: grab; }
.cp-piece[draggable="true"]:active { cursor: grabbing; transform: scale(1.06); }
.cp-piece svg {
    width: 100%;
    height: 100%;
    display: block;
    pointer-events: none;
    filter: drop-shadow(0 2px 2px rgba(0, 0, 0, 0.25));
}
.cp-dot {
    position: absolute;
    z-index: 4;
    width: 28%;
    height: 28%;
    border-radius: 50%;
    background: rgba(15, 23, 42, 0.34);
    pointer-events: none;
}
.cp-ring {
    position: absolute;
    z-index: 4;
    inset: 6%;
    border-radius: 50%;
    border: 5px solid rgba(15, 23, 42, 0.36);
    box-sizing: border-box;
    pointer-events: none;
}
.cp-coord-rank {
    position: absolute;
    top: 3px;
    left: 4px;
    font-size: 11px;
    font-weight: 800;
    line-height: 1;
    z-index: 2;
    pointer-events: none;
    font-family: system-ui, -apple-system, sans-serif;
}
.cp-coord-file {
    position: absolute;
    bottom: 2px;
    right: 4px;
    font-size: 11px;
    font-weight: 800;
    line-height: 1;
    z-index: 2;
    pointer-events: none;
    font-family: system-ui, -apple-system, sans-serif;
}
.cp-arrow-layer {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
    z-index: 5;
}
.cp-promo-overlay {
    position: absolute;
    inset: 0;
    background: rgba(7, 13, 29, 0.72);
    backdrop-filter: blur(4px);
    z-index: 10;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 12px;
    border-radius: 14px;
}
.cp-promo-title {
    color: #f8fafc;
    font-family: system-ui, -apple-system, sans-serif;
    font-size: 15px;
    font-weight: 800;
}
.cp-promo-row { display: flex; gap: 10px; }
.cp-promo-btn {
    width: 64px;
    height: 64px;
    border-radius: 12px;
    border: 2px solid #38bdf8;
    background: #1e293b;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    padding: 6px;
}
.cp-promo-btn:hover { transform: translateY(-2px); background: #334155; }
.cp-promo-btn svg { width: 100%; height: 100%; pointer-events: none; }
.cp-promo-cancel {
    border: 1px solid rgba(148, 163, 184, 0.5);
    background: transparent;
    color: #cbd5e1;
    padding: 5px 14px;
    border-radius: 8px;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
}
.cp-promo-cancel:hover { background: rgba(255, 255, 255, 0.1); }
"""

BOARD_JS = r"""
const instances = new WeakMap();
const FILES = ["a", "b", "c", "d", "e", "f", "g", "h"];

function parseFenPlacement(fen) {
    const map = {};
    const placement = (fen || "").split(" ")[0];
    const rows = placement.split("/");
    if (rows.length !== 8) return map;
    for (let r = 0; r < 8; r++) {
        let f = 0;
        const rank = 8 - r;
        for (const ch of rows[r]) {
            if (ch >= "1" && ch <= "8") {
                f += parseInt(ch, 10);
            } else {
                map[FILES[f] + String(rank)] = ch;
                f++;
            }
        }
    }
    return map;
}

function isFriendly(sym, turn) {
    if (!sym) return false;
    return turn === "w" ? sym === sym.toUpperCase() : sym === sym.toLowerCase();
}

function sqCenter(sq, orientation) {
    const fIdx = FILES.indexOf(sq[0]);
    const rIdx = parseInt(sq[1], 10) - 1;
    const col = orientation === "w" ? fIdx : 7 - fIdx;
    const row = orientation === "w" ? 7 - rIdx : rIdx;
    return { x: (col + 0.5) * 12.5, y: (row + 0.5) * 12.5 };
}

function renderBoard(root, inst) {
    const d = inst.data;
    if (!d) return;
    const theme = d.theme || {};
    const orientation = d.orientation === "b" ? "b" : "w";
    const pieces = parseFenPlacement(d.fen);
    const legal = d.legal_moves || [];
    const lastMove = d.last_move || null;
    const hint = d.hint || null;
    const checkSq = d.check_sq || null;
    const canMove = Boolean(d.can_move);

    const targets = new Map();
    if (inst.selected && canMove) {
        for (const uci of legal) {
            if (uci.slice(0, 2) === inst.selected) {
                const to = uci.slice(2, 4);
                if (!targets.has(to)) targets.set(to, []);
                targets.get(to).push(uci);
            }
        }
    }

    const ranks = orientation === "w" ? [8, 7, 6, 5, 4, 3, 2, 1] : [1, 2, 3, 4, 5, 6, 7, 8];
    const files = orientation === "w" ? [0, 1, 2, 3, 4, 5, 6, 7] : [7, 6, 5, 4, 3, 2, 1, 0];

    let html = `<div class="cp-board-shell" style="--frame-border:${theme.border || "#5c3d22"};--last-hl:${theme.last || "rgba(245,198,56,0.48)"};">`;
    html += `<div class="cp-board-frame">`;

    for (let ri = 0; ri < 8; ri++) {
        const rank = ranks[ri];
        for (let fi = 0; fi < 8; fi++) {
            const fIdx = files[fi];
            const sq = FILES[fIdx] + String(rank);
            const isLight = (fIdx + rank) % 2 === 1;
            const bg = isLight ? (theme.light || "#f0d9b5") : (theme.dark || "#b58863");
            const coordColor = isLight ? (theme.coord_light || "#8a5a36") : (theme.coord_dark || "#f5e6cf");
            const sym = pieces[sq] || null;
            const friendly = isFriendly(sym, d.turn);

            const cls = ["cp-sq"];
            if (canMove && (friendly || targets.has(sq))) cls.push("cp-interactive");
            if (inst.selected === sq) cls.push("cp-selected");
            if (lastMove && (lastMove.from === sq || lastMove.to === sq)) cls.push("cp-last");
            if (checkSq === sq) cls.push("cp-check");

            html += `<div class="${cls.join(" ")}" data-sq="${sq}" style="background:${bg};">`;
            if (fi === 0) html += `<span class="cp-coord-rank" style="color:${coordColor};">${rank}</span>`;
            if (ri === 7) html += `<span class="cp-coord-file" style="color:${coordColor};">${FILES[fIdx]}</span>`;
            if (sym && d.svgs && d.svgs[sym]) {
                const dragAttr = (canMove && friendly) ? 'draggable="true"' : 'draggable="false"';
                html += `<div class="cp-piece" ${dragAttr} data-sq="${sq}">${d.svgs[sym]}</div>`;
            }
            if (targets.has(sq)) {
                const isEp = sym === null && inst.selected && pieces[inst.selected] &&
                    pieces[inst.selected].toLowerCase() === "p" && sq[0] !== inst.selected[0];
                html += (sym || isEp) ? `<div class="cp-ring"></div>` : `<div class="cp-dot"></div>`;
            }
            html += `</div>`;
        }
    }

    if (hint && hint.from && hint.to) {
        const a = sqCenter(hint.from, orientation);
        const b = sqCenter(hint.to, orientation);
        const dx = b.x - a.x;
        const dy = b.y - a.y;
        const len = Math.hypot(dx, dy) || 1;
        const endX = b.x - (dx / len) * 2.6;
        const endY = b.y - (dy / len) * 2.6;
        html += `<svg class="cp-arrow-layer" viewBox="0 0 100 100" preserveAspectRatio="none">
            <defs>
                <marker id="cp-hint-head" markerWidth="4.2" markerHeight="4.2" refX="2.1" refY="2.1" orient="auto">
                    <path d="M0,0 L4.2,2.1 L0,4.2 Z" fill="rgba(14,165,233,0.92)" />
                </marker>
            </defs>
            <line x1="${a.x}" y1="${a.y}" x2="${endX}" y2="${endY}"
                stroke="rgba(14,165,233,0.88)" stroke-width="2.4" stroke-linecap="round"
                marker-end="url(#cp-hint-head)" />
            <circle cx="${a.x}" cy="${a.y}" r="2.2" fill="rgba(14,165,233,0.88)" />
        </svg>`;
    }

    html += `</div>`;

    if (inst.pendingPromo) {
        const { from, to, color } = inst.pendingPromo;
        const opts = color === "w" ? ["Q", "R", "B", "N"] : ["q", "r", "b", "n"];
        html += `<div class="cp-promo-overlay"><div class="cp-promo-title">Choose Promotion Piece</div><div class="cp-promo-row">`;
        for (const sym of opts) {
            const pChar = sym.toLowerCase();
            html += `<button class="cp-promo-btn" data-promo="${from}${to}${pChar}" title="Promote to ${pChar.toUpperCase()}">${d.svgs[sym]}</button>`;
        }
        html += `</div><button class="cp-promo-cancel" data-promo-cancel="1">Cancel</button></div>`;
    }

    html += `</div>`;
    root.innerHTML = html;
}

function attemptMove(inst, from, to, root) {
    const d = inst.data;
    const legal = d.legal_moves || [];
    const matches = legal.filter((u) => u.slice(0, 2) === from && u.slice(2, 4) === to);
    if (matches.length === 0) return false;
    if (matches.length > 1 || matches[0].length === 5) {
        inst.pendingPromo = { from, to, color: d.turn };
        inst.selected = null;
        renderBoard(root, inst);
        return true;
    }
    inst.selected = null;
    inst.pendingPromo = null;
    renderBoard(root, inst);
    inst.setTriggerValue("move", { uci: matches[0], fen: d.fen });
    return true;
}

export default function(component) {
    const { parentElement, data, setTriggerValue } = component;
    const root = parentElement.querySelector("#board-root");
    if (!root) return;

    let inst = instances.get(parentElement);
    if (!inst) {
        inst = {
            selected: null,
            pendingPromo: null,
            draggingFrom: null,
            lastFen: null,
            data: null,
            setTriggerValue: null,
            handlers: null,
        };
        instances.set(parentElement, inst);
    }

    inst.data = data;
    inst.setTriggerValue = setTriggerValue;

    if (inst.lastFen !== data.fen) {
        inst.selected = null;
        inst.pendingPromo = null;
        inst.draggingFrom = null;
        inst.lastFen = data.fen;
    }

    if (!inst.handlers) {
        const onClick = (e) => {
            const promoCancel = e.target.closest("[data-promo-cancel]");
            if (promoCancel) {
                inst.pendingPromo = null;
                renderBoard(root, inst);
                return;
            }
            const promoBtn = e.target.closest("[data-promo]");
            if (promoBtn) {
                const uci = promoBtn.getAttribute("data-promo");
                inst.pendingPromo = null;
                inst.selected = null;
                renderBoard(root, inst);
                inst.setTriggerValue("move", { uci, fen: inst.data.fen });
                return;
            }
            if (!inst.data || !inst.data.can_move || inst.pendingPromo) return;
            const sqEl = e.target.closest(".cp-sq");
            if (!sqEl) return;
            const sq = sqEl.getAttribute("data-sq");
            const pieces = parseFenPlacement(inst.data.fen);
            const friendly = isFriendly(pieces[sq] || null, inst.data.turn);

            if (inst.selected) {
                if (sq === inst.selected) {
                    inst.selected = null;
                    renderBoard(root, inst);
                    return;
                }
                if (attemptMove(inst, inst.selected, sq, root)) return;
            }
            inst.selected = friendly ? sq : null;
            renderBoard(root, inst);
        };

        const onDragStart = (e) => {
            if (!inst.data || !inst.data.can_move || inst.pendingPromo) {
                e.preventDefault();
                return;
            }
            const pieceEl = e.target.closest(".cp-piece");
            if (!pieceEl) return;
            const fromSq = pieceEl.getAttribute("data-sq");
            const pieces = parseFenPlacement(inst.data.fen);
            if (!isFriendly(pieces[fromSq], inst.data.turn)) {
                e.preventDefault();
                return;
            }
            inst.draggingFrom = fromSq;
            inst.selected = fromSq;
            if (e.dataTransfer) {
                e.dataTransfer.setData("text/plain", fromSq);
                e.dataTransfer.effectAllowed = "move";
            }
            setTimeout(() => renderBoard(root, inst), 0);
        };

        const onDragOver = (e) => {
            if (!inst.draggingFrom) return;
            const sqEl = e.target.closest(".cp-sq");
            if (!sqEl) return;
            e.preventDefault();
            if (e.dataTransfer) e.dataTransfer.dropEffect = "move";
            root.querySelectorAll(".cp-dragover").forEach((el) => el.classList.remove("cp-dragover"));
            sqEl.classList.add("cp-dragover");
        };

        const onDrop = (e) => {
            root.querySelectorAll(".cp-dragover").forEach((el) => el.classList.remove("cp-dragover"));
            const sqEl = e.target.closest(".cp-sq");
            const fromSq = inst.draggingFrom || (e.dataTransfer ? e.dataTransfer.getData("text/plain") : null);
            inst.draggingFrom = null;
            if (!sqEl || !fromSq) return;
            e.preventDefault();
            const toSq = sqEl.getAttribute("data-sq");
            if (toSq && toSq !== fromSq) {
                if (!attemptMove(inst, fromSq, toSq, root)) {
                    inst.selected = null;
                    renderBoard(root, inst);
                }
            }
        };

        const onDragEnd = () => {
            root.querySelectorAll(".cp-dragover").forEach((el) => el.classList.remove("cp-dragover"));
            inst.draggingFrom = null;
        };

        inst.handlers = { onClick, onDragStart, onDragOver, onDrop, onDragEnd };
        root.addEventListener("click", onClick);
        root.addEventListener("dragstart", onDragStart);
        root.addEventListener("dragover", onDragOver);
        root.addEventListener("drop", onDrop);
        root.addEventListener("dragend", onDragEnd);
    }

    renderBoard(root, inst);

    return () => {
        if (inst.handlers) {
            root.removeEventListener("click", inst.handlers.onClick);
            root.removeEventListener("dragstart", inst.handlers.onDragStart);
            root.removeEventListener("dragover", inst.handlers.onDragOver);
            root.removeEventListener("drop", inst.handlers.onDrop);
            root.removeEventListener("dragend", inst.handlers.onDragEnd);
            inst.handlers = null;
        }
        instances.delete(parentElement);
    };
}
"""

if HAS_COMPONENTS_V2:
    CHESS_BOARD_COMPONENT = st.components.v2.component(
        name="chess_pulse_board_v1",
        html='<div id="board-root"></div>',
        css=BOARD_CSS,
        js=BOARD_JS,
    )


def render_static_svg_fallback(
    board: chess.Board,
    orientation: bool,
    last_move: Optional[chess.Move],
    hint_move: Optional[chess.Move],
) -> None:
    check_sq = board.king(board.turn) if board.is_check() else None
    sig = inspect.signature(chess.svg.board)
    kwargs: Dict[str, Any] = {
        "board": board,
        "lastmove": last_move,
        "check": check_sq,
        "size": 520,
    }
    if "orientation" in sig.parameters:
        kwargs["orientation"] = orientation
    elif "flipped" in sig.parameters:
        kwargs["flipped"] = not orientation
    if hint_move is not None and "arrows" in sig.parameters:
        kwargs["arrows"] = [(hint_move.from_square, hint_move.to_square)]
    svg_str = chess.svg.board(**kwargs)
    b64 = base64.b64encode(svg_str.encode("utf-8")).decode("utf-8")
    st.markdown(
        f'<div style="text-align:center;"><img src="data:image/svg+xml;base64,{b64}" '
        f'style="width:100%;max-width:520px;border-radius:12px;"/></div>',
        unsafe_allow_html=True,
    )


# -----------------------------------------------------------------------------
# Session State Management & Game Helpers
# -----------------------------------------------------------------------------
def reset_game(fen: str = chess.STARTING_FEN, human_color: bool = chess.WHITE) -> None:
    b = chess.Board(fen)
    st.session_state.initial_fen = b.fen()
    st.session_state.fen = b.fen()
    st.session_state.uci_history = []
    st.session_state.san_history = []
    st.session_state.human_color = human_color
    st.session_state.flipped = (human_color == chess.BLACK)
    st.session_state.resigned_by = None
    st.session_state.hint_uci = None
    st.session_state.eval_cp = evaluate_board_white(b)
    st.session_state.last_move_notice = ""
    st.session_state.coach_messages = []


def apply_move(board: chess.Board, move: chess.Move) -> None:
    san = board.san(move)
    uci = move.uci()
    board.push(move)
    st.session_state.fen = board.fen()
    st.session_state.uci_history.append(uci)
    st.session_state.san_history.append(san)
    st.session_state.hint_uci = None
    st.session_state.eval_cp = evaluate_board_white(board)


def load_board_from_state() -> chess.Board:
    b = chess.Board(st.session_state.initial_fen)
    for u in st.session_state.uci_history:
        b.push(chess.Move.from_uci(u))
    return b


if "fen" not in st.session_state:
    reset_game(chess.STARTING_FEN, chess.WHITE)
if "mode" not in st.session_state:
    st.session_state.mode = "Play vs AI"
if "difficulty" not in st.session_state:
    st.session_state.difficulty = "Intermediate (Depth 2)"
if "auto_flip_2p" not in st.session_state:
    st.session_state.auto_flip_2p = False
if "coach_lang" not in st.session_state:
    st.session_state.coach_lang = "English"
if "pending_coach_q" not in st.session_state:
    st.session_state.pending_coach_q = None

# -----------------------------------------------------------------------------
# Sidebar Controls
# -----------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## ♟️ Game Settings")

    mode_choice = st.radio(
        "Game Mode",
        options=["Play vs AI", "2-Player Local"],
        index=0 if st.session_state.mode == "Play vs AI" else 1,
    )
    if mode_choice != st.session_state.mode:
        st.session_state.mode = mode_choice
        st.rerun()

    if st.session_state.mode == "Play vs AI":
        side_choice = st.selectbox("Play As", options=["White", "Black", "Random"])
        diff_opts = ["Beginner (Depth 1)", "Intermediate (Depth 2)", "Strong (Depth 3)"]
        st.session_state.difficulty = st.selectbox(
            "Bot Strength",
            options=diff_opts,
            index=diff_opts.index(st.session_state.difficulty),
        )
    else:
        side_choice = "White"
        st.session_state.auto_flip_2p = st.toggle(
            "Auto-flip board each turn",
            value=st.session_state.auto_flip_2p,
        )

    theme_name = st.selectbox("Board Theme", options=list(BOARD_THEMES.keys()), index=1)

    if st.button("🔄 New Game", type="primary", use_container_width=True):
        if st.session_state.mode == "Play vs AI":
            hc = (
                random.choice([chess.WHITE, chess.BLACK])
                if side_choice == "Random"
                else (chess.WHITE if side_choice == "White" else chess.BLACK)
            )
        else:
            hc = chess.WHITE
        reset_game(chess.STARTING_FEN, hc)
        st.rerun()

    st.divider()
    st.markdown("### 🧠 AI Coach (Optional)")
    secret_key, has_secret = get_groq_api_key()
    if has_secret:
        st.success("Groq API key loaded from Secrets.")
        override = st.text_input("Override Groq Key (optional)", type="password", placeholder="gsk_...")
        groq_api_key = override.strip() if override.strip() else secret_key
    else:
        groq_api_key = st.text_input(
            "Groq API Key",
            type="password",
            placeholder="gsk_...",
            help="Optional — board, bot, hints & PGN work without a key.",
        ).strip()
    groq_models = fetch_groq_models(groq_api_key or "")
    groq_model = st.selectbox("Coach Model", options=groq_models, index=0)
    st.session_state.coach_lang = st.selectbox(
        "Coach Language",
        options=["English", "Roman Urdu"],
        index=0 if st.session_state.coach_lang == "English" else 1,
    )

    st.divider()
    with st.expander("🧩 Load Preset / Custom FEN"):
        preset_pick = st.selectbox("Preset Position", options=list(PRESET_POSITIONS.keys()))
        custom_fen = st.text_input("Or paste custom FEN", value="")
        if st.button("Load Position", use_container_width=True):
            fen_to_load = custom_fen.strip() if custom_fen.strip() else PRESET_POSITIONS[preset_pick]
            try:
                test_b = chess.Board(fen_to_load)
                reset_game(test_b.fen(), test_b.turn if st.session_state.mode == "Play vs AI" else chess.WHITE)
                st.rerun()
            except ValueError as err:
                st.error(f"Invalid FEN: {err}")

# -----------------------------------------------------------------------------
# Hero Banner
# -----------------------------------------------------------------------------
st.markdown(
    """
    <div class="cp-hero">
        <h1>♟️ ChessPulse AI — Play, Analyze & Learn</h1>
        <p>Click-to-move or drag-and-drop chessboard powered by python-chess, a pure-Python alpha-beta engine, and an optional Groq move coach in English or Roman Urdu.</p>
        <div class="cp-badges">
            <span class="cp-pill">Interactive Board (v2)</span>
            <span class="cp-pill">Vs AI & 2-Player</span>
            <span class="cp-pill">Hints & Eval Bar</span>
            <span class="cp-pill">PGN Export</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# -----------------------------------------------------------------------------
# Reconstruct Board & AI Turn Handler
# -----------------------------------------------------------------------------
board = load_board_from_state()
status_text, status_cls, is_over, pgn_result = get_game_status(board, st.session_state.resigned_by)

diff_map = {
    "Beginner (Depth 1)": (1, 0.5, 65),
    "Intermediate (Depth 2)": (2, 1.2, 0),
    "Strong (Depth 3)": (3, 1.8, 0),
}
ai_depth, ai_time, ai_jitter = diff_map[st.session_state.difficulty]

ai_to_move = (
    st.session_state.mode == "Play vs AI"
    and not is_over
    and board.turn != st.session_state.human_color
)
if ai_to_move:
    with st.spinner("🤖 Bot is thinking..."):
        ai_mv, ai_eval = compute_best_move(board, depth=ai_depth, time_limit_s=ai_time, jitter_cp=ai_jitter)
        if ai_mv is not None:
            apply_move(board, ai_mv)
            st.session_state.eval_cp = ai_eval
            st.rerun()

if st.session_state.mode == "2-Player Local" and st.session_state.auto_flip_2p:
    orientation_white = (board.turn == chess.WHITE)
else:
    orientation_white = not st.session_state.flipped

last_move = board.peek() if board.move_stack else None
hint_move = None
if st.session_state.hint_uci:
    try:
        hm = chess.Move.from_uci(st.session_state.hint_uci)
        if hm in board.legal_moves:
            hint_move = hm
    except Exception:
        hint_move = None

can_human_move = (not is_over) and (
    st.session_state.mode == "2-Player Local" or board.turn == st.session_state.human_color
)

# -----------------------------------------------------------------------------
# Main 2-Column Layout: Board (Left) + Controls, Moves & AI Coach (Right)
# -----------------------------------------------------------------------------
col_board, col_panel = st.columns([1.22, 1.0], gap="large")

with col_board:
    if HAS_COMPONENTS_V2:
        board_payload = {
            "fen": board.fen(),
            "turn": "w" if board.turn == chess.WHITE else "b",
            "orientation": "w" if orientation_white else "b",
            "legal_moves": [m.uci() for m in board.legal_moves],
            "last_move": {"from": chess.square_name(last_move.from_square), "to": chess.square_name(last_move.to_square)} if last_move else None,
            "hint": {"from": chess.square_name(hint_move.from_square), "to": chess.square_name(hint_move.to_square)} if hint_move else None,
            "check_sq": chess.square_name(board.king(board.turn)) if board.is_check() and board.king(board.turn) is not None else None,
            "can_move": can_human_move,
            "theme": BOARD_THEMES[theme_name],
            "svgs": PIECE_SVGS,
        }
        result = CHESS_BOARD_COMPONENT(
            data=board_payload,
            on_move_change=lambda: None,
            key="chess_pulse_board_instance",
        )
        raw_trigger = getattr(result, "move", None)
        if isinstance(raw_trigger, dict):
            trg_uci = raw_trigger.get("uci", "")
            trg_fen = raw_trigger.get("fen", "")
            if trg_uci and trg_fen == board.fen() and can_human_move:
                try:
                    mv = chess.Move.from_uci(str(trg_uci))
                    if mv in board.legal_moves:
                        apply_move(board, mv)
                        st.session_state.last_move_notice = ""
                        st.rerun()
                except Exception:
                    pass
    else:
        st.info("Running Streamlit < 1.51: upgrade with `pip install streamlit>=1.51.0` for click/drag board interaction.")
        render_static_svg_fallback(board, orientation_white, last_move, hint_move)

    st.write("")
    undo_disabled = (
        len(st.session_state.uci_history) == 0
        or (
            st.session_state.mode == "Play vs AI"
            and st.session_state.human_color == chess.BLACK
            and len(st.session_state.uci_history) <= 1
        )
    )
    b1, b2, b3, b4 = st.columns(4)
    with b1:
        if st.button("↩️ Undo", use_container_width=True, disabled=undo_disabled):
            if st.session_state.mode == "Play vs AI":
                pops = 2 if (board.turn == st.session_state.human_color and len(st.session_state.uci_history) >= 2) else 1
            else:
                pops = 1
            for _ in range(min(pops, len(st.session_state.uci_history))):
                st.session_state.uci_history.pop()
                st.session_state.san_history.pop()
            st.session_state.resigned_by = None
            st.session_state.hint_uci = None
            nb = load_board_from_state()
            st.session_state.fen = nb.fen()
            st.session_state.eval_cp = evaluate_board_white(nb)
            st.rerun()
    with b2:
        if st.button("🔃 Flip", use_container_width=True):
            st.session_state.flipped = not st.session_state.flipped
            st.rerun()
    with b3:
        if st.button("💡 Hint", use_container_width=True, disabled=(not can_human_move)):
            with st.spinner("Finding hint..."):
                hm, heval = compute_best_move(board, depth=2, time_limit_s=1.0, jitter_cp=0)
            if hm is not None:
                st.session_state.hint_uci = hm.uci()
                st.session_state.eval_cp = heval
                st.session_state.last_move_notice = f"Hint: **{board.san(hm)}** (`{hm.uci()}`)"
                st.rerun()
    with b4:
        if st.button("🏳️ Resign", use_container_width=True, disabled=is_over):
            st.session_state.resigned_by = (
                ("White" if st.session_state.human_color == chess.WHITE else "Black")
                if st.session_state.mode == "Play vs AI"
                else ("White" if board.turn == chess.WHITE else "Black")
            )
            st.rerun()

    if st.session_state.last_move_notice:
        st.info(st.session_state.last_move_notice)

    with st.expander("⌨️ Type a Move (SAN or UCI)"):
        mcol1, mcol2 = st.columns([3, 1])
        with mcol1:
            typed_mv = st.text_input(
                "Enter move",
                placeholder="e.g. e4, Nf3, O-O, or e2e4",
                label_visibility="collapsed",
                key="typed_move_box",
            )
        with mcol2:
            if st.button("Play", use_container_width=True, disabled=(not can_human_move)):
                raw = typed_mv.strip()
                if raw:
                    parsed: Optional[chess.Move] = None
                    try:
                        parsed = board.parse_san(raw)
                    except Exception:
                        try:
                            cand = chess.Move.from_uci(raw.lower())
                            if cand in board.legal_moves:
                                parsed = cand
                        except Exception:
                            parsed = None
                    if parsed is not None:
                        apply_move(board, parsed)
                        st.session_state.last_move_notice = ""
                        st.rerun()
                    else:
                        st.error(f"Illegal or unrecognized move: `{raw}`")

with col_panel:
    st.markdown(
        f'<div class="cp-card {status_cls}">'
        f'<div class="cp-label">Game Status • {html.escape(st.session_state.mode)}</div>'
        f'<div class="cp-status-text">{html.escape(status_text)}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    mat = get_material_info(board)
    eval_label, white_pct = format_eval(st.session_state.eval_cp)
    w_adv_html = f'<span class="cp-adv-badge">+{mat["white_adv"]}</span>' if mat["white_adv"] > 0 else ""
    b_adv_html = f'<span class="cp-adv-badge">+{abs(mat["white_adv"])}</span>' if mat["white_adv"] < 0 else ""
    st.markdown(
        f'<div class="cp-card">'
        f'<div class="cp-label">Engine Evaluation & Material</div>'
        f'<div class="cp-eval-wrap">'
        f'<div class="cp-eval-white" style="width:{white_pct}%;"></div>'
        f'<div class="cp-eval-black"></div>'
        f'</div>'
        f'<div class="cp-eval-meta"><span>White</span><span>Eval: {html.escape(eval_label)}</span><span>Black</span></div>'
        f'<hr style="border-color:rgba(148,163,184,0.2);margin:0.65rem 0;">'
        f'<div class="cp-mat-row"><span><b>White</b> captured:</span><span class="cp-mat-pieces">{mat["captured_by_white"] or "—"} {w_adv_html}</span></div>'
        f'<div class="cp-mat-row"><span><b>Black</b> captured:</span><span class="cp-mat-pieces">{mat["captured_by_black"] or "—"} {b_adv_html}</span></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    tab_moves, tab_coach = st.tabs(["📜 Moves & PGN", "🧠 AI Coach"])

    with tab_moves:
        san_list = st.session_state.san_history
        if not san_list:
            st.markdown('<div class="cp-card"><span style="color:#94a3b8;">No moves played yet. Click or drag any piece to start!</span></div>', unsafe_allow_html=True)
        else:
            rows_html = []
            for i in range(0, len(san_list), 2):
                mnum = (i // 2) + 1
                w_mv = html.escape(san_list[i])
                if i == len(san_list) - 1:
                    w_mv = f'<span class="cp-move-last">{w_mv}</span>'
                b_mv = html.escape(san_list[i + 1]) if i + 1 < len(san_list) else ""
                if i + 1 == len(san_list) - 1:
                    b_mv = f'<span class="cp-move-last">{b_mv}</span>'
                rows_html.append(
                    f'<div class="cp-move-row"><span class="cp-move-num">{mnum}.</span><span>{w_mv}</span><span>{b_mv}</span></div>'
                )
            st.markdown(f'<div class="cp-card"><div class="cp-moves-box">{"".join(rows_html)}</div></div>', unsafe_allow_html=True)

        w_label = (
            "You" if (st.session_state.mode == "Play vs AI" and st.session_state.human_color == chess.WHITE)
            else ("Bot" if st.session_state.mode == "Play vs AI" else "White")
        )
        b_label = (
            "You" if (st.session_state.mode == "Play vs AI" and st.session_state.human_color == chess.BLACK)
            else ("Bot" if st.session_state.mode == "Play vs AI" else "Black")
        )
        pgn_text = build_pgn_string(
            st.session_state.initial_fen, st.session_state.uci_history, pgn_result, w_label, b_label
        )
        st.download_button(
            "⬇️ Download Game (.pgn)",
            data=pgn_text,
            file_name=f"chesspulse_{date.today().isoformat()}.pgn",
            mime="application/x-chess-pgn",
            use_container_width=True,
        )
        with st.expander("Current FEN"):
            st.code(board.fen(), language="text")

    with tab_coach:
        if not HAS_GROQ or not groq_api_key:
            st.info(
                "Add a free `GROQ_API_KEY` in the sidebar (or Streamlit Secrets) to unlock move explanations, plans & Roman Urdu coaching. "
                "The board, bot, Hint button, and Eval Bar work without any API key."
            )
        else:
            cq1, cq2 = st.columns(2)
            cq3, cq4 = st.columns(2)
            if cq1.button("Explain last move", use_container_width=True):
                st.session_state.pending_coach_q = "Briefly explain the last move played: what idea is behind it, and did it help or hurt?"
            if cq2.button("Best plan right now?", use_container_width=True):
                st.session_state.pending_coach_q = "Based on the Python engine's recommended move and position, what plan should the side to move follow next?"
            if cq3.button("Any tactics / threats?", use_container_width=True):
                st.session_state.pending_coach_q = "Point out the main threats, hanging pieces, or tactical ideas in this position."
            if cq4.button("Roman Urdu mein batao", use_container_width=True):
                st.session_state.pending_coach_q = "Is position ko asaan Roman Urdu mein samjhao aur agla behtareen move kyun acha hai batao."

            coach_box = st.container(height=230)
            with coach_box:
                for cm in st.session_state.coach_messages:
                    with st.chat_message(cm["role"], avatar="🧑‍🎓" if cm["role"] == "user" else "♟️"):
                        st.markdown(cm["content"])

            typed_q = st.chat_input("Ask your chess coach...", key="coach_chat_input")
            coach_q = typed_q or st.session_state.pending_coach_q
            if st.session_state.pending_coach_q:
                st.session_state.pending_coach_q = None

            if coach_q:
                st.session_state.coach_messages.append({"role": "user", "content": coach_q})
                rec_mv, rec_eval = compute_best_move(board, depth=2, time_limit_s=0.9, jitter_cp=0)
                rec_san = board.san(rec_mv) if rec_mv else None
                rec_uci = rec_mv.uci() if rec_mv else None
                rec_eval_lbl, _ = format_eval(rec_eval)
                ctx = build_coach_context(board, st.session_state.san_history, rec_eval_lbl, rec_san, rec_uci)

                sys_prompt = (
                    f"You are ChessPulse AI, a friendly, accurate chess coach replying in {st.session_state.coach_lang}.\n"
                    "STRICT RULES:\n"
                    "1. Use ONLY the verified position facts, legal moves, evaluation, and recommended move from the Python engine below — avoid inventing illegal moves.\n"
                    "2. Keep explanations clear, concise (3–5 short bullets or 1 tight paragraph), and practical for club/casual players.\n"
                    "3. If the user asks in Roman Urdu or Coach Language is Roman Urdu, reply in clean, easy Roman Urdu.\n\n"
                    f"{ctx}"
                )
                msgs = [{"role": "system", "content": sys_prompt}] + [
                    {"role": m["role"], "content": m["content"]}
                    for m in st.session_state.coach_messages[-5:-1]
                ] + [{"role": "user", "content": coach_q}]

                with coach_box:
                    with st.chat_message("user", avatar="🧑‍🎓"):
                        st.markdown(coach_q)
                    with st.chat_message("assistant", avatar="♟️"):
                        try:
                            full_txt = st.write_stream(stream_groq_reply(groq_api_key, groq_model, msgs))
                        except Exception as err:
                            full_txt = f"Groq API error: {err}"
                            st.error(full_txt)
                st.session_state.coach_messages.append({"role": "assistant", "content": full_txt})
