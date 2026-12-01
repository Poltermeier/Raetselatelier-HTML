"""Puzzle-specific deductions and the scope of the two assistance controls."""
from itertools import combinations
from math import prod

from .jump_puzzle import shortest_path_graph
from .logic_lab import TITLES as LAB_TITLES
from .network_puzzles import FlowBalance, NETWORK_TITLES
from .spatial_puzzles import SPATIAL_TITLES
from .solver import AllDifferent, Contradiction, Sum, deduce

MODEL_HINTS = frozenset("""
    harakiri rechenfreude perlenschnursudoku kistenguck mein-guter-nachbar
    binaersystem beziehungskiste denk-denk kakuro-sudoku camping kropki-sudoku
    windrose rinjin-sudoku nonogramm bild-nonogramm bienensudoku pontifex-hashikake
    denk-denk-pyramide crossie formen-sudoku hidato lauter-einser-und-zweier-5x5
    lauter-einser-und-zweier-6x6 mini-sudoku strassen kaesekaestchen
    tuer-an-tuer-sudoku von-1-bis-9 osternest-sudoku zehnergitter slitherlink
    killer-sudoku numberlink country-road minesweeper ripple-effect katzensuche
    logic-equations suguru tatami kontakt fensterkreuz-sudoku leo-laternenmann
    hitori abknicker lichtstrahl logikschaltungen pipes
""".split())

SPECIAL_HINTS = {
    **dict.fromkeys(LAB_TITLES, "logic_lab_hint"),
    **dict.fromkeys(SPATIAL_TITLES.keys() | NETWORK_TITLES.keys(), "spatial_hint"),
    "distance": "distance_hint", "summe-produkt": "sum_product_hint",
    "fillomino": "fillomino_hint", "kombinationsschloss": "lock_hint",
    "breite-plus-hoehe": "rectangle_hint", "shikaku": "rectangle_hint",
    "h2o": "placement_hint", "twiddle": "twiddle_hint",
    "jump-puzzle": "jump_hint", "pfeil-labyrinth": "jump_hint", "schach-labyrinth": "jump_hint",
    "schachraetsel": "best_move_hint", "optimal-umgefuellt": "pour_hint",
    "gruppen": "group_hint", "ermittlungsakte": "next_case_tip",
    "solitaer": "replay_hint", "water-sort": "replay_hint", "row-shift": "replay_hint",
    "mahjong": "replay_hint", "freecell": "replay_hint",
    "sets": "set_hint", "wortring": "ring_hint",
    "friedman-zahlen": "expression_hint", "vier-zahlen-ein-ziel": "expression_hint",
    "schachaufstellung": "placement_hint", "buchstabenwerkstatt": "spelling_hint",
    "pentomino-puzzle": "pentomino_hint", "superhirn": "mastermind_hint",
    "minotaurus-labyrinth": "maze_hint", "spiegellabyrinth": "maze_hint",
}

REVIEW_TYPES = (MODEL_HINTS - {"bild-nonogramm"}) | SPATIAL_TITLES.keys() | NETWORK_TITLES.keys() | {
    "distance", "summe-produkt", "fillomino", "h2o", "schachaufstellung",
    "kombinationsschloss", "breite-plus-hoehe", "shikaku",
    "einsteinraetsel", "luegnerdorf", "zeitliniendetektiv", "balkenwaage",
    "zahlenaussage", "fehlende-zahl", "gemeinsamer-teiler",
}


def assistance_available(puzzle):
    if puzzle is None:
        return False, False
    type_id = puzzle.type_id
    hint = type_id in SPECIAL_HINTS or (
        type_id in MODEL_HINTS and puzzle.analysis.get("logical_solvable", False))
    review = type_id in REVIEW_TYPES and puzzle.analysis.get("unique", False)
    return hint, review


def wrong_answers(puzzle, answers):
    return {key: value for key, value in answers.items()
            if key in puzzle.solution and key not in puzzle.givens and value != puzzle.solution[key]}


def jump_distances(puzzle):
    view = puzzle.view
    predecessors = [[] for _ in range(view["size"] ** 2)]
    for position in range(len(predecessors)):
        for target in puzzle.targets(position):
            predecessors[target].append(position)
    goal = view["goal"]
    distances, _, _ = shortest_path_graph(predecessors.__getitem__, goal, goal)
    return distances


def numbers(values):
    return ", ".join(map(str, sorted(values)))


def coordinates(key):
    row, col = key.split(",")
    return int(row)+1, int(col)+1


def field_name(key):
    if "," in key:
        row, col = coordinates(key)
        return f"Zeile {row}, Spalte {col}"
    return key


def grid_line(keys):
    if len(keys) < 2 or any("," not in key for key in keys):
        return None
    rows, cols = zip(*(coordinates(key) for key in keys))
    if len(set(rows)) == 1:
        return f"Zeile {rows[0]}"
    if len(set(cols)) == 1:
        return f"Spalte {cols[0]}"
    return None


def group_name(puzzle, keys, key):
    type_id = puzzle.type_id
    view = puzzle.view
    if type_id == "harakiri":
        # In Karakiri the first half of the constraints describes the rings.
        idx = next(i for i, constraint in enumerate(puzzle.model.constraints) if constraint.keys == keys)
        rings = len(puzzle.model.constraints)//2
        return f"Ring {idx+1} (von innen)" if idx < rings else "dem Durchmesser durch das markierte Feld"
    if type_id == "perlenschnursudoku" and grid_line(keys) is None:
        if any(set(keys) == set(path) for path in view["paths"]):
            return "der Perlenschnur durch das markierte Feld"
        return "der Diagonale durch das markierte Feld"
    if type_id == "fensterkreuz-sudoku":
        if any(set(keys) == set(cells) for cells in view["windows"]):
            return "dem blauen Fenster um das markierte Feld"
        points = [coordinates(k) for k in keys]
        if len({r-c for r, c in points}) == 1 or len({r+c for r, c in points}) == 1:
            return "der Diagonale durch das markierte Feld"
    if type_id == "denk-denk-pyramide":
        return "der Ebene durch das markierte Feld"
    if type_id == "bienensudoku":
        return "der Wabengruppe um das markierte Feld"
    if type_id in {"beziehungskiste", "windrose", "rechenfreude", "logic-equations", "katzensuche"}:
        return "der Gruppe der unterschiedlichen Werte"
    line = grid_line(keys)
    return f"der {line}" if line else f"der Gruppe mit {len(keys)} Feldern um das markierte Feld"


def constraint_clue(puzzle, index, rule, key, domains, remaining):
    if isinstance(rule, FlowBalance):
        if len(rule.nodes) == 1:
            return f"Am Knoten {rule.nodes[0]} muss Abfluss minus Zufluss {rule.total} ergeben."
        return (f"Fasse die Knoten {', '.join(rule.nodes)} zusammen. "
                f"Über ihre äußeren Leitungen fließen {rule.total} Einheiten mehr hinaus als hinein.")
    view, type_id = puzzle.view, puzzle.type_id
    keys = rule.keys
    name = type(rule).__name__
    removed = domains[key] - remaining
    line = grid_line(keys)
    if name == "Table" and type_id in {"windrose", "rechenfreude", "logic-equations"}:
        equations = view.get("constraint_equations", view["equations"])
        equation = equations[index-1] if 0 < index <= len(equations) else None
        if equation:
            return f"Prüfe „{equation}“ und grenze damit den Wert für {key} ein."
        if type_id == "rechenfreude" and key == "Ergebnis" and len(remaining) == 1:
            return f"Setze die bekannten Symbolwerte in „{view['expression']}“ ein. Beachte die Rechenreihenfolge."
    if type_id in {"nonogramm", "bild-nonogramm"} and line:
        axis, number = line.split()
        runs = view["row_hints" if axis == "Zeile" else "col_hints"][int(number)-1]
        if not runs:
            return f"{line} hat keine Blockvorgabe und bleibt deshalb vollständig leer."
        return (f"Vergleiche in {line} alle Lagen der Blöcke {' · '.join(map(str, runs))}. "
                "Berücksichtige die eingetragenen Kreuze und gefüllten Felder.")
    if isinstance(rule, Sum):
        fixed = [next(iter(domains[k])) for k in keys if len(domains[k]) == 1]
        missing = rule.total - sum(fixed)
        if type_id == "minesweeper":
            clue = next((k for k, n in view["labels"].items() if n == rule.total and
                         set(keys) == {peer for peer in puzzle.model.domains
                                      if max(abs(a-b) for a, b in zip(coordinates(k), coordinates(peer))) == 1}), None)
            area = f"das Zahlenfeld bei {field_name(clue)}" if clue else "das benachbarte Zahlenfeld"
            return f"Prüfe {area} mit der {rule.total}. Ziehe die bereits feststehenden Minen ab. Es fehlen noch {missing}."
        if type_id == "camping":
            return f"Zähle die Zelte in {line or 'der markierten Gruppe'}. Von insgesamt {rule.total} fehlen noch {missing}."
        if type_id == "kistenguck":
            for clue, count in view["labels"].items():
                row, col = coordinates(clue)
                visible = {k for k in puzzle.model.domains if any(a == b for a, b in zip((row, col), coordinates(k)))}
                if count == rule.total and visible == set(keys):
                    return f"Die {count} bei {field_name(clue)} zählt alle Kisten in ihrer Zeile und Spalte. Es fehlen dort noch {missing}."
            return f"Insgesamt werden sieben Kisten benötigt. Es fehlen noch {missing}."
        if type_id == "pontifex-hashikake":
            return f"Eine angrenzende Insel verlangt {rule.total} Brücken. Ziehe die dort bereits feststehenden Brücken ab. Es fehlen noch {missing}."
        if view["kind"] == "routes":
            return f"Zähle die Kanten an der zugehörigen Vorgabe. Von insgesamt {rule.total} fehlen noch {missing}."
        return f"Die Vorgabe für {line or 'die markierte Gruppe'} ist {rule.total}. Nach Abzug der feststehenden Werte bleiben {missing}."
    if isinstance(rule, AllDifferent):
        unit = group_name(puzzle, keys, key)
        used = removed & {next(iter(domains[k])) for k in keys if len(domains[k]) == 1}
        if used:
            return f"In {unit} sind {numbers(used)} schon vergeben."
        return f"Vergleiche die erlaubten Werte in {unit}. Jeder Wert darf dort höchstens einmal vorkommen."
    if name == "Table":
        return table_clue(puzzle, keys, key, domains, line)
    return {
        "ConsecutiveNeighbors": "Prüfe beim markierten Feld, auf welchen Nachbarfeldern noch Platz für die direkten Vorgänger und Nachfolger ist.",
        "RelationshipOrder": "Prüfe, welche Vorgänger und Nachfolger in Kreisen ohne Verbindung zum markierten Kreis stehen können.",
        "DistinctLines": "Vergleiche diese Zeile oder Spalte mit den fast fertig ausgefüllten Linien. Zwei vollständige Linien dürfen sich nicht gleichen.",
        "TentMatching": "Prüfe, welche benachbarten Bäume das markierte Feld noch als Zeltplatz brauchen. Jeder Baum benötigt genau ein eigenes Zelt.",
        "Counts": "Zähle in der markierten Matte, wie oft jede Zahl schon vorkommt. Die vorgegebene Häufigkeit begrenzt die übrigen Felder.",
        "ContainsAll": "Vergleiche die fehlenden Ziffern im zugehörigen Kakuro-Block mit ihren noch möglichen Positionen.",
        "CountSubsets": "Vergleiche die überlappenden Nachbarfelder zweier Zahlen. Im gemeinsamen Teil zählen dieselben Minen für beide Vorgaben.",
        "SightDifference": "Vergleiche die Sichtfelder überlappender Häuser. Ziehe die gemeinsam sichtbaren Laternen auf beiden Seiten ab.",
        "RegionPermutation": "Vergleiche die Positionen in den beiden Gruppen. Der markierte Eintrag muss zur sichtbaren Zuordnung passen.",
        "PathEdgeLinks": "Zähle die Felder der Wege von den Startzahlen zu den Platten. Ein Weg darf nur an einer Platte enden und muss die Startzahl erfüllen.",
        "RayEdgeLinks": "Vergleiche, welche Zahlen die markierte Kante mit einem geraden Strahl erreichen können. Jeder Strahl zählt zur Reichweite seiner Startzahl.",
        "CircleRule": "Prüfe die Geraden und Knicke an den Kreisen neben der markierten Kante. Berücksichtige auch das Feld direkt vor und nach dem Kreis.",
        "RouteTopology": "Verfolge die offenen Enden an der markierten Kante. Prüfe, ob der Abschnitt seine vorgeschriebene Verbindung noch erreichen kann.",
        "PipeNetwork": "Verfolge die gleichfarbigen Rohrenden um die markierte Stelle. Das Rohr muss an ein passendes Ende anschließen.",
    }.get(name)


def table_clue(puzzle, keys, key, domains, line):
    type_id, view = puzzle.type_id, puzzle.view
    if type_id in {"denk-denk", "killer-sudoku"}:
        cages = view.get("corner_labels", {})
        label = next((cages[k] for k in keys if k in cages), None)
        if label is not None:
            return f"Prüfe den Rechenkäfig mit der Vorgabe {label}. Kombiniere seine offenen Zahlen mit den bereits feststehenden."
    if type_id == "kakuro-sudoku":
        for run in view["runs"]:
            if tuple(run["cells"]) == keys:
                location = field_name(run["clue"])
                return f"Die Zahlen im Lauf bei {location} müssen verschieden sein. Suche dort Kombinationen für die Summe {run['total']}."
    if type_id == "binaersystem" and line:
        return f"Prüfe {line}. Dreimal dieselbe Zahl nebeneinander und eine falsche Anzahl von Nullen oder Einsen fallen weg."
    if type_id == "logikschaltungen":
        return f"Verfolge den markierten Eingang {key} zu den blauen und gelben Messpunkten. Eine Belegung scheidet aus, sobald ein gemessener Ausgang abweicht."
    if type_id == "pipes":
        return "Drehe das markierte Rohr gedanklich. Seine Enden dürfen weder am Rand auslaufen noch einem feststehenden Anschluss widersprechen."
    if type_id == "kropki-sudoku":
        other = next(peer for peer in keys if peer != key)
        dot = next((color for a, b, color in view["dots"] if {a, b} == set(keys)), None)
        relation = {"white": "weißer Punkt bedeutet Abstand 1", "black": "schwarzer Punkt bedeutet Verhältnis 1:2",
                    None: "fehlender Punkt schließt Abstand 1 und Verhältnis 1:2 aus"}[dot]
        return f"Der {relation}. Vergleiche das markierte Feld mit {field_name(other)}."
    if type_id in {"kropki-sudoku", "rinjin-sudoku", "tuer-an-tuer-sudoku", "mein-guter-nachbar", "beziehungskiste", "ripple-effect", "suguru", "tatami", "camping", "hitori"}:
        peer = next((k for k in keys if k != key and len(domains[k]) == 1), None)
        target = f" und {field_name(peer)} mit dem Wert {numbers(domains[peer])}" if peer else ""
        basis = {
            "rinjin-sudoku": "Prüfe die Nachbarschaftsregel für das markierte Feld",
            "tuer-an-tuer-sudoku": "Prüfe die eingezeichnete Beziehung am markierten Feld",
            "mein-guter-nachbar": "Prüfe die erlaubte Differenz am markierten Feld",
            "beziehungskiste": "Verbundene Kreise brauchen mindestens 2 Abstand. Prüfe den markierten Kreis",
            "ripple-effect": "Gleiche Zahlen brauchen den vorgeschriebenen Abstand. Prüfe das markierte Feld",
            "suguru": "Auch diagonal benachbarte Felder brauchen unterschiedliche Zahlen. Prüfe das markierte Feld",
            "tatami": "Prüfe die Wiederholungsregel für das markierte Feld",
            "camping": "Zelte dürfen sich auch diagonal nicht berühren. Prüfe den markierten Platz",
            "hitori": f"Prüfe {line}. Weiße Zahlen dürfen sich dort nicht wiederholen, schwarze Felder dürfen sich nicht berühren",
        }[type_id]
        return basis + target + "."
    if view["kind"] == "routes":
        return "Prüfe die Anschlüsse rund um die markierte Kante. Kombiniere die gesetzten Kanten mit den erlaubten Fortsetzungen."
    return {
        "strassen": "Suche für die Straße durch das markierte Feld einen lückenlosen Zahlenbereich. Die bereits festen Zahlen müssen hineinpassen.",
        "kaesekaestchen": "Vergleiche auf der markierten Platte die erlaubten Käsemuster mit den bereits feststehenden Feldern.",
        "denk-denk-pyramide": "Vergleiche das markierte Feld mit den zwei Feldern direkt darüber oder darunter. Die Pyramidenregel verbindet die drei Werte.",
        "mini-sudoku": "Vergleiche die möglichen Zahlenpaare für die eingezeichnete Summe am markierten Feld.",
        "von-1-bis-9": "Gleiche die möglichen Summanden mit den Randsummen am markierten Feld ab.",
        "zehnergitter": "Prüfe die Zahlenkombinationen für die vorgegebene Summe am markierten Feld.",
        "pontifex-hashikake": "Prüfe, welche Brücken an der markierten Verbindung noch möglich sind. Brücken dürfen sich nicht kreuzen.",
        "katzensuche": "Vergleiche die sichtbare Aussage zur markierten Zeile mit den verfügbaren Zuordnungen.",
    }.get(type_id)


def hint_result(puzzle, key, before, after):
    if len(after) > 1:
        if len(after) <= 4:
            return f"Für die markierte Stelle bleiben damit {numbers(after)} als Kandidaten."
        return f"Für die markierte Stelle kannst du {numbers(before - after)} streichen."
    value = next(iter(after))
    kind, type_id = puzzle.view["kind"], puzzle.type_id
    if type_id in {"nonogramm", "bild-nonogramm"}:
        return "In allen erlaubten Mustern ist das markierte Feld " + ("gefüllt." if value else "leer. Setze dort ein Kreuz.")
    if type_id == "kistenguck":
        return "Auf das markierte Feld gehört eine Kiste." if value else "Auf dem markierten Feld steht keine Kiste."
    if kind == "routes":
        return "Die markierte Kante " + ("gehört zum Weg." if value else "muss frei bleiben.")
    if kind == "hashi":
        return f"Setze genau {value} Brücken zwischen die markierten Inseln." if value else "Lass die markierte Verbindung frei."
    if kind == "mines":
        return "Das markierte Feld enthält eine Mine." if value else "Das markierte Feld ist minenfrei."
    if type_id == "camping":
        return "Auf das markierte Feld gehört ein Zelt." if value else "Auf dem markierten Feld steht kein Zelt."
    if type_id == "osternest-sudoku":
        return "Im markierten Nest liegt ein Ei." if value else "Das markierte Nest bleibt leer."
    if type_id == "kaesekaestchen":
        return "Auf das markierte Feld gehört Käse." if value else "Das markierte Feld bleibt ohne Käse."
    if type_id == "leo-laternenmann":
        return "Auf das markierte Feld gehört eine Laterne." if value else "Das markierte Feld bleibt ohne Laterne."
    if type_id == "hitori":
        return "Das markierte Zahlenfeld wird " + ("gestrichen." if value else "weiß gelassen.")
    if type_id == "pipes":
        exits = [direction for bit, direction in enumerate(("oben", "rechts", "unten", "links")) if value & (1 << bit)]
        return "Richte die Anschlüsse nach " + " und ".join(exits) + " aus."
    return f"Für die markierte Stelle bleibt damit nur {value}."


def windrose_step(puzzle, known, open_keys):
    # Show the two printed clues when they independently narrow the same field.
    equations = puzzle.view["constraint_equations"]
    options = {key: [] for key in puzzle.model.domains if key in open_keys}
    used = set(known.values())
    for equation, rule in zip(equations, puzzle.model.constraints[1:]):
        domains = {key: {known[key]} if key in known else puzzle.model.domains[key] - used for key in rule.keys}
        if not any(key in open_keys for key in domains):
            continue
        reduced = {k: values.copy() for k, values in domains.items()}
        rule.reduce(reduced)
        for key, values in reduced.items():
            if key in open_keys and values != domains[key]:
                options[key].append((equation, values))
    for key, clues in options.items():
        for equation, values in clues:
            if len(values) == 1:
                return key, (f"Prüfe „{equation}“ für {key}. Wenn du bereits vergebene Zahlen ausschließt, "
                             f"bleibt nur {numbers(values)}.")
    for key, clues in options.items():
        for (left, a), (right, b) in combinations(clues, 2):
            if len(a & b) == 1 and max(len(a), len(b)) <= 6:
                return key, (f"Aus „{left}“ kommen für {key} die Werte {numbers(a)} infrage. "
                             f"Aus „{right}“ bleiben {numbers(b)}. Beide Gleichungen erlauben nur {numbers(a & b)}.")
    return None


def model_hint(puzzle, answers):
    """Pick a deduction made directly from visible clues and current entries."""
    model = puzzle.model
    known = puzzle.givens | answers
    open_keys = set(puzzle.editable) - known.keys()
    if not open_keys:
        return None
    if any(key not in model.domains or value not in model.domains[key] for key, value in known.items()):
        return None
    if puzzle.type_id == "windrose":
        try:
            step = windrose_step(puzzle, known, open_keys)
        except Contradiction:
            return None
        if step:
            return step
    domains = {key: {known[key]} if key in known else values for key, values in model.domains.items()}
    best = None
    for index, rule in enumerate(model.constraints):
        reduced = {k: domains[k].copy() for k in rule.keys}
        try:
            rule.reduce(reduced)
        except Contradiction:
            return None
        for key, remaining in reduced.items():
            if key not in open_keys or remaining == domains[key]:
                continue
            clue = constraint_clue(puzzle, index, rule, key, domains, remaining)
            if not clue:
                continue
            equation = clue.startswith("Prüfe „")
            score = (equation, len(remaining) == 1, -len(remaining), len(domains[key])-len(remaining))
            if best is None or score > best[0]:
                best = score, key, clue + " " + hint_result(puzzle, key, domains[key], remaining)
    if best:
        return best[1], best[2]
    # Some path constraints first narrow an internal route before any edge changes.
    proof = deduce(model, known, seconds=.5)
    if proof.status in {"solved", "stalled"}:
        for step in proof.steps:
            index = step["constraint"]
            rule = model.constraints[index]
            for key, removed in step["removed"].items():
                remaining = domains[key] - set(removed)
                if key in open_keys:
                    clue = constraint_clue(puzzle, index, rule, key, domains, remaining)
                    if clue:
                        return key, clue + " " + hint_result(puzzle, key, domains[key], remaining)
                domains[key] = remaining
    return None


def sum_product_step(puzzle, answers):
    values = puzzle.givens | answers
    rows = [[f"{r},{c}" for c in range(puzzle.view["cols"])] for r in range(puzzle.view["rows"])]
    for lines, aggregate, multiply, word in (
            (list(zip(*rows)), prod, True, "Spaltenprodukt"), (rows, sum, False, "Zeilensumme")):
        complete = next((line for line in lines if all(key in values for key in line)), None)
        if complete is None:
            continue
        total = aggregate(values[key] for key in complete)
        for index, line in enumerate(lines, 1):
            missing = [key for key in line if key not in values]
            if len(missing) == 1:
                used = aggregate(values[key] for key in line if key in values)
                axis = "Spalte" if multiply else "Zeile"
                operator = "geteilt durch" if multiply else "minus"
                return missing[0], f"Das gemeinsame {word} ist {total}. Rechne für {axis} {index} mit {total} {operator} {used}."
    if len(rows) == 2:
        for row in rows:
            for key in row:
                if key not in values:
                    r, c = coordinates(key)
                    other = rows[1-(r-1)][c-1]
                    if other in values:
                        return key, (f"Nenne das gleiche Spaltenprodukt P. In Spalte {c} ist {values[other]} vorgegeben. "
                                     f"Schreibe P ÷ {values[other]} für das markierte Feld und analog für die übrigen Spalten. "
                                     "Setze diese Terme in die beiden gleichen Zeilensummen ein.")
    return None
