"""
Beta4 - Connect Four Competition Bot
Deep negamax with alpha-beta pruning, killer moves, and strict time control.

Author: Ojasw Kant (ok859)
"""

from pingv4 import AbstractBot, ConnectFourBoard, CellState
import time

# Transposition table flags
EXACT = 0
LOWER = 1
UPPER = 2


class ok859(AbstractBot):
    @property
    def strategy_name(self) -> str:
        return "Beta4-Negamax"

    @property
    def author_name(self) -> str:
        return "Ojasw Kant"

    @property
    def author_netid(self) -> str:
        return "ok859"

    def __init__(self, color=None):
        self.color = color
        self.tt = {}  # transposition table
        self.nodes = 0
        self.t0 = 0.0
        self.abort = False
        self.TIME_LIMIT = 4.0  # hard cap per move (must be < 10s)

        # Killer moves per depth (2 per depth)
        self.killers = [[None, None] for _ in range(50)]

        # Column ordering: center first
        self.COL_ORDER = [3, 2, 4, 1, 5, 0, 6]

        # Scoring weights for window evaluation
        # col weights for positional score
        self.COL_WEIGHT = [0, 1, 2, 3, 2, 1, 0]

    # -----------------------------------------------------------------
    def get_move(self, board: ConnectFourBoard) -> int:
        self.t0 = time.time()
        self.abort = False
        self.nodes = 0

        valid = board.get_valid_moves()
        if len(valid) == 1:
            return valid[0]

        # --- instant win ---
        for m in valid:
            if board.make_move(m).is_victory:
                return m

        # --- instant block ---
        # simulate opponent turn: for each col, if opponent playing there wins, block
        block = self._must_block(board, valid)
        if block is not None:
            return block

        # --- iterative deepening ---
        best = valid[0]
        if 3 in valid:
            best = 3  # default to center

        pieces = sum(board.column_heights)
        max_depth = min(42 - pieces, 30)  # don't go past end of game

        for depth in range(1, max_depth + 1):
            if self._timeout():
                break
            move, score = self._root_search(board, depth, valid)
            if not self.abort and move is not None:
                best = move
                # found forced win, stop
                if score > 90000:
                    break

        return best

    # -----------------------------------------------------------------
    def _must_block(self, board, valid):
        """Check if opponent wins if we don't block a specific column."""
        # We need to find: which column, if opponent played there, wins?
        # Since it's our turn, we can't directly let opponent play.
        # Trick: for each valid column c, play any other move, then check
        # if opponent can win at c.
        threats = []
        # Pick a "dummy" move (first valid)
        for c in valid:
            # Check: after we play some other move, can opponent win at c?
            for other in valid:
                if other == c:
                    continue
                after = board.make_move(other)
                opp_valid = after.get_valid_moves()
                if c in opp_valid:
                    if after.make_move(c).is_victory:
                        threats.append(c)
                break  # only need one other move to test
        if len(threats) == 1:
            return threats[0]
        if len(threats) > 1:
            # Multiple threats - we're likely losing, but block one
            # Prefer center
            threats.sort(key=lambda x: abs(x - 3))
            return threats[0]
        return None

    # -----------------------------------------------------------------
    def _root_search(self, board, depth, valid):
        ordered = self._order_moves(valid, board.hash, depth)
        best_move = ordered[0]
        best_score = -999999
        alpha = -999999
        beta = 999999

        for m in ordered:
            if self._timeout():
                break
            nb = board.make_move(m)
            if nb.is_victory:
                return m, 100000 + depth
            s = -self._negamax(nb, depth - 1, -beta, -alpha, 1)
            if self.abort:
                break
            if s > best_score:
                best_score = s
                best_move = m
            alpha = max(alpha, s)

        return best_move, best_score

    # -----------------------------------------------------------------
    def _negamax(self, board, depth, alpha, beta, ply):
        self.nodes += 1
        if self.nodes & 4095 == 0 and self._timeout():
            return 0

        a0 = alpha
        h = board.hash

        # TT lookup
        entry = self.tt.get(h)
        if entry is not None:
            td, ts, tf, tm = entry
            if td >= depth:
                if tf == EXACT:
                    return ts
                elif tf == LOWER:
                    alpha = max(alpha, ts)
                elif tf == UPPER:
                    beta = min(beta, ts)
                if alpha >= beta:
                    return ts

        # terminal
        if board.is_victory:
            return -(100000 + depth)
        if board.is_draw:
            return 0
        if depth <= 0:
            return self._eval(board)

        valid = board.get_valid_moves()
        ordered = self._order_moves(valid, h, ply)

        best = -999999
        best_m = ordered[0]

        for m in ordered:
            nb = board.make_move(m)
            s = -self._negamax(nb, depth - 1, -beta, -alpha, ply + 1)
            if self.abort:
                return 0
            if s > best:
                best = s
                best_m = m
            alpha = max(alpha, s)
            if alpha >= beta:
                # store killer
                k = self.killers[ply]
                if k[0] != m:
                    k[1] = k[0]
                    k[0] = m
                break

        # TT store
        if best <= a0:
            flag = UPPER
        elif best >= beta:
            flag = LOWER
        else:
            flag = EXACT
        self.tt[h] = (depth, best, flag, best_m)

        return best

    # -----------------------------------------------------------------
    def _order_moves(self, moves, board_hash, ply):
        """Order: TT best move > killer moves > center preference."""
        tt_best = None
        entry = self.tt.get(board_hash)
        if entry is not None:
            tt_best = entry[3]

        k0 = self.killers[ply][0] if ply < 50 else None
        k1 = self.killers[ply][1] if ply < 50 else None

        def prio(m):
            if m == tt_best:
                return -200
            if m == k0:
                return -100
            if m == k1:
                return -90
            return abs(m - 3)  # center preference

        return sorted(moves, key=prio)

    # -----------------------------------------------------------------
    def _eval(self, board):
        """Evaluate position for current player."""
        cp = board.current_player
        op = CellState.Yellow if cp == CellState.Red else CellState.Red
        cs = board.cell_states  # cs[col][row]

        score = 0

        # --- Window evaluation ---
        # Horizontal
        for r in range(6):
            for c in range(4):
                mc = oc = ec = 0
                for i in range(4):
                    cell = cs[c + i][r]
                    if cell == cp:
                        mc += 1
                    elif cell == op:
                        oc += 1
                    else:
                        ec += 1
                score += self._window_score(mc, oc, ec)

        # Vertical
        for c in range(7):
            for r in range(3):
                mc = oc = ec = 0
                for i in range(4):
                    cell = cs[c][r + i]
                    if cell == cp:
                        mc += 1
                    elif cell == op:
                        oc += 1
                    else:
                        ec += 1
                score += self._window_score(mc, oc, ec)

        # Diagonal /
        for r in range(3):
            for c in range(4):
                mc = oc = ec = 0
                for i in range(4):
                    cell = cs[c + i][r + i]
                    if cell == cp:
                        mc += 1
                    elif cell == op:
                        oc += 1
                    else:
                        ec += 1
                score += self._window_score(mc, oc, ec)

        # Diagonal \
        for r in range(3, 6):
            for c in range(4):
                mc = oc = ec = 0
                for i in range(4):
                    cell = cs[c + i][r - i]
                    if cell == cp:
                        mc += 1
                    elif cell == op:
                        oc += 1
                    else:
                        ec += 1
                score += self._window_score(mc, oc, ec)

        # --- Center / positional bonus ---
        for c in range(7):
            w = self.COL_WEIGHT[c]
            if w == 0:
                continue
            for r in range(board.column_heights[c]):
                cell = cs[c][r]
                if cell == cp:
                    score += w
                elif cell == op:
                    score -= w

        return score

    # -----------------------------------------------------------------
    @staticmethod
    def _window_score(my, opp, empty):
        if my > 0 and opp > 0:
            return 0
        if my == 4:
            return 100000
        if opp == 4:
            return -100000
        if my == 3 and empty == 1:
            return 50
        if opp == 3 and empty == 1:
            return -65  # prioritize blocking
        if my == 2 and empty == 2:
            return 5
        if opp == 2 and empty == 2:
            return -5
        return 0

    # -----------------------------------------------------------------
    def _timeout(self):
        if time.time() - self.t0 > self.TIME_LIMIT:
            self.abort = True
            return True
        return False


Bot = ok859
