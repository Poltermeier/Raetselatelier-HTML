"""Small diagrams rendered from actual generator data for rules that need emphasis."""

from itertools import combinations
from math import prod
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from raetselkalender.catalog import generate

SEED = 426
PAPER = "#fffef9"
INK = "#263b34"
MUTED = "#527064"
GRID = "#a9baaf"
MINT = "#c8e0cd"
GOLD = "#f4db9f"
BLUE = "#c8e1eb"
PALETTE = ("#e5eddf", "#e7edf1", "#f7edd1", "#ecdae1")
STEP = 52
MARGIN = 9


@lru_cache(maxsize=12)
def font(size):
    return ImageFont.truetype("DejaVuSans-Bold.ttf", size)


def diagram(width, height):
    image = Image.new("RGB", (width, height), PAPER)
    return image, ImageDraw.Draw(image)


def grid(draw, rows, cols, values, colors, *, vertical=0):
    for row in range(rows):
        for col in range(cols):
            key = f"{row},{col}"
            left, top = x_y(row, col)
            draw.rectangle((left, top, left + STEP, top + STEP), fill=colors.get(key, PAPER), outline=GRID)
            value = values.get(key)
            if value is not None:
                color = PAPER if colors.get(key) == INK else INK
                draw.text((left+STEP/2, top+STEP/2), str(value), font=font(28), anchor="mm", fill=color)
    draw.rectangle((MARGIN, MARGIN, MARGIN+cols*STEP, MARGIN+rows*STEP+vertical), outline=INK, width=3)


def x_y(row, col):
    return MARGIN + col*STEP, MARGIN + row*STEP


def cell_coords(key):
    return tuple(map(int, key.split(",")))


def center(key):
    left, top = x_y(*cell_coords(key))
    return left + STEP/2, top + STEP/2


def edges(draw, groups, dashed=False):
    for group in groups:
        keys = set(group)
        for key in group:
            r, c = cell_coords(key)
            x, y = x_y(r, c)
            for dr, dc, line in (
                (-1, 0, (x, y, x+STEP, y)), (1, 0, (x, y+STEP, x+STEP, y+STEP)),
                (0, -1, (x, y, x, y+STEP)), (0, 1, (x+STEP, y, x+STEP, y+STEP)),
            ):
                if f"{r+dr},{c+dc}" in keys:
                    continue
                if dashed:
                    a, b, d, e = line
                    for start in range(3, STEP-6, 12):
                        end = start+6
                        draw.line((a+(start if a != d else 0), b+(start if b != e else 0),
                                   a+(end if a != d else 0), b+(end if b != e else 0)), fill=MUTED, width=2)
                else:
                    draw.line(line, fill=INK, width=3)


def lock(puzzle):
    image, draw = diagram(415, 180)
    for row, (digits, (exact, misplaced)) in enumerate(puzzle.view["lock_clues"][:2]):
        top = 6+row*58
        for col, digit in enumerate(digits):
            left = MARGIN+col*58
            draw.rounded_rectangle((left, top, left+51, top+49), radius=6, fill=PALETTE[0], outline=GRID, width=2)
            draw.text((left+25, top+24), str(digit), fill=INK, font=font(33), anchor="mm")
        draw.text((260, top+24), f"✓ {exact}   ↔ {misplaced}", fill=MUTED, font=font(25), anchor="lm")
    for col in range(4):
        left = MARGIN+col*58
        draw.rounded_rectangle((left, 127, left+51, 174), radius=6, outline=INK, width=2)
        draw.text((left+25, 151), "?", fill=MUTED, font=font(25), anchor="mm")
    return image


def sum_product(puzzle):
    step = 73
    image, draw = diagram(330, 211)
    for row in range(2):
        digits = []
        for col in range(3):
            key = f"{row},{col}"
            digit = puzzle.solution[key]
            digits.append(digit)
            x, y = 8+col*step, 8+row*step
            draw.rectangle((x, y, x+step, y+step), fill=MINT if key in puzzle.givens else PAPER, outline=INK, width=2)
            draw.text((x+step/2,y+step/2), str(digit), fill=INK, font=font(36), anchor="mm")
        draw.text((244, 44+row*step), f"Σ {sum(digits)}", fill=MUTED, font=font(25), anchor="lm")
    for col in range(3):
        value = prod(puzzle.solution[f"{row},{col}"] for row in range(2))
        draw.text((44+col*step, 183), f"×{value}", fill=MUTED, font=font(24), anchor="mm")
    return image


def region_grid(puzzle):
    view = puzzle.view
    rows = view.get("rows", view.get("size"))
    cols = view.get("cols", rows)
    footing = STEP if puzzle.type_id == "zehnergitter" else 0
    image, draw = diagram(cols*STEP + 2*MARGIN, rows*STEP + 2*MARGIN + footing)
    values = dict(puzzle.givens)
    groups = view.get("regions", [])
    colors = {key: PALETTE[i%len(PALETTE)] for i, group in enumerate(groups) for key in group}
    pair = ()

    if puzzle.type_id == "strassen":
        black = view["black_cells"]
        values.update(black)
        colors.update(dict.fromkeys(black, INK))
        street = max((s for s in view["straights"] if len(s) > 1 and cell_coords(s[0])[0] == cell_coords(s[1])[0]), key=len)
        colors.update(dict.fromkeys(street, BLUE))
        values.update({key: puzzle.solution[key] for key in street})
    elif puzzle.type_id == "osternest-sudoku":
        values = {key: label for key, label in view["labels"].items()}
    elif puzzle.type_id == "tatami":
        colors = {key: GOLD if group[0][0] == group[-1][0] else MINT for group in groups for key in group}
        values = puzzle.solution
    elif puzzle.type_id == "suguru":
        group = next(group for group in groups if len(group) == 5)
        colors.update(dict.fromkeys(group, GOLD))
        values.update({key: puzzle.solution[key] for key in group})
    elif puzzle.type_id == "ripple-effect":
        twos = [key for key, digit in puzzle.solution.items() if digit == 2]
        pair = min(((a, b) for a, b in combinations(twos, 2) if cell_coords(a)[0] == cell_coords(b)[0]),
                   key=lambda cells: abs(cell_coords(cells[0])[1] - cell_coords(cells[1])[1]))
        values.update(dict.fromkeys(pair, None))
        colors.update(dict.fromkeys(pair, BLUE))
    elif puzzle.type_id == "zehnergitter":
        for row in range(rows):
            key = f"{row},4"
            values[key] = puzzle.solution[key]
            colors[key] = BLUE
    elif puzzle.type_id == "shikaku":
        for index, (name, row, col, area) in enumerate(view["clues"]):
            top, left, height, width = view["candidates"][name][puzzle.solution[name]]
            group = [f"{r},{c}" for r in range(top, top+height) for c in range(left, left+width)]
            colors.update(dict.fromkeys(group, PALETTE[index%4]))
            groups.append(group)
            values[f"{row},{col}"] = area
    elif puzzle.type_id == "killer-sudoku":
        groups = [cage["cells"] for cage in view["cage_sums"]]
        for index, group in enumerate(groups):
            colors.update(dict.fromkeys(group, PALETTE[index%4]))

    grid(draw, rows, cols, values, colors, vertical=footing)
    edges(draw, groups, dashed=puzzle.type_id == "killer-sudoku")

    if puzzle.type_id == "killer-sudoku":
        for cage in view["cage_sums"]:
            x, y = x_y(*cell_coords(min(cage["cells"])))
            draw.text((x+7,y+6), str(cage["total"]), fill=INK, font=font(22), anchor="lt")
        for start in (3, 6):
            x, y = x_y(start, start)
            draw.line((x,MARGIN,x,MARGIN+rows*STEP), fill=INK, width=4)
            draw.line((MARGIN,y,MARGIN+cols*STEP,y), fill=INK, width=4)
    elif puzzle.type_id == "osternest-sudoku":
        for key, egg in puzzle.solution.items():
            if egg:
                x, y = center(key)
                draw.ellipse((x-15,y-20,x+15,y+20), fill=GOLD, outline="#926633", width=2)
                draw.line((x-12,y+4,x-5,y-2,x,y+4,x+5,y-2,x+12,y+4), fill="#a46943", width=2)
    elif puzzle.type_id == "ripple-effect":
        (x1,y), (x2,_) = sorted(map(center, pair))
        draw.line((x1,y,x2,y),fill="#356c84",width=4)
        for x in (x1,x2):
            draw.ellipse((x-17,y-17,x+17,y+17),fill=BLUE,outline="#356c84",width=3)
            draw.text((x,y),"2",fill=INK,font=font(23),anchor="mm")
    elif puzzle.type_id == "zehnergitter":
        for col, (total,) in enumerate(view["col_hints"]):
            x, y = x_y(rows,col)
            draw.rectangle((x,y,x+STEP,y+STEP), fill=BLUE if col == 4 else PALETTE[1], outline=GRID)
            draw.text((x+STEP/2,y+STEP/2),str(total),fill=INK,font=font(25),anchor="mm")
    return image


def spatial_board(puzzle):
    from raetselkalender.spatial_ui import GALAXY_COLORS

    view, solution = puzzle.view, puzzle.solution
    size = view["size"]
    mode = view["mode"]
    owners = view.get("tanks", solution) if mode != "battleships" else {}
    colors, groups = {}, {}
    for key, value in solution.items():
        if mode == "spiral-galaxien":
            colors[key] = GALAXY_COLORS[value % len(GALAXY_COLORS)]
        elif mode == "aquarium" and value:
            colors[key] = "#acd9f6"
        if key in owners:
            groups.setdefault(owners[key], []).append(key)
    inner, draw = diagram(2*MARGIN+size*STEP, 2*MARGIN+size*STEP)
    grid(draw, size, size, {}, colors)
    edges(draw, groups.values())
    if mode == "spiral-galaxien":
        for row, col in view["centers"]:
            x, y = MARGIN+(col+1)*STEP/2, MARGIN+(row+1)*STEP/2
            draw.ellipse((x-8, y-8, x+8, y+8), fill=PAPER, outline=INK, width=2)
        return inner
    if mode == "battleships":
        seen = set()
        for key, value in solution.items():
            if not value or key in seen:
                continue
            r, c = cell_coords(key)
            width, height = 1, 1
            while solution.get(f"{r},{c+width}") == 1:
                width += 1
            while solution.get(f"{r+height},{c}") == 1:
                height += 1
            seen.update(f"{r+y},{c+x}" for y in range(height) for x in range(width))
            x, y = x_y(r, c)
            draw.rounded_rectangle((x+7, y+7, x+width*STEP-7, y+height*STEP-7), radius=16, fill="#223f70")
    result, margin = diagram(inner.width+34, inner.height+34)
    result.paste(inner, (34, 34))
    for index, total in enumerate(view["row_totals"]):
        margin.text((24, 34+MARGIN+(index+.5)*STEP), str(total), fill=INK, font=font(22), anchor="mm")
    for index, total in enumerate(view["col_totals"]):
        margin.text((34+MARGIN+(index+.5)*STEP, 24), str(total), fill=INK, font=font(22), anchor="mm")
    return result


def network_board(puzzle):
    from raetselkalender.network_puzzles import edge_key

    view = puzzle.view
    power = view["mode"] == "stromnetz"
    image, draw = diagram(520, max(425, max(y for _, y in view["positions"].values())+47) if power else 425)
    for a, b in view["edges"]:
        key = edge_key(a, b)
        current = puzzle.solution[key]
        capacity = view["capacities"][key] if power else 1
        if not capacity:
            continue
        x1, y1 = view["positions"][a]
        x2, y2 = view["positions"][b]
        if current:
            draw.line((x1, y1, x2, y2), fill="#48866f", width=6)
        else:
            for i in range(0, 20, 2):
                start, end = i/20, (i+1)/20
                draw.line((x1+(x2-x1)*start, y1+(y2-y1)*start,
                           x1+(x2-x1)*end, y1+(y2-y1)*end), fill=GRID, width=3)
        if power:
            x, y = (x1*.63+x2*.37, y1*.63+y2*.37)
            draw.rounded_rectangle((x-29, y-13, x+29, y+13), radius=7, fill=PAPER, outline=GRID)
            draw.text((x, y), f"{current}/{capacity}", fill=INK, font=font(18), anchor="mm")
    for name, (x, y) in view["positions"].items():
        draw.ellipse((x-25, y-25, x+25, y+25), fill=MINT, outline="#468068", width=3)
        draw.text((x, y), name, fill=INK, font=font(23), anchor="mm")
    return image



DIAGRAMS = dict.fromkeys(("killer-sudoku", "osternest-sudoku", "ripple-effect", "shikaku",
                           "strassen", "suguru", "tatami", "zehnergitter"), region_grid)
DIAGRAMS.update({"kombinationsschloss": lock, "summe-produkt": sum_product})
DIAGRAMS.update(dict.fromkeys(("spiral-galaxien", "aquarium", "battleships"), spatial_board))
DIAGRAMS.update(dict.fromkeys(("netzwerktopologie", "stromnetz"), network_board))


def render_diagram(type_id):
    puzzle = generate(type_id, SEED, "mittel")
    return DIAGRAMS[type_id](puzzle)
