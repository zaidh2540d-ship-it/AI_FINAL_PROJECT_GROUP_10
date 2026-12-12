"""Game screen: board, slide animations, highlights, draw rules (claim / offer), AI in a background thread."""
import math
import threading
import time

import pygame

from chess_ai.core.board import Board
from chess_ai.core.constants import square_name
from chess_ai.engine import search
from chess_ai.engine.evaluation import evaluate
from chess_ai.ui import sprites as S
from chess_ai.ui.widgets import Button, rounded_panel, text

TILE, BOARD, PANEL_PX, PAD = S.TILE, S.BOARD, S.PANEL_PX, 14
OFF = (TILE - S.SPRITE) // 2                                 # centres a 20px sprite in a 24px tile
ANIM_SECS = 0.22


class GameScreen:
    def __init__(self, app, white_cfg, black_cfg):
        self.app = app
        self.cfg = {"w": dict(white_cfg), "b": dict(black_cfg)}      # {'kind': 'human' | algo name, 'depth': int}
        self.algos = search.available()
        self.canvas = pygame.Surface((BOARD, BOARD))                  # low-res board canvas, upscaled later
        self.gen, self.results = 0, {}
        self.eval_pos, self.eval_target, self._last_t = 0.5, 0.5, time.time()
        self.btn_undo = Button("Undo", S.BTN["blue"], self.undo, size="md")
        self.btn_redo = Button("Redo", S.BTN["teal"], self.redo, size="md")
        self.btn_algo = Button("AI", S.BTN["amber"], self.next_algo, size="md")
        self.btn_depth = Button("Depth", S.BTN["amber"], self.next_depth, size="md")
        self.btn_draw = Button("Offer draw", S.BTN["pink"], self.on_draw, size="md")
        self.btn_pause = Button("Pause", S.BTN["amber"], self.toggle_pause, size="md")
        self.btn_new = Button("New game", S.BTN["green"], self.new_game, size="md")
        self.btn_setup = Button("Setup", S.BTN["violet"], app.goto_setup, size="md", fg=S.TEXT)
        self.btn_yes = Button("Accept", S.BTN["green"], lambda: self.answer_offer(True), size="md", delay=0.1)
        self.btn_no = Button("Decline", S.BTN["coral"], lambda: self.answer_offer(False), size="md", delay=0.1)
        self.new_game()

    def human(self, side): return self.cfg[side]["kind"] == "human"
    def is_human_vs_ai(self): return self.human("w") != self.human("b")
    def is_ai_vs_ai(self): return not self.human("w") and not self.human("b")
    def panel_buttons(self):
        mid_btn = self.btn_pause if self.is_ai_vs_ai() else self.btn_draw
        return (self.btn_undo, self.btn_redo, self.btn_algo, self.btn_depth, mid_btn, self.btn_new, self.btn_setup)

    # ------------------------------------------------------------ state
    def new_game(self):
        self.gen += 1                                                 # invalidates any AI thread still running
        self.board = Board()
        self.redo_stack, self.move_log, self.redo_log, self.hist_scroll = [], [], [], 0
        self.hist_rect = pygame.Rect(0, 0, 0, 0)
        self.selected = self.last = self.promo = self.popup = None    # clicked square / (from,to) / promo moves / draw-offer side
        self.anims, self.ghosts, self.thinking, self.paused = [], [], False, False
        self.eval_pos, self.eval_target = 0.5, 0.5
        self.banner = self.note = self.forced = ""                    # banner: AI problems | note: short messages | forced: agreed/claimed draw
        self.refresh()

    @staticmethod
    def _eval_fraction(cp: int) -> float:
        """Map centipawns (White POV) to [0.0, 1.0] White share (left side)."""
        if abs(cp) >= 50_000: return 1.0 if cp > 0 else 0.0
        frac = 1.0 / (1.0 + math.pow(10.0, -max(-2000, min(2000, cp)) / 400.0))
        return max(0.04, min(0.96, frac))

    def refresh(self):                                                # recompute cached facts after every board change
        b = self.board
        self.legal, self.check = b.legal_moves(), b.in_check()
        self.result = "1/2-1/2" if self.forced else b.result()
        self.claim = "" if self.result else b.claimable_draw()
        if not self.result: self.status = ""
        elif self.result == "1/2-1/2": self.status = "Draw: " + (self.forced or b.draw_reason())
        else: self.status = "Checkmate! " + ("White" if self.result == "1-0" else "Black") + " wins"
        try:
            cp = evaluate(b)
            self.eval_text = f"eval {cp / 100:+.2f}"                 # live feedback for TODO(7)
            if self.result == "1-0": self.eval_target = 1.0
            elif self.result == "0-1": self.eval_target = 0.0
            elif self.result == "1/2-1/2": self.eval_target = 0.5
            else: self.eval_target = self._eval_fraction(cp)
        except NotImplementedError:
            self.eval_text = "eval: TODO(7)"
            self.eval_target = 0.5                                    # static balanced bar until TODO(7) is done
        except Exception:
            self.eval_text = "eval: error"
            self.eval_target = 0.5

    def _format_move(self, m):
        b = self.board
        piece = b.piece_at(m.frm)
        ptype = piece.upper()
        if m.flag == "castle_k": return piece, "O-O"
        if m.flag == "castle_q": return piece, "O-O-O"
        cap = b.is_capture(m)
        if ptype == "P":
            body = ("abcdefgh"[m.frm % 8] + "x" if cap else "") + square_name(m.to) + ("=" + m.promo.upper() if m.promo else "")
            return piece, body
        other = [o for o in self.legal if o.to == m.to and o.frm != m.frm and b.piece_at(o.frm).upper() == ptype]
        dis = ""
        if other:
            if all(o.frm % 8 != m.frm % 8 for o in other): dis = "abcdefgh"[m.frm % 8]
            elif all(o.frm // 8 != m.frm // 8 for o in other): dis = str(8 - m.frm // 8)
            else: dis = square_name(m.frm)
        return piece, dis + ("x" if cap else "") + square_name(m.to)

    def play(self, m):
        b = self.board
        white = b.turn == "w"
        piece, san = self._format_move(m)
        cap_sq = m.to + (8 if white else -8) if m.flag == "ep" else m.to
        cap, now = b.piece_at(cap_sq), time.time()
        self.anims = [dict(p=piece, a=m.frm, b=m.to, t0=now)]         # main piece slides
        rook = "R" if white else "r"
        if m.flag == "castle_k": self.anims.append(dict(p=rook, a=m.to + 1, b=m.to - 1, t0=now))
        if m.flag == "castle_q": self.anims.append(dict(p=rook, a=m.to - 2, b=m.to + 1, t0=now))
        self.ghosts = [(cap_sq, cap)] if cap != "." else []           # captured piece stays visible until the slide ends
        b.make_move(m)                                                # board is already in the NEW state
        self.redo_stack.clear(); self.redo_log.clear()
        self.last, self.selected, self.promo, self.note = (m.frm, m.to), None, None, ""
        self.refresh()
        if self.check: san += "#" if not self.legal else "+"
        self.move_log.append((piece, san))
        self.hist_scroll = 10**9                                      # auto-scroll to latest move
        if self.result: self.app.sounds.play("game_end")
        elif self.check: self.app.sounds.play("check")
        elif m.promo: self.app.sounds.play("promote")
        elif m.flag in ("castle_k", "castle_q"): self.app.sounds.play("castle")
        elif cap != ".": self.app.sounds.play("capture")
        else: self.app.sounds.play("move")

    def toggle_pause(self):
        if not self.is_ai_vs_ai(): return
        self.paused = not self.paused
        if self.paused:
            self.gen += 1
            self.thinking = False
            self.results.clear()

    def can_undo(self):
        if self.anims or self.promo or self.popup: return False
        if self.is_human_vs_ai():
            needed = 2 if self.human(self.board.turn) else 1
            return len(self.board.history) >= needed
        return len(self.board.history) >= 1

    def can_redo(self):
        return bool(self.redo_stack) and not (self.anims or self.promo or self.popup)

    def undo(self):
        b = self.board
        if not self.can_undo(): return
        plies = (2 if self.human(b.turn) else 1) if self.is_human_vs_ai() else 1
        for _ in range(plies):
            self.redo_stack.append(b.history[-1][0])
            if self.move_log: self.redo_log.append(self.move_log.pop())
            b.unmake_move()
        if self.is_ai_vs_ai(): self.paused = True
        self.gen += 1
        self.thinking, self.anims, self.ghosts, self.selected, self.promo, self.forced, self.popup = False, [], [], None, None, "", None
        self.last = (b.history[-1][0].frm, b.history[-1][0].to) if b.history else None
        self.note = ""
        self.refresh()

    def redo(self):
        b = self.board
        if not self.can_redo(): return
        b.make_move(self.redo_stack.pop())
        if self.redo_log: self.move_log.append(self.redo_log.pop())
        if self.is_human_vs_ai() and self.redo_stack and not self.human(b.turn):
            b.make_move(self.redo_stack.pop())
            if self.redo_log: self.move_log.append(self.redo_log.pop())
        if self.is_ai_vs_ai(): self.paused = True
        self.gen += 1
        self.thinking, self.anims, self.ghosts, self.selected, self.promo, self.forced, self.popup = False, [], [], None, None, "", None
        self.last = (b.history[-1][0].frm, b.history[-1][0].to) if b.history else None
        self.note = ""
        self.hist_scroll = 10**9
        self.refresh()

    def next_algo(self):                                              # key A: next algorithm for every AI side
        for s in "wb":
            if not self.human(s): self.cfg[s]["kind"] = self.algos[(self.algos.index(self.cfg[s]["kind"]) + 1) % len(self.algos)]
        self.gen += 1; self.thinking = False; self.banner = ""

    def next_depth(self):                                             # key D: depth 1..5 for every AI side
        for s in "wb":
            if not self.human(s): self.cfg[s]["depth"] = self.cfg[s].get("depth", 2) % 5 + 1

    # ------------------------------------------------------------ draw rules
    def on_draw(self):
        if self.result or self.anims or self.promo or self.popup or not self.human(self.board.turn): return
        side = self.board.turn
        if self.claim: return self.claim_draw(self.claim + " (claimed)")      # rule-based claim: no agreement needed
        other = "b" if side == "w" else "w"
        if self.human(other): self.popup = side                       # a human opponent decides in a popup
        else: self.ai_answers_offer(other)

    def ai_answers_offer(self, ai):
        try:
            e = evaluate(self.board)
            accept = (e if ai == "w" else -e) <= 0                    # the AI accepts if it is not ahead
        except Exception: accept = False                              # no evaluation yet -> declines
        if accept: self.claim_draw("agreement")
        else: self.note = "AI declined the draw offer"

    def answer_offer(self, accept):
        self.popup = None
        if accept: self.claim_draw("agreement")
        else: self.note = "Draw offer declined"

    def claim_draw(self, reason):
        self.forced, self.popup = reason, None
        self.refresh()
        self.app.sounds.play("game_end")

    def origin(self):
        sw, sh = self.app.screen.get_size()
        bw = BOARD * self.app.scale
        return max(0, (sw - (bw + PANEL_PX)) // 2), max(0, (sh - bw) // 2)

    # ------------------------------------------------------------ input
    def handle(self, e):
        if e.type == pygame.KEYDOWN:
            k = e.key
            if k == pygame.K_ESCAPE: self.app.goto_setup()
            elif k == pygame.K_r: self.new_game()
            elif k == pygame.K_u: self.undo()
            elif k == pygame.K_y: self.redo()
            elif k == pygame.K_a: self.next_algo()
            elif k == pygame.K_d: self.next_depth()
            elif k == pygame.K_h: self.on_draw()
            elif k == pygame.K_SPACE: self.toggle_pause()
            return
        if self.popup:                                                # the draw-offer popup blocks everything else
            for b in (self.btn_yes, self.btn_no):
                if b.handle(e): return
            return
        for b in self.panel_buttons():
            if b.handle(e): return
        if e.type == pygame.MOUSEWHEEL and self.hist_rect.collidepoint(pygame.mouse.get_pos()):
            self.hist_scroll = max(0, self.hist_scroll - e.y)
            return
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            ox, oy = self.origin()
            self.click((e.pos[0] - ox) // self.app.scale, (e.pos[1] - oy) // self.app.scale)    # screen px -> canvas px

    def click(self, x, y):
        b = self.board
        if not self.human(b.turn) or self.anims or self.result or not (0 <= x < BOARD and 0 <= y < BOARD): return
        if self.promo:                                                # promotion picker is open
            x0, y0 = (BOARD - 4 * TILE) // 2, (BOARD - TILE) // 2
            i = (x - x0) // TILE
            if y0 <= y < y0 + TILE and 0 <= i < 4: self.play(self.promo[i])
            self.promo = None
            return                                                    # any click outside cancels
        sq = (y // TILE) * 8 + x // TILE
        picks = [m for m in self.legal if m.frm == self.selected and m.to == sq]
        if len(picks) > 1: self.promo = picks                         # same from/to, 4 promo pieces -> ask
        elif picks: self.play(picks[0])
        else:
            p = b.piece_at(sq)
            self.selected = sq if p != "." and p.isupper() == (b.turn == "w") else None

    # ------------------------------------------------------------ AI (background thread: the UI never freezes)
    def _think(self, gen, board, cfg):
        try:
            m = search.best_move(board, cfg.get("depth", 2), cfg["kind"])
        except Exception as ex:
            self.banner = f"TODO: {cfg['kind']} not written yet - random move" if isinstance(ex, NotImplementedError) \
                else f"{cfg['kind']} crashed: {ex}"
            m = search.best_move(board, 1, "random")
        self.results[gen] = m

    def update(self, now):
        dt = max(0.0, min(0.1, now - self._last_t))
        self._last_t = now
        if abs(self.eval_pos - self.eval_target) > 0.001:
            self.eval_pos += (self.eval_target - self.eval_pos) * (1.0 - math.exp(-9.0 * dt))
        else:
            self.eval_pos = self.eval_target
        for b in (*self.panel_buttons(), self.btn_yes, self.btn_no): b.update(now)
        self.anims = [a for a in self.anims if now - a["t0"] < ANIM_SECS]
        if not self.anims: self.ghosts = []
        side = self.board.turn
        if self.result or self.anims or self.promo or self.popup or self.human(side) or self.paused: return
        if self.claim: return self.claim_draw(self.claim + " (claimed by AI)")      # engines always claim
        if not self.thinking:
            self.thinking = True
            threading.Thread(target=self._think, args=(self.gen, self.board.copy(), self.cfg[side]), daemon=True).start()
        elif self.gen in self.results:
            self.thinking = False
            self.play(self.results.pop(self.gen))

    # ------------------------------------------------------------ drawing
    def tint(self, sq, rgba):
        ov = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
        ov.fill(rgba)
        self.canvas.blit(ov, ((sq % 8) * TILE, (sq // 8) * TILE))

    def piece(self, p, x, y):
        self.canvas.blit(self.app.sprites[p], (x + OFF, y + OFF))

    def describe(self, side):
        c = self.cfg[side]
        return "Human" if c["kind"] == "human" else c["kind"] + ("" if c["kind"] == "random" else f" d{c.get('depth', 2)}")

    def draw(self, now):
        app, c, b, scr = self.app, self.canvas, self.board, self.app.screen
        c.fill(S.BG)
        for sq in range(64):
            r, col = divmod(sq, 8)
            c.fill(S.LIGHT if (r + col) % 2 == 0 else S.DARK, (col * TILE, r * TILE, TILE, TILE))
        for s in (self.last or ()): self.tint(s, (255, 235, 90, 110))                           # last move
        if self.check: self.tint(b.squares.index("K" if b.turn == "w" else "k"), (230, 50, 50, 170))
        if self.selected is not None:
            self.tint(self.selected, (255, 255, 255, 130))                                       # selected piece
            for to, cap in {(m.to, b.piece_at(m.to) != "." or m.flag == "ep") for m in self.legal if m.frm == self.selected}:
                if cap: self.tint(to, (230, 70, 50, 150))                                        # capture target
                else:
                    dot = max(6, TILE // 4)
                    off = (TILE - dot) // 2
                    c.fill(S.DOT, ((to % 8) * TILE + off, (to // 8) * TILE + off, dot, dot))      # quiet move dot
        hidden = {a["b"] for a in self.anims}                                                    # destinations being animated
        for sq, p in enumerate(b.squares):
            if p != "." and sq not in hidden: self.piece(p, (sq % 8) * TILE, (sq // 8) * TILE)
        for sq, p in self.ghosts: self.piece(p, (sq % 8) * TILE, (sq // 8) * TILE)
        for a in self.anims:
            t = min(1.0, (now - a["t0"]) / ANIM_SECS)
            e = t * t * (3 - 2 * t)                                                              # smoothstep ease in/out
            ax, ay, bx, by = (a["a"] % 8) * TILE, (a["a"] // 8) * TILE, (a["b"] % 8) * TILE, (a["b"] // 8) * TILE
            y = round(ay + (by - ay) * e) - (round(5 * math.sin(math.pi * t)) if a["p"] in "Nn" else 0)   # knights hop
            self.piece(a["p"], round(ax + (bx - ax) * e), y)
        if self.promo:                                                                           # promotion picker
            ov = pygame.Surface((BOARD, BOARD), pygame.SRCALPHA)
            ov.fill((0, 0, 0, 150))
            c.blit(ov, (0, 0))
            x0, y0 = (BOARD - 4 * TILE) // 2, (BOARD - TILE) // 2
            for i, pr in enumerate("qrbn"):
                c.fill(S.LIGHT if i % 2 == 0 else S.DARK, (x0 + i * TILE, y0, TILE, TILE))
                self.piece(pr.upper() if b.turn == "w" else pr, x0 + i * TILE, y0)
        bw = BOARD * app.scale                                                                   # board width in real pixels
        ox, oy = self.origin()
        scr.fill(S.BG)
        scr.blit(pygame.transform.scale(c, (bw, bw)), (ox, oy))                                  # nearest-neighbour upscale = pixel look
        ts, f = TILE * app.scale, app.fonts["sm"]
        for i in range(8):                                                                       # coordinates, crisp at real resolution
            img = f.render("abcdefgh"[i], app.aa, S.DARK if (7 + i) % 2 == 0 else S.LIGHT)
            scr.blit(img, (ox + i * ts + ts - img.get_width() - 4, oy + bw - img.get_height() - 2))
            img = f.render(str(8 - i), app.aa, S.DARK if i % 2 == 0 else S.LIGHT)
            scr.blit(img, (ox + 4, oy + i * ts + 2))
        # ---- side panel ----
        scr.fill(S.PANEL_BG, (ox + bw, oy, PANEL_PX, bw))
        x, wrap, st = ox + bw + PAD, PANEL_PX - 2 * PAD, search.last_stats
        y = text(app, scr, "PIXEL CHESS", (x, oy + PAD), S.GOLD, "lg")
        y = text(app, scr, ("White" if b.turn == "w" else "Black") + " to move" + ("  CHECK!" if self.check else ""), (x, y + 4),
                 S.RED if self.check else S.TEXT)
        y = text(app, scr, f"White: {self.describe('w')}", (x, y), S.DIM)
        y = text(app, scr, f"Black: {self.describe('b')}", (x, y), S.DIM)
        y = text(app, scr, self.eval_text, (x, y + 4), S.DIM)
        # ---- horizontal evaluation bar (left = White, right = Black) ----
        bar_r = pygame.Rect(x, y + 2, wrap, 14)
        pygame.draw.rect(scr, (24, 20, 34), bar_r, border_radius=7)
        white_w = max(0, min(bar_r.w, round(bar_r.w * self.eval_pos)))
        if white_w > 0:
            left_r = pygame.Rect(bar_r.x, bar_r.y, white_w, bar_r.h)
            pygame.draw.rect(scr, (236, 228, 210), left_r,
                           border_top_left_radius=7, border_bottom_left_radius=7,
                           border_top_right_radius=7 if white_w >= bar_r.w - 2 else 0,
                           border_bottom_right_radius=7 if white_w >= bar_r.w - 2 else 0)
        pygame.draw.rect(scr, (86, 76, 118), bar_r, width=1, border_radius=7)
        pygame.draw.line(scr, S.GOLD, (bar_r.centerx, bar_r.y + 1), (bar_r.centerx, bar_r.bottom - 2), 1)
        y = bar_r.bottom + 6
        if self.thinking: y = text(app, scr, "thinking" + "." * (int(now * 3) % 4), (x, y), S.GOLD)
        elif self.paused and self.is_ai_vs_ai(): y = text(app, scr, "paused", (x, y), S.GOLD)
        elif st.nodes: y = text(app, scr, f"nodes {st.nodes}  prunes {st.prunes}  {st.seconds:.2f}s", (x, y), S.DIM, "sm", wrap=wrap)
        msg = self.banner or self.note or (("Draw available: " + self.claim) if self.claim else "")
        if msg:
            text(app, scr, msg, (x, y + 2), S.RED if self.banner else S.GOLD, "sm", wrap=wrap)
        # ---- move history box (fixed height between reserved status area and buttons) ----
        top_y, bot_y = oy + 208, oy + bw - 234
        if bot_y - top_y >= 64:
            self.hist_rect = pygame.Rect(x, top_y, wrap, bot_y - top_y)
            rounded_panel(scr, self.hist_rect, (30, 25, 46), 14, depth=4)
            f_sm, row_h = app.fonts["sm"], 22
            rows = (len(self.move_log) + 1) // 2
            vis_rows = max(1, (self.hist_rect.h - 14) // row_h)
            max_scroll = max(0, rows - vis_rows)
            self.hist_scroll = min(self.hist_scroll, max_scroll)
            clip_prev = scr.get_clip()
            scr.set_clip(self.hist_rect.inflate(-8, -8))
            col_w = (self.hist_rect.w - 46) // 2
            for idx in range(self.hist_scroll, min(rows, self.hist_scroll + vis_rows)):
                ry = self.hist_rect.y + 7 + (idx - self.hist_scroll) * row_h
                if idx % 2 == 1:
                    pygame.draw.rect(scr, (36, 30, 56), (self.hist_rect.x + 6, ry - 1, self.hist_rect.w - 12, row_h - 1), border_radius=6)
                scr.blit(f_sm.render(f"{idx + 1}.", app.aa, S.DIM), (self.hist_rect.x + 10, ry + 2))
                for side_i in (0, 1):
                    mi = idx * 2 + side_i
                    if mi >= len(self.move_log): break
                    mp, msan = self.move_log[mi]
                    mx = self.hist_rect.x + 42 + side_i * col_w
                    if mp.upper() != "P" and not msan.startswith("O-"):
                        scr.blit(app.mini(mp, 16), (mx, ry + 2))
                        mx += 19
                    is_last = mi == len(self.move_log) - 1
                    scr.blit(f_sm.render(msan, app.aa, S.GOLD if is_last else S.TEXT), (mx, ry + 2))
            scr.set_clip(clip_prev)
        else:
            self.hist_rect = pygame.Rect(0, 0, 0, 0)
        bwid, bh, gap = PANEL_PX - 2 * PAD, 44, 12
        half_w = (bwid - gap) // 2
        lx, rx = ox + bw + PAD + half_w // 2, ox + bw + PANEL_PX - PAD - half_w // 2
        bx = ox + bw + PANEL_PX // 2
        ai_sides = [self.cfg[s] for s in "wb" if not self.human(s)]
        has_ai = bool(ai_sides)
        has_depth = any(c["kind"] != "random" for c in ai_sides)
        self.btn_undo.enabled = self.can_undo()
        self.btn_redo.enabled = self.can_redo()
        self.btn_algo.enabled = has_ai
        self.btn_algo.label = f"AI: {ai_sides[0]['kind'][:9]}" if has_ai else "AI: none"
        self.btn_depth.enabled = has_depth
        self.btn_depth.label = f"Depth: {ai_sides[0].get('depth', 2)}" if has_depth else "Depth: -"
        self.btn_draw.label = "Claim draw" if self.claim else "Offer draw"
        self.btn_draw.enabled = not (self.result or self.anims or self.promo or self.popup) and self.human(b.turn)
        self.btn_pause.label = "Play" if self.paused else "Pause"
        self.btn_pause.colors = S.BTN["green"] if self.paused else S.BTN["amber"]
        self.btn_pause.enabled = not self.result
        self.btn_undo.place(lx, oy + bw - 202, half_w, bh)
        self.btn_redo.place(rx, oy + bw - 202, half_w, bh)
        self.btn_algo.place(lx, oy + bw - 146, half_w, bh)
        self.btn_depth.place(rx, oy + bw - 146, half_w, bh)
        (self.btn_pause if self.is_ai_vs_ai() else self.btn_draw).place(lx, oy + bw - 90, half_w, bh)
        self.btn_new.place(rx, oy + bw - 90, half_w, bh)
        self.btn_setup.place(bx, oy + bw - 34, bwid, bh)
        for btn in self.panel_buttons(): btn.draw(app, now)
        if self.status:                                                                          # game-over banner on the board
            panel = pygame.Surface((int(bw * .84), 96), pygame.SRCALPHA)
            pygame.draw.rect(panel, (20, 16, 36, 225), panel.get_rect(), border_radius=24)
            scr.blit(panel, panel.get_rect(center=(ox + bw // 2, oy + bw // 2)))
            text(app, scr, self.status, (ox + bw // 2, oy + bw // 2 - 12), S.GOLD, "md", center=True)
            text(app, scr, "R = new game   Esc = setup", (ox + bw // 2, oy + bw // 2 + 22), S.DIM, "sm", center=True)
        if self.popup:                                                                           # human-vs-human draw offer
            ov = pygame.Surface((bw, bw), pygame.SRCALPHA)
            ov.fill((0, 0, 0, 150))
            scr.blit(ov, (ox, oy))
            rect = pygame.Rect(0, 0, 440, 170)
            rect.center = (ox + bw // 2, oy + bw // 2)
            rounded_panel(scr, rect, (58, 50, 92), 26)
            text(app, scr, ("White" if self.popup == "w" else "Black") + " offers a draw", (rect.centerx, rect.y + 44), S.TEXT, "md", center=True)
            self.btn_yes.place(rect.centerx - 100, rect.bottom - 56, 170, 54)
            self.btn_no.place(rect.centerx + 100, rect.bottom - 56, 170, 54)
            self.btn_yes.draw(app, now); self.btn_no.draw(app, now)
