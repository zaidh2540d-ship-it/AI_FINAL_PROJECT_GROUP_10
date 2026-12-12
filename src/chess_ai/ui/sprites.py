"""Pixel-art pieces (18x18 art + 1px outline = 20x20 sprites) with auto-shading, plus palette and sizes.
Want your own art? Replace build_sprites() to load PNGs from assets/pieces/ into the same dict ('P','p','N','n',...)."""
import pygame

TILE, BOARD, PANEL_PX, SPRITE = 32, 256, 380, 26        # board canvas = 8 tiles of 32 art-pixels (256x256), upscaled by App.scale

LIGHT, DARK, BG, PANEL_BG = (240, 217, 181), (181, 136, 99), (28, 24, 40), (40, 34, 58)
BG1, BG2 = (34, 28, 56), (42, 35, 68)                    # menu checker background
TEXT, DIM, GOLD, RED, DOT = (240, 232, 210), (160, 150, 185), (255, 214, 90), (240, 90, 80), (60, 150, 90)
BTN = {  # (face, shadow) pairs for cute buttons
    "amber": ((255, 196, 92), (196, 132, 48)), "green": ((120, 222, 140), (62, 152, 88)),
    "coral": ((246, 126, 116), (180, 72, 72)), "violet": ((120, 108, 190), (72, 62, 132)),
    "teal": ((100, 208, 214), (52, 142, 156)), "pink": ((255, 150, 190), (196, 92, 130)),
    "blue": ((112, 176, 245), (58, 112, 182)), "grey": ((120, 116, 136), (80, 76, 96)),
}
THEME = {  # fill, highlight (left/top edge), shadow (right edge + detail lines), outline
    True: dict(fill=(232, 224, 204), hi=(255, 251, 238), sh=(160, 142, 138), line=(46, 32, 58)),
    False: dict(fill=(92, 78, 128), hi=(146, 130, 184), sh=(50, 40, 80), line=(14, 10, 24)),
}

# Left half of each 24-row piece (12 chars, mirrored automatically). '#' fill, 'x' dark detail line, '.' empty.
# A row that is already 24 chars is used as is.
HALF = {
    "P": [
        "............",
        "............",
        ".........###",
        "........####",
        ".......#####",
        ".......#####",
        ".......#####",
        "........####",
        ".......xxxxx",
        "........####",
        ".........###",
        ".........###",
        "........####",
        "........####",
        ".......#####",
        ".......#####",
        "......######",
        "......xxxxxx",
        ".....#######",
        "....########",
        "...#########",
        "...xxxxxxxxx",
        "............",
        "............",
    ],
    "R": [
        "............",
        "....###...##",
        "....###...##",
        "....########",
        "....########",
        ".....xxxxxxx",
        "......######",
        ".......#####",
        ".......#####",
        ".......#####",
        ".......#####",
        ".......#####",
        ".......#####",
        ".......#####",
        "......######",
        "......######",
        ".....#######",
        ".....xxxxxxx",
        "....########",
        "....########",
        "...#########",
        "...xxxxxxxxx",
        "............",
        "............",
    ],
    "B": [
        "...........#",
        "..........##",
        ".........###",
        "........####",
        ".......####x",
        ".......###x#",
        "......###x##",
        "......######",
        ".......#####",
        ".......xxxxx",
        "........####",
        "........####",
        ".......#####",
        ".......#####",
        "......######",
        "......######",
        ".....#######",
        ".....xxxxxxx",
        "....########",
        "....########",
        "...#########",
        "...xxxxxxxxx",
        "............",
        "............",
    ],
    "Q": [
        "..#.....#...",
        "..##...###..",
        "...#...###..",
        "...##.####.#",
        "....########",
        "....########",
        ".....#######",
        ".....xxxxxxx",
        "......######",
        ".......#####",
        ".......#####",
        ".......#####",
        "......######",
        "......######",
        ".....#######",
        ".....#######",
        "....########",
        "....xxxxxxxx",
        "...#########",
        "...#########",
        "..##########",
        "..xxxxxxxxxx",
        "............",
        "............",
    ],
    "K": [
        "..........##",
        "........####",
        "........####",
        "..........##",
        "......######",
        ".....#######",
        "....########",
        "....########",
        ".....#######",
        ".....xxxxxxx",
        "......######",
        ".......#####",
        ".......#####",
        "......######",
        "......######",
        ".....#######",
        ".....#######",
        "....########",
        "....xxxxxxxx",
        "...#########",
        "...#########",
        "..##########",
        "..xxxxxxxxxx",
        "............",
    ],
}
KNIGHT_ART = [
    "........................",
    "...........##.##........",
    "..........#######.......",
    ".........#########......",
    "........###########.....",
    ".......###x#########....",
    "......##############....",
    ".....###############x...",
    "....##########.#####....",
    "....###x####...######...",
    ".....######....######...",
    ".......###.....######x..",
    "..............#######...",
    ".............########...",
    "............#########x..",
    "...........##########...",
    "..........###########...",
    ".........############...",
    "........xxxxxxxxxxxxxx..",
    ".......###############..",
    "......#################.",
    ".....###################",
    ".....xxxxxxxxxxxxxxxxxxx",
    "........................",
]


def shape(letter):
    """-> (set of filled (x, y), set of detail (x, y)) for an UPPERCASE piece letter."""
    on, detail = set(), set()
    if letter == "N":
        assert len(KNIGHT_ART) == 24
        for y, row in enumerate(KNIGHT_ART):
            assert len(row) == 24, y
            for x, ch in enumerate(row):
                if ch in "#x": on.add((x, y))
                if ch == "x": detail.add((x, y))
        return on, detail
    rows = HALF[letter]
    assert len(rows) == 24, letter
    for y, row in enumerate(rows):
        full = row if len(row) == 24 else row + row[::-1]
        assert len(row) in (12, 24), (letter, y)
        for x, ch in enumerate(full):
            if ch in "#x": on.add((x, y))
            if ch == "x": detail.add((x, y))
    return on, detail


def pixels(letter, white):
    """-> {(x, y): (r, g, b)} for a 26x26 sprite (pure python, so it can be previewed without pygame)."""
    on, detail = shape(letter.upper())
    t, out = THEME[white], {}
    for x, y in on:                                       # 4-connected outline: crisp corners, never blobby
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            if (x + dx, y + dy) not in on: out[(x + dx + 1, y + dy + 1)] = t["line"]
    for x, y in on:
        c = t["fill"]
        if (x - 1, y) not in on or (x, y - 1) not in on: c = t["hi"]   # crisp top-left rim light
        elif (x + 1, y) not in on: c = t["sh"]                         # right edge in shadow
        if (x, y) in detail: c = t["sh"]
        out[(x + 1, y + 1)] = c
    return out


def build_sprites() -> dict:
    """{'P': Surface, 'p': Surface, ...} each SPRITE x SPRITE."""
    out = {}
    for letter in "PNBRQK":
        for white in (True, False):
            surf = pygame.Surface((SPRITE, SPRITE), pygame.SRCALPHA)
            for pos, color in pixels(letter, white).items(): surf.set_at(pos, color)
            out[letter if white else letter.lower()] = surf
    return out
