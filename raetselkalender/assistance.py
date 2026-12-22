"""Puzzle-specific deductions and the scope of the two assistance controls."""
from dataclasses import dataclass
from itertools import combinations
from math import prod

from .discovery_puzzles import TITLES as DISCOVERY_TITLES
from .planning import TITLES as PLAN_MODES
from .classic_puzzles import ACTIVITIES as CLASSIC_MODES
from .jump_puzzle import shortest_path_graph
from .logic_lab import TITLES as LAB_TITLES
from .meta_logic import TITLES as META_TITLES
from .network_puzzles import FlowBalance, NETWORK_TITLES, TopologyRule
from .spatial_puzzles import GalaxyRegions, SPATIAL_TITLES
from .solver import AllDifferent, Contradiction, Sum, deduce

MODEL_HINTS = frozenset("""
    harakiri rechenfreude perlenschnursudoku kistenguck mein-guter-nachbar
    binaersystem beziehungskiste denk-denk kakuro-sudoku camping kropki-sudoku
    windrose rinjin-sudoku nonogramm bild-nonogramm bienensudoku pontifex-hashikake
    denk-denk-pyramide crossie sudoku formen-sudoku hidato lauter-einser-und-zweier
    mini-sudoku strassen kaesekaestchen
    tuer-an-tuer-sudoku von-1-bis-9 osternest-sudoku zehnergitter slitherlink
    killer-sudoku numberlink country-road minesweeper ripple-effect katzensuche
    logic-equations suguru tatami kontakt fensterkreuz-sudoku leo-laternenmann
    hitori abknicker lichtstrahl logikschaltungen pipes magisches-quadrat
""".split())

SPECIAL_HINTS = {
    **dict.fromkeys(PLAN_MODES, "planning_hint"),
    **dict.fromkeys(CLASSIC_MODES, "classic_hint"),
    **dict.fromkeys(DISCOVERY_TITLES.keys() | META_TITLES.keys(), "discovery_hint"),
    **dict.fromkeys(LAB_TITLES, "logic_lab_hint"),
    **dict.fromkeys(SPATIAL_TITLES.keys() | NETWORK_TITLES.keys(), "spatial_hint"),
    "distance": "distance_hint", "summe-produkt": "sum_product_hint",
    "schaltmatrix": "switch_hint", "rotate-rings": "rings_hint",
    "fillomino": "fillomino_hint", "kombinationsschloss": "lock_hint",
    "breite-plus-hoehe": "rectangle_hint", "shikaku": "rectangle_hint",
    "h2o": "placement_hint", "twiddle": "twiddle_hint",
    "jump-puzzle": "jump_hint", "pfeil-labyrinth": "jump_hint", "schach-labyrinth": "jump_hint",
    "schachraetsel": "best_move_hint", "optimal-umgefuellt": "pour_hint",
    "gruppen": "group_hint", "ermittlungsakte": "next_case_tip",
    "solitaer": "replay_hint", "water-sort": "replay_hint", "row-shift": "replay_hint",
    "mahjong": "replay_hint", "freecell": "replay_hint",
    "sets": "set_hint", "wortring": "ring_hint",
    "gleisbau": "track_hint", "wortgeflecht": "lattice_hint",
    "suchsel": "suchsel_hint", "schlaengelwort": "snake_hint", "woerter-im-wort": "intervals_hint",
    "friedman-zahlen": "expression_hint", "vier-zahlen-ein-ziel": "expression_hint",
    "schachaufstellung": "placement_hint", "buchstabenwerkstatt": "spelling_hint",
    "pentomino-puzzle": "pentomino_hint", "superhirn": "mastermind_hint",
    "minotaurus-labyrinth": "maze_hint", "spiegellabyrinth": "maze_hint",
}

HINT_ORIENTATION = {
    "musterwiedererkennung": "Vergleiche erst ein auffälliges Paar benachbarter Farben.",
    "rekonstruktion": "Vergleiche Außenkanten und Einbuchtungen von Silhouette und Teilen.",
    "farbenkarte": "Suche ein Rechteck mit vielen Nachbarn und prüfe seine Kanten.",
    "zahlenfolge": "Eine Regel muss sowohl vor als auch nach der gesuchten Stelle gelten.",
    "zahlenlabyrinth": "Vergleiche Nachbarzahlen mit dem nächsten Teiler in der Folge.",
    "regelmutation": "Prüfe, welche Regelfelder du als Nächstes erreichen kannst.",
    "widerspruchsmechanik": "Vergleiche die paarweisen Summen mit der Gesamtsumme.",
    "unzuverlaessiger-solver": "Prüfe die Folgerungen in Reihenfolge. Eine wahre Aussage kann trotzdem unbegründet sein.",
    "wettlogik": "Lies zuerst das Ziel der Aufgabe. Welche Größe musst du vergleichen?",

    "schaltmatrix": "Zwei Betätigungen desselben Schalters heben sich auf. Überlege für jede Lampe, wie oft sie insgesamt kippen soll.",
    "distance": "Vergleiche kurze und lange Abstände. Für den Schluss müssen längere Strecken übrig bleiben.",
    "summe-produkt": "Suche eine Zeile oder Spalte, aus der sich die gemeinsame Summe oder das gemeinsame Produkt ableiten lässt.",
    "fillomino": "Zähle die Felder gleich großer Gruppen. Welche Gruppen sind vollständig und welche müssen noch wachsen?",
    "kombinationsschloss": "Kombiniere die Ziffernsumme und die Reihenfolge mit den Rückmeldungen der Testcodes.",
    **dict.fromkeys(("breite-plus-hoehe", "shikaku"),
                   "Beginne bei einer Zahl mit wenig Platz. Welche Rechtecke passen zwischen Rand, Grenzen und andere Zahlen?"),
    "h2o": "Suche ein H mit wenigen freien Nachbarfeldern. An welchem möglichen O gäbe es noch ein zweites H?",
    "schachaufstellung": "Beginne bei Zahlenfeldern mit null offenen Angriffen. Welche Richtungen sind für die übrigen Figuren ausgeschlossen?",
    "twiddle": "Vergleiche die Lage einer Zahl mit ihrem Zielfeld. Welcher Drehblock bringt sie näher ans Ziel?",
    **dict.fromkeys(("jump-puzzle", "pfeil-labyrinth", "schach-labyrinth"),
                   "Verfolge mehrere mögliche Sprünge. Welche Zielfelder öffnen einen kürzeren Weg zum Ausgang?"),
    "schachraetsel": "Prüfe zuerst Schachs, Schlagzüge und Drohungen. Rechne jeweils die stärkste Antwort des Gegners.",
    "optimal-umgefuellt": "Beim Umfüllen wird entweder das Quellgefäß leer oder das Zielgefäß voll. Welche neuen Füllstände erreichst du dadurch?",
    "gruppen": "Prüfe für ein Wort mehrere Bedeutungen. Suche ein Thema, das zu vier der übrigen Wörter passt.",
    "solitaer": "Achte auf leere Ziellöcher und vereinzelte Steine. Welche Sprünge halten möglichst viele Steine verbunden?",
    "water-sort": "Vergleiche die obersten Farben und die freien Plätze. Welches Umfüllen legt eine verdeckte Farbe frei oder bündelt gleiche Farben?",
    "row-shift": "Nutze die Lücke, um einen Stein näher an seinen Zielplatz zu bringen. Halte fertige Reihen möglichst zusammen.",
    "mahjong": "Suche unter den freien Paaren nach einem, das andere Steine freilegt. Berücksichtige die Seiten und die obere Ebene.",
    "freecell": "Welche Karte möchtest du freilegen? Prüfe, ob ein Zielstapel, eine freie Zelle oder eine passende Spalte dabei hilft.",
    "sets": "Prüfe jedes Merkmal einzeln. Bei zwei Karten entscheidet Gleichheit oder Verschiedenheit, was die dritte Karte braucht.",
    "schlaengelwort": "Suche einen Wortanfang zum Thema und folge den Linien.",
    "woerter-im-wort": "Vergleiche zuerst zwei Bereiche, die sich überlappen.",
    "wortring": "Lies den Ring von verschiedenen Startpunkten in beide Richtungen. Welche Buchstabenfolge passt zum Thema?",
    "friedman-zahlen": "Zerlege die Zielzahl in einfache Teilrechnungen. Welche Ziffern kannst du für die Teilergebnisse verwenden?",
    "vier-zahlen-ein-ziel": "Zerlege 24 in Faktoren oder Summanden. Kannst du die vier Zahlen in zwei passende Teilrechnungen aufteilen?",
    "buchstabenwerkstatt": "Beginne mit dem Pflichtbuchstaben und versuche geläufige Wortanfänge oder Endungen.",
    "pentomino-puzzle": "Beginne bei freien Ecken und engen Lücken. Welche unbenutzten Teile passen dort gedreht oder gespiegelt hinein?",
    "superhirn": "Trenne richtige Farben von richtigen Positionen. Vergleiche zwei Versuche, die sich möglichst wenig unterscheiden.",
    "minotaurus-labyrinth": "Rechne erst deinen Schritt, dann beide Schritte des Minotaurus. Wo blockiert eine Mauer seinen bevorzugten Weg?",
    "spiegellabyrinth": "Verfolge beide Figuren gleichzeitig. Eine Mauer kann eine Figur anhalten, während die andere weiterzieht.",
    "einsteinraetsel": "Beginne bei einem Hinweis, der zwei Merkmale direkt verbindet. Nutze das Raster, um andere Paarungen derselben Zeile oder Spalte auszuschließen.",
    "zeitliniendetektiv": "Vergleiche feste Termine und Zeitabstände. Welches Ereignis hat dadurch am wenigsten mögliche Zeitfenster?",
    "luegnerdorf": "Vergleiche bei einer Person die Aussagen in ihrer Reihenfolge. Prüfe für jede Rolle, welches Muster aus Wahrheit und Lüge möglich ist.",
    "unbekannte-maschine": "Wähle Eingaben, bei denen die noch möglichen Regeln verschiedene Ergebnisse vorhersagen.",
    "mustervervollstaendigung": "Vergleiche in einer vollständigen Zeile und Spalte jeweils nur ein Merkmal. Form und Position können unterschiedlichen Regeln folgen.",
    "wuerfelnetz": "Finde zwei Flächen, die sich beim Falten gegenüberliegen. Solche Paare können nie an derselben Ecke sichtbar sein.",
    "balkenwaage": "Suche zwei Waagen mit denselben Symbolgruppen und unterschiedlichen Referenzgewichten.",
    "zahlenaussage": "Gehe von der Ergebniszahl aus rückwärts. Welcher Rechenschritt kam zuletzt und wie kannst du ihn rückgängig machen?",
    "fehlende-zahl": "Jede Lücke steht für dieselbe Zahl. Schreibe dafür überall x und vereinfache zunächst beide Seiten.",
    "gemeinsamer-teiler": "Beginne mit zwei der sechs Zahlen. Ein gemeinsamer Teiler muss bei beiden ohne Rest aufgehen.",
}

REVIEW_TYPES = (MODEL_HINTS - {"bild-nonogramm"}) | SPATIAL_TITLES.keys() | NETWORK_TITLES.keys() | {
    "distance", "summe-produkt", "fillomino", "gleisbau", "h2o", "schachaufstellung",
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
    if not assistance_available(puzzle)[1]:
        return {}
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
    if isinstance(rule, TopologyRule):
        if rule.fact[0] == "resilience":
            return "Lass die markierte Kante probeweise weg. Prüfe, ob das Netz dann beim Ausfall einer weiteren Verbindung noch zusammenhält."
        _, start, goal = rule.fact
        return f"Von {start} nach {goal} muss der kürzeste Weg genau {rule.total} Kanten haben. Vergleiche die Weglänge mit und ohne die markierte Kante."
    if isinstance(rule, GalaxyRegions):
        if len(remaining) == 1:
            owner, = remaining
            mate = rule.mirrors[owner].get(key)
            if mate and domains[mate] == {owner}:
                return f"Das Gegenstück bei {field_name(mate)} gehört schon zum Mittelpunkt {owner+1}. Prüfe die Lage nach einer Halbdrehung."
        center = min(domains[key] - remaining)
        mirror = rule.mirrors[center].get(key)
        if mirror and center not in domains[mirror]:
            return f"Bei einer Halbdrehung um Mittelpunkt {center+1} läge das Gegenstück bei {field_name(mirror)}. Prüfe, ob es noch zu dieser Galaxie gehören kann."
        return f"Verfolge eine freie Verbindung zum Mittelpunkt {center+1}. Ein Feld und sein Gegenstück müssen gemeinsam erreichbar sein."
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
        if type_id in {"aquarium", "battleships"} and line:
            return (f"In {line} fehlen noch {missing} von {rule.total} belegten Feldern. "
                    "Vergleiche die Restzahl mit den Feldern, die noch belegt werden könnten.")
        if type_id == "netzwerktopologie":
            return (f"Für diese Bedingung fehlen noch {missing} von {rule.total} Verbindungen. "
                    "Prüfe, wie viele passende Kanten noch offen sind.")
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
        if type_id == "aquarium":
            return "Vergleiche die Wasserstände für das markierte Becken. Gleich hohe Felder müssen denselben Zustand haben."
        if type_id == "battleships":
            return ("Zwei diagonal benachbarte Felder können nicht beide zu Schiffen gehören." if len(keys) == 2
                    else f"Vergleiche die zusammenhängenden Schiffsfelder mit der Höchstlänge {max(view['fleet'])}.")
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


@dataclass(frozen=True)
class Deduction:
    key: str
    orientation: str
    reasoning: str
    scope: tuple[str, ...] = ()


def deduction_orientation(puzzle, rule, key):
    if isinstance(rule, GalaxyRegions):
        return f"Betrachte das Feld bei {field_name(key)}. Zu welchem Mittelpunkt kann es mit seinem Gegenstück gehören?"
    if isinstance(rule, TopologyRule):
        if rule.fact[0] == "resilience":
            return "Suche einen Teil des Netzes mit wenigen Verbindungen nach außen."
        _, start, goal = rule.fact
        return f"Vergleiche die möglichen kürzesten Wege von {start} nach {goal}."
    if isinstance(rule, FlowBalance):
        names = ", ".join(rule.nodes)
        return f"Betrachte die Bilanz bei {names}. Welche Leitungen können dort Strom hinein- oder hinausführen?"
    if puzzle.type_id == "harakiri":
        return "Vergleiche, welche Zahlen in einem Ring und auf einem Durchmesser bereits vorkommen."
    line = grid_line(rule.keys)
    if line:
        return f"Betrachte {line}. Welche Spielregel schränkt dort die Möglichkeiten ein?"
    if isinstance(rule, AllDifferent):
        return f"Betrachte die Gruppe bei {field_name(key)}. Welche Werte sind dort bereits vergeben?"
    kind = puzzle.view["kind"]
    if kind == "routes":
        return "Verfolge offene Wegenden. Welche Fortsetzungen halten den Weg mit den Vorgaben vereinbar?"
    if kind == "hashi":
        return "Vergleiche die Zahlen der Inseln mit den Nachbarn, die noch über freie Brücken erreichbar sind."
    return f"Vergleiche die Vorgaben nahe {field_name(key)}. Welche davon schränken sich gegenseitig ein?"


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
                return Deduction(key, f"Betrachte die Gleichung „{equation}“.",
                                 f"Prüfe „{equation}“ für {key}. Schließe dabei die bereits vergebenen Zahlen aus.")
    for key, clues in options.items():
        for (left, a), (right, b) in combinations(clues, 2):
            if len(a & b) == 1 and max(len(a), len(b)) <= 6:
                return Deduction(key, f"Vergleiche die Gleichungen „{left}“ und „{right}“.",
                                 f"Aus „{left}“ kommen für {key} die Werte {numbers(a)} infrage. "
                                 f"Aus „{right}“ bleiben {numbers(b)}. Welche Zahl kommt in beiden Listen vor?")
    return None


def aquarium_step(puzzle, answers):
    """Compare each tank level with the remaining capacity of each margin."""
    constraints = puzzle.model.constraints
    size = puzzle.view["size"]
    margins = constraints[:2*size]
    tanks = [(tank.keys, [row for row in tank.rows
                         if all(key not in answers or answers[key] == value for key, value in zip(tank.keys, row))])
             for tank in constraints[2*size:]]
    if any(not levels for _, levels in tanks):
        return None
    for margin in margins:
        line = grid_line(margin.keys)
        contributions = []
        for keys, levels in tanks:
            indices = [i for i, key in enumerate(keys) if key in margin.keys]
            contributions.append([sum(row[i] for i in indices) for row in levels])
        low = sum(map(min, contributions))
        high = sum(map(max, contributions))
        for (keys, levels), counts in zip(tanks, contributions):
            ceiling = margin.total - (low-min(counts))
            floor = margin.total - (high-max(counts))
            allowed = [row for row, count in zip(levels, counts) if floor <= count <= ceiling]
            if not allowed or len(allowed) == len(levels):
                continue
            for row, count in zip(levels, counts):
                if row in allowed:
                    continue
                index = next(i for i, key in enumerate(keys) if key not in answers
                             and any(other[i] != row[i] for other in allowed))
                filled = [coordinates(key)[0] for key, value in zip(keys, row) if value]
                height = f"Ein Wasserstand ab Zeile {min(filled)}" if filled else "Ein leeres Becken"
                if count > ceiling:
                    reason = f"Andere Becken brauchen mindestens {low-min(counts)} der {margin.total} Wasserfelder."
                else:
                    reason = f"Andere Becken liefern höchstens {high-max(counts)} der {margin.total} Wasserfelder."
                return Deduction(keys[index], f"Betrachte {line} mit der Randzahl {margin.total}.",
                                 f"{height} ergäbe dort {count} Wasserfelder in diesem Becken. {reason} Vergleiche die übrigen Wasserstände.",
                                 keys)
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
    if puzzle.type_id == "aquarium":
        step = aquarium_step(puzzle, known)
        if step:
            return step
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
                best = score, Deduction(key, deduction_orientation(puzzle, rule, key), clue, rule.keys)
    if best:
        return best[1]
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
                        return Deduction(key, deduction_orientation(puzzle, rule, key), clue, rule.keys)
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
