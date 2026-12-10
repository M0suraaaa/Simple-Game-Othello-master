"""main.py - Menu utama, mode Manusia vs AI dan AI vs AI, serta game loop. Jalankan file ini."""

import time

import pygame

from board import (BLACK, WHITE, apply_move, count_discs, game_over,
                   get_valid_moves, new_board)
from ai import SearchStats, ai_choose_move
from report import ALGO_LABEL, COLUMNS, LEVEL_LABEL, format_table, make_row

CELL = 80
BOARD_SIZE = CELL * 8
BAR_HEIGHT = 70
WIDTH, HEIGHT = BOARD_SIZE, BOARD_SIZE + BAR_HEIGHT

GREEN = (34, 139, 34)
DARK_GREEN = (0, 90, 0)
BLACK_C = (20, 20, 20)
WHITE_C = (240, 240, 240)
HINT = (200, 200, 60)
BAR_BG = (40, 40, 40)
MENU_BG = (25, 25, 25)
BTN_BG = (55, 55, 55)
BTN_SEL = (70, 110, 70)
GREY = (150, 150, 150)

HUMAN, AI = BLACK, WHITE

ALGOS = ["alphabeta", "minimax", "greedy"]   # algoritma AI (greedy tidak memakai depth)
LEVELS = [1, 3, 4]                          # kedalaman: Mudah, Sedang, Sulit
GAME_COUNTS = [1, 5, 10, 20]                # jumlah game pada mode AI vs AI
AI_DELAY_MS = 350                           # jeda setelah tiap langkah AI (mode AI vs AI)

# Lebar kolom tabel manusia vs AI di layar (piksel), urutan sesuai report.COLUMNS
COL_WIDTHS = [140, 45, 75, 70, 90, 80, 80]
MATCH_HEADERS = ["Algoritma", "Menang", "Kalah", "Seri", "Selisih",
                 "ms/langkah", "Simpul", "Dipotong"]


def cycle(options, current):
    return options[(options.index(current) + 1) % len(options)]


def text_table(headers, rows):
    """Tabel teks rata kolom."""
    rows = [[str(x) for x in r] for r in rows]
    widths = [max([len(h)] + [len(r[i]) for r in rows]) for i, h in enumerate(headers)]

    def line(cells):
        return " | ".join(c.ljust(w) for c, w in zip(cells, widths))

    sep = "-+-".join("-" * w for w in widths)
    return "\n".join([line(headers), sep] + [line(r) for r in rows])


# ---------------------------------------------------------------------------
# Pertandingan AI vs AI
# ---------------------------------------------------------------------------
class AIMatch:
    """
    Beberapa game AI vs AI. Slot "A" dan "B" adalah dua algoritma.
    Warna ditukar setiap game (A hitam di game ganjil, putih di game genap)
    supaya kedua algoritma mendapat kesempatan sama sebagai pemain pertama.
    """

    def __init__(self, algo_a, algo_b, depth, games):
        self.algo = {"A": algo_a, "B": algo_b}
        self.depth = depth
        self.total = games
        self.stats = {"A": SearchStats(), "B": SearchStats()}
        self.wins = {"A": 0, "B": 0}
        self.draws = 0
        self.diffs = {"A": [], "B": []}     # selisih disk per game dari sudut slot
        self.moves = []                     # jumlah langkah tiap game
        self.game_no = 0
        self.done = False
        # keadaan tampilan
        self.paused = False
        self.fast = False
        self.show_table = False
        self.printed = False
        self.next_at = 0
        self._start_game()

    def _start_game(self):
        self.game_no += 1
        self.board = new_board()
        self.turn = BLACK
        self.plies = 0
        a_color = BLACK if self.game_no % 2 == 1 else WHITE
        self.color = {"A": a_color, "B": -a_color}

    def slot_of(self, color):
        return "A" if self.color["A"] == color else "B"

    def step(self):
        """Satu langkah. Mengembalikan True bila sebuah langkah benar-benar dimainkan."""
        if self.done:
            return False
        if game_over(self.board):
            self._finish_game()
            return False
        if not get_valid_moves(self.board, self.turn):   # pass
            self.turn = -self.turn
            return False
        slot = self.slot_of(self.turn)
        move = ai_choose_move(self.board, self.turn, self.depth,
                              self.algo[slot], self.stats[slot])
        self.board = apply_move(self.board, move, self.turn)
        self.plies += 1
        self.turn = -self.turn
        return True

    def _finish_game(self):
        black, white = count_discs(self.board)
        diff_a = (black - white) * self.color["A"]
        self.diffs["A"].append(diff_a)
        self.diffs["B"].append(-diff_a)
        if diff_a > 0:
            self.wins["A"] += 1
        elif diff_a < 0:
            self.wins["B"] += 1
        else:
            self.draws += 1
        self.moves.append(self.plies)
        if self.game_no >= self.total:
            self.done = True
        else:
            self._start_game()

    def summary_lines(self):
        played = len(self.moves)
        rows = []
        for slot in ("A", "B"):
            other = "B" if slot == "A" else "A"
            s = self.stats[slot].summary()
            diffs = self.diffs[slot]
            has = s["langkah"] > 0
            rows.append([
                f"{slot}: {ALGO_LABEL[self.algo[slot]]}",
                self.wins[slot],
                self.wins[other],
                self.draws,
                f"{sum(diffs) / played:+.1f}" if played else "-",
                f"{s['waktu_rata2_ms']:.1f}" if has else "-",
                f"{s['simpul_rata2']:.0f}" if has else "-",
                f"{s['dipotong_rata2']:.0f}" if has else "-",
            ])
        avg = sum(self.moves) / played if played else 0
        title = f"Hasil {played}/{self.total} game | rata2 {avg:.1f} langkah per game"
        return [title] + text_table(MATCH_HEADERS, rows).splitlines()


def new_match(cfg):
    return AIMatch(cfg["algo_a"], cfg["algo_b"], cfg["depth"], cfg["games"])


# ---------------------------------------------------------------------------
# Permainan manusia vs AI
# ---------------------------------------------------------------------------
def new_human_game():
    return {"board": new_board(), "turn": HUMAN, "message": "",
            "stats": SearchStats(), "human_time": 0.0, "think_start": None,
            "show_table": False, "printed": False}


def build_rows(board, depth, human_time_s, stats, algo):
    """Dua baris tabel: pemain manusia dan AI."""
    black, white = count_discs(board)
    return [
        make_row("Kamu (Manusia)", black, human_time_s, depth),
        make_row(f"AI ({ALGO_LABEL[algo]})", white,
                 stats.summary().get("waktu_total_ms", 0) / 1000, depth, stats),
    ]


def human_texts(board, turn, depth, message, over):
    black, white = count_discs(board)
    score = f"Kamu (Hitam): {black}   AI (Putih): {white}   Level: {LEVEL_LABEL.get(depth, depth)}"
    if over:
        if black > white:
            status = "Game selesai: Kamu menang! (R = ulang, M = menu)"
        elif white > black:
            status = "Game selesai: AI menang! (R = ulang, M = menu)"
        else:
            status = "Game selesai: Seri! (R = ulang, M = menu)"
    elif message:
        status = message
    else:
        status = "Giliranmu (T = tabel, M = menu)" if turn == HUMAN else "AI sedang berpikir..."
    return score, status


def match_texts(match):
    black, white = count_discs(match.board)
    score = f"Game {match.game_no}/{match.total}   Hitam {black} - Putih {white}"
    if match.done:
        status = "Selesai (T = tabel, R = ulang, M = menu)"
    elif match.paused:
        status = "Jeda (P = lanjut, M = menu)"
    else:
        h = ALGO_LABEL[match.algo[match.slot_of(BLACK)]]
        p = ALGO_LABEL[match.algo[match.slot_of(WHITE)]]
        status = f"Hitam: {h}  vs  Putih: {p}"
    return score, status


# ---------------------------------------------------------------------------
# Menu
# ---------------------------------------------------------------------------
def menu_entries(cfg):
    keys = ["mode", "level", "algo_a"]
    if cfg["mode"] == "ai":
        keys += ["algo_b", "games"]
    return keys + ["start", "exit"]


def menu_label(key, cfg):
    if key == "mode":
        return "Mode: Manusia vs AI" if cfg["mode"] == "human" else "Mode: AI vs AI"
    if key == "level":
        return f"Tingkat: {LEVEL_LABEL[cfg['depth']]}"
    if key == "algo_a":
        nama = "Algoritma AI" if cfg["mode"] == "human" else "Algoritma A"
        return f"{nama}: {ALGO_LABEL[cfg['algo_a']]}"
    if key == "algo_b":
        return f"Algoritma B: {ALGO_LABEL[cfg['algo_b']]}"
    if key == "games":
        return f"Jumlah game: {cfg['games']}"
    return {"start": "Mulai", "exit": "Keluar"}[key]


def activate(key, cfg):
    if key == "mode":
        cfg["mode"] = "ai" if cfg["mode"] == "human" else "human"
    elif key == "level":
        cfg["depth"] = cycle(LEVELS, cfg["depth"])
    elif key == "algo_a":
        cfg["algo_a"] = cycle(ALGOS, cfg["algo_a"])
    elif key == "algo_b":
        cfg["algo_b"] = cycle(ALGOS, cfg["algo_b"])
    elif key == "games":
        cfg["games"] = cycle(GAME_COUNTS, cfg["games"])


def menu_rects(n):
    w, h, gap = 380, 46, 12
    x = (WIDTH - w) // 2
    y0 = 190
    return [pygame.Rect(x, y0 + i * (h + gap), w, h) for i in range(n)]


def draw_menu(screen, title_font, font, entries, selected, cfg):
    screen.fill(MENU_BG)

    title = title_font.render("Othello", True, HINT)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, 100)))
    sub = font.render("Minimax & Alpha-Beta Pruning", True, GREY)
    screen.blit(sub, sub.get_rect(center=(WIDTH // 2, 145)))

    for i, rect in enumerate(menu_rects(len(entries))):
        color = BTN_SEL if i == selected else BTN_BG
        pygame.draw.rect(screen, color, rect, border_radius=8)
        if i == selected:
            pygame.draw.rect(screen, HINT, rect, 2, border_radius=8)
        label = font.render(menu_label(entries[i], cfg), True, WHITE_C)
        screen.blit(label, label.get_rect(center=rect.center))

    hint = font.render("Panah atas/bawah pilih, Enter atau klik untuk mengubah",
                       True, GREY)
    screen.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT - 40)))


# ---------------------------------------------------------------------------
# Gambar papan dan panel
# ---------------------------------------------------------------------------
def draw_board(screen, font, board, hints, score_text, status_text):
    screen.fill(GREEN)

    for i in range(9):
        pygame.draw.line(screen, DARK_GREEN, (i * CELL, 0), (i * CELL, BOARD_SIZE), 2)
        pygame.draw.line(screen, DARK_GREEN, (0, i * CELL), (BOARD_SIZE, i * CELL), 2)

    for r in range(8):
        for c in range(8):
            center = (c * CELL + CELL // 2, r * CELL + CELL // 2)
            if board[r][c] == BLACK:
                pygame.draw.circle(screen, BLACK_C, center, CELL // 2 - 8)
            elif board[r][c] == WHITE:
                pygame.draw.circle(screen, WHITE_C, center, CELL // 2 - 8)

    for r, c in hints:
        center = (c * CELL + CELL // 2, r * CELL + CELL // 2)
        pygame.draw.circle(screen, HINT, center, 8)

    pygame.draw.rect(screen, BAR_BG, (0, BOARD_SIZE, WIDTH, BAR_HEIGHT))
    screen.blit(font.render(score_text, True, WHITE_C), (10, BOARD_SIZE + 8))
    screen.blit(font.render(status_text, True, HINT), (10, BOARD_SIZE + 38))


def draw_table(screen, font, rows):
    """Tabel hasil manusia vs AI sebagai panel di tengah papan."""
    row_h = 30
    panel_w = sum(COL_WIDTHS) + 20
    panel_h = row_h * (len(rows) + 2) + 20
    x0 = (WIDTH - panel_w) // 2
    y0 = (BOARD_SIZE - panel_h) // 2

    panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
    panel.fill((20, 20, 20, 225))
    screen.blit(panel, (x0, y0))
    pygame.draw.rect(screen, HINT, (x0, y0, panel_w, panel_h), 2)

    keys = [k for _, k in COLUMNS]
    x = x0 + 10
    for (title, _), w in zip(COLUMNS, COL_WIDTHS):
        screen.blit(font.render(title, True, HINT), (x, y0 + 10))
        x += w
    pygame.draw.line(screen, HINT, (x0 + 10, y0 + 10 + row_h - 4),
                     (x0 + panel_w - 10, y0 + 10 + row_h - 4), 1)
    for i, row in enumerate(rows):
        x = x0 + 10
        y = y0 + 10 + row_h * (i + 1) + 4
        for key, w in zip(keys, COL_WIDTHS):
            screen.blit(font.render(row[key], True, WHITE_C), (x, y))
            x += w
    note = "T = tabel, M = menu"
    screen.blit(font.render(note, True, GREY), (x0 + 10, y0 + panel_h - 24))


def draw_text_panel(screen, font, lines):
    """Panel teks di tengah papan (dipakai untuk ringkasan AI vs AI)."""
    line_h = font.get_linesize()
    panel_w = max(font.size(line)[0] for line in lines) + 24
    panel_h = line_h * len(lines) + 24
    x0 = (WIDTH - panel_w) // 2
    y0 = (BOARD_SIZE - panel_h) // 2

    panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
    panel.fill((20, 20, 20, 225))
    screen.blit(panel, (x0, y0))
    pygame.draw.rect(screen, HINT, (x0, y0, panel_w, panel_h), 2)

    for i, line in enumerate(lines):
        color = HINT if i <= 1 else WHITE_C
        screen.blit(font.render(line, True, color), (x0 + 12, y0 + 12 + i * line_h))


# ---------------------------------------------------------------------------
# Game loop
# ---------------------------------------------------------------------------
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Othello - Minimax & Alpha-Beta")
    font = pygame.font.SysFont(None, 28)
    title_font = pygame.font.SysFont(None, 60)
    table_font = pygame.font.SysFont(None, 22)
    mono_font = pygame.font.SysFont("consolas,menlo,couriernew,monospace", 13)
    clock = pygame.time.Clock()

    cfg = {"mode": "human", "depth": 3, "algo_a": "alphabeta",
           "algo_b": "minimax", "games": 5}
    state = "menu"          # "menu", "playing" (manusia vs AI), "match" (AI vs AI)
    selected = 0
    g = new_human_game()
    match = None
    running = True

    while running:
        entries = menu_entries(cfg)
        selected = min(selected, len(entries) - 1)
        clicked = None

        over = False
        valid = []
        if state == "playing":
            over = game_over(g["board"])
            valid = get_valid_moves(g["board"], g["turn"]) if not over else []
            # Pass otomatis jika pemain yang giliran tidak punya langkah
            if not over and not valid:
                who = "Kamu" if g["turn"] == HUMAN else "AI"
                g["message"] = f"{who} tidak punya langkah, giliran dilewati"
                g["turn"] = -g["turn"]
                valid = get_valid_moves(g["board"], g["turn"])
            # Mulai menghitung waktu berpikir pemain manusia
            if (not over and g["turn"] == HUMAN and valid
                    and g["think_start"] is None):
                g["think_start"] = time.perf_counter()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif state == "menu":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_UP:
                        selected = (selected - 1) % len(entries)
                    elif event.key == pygame.K_DOWN:
                        selected = (selected + 1) % len(entries)
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                        clicked = entries[selected]
                    elif event.key == pygame.K_ESCAPE:
                        running = False
                elif event.type == pygame.MOUSEMOTION:
                    for i, rect in enumerate(menu_rects(len(entries))):
                        if rect.collidepoint(event.pos):
                            selected = i
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for i, rect in enumerate(menu_rects(len(entries))):
                        if rect.collidepoint(event.pos):
                            selected = i
                            clicked = entries[i]

            elif state == "playing":
                if event.type == pygame.KEYDOWN:
                    new_depth = None
                    if event.key == pygame.K_r:
                        new_depth = cfg["depth"]
                    elif event.key == pygame.K_1:
                        new_depth = 1
                    elif event.key == pygame.K_2:
                        new_depth = 3
                    elif event.key == pygame.K_3:
                        new_depth = 4
                    elif event.key == pygame.K_t:
                        g["show_table"] = not g["show_table"]
                    elif event.key == pygame.K_m:
                        state = "menu"
                        g = new_human_game()
                    if new_depth is not None:
                        cfg["depth"] = new_depth
                        g = new_human_game()
                elif (event.type == pygame.MOUSEBUTTONDOWN and g["turn"] == HUMAN
                      and not over):
                    x, y = event.pos
                    if y < BOARD_SIZE:
                        cell = (y // CELL, x // CELL)
                        if cell in valid:
                            if g["think_start"] is not None:
                                g["human_time"] += time.perf_counter() - g["think_start"]
                                g["think_start"] = None
                            g["board"] = apply_move(g["board"], cell, HUMAN)
                            g["turn"] = AI
                            g["message"] = ""

            elif state == "match":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_p:
                        match.paused = not match.paused
                    elif event.key == pygame.K_f:
                        match.fast = not match.fast
                    elif event.key == pygame.K_t:
                        match.show_table = not match.show_table
                    elif event.key == pygame.K_r:
                        match = new_match(cfg)
                    elif event.key == pygame.K_m:
                        state = "menu"
                        match = None

        # Tindakan dari menu
        if clicked is not None:
            if clicked == "start":
                if cfg["mode"] == "human":
                    state = "playing"
                    g = new_human_game()
                else:
                    state = "match"
                    match = new_match(cfg)
            elif clicked == "exit":
                running = False
            else:
                activate(clicked, cfg)

        # Gambar
        if state == "menu":
            draw_menu(screen, title_font, font, entries, selected, cfg)

        elif state == "playing":
            over = game_over(g["board"])
            hints = valid if (not over and g["turn"] == HUMAN) else []
            score, status = human_texts(g["board"], g["turn"], cfg["depth"],
                                        g["message"], over)
            draw_board(screen, font, g["board"], hints, score, status)
            if over or g["show_table"]:
                rows = build_rows(g["board"], cfg["depth"], g["human_time"],
                                  g["stats"], cfg["algo_a"])
                draw_table(screen, table_font, rows)
                if over and not g["printed"]:
                    print(format_table(rows))
                    g["printed"] = True

        elif state == "match":
            score, status = match_texts(match)
            draw_board(screen, font, match.board, [], score, status)
            if match.done or match.show_table:
                draw_text_panel(screen, mono_font, match.summary_lines())
                if match.done and not match.printed:
                    print("\n".join(match.summary_lines()))
                    match.printed = True

        pygame.display.flip()

        # Giliran AI manusia vs AI (dijalankan setelah layar digambar)
        if state == "playing" and g["turn"] == AI and not game_over(g["board"]):
            move = ai_choose_move(g["board"], AI, cfg["depth"], cfg["algo_a"], g["stats"])
            if move:
                g["board"] = apply_move(g["board"], move, AI)
            else:
                g["message"] = "AI tidak punya langkah, giliran dilewati"
            g["turn"] = HUMAN

        # Langkah pertandingan AI vs AI
        if state == "match" and not match.paused and not match.done:
            now = pygame.time.get_ticks()
            if now >= match.next_at:
                if match.fast:
                    moves = 0
                    while not match.done and moves < 5:
                        moves += match.step()
                elif match.step():
                    match.next_at = now + AI_DELAY_MS

        clock.tick(30)

    pygame.quit()


if __name__ == "__main__":
    main()