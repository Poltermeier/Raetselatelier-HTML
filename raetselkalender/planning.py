"""Programs, simultaneous time loops and routes through the German lexicon."""
from collections import defaultdict, deque
from functools import lru_cache
import random

from .puzzle import Puzzle, LogicalProofMissing
from .solver import Model
from .word_games import lexicon

ROBOT, TIME, LADDER = "programm-ohne-programmierer", "zeitparadoxon", "wortleiter"
TITLES = {ROBOT: "Programm ohne Programmierer", TIME: "Das Zeitparadoxon", LADDER: "Wortleiter"}
RULES = {
    ROBOT: "Bringe alle Roboter mit derselben Befehlsfolge zum Stern. Der Pfeil zeigt, wohin ein Roboter schaut. "
           "Auf blauen Punkten biegt der Weg immer zur gleichen Seite ab, vor einer Wand sonst zur anderen. "
           "Manchmal musst du die Roboter zuerst drehen. "
           "Tippe links auf Bausteine. Rechts liest du dein Programm von oben nach unten. "
           "„Wenn“ gilt nur für die nächste Aktion. Wähle die Anzahl direkt bei „Wiederhole“. "
           "Die grüne Linie zeigt, was sich wiederholt. „Schleife beenden“ beendet diesen Bereich. "
           "Ohne diesen Baustein reicht er bis zum Ende des Abschnitts. "
           "Optional kannst du Schritte zusammenfassen. Setze „Ablauf A anlegen“ ans Ende und füge darunter "
           "z. B. eine Drehung und einen Schritt ein. Jedes „A ausführen“ weiter oben macht beides und "
           "setzt das Programm danach an dieser Stelle fort.",
    TIME: "Hole den Schlüssel und erreiche ★ in derselben Schleife. Nach 12 Zügen beginnt die nächste "
          "Figur am Start. Frühere Figuren spielen ihre Züge wieder ab. Steht zu Zugbeginn jemand "
          "auf a, ist Tür A für diesen Zug offen, entsprechend für alle Buchstaben. Figuren dürfen sich "
          "überlagern. Verbleibende Züge kannst du mit Warten füllen.",
    LADDER: "Ändere pro Stufe genau einen Buchstaben, ohne die Reihenfolge zu ändern. "
            "Nutze deutsche Wörter aus dem Atelier-Wortschatz, jedes nur einmal. "
            "Jeder Weg zum Ziel zählt. Umlaute und ß sind einzelne Buchstaben.",
}
ARROWS = "↑→↓←"
STEP = (-9, 1, 9, -1)
TICKS = 12


class PlanningPuzzle(Puzzle):
    def check(self, entries):
        path = entries.get("path", [])
        if not isinstance(path, list) or not all(isinstance(item, str) for item in path):
            return "wrong", []
        if not path:
            return "incomplete", []
        v = self.view
        if self.type_id == LADDER:
            chain = [v["start"], *path]
            if (len(set(chain)) != len(chain) or v["goal"] in chain[:-1]
                    or any(b not in word_graph().get(a, ()) for a, b in zip(chain, path))):
                return "wrong", []
            if path[-1] == v["goal"]:
                return "correct", []
            return ("incomplete" if onward(v, path) else "wrong"), []
        if self.type_id == ROBOT:
            results = run_program(v, path)
            return ("correct" if results and all(r[-1] == "ok" for r in results) else "wrong"), []
        if len(path) > v["loops"] * TICKS or any(a not in (*ARROWS, "·") for a in path):
            return "wrong", []
        # A later actor must never legalize an impossible recording.
        for end in range(TICKS, len(path)+1, TICKS):
            if replay(v, path[:end], advance=False) is None:
                return "wrong", []
        state = replay(v, path)
        if state is None:
            return "wrong", []
        return ("correct" if state[2] else "incomplete"), []


def make(kind, seed, level, path, **view):
    rules = RULES[kind]
    if kind == ROBOT and level == "schwer":
        rules += " Nimm auf jedem Feld das Paket ◆ auf und lege es auf dem Stern ab."
    puzzle = PlanningPuzzle(kind, TITLES[kind], rules, Model({}, []), {"path": path}, {},
                            dict(kind="activity", mode=kind, **view), seed, level,
                            analysis=dict(unique=False, rules_verified=True))
    if puzzle.check(puzzle.solution)[0] != "correct":
        raise LogicalProofMissing("Der Beispielweg ist ungültig.")
    return puzzle


@lru_cache(maxsize=1)
def word_graph():
    # Build edges once, in stable order even under different Python hash seeds.
    data = lexicon()
    # Spelling Bee excludes many ordinary nouns with repeated letters.
    extra = set("""
        aale affe akku alge amme anis arie aula aura baby balg ball bank bann bass beet bett
        biss blei boje boot bord bube bund bunt dame damm dein dill ding dorf dutt düne ebbe eber
        ecke efeu egel ehre eier eile elfe ende ente erbe erde erle esel eule euro fach fall farn
        fass fell fett fink flur foto fuge funk furt föhn füße gang gast glas golf gott guss haar
        hahn hals hart harz hefe heft hell helm herr hexe hoch hohl huhn hund höhe idee iglu jade
        kalk kamm kasse keks kiel korn kran krug lama laub lehm lila linde malz mann mast
        maut meer mild mine mohn moor moos müll nabe narr nass neun nuss paar pass pech pfau pony
        pore post pott puma raps rebe rede rehe rein rind riss ritt rohr rost saal saat sand satt
        sieb sinn sole stab star takt teer test text tipp tore trog tuba tube tüte ulme wabe wall
        watt wege wehr wein wild wind wurm zehe zelt zimt zink zinn zoll züge äste äxte öfen
    """.split())
    vocabulary = data.bee_words_v4 | set(data.wordle) | extra
    words = sorted(w for w in vocabulary if len(w) in (4, 5))
    groups = defaultdict(list)
    for word in words:
        for i in range(len(word)):
            groups[word[:i] + "_" + word[i+1:]].append(word)
    graph = defaultdict(list)
    for group in groups.values():
        for word in group:
            graph[word].extend(other for other in group if word != other)
    return dict(graph)


def routes(start, banned=()):
    paths = {start: []}
    queue = deque([start])
    while queue:
        word = queue.popleft()
        for other in word_graph().get(word, ()):
            if other not in paths and other not in banned:
                paths[other] = paths[word] + [other]
                queue.append(other)
    return paths


def onward(v, path):
    return routes(path[-1] if path else v["start"], {v["start"], *path}).get(v["goal"])


def ladder(seed, level):
    rng = random.Random(seed)
    low, high = (4, 6) if level == "mittel" else (8, 12)
    starts = [w for w, neighbors in word_graph().items() if len(neighbors) >= 2]
    rng.shuffle(starts)
    for start in starts:
        paths = routes(start)
        targets = [w for w, path in paths.items() if low <= len(path) <= high]
        rng.shuffle(targets)
        for goal in targets:
            v = dict(start=start, goal=goal)
            if any(onward(v, [w]) for w in word_graph()[start] if w != paths[goal][0]):
                return make(LADDER, seed, level, paths[goal], **v)
    raise LogicalProofMissing("Keine Wortleiter gefunden.")


# Robot instructions. Conditions guard a single action or function call.
ACTIONS = ("↑", "↶", "↷", "+", "−", "↺")
TESTS = ("?▧", "?●", "?◆", "?★", "?↑", "?←", "?→", "?+")
REPEATS = {f"×{n}": n for n in range(2, 33)}
COMMANDS = (*ACTIONS, *TESTS, "×32", "end", "F", "ƒ")


def program_error(path):
    if not path:
        return ("Wähle zuerst einen Baustein aus.", "Choose a block to start.")
    if path.count("ƒ") > 1:
        return ("Lege Ablauf A nur einmal an.", "Define routine A only once.")
    split = path.index("ƒ") if "ƒ" in path else len(path)
    if "F" in path[split:]:
        return ("Verschiebe „A ausführen“ über „Ablauf A anlegen“.", "Move “Run A” above “Define routine A”.")
    if "ƒ" in path and "F" not in path:
        return ("Füge oben „A ausführen“ ein, wo die Schritte von A laufen sollen.",
                "Insert “Run A” above the definition where you want its steps to run.")
    if "F" in path and "ƒ" not in path:
        return ("Setze „Ablauf A anlegen“ ans Ende und füge die Schritte von A darunter ein.",
                "Add “Define routine A” at the end and put its steps below.")
    if path[-1] == "ƒ":
        return ("Füge unter „Ablauf A anlegen“ einen Schritt ein.", "Add a step below “Define routine A”.")
    for section in (path[:split], path[split+1:]):
        repeating = False
        for i, token in enumerate(section):
            if token in REPEATS:
                if repeating:
                    return ("Beende zuerst die vorige Schleife.", "End the previous loop first.")
                repeating = True
                if i+1 == len(section) or section[i+1] == "end":
                    return ("Füge unter „Wiederhole“ einen Schritt ein.", "Add a step below “Repeat”.")
            elif token == "end":
                if not repeating:
                    return ("Setze zuerst „Wiederhole“ ein.", "Insert “Repeat” first.")
                repeating = False
            elif token not in COMMANDS:
                return ("Unbekannter Baustein.", "Unknown block.")
            if token in TESTS and (i+1 == len(section) or section[i+1] not in (*ACTIONS, "F")):
                return ("Setze direkt nach „Wenn“ eine Aktion, zum Beispiel „Nach links drehen“.",
                        "Add an action directly after “If”, such as “Turn left”.")


def compile_program(path):
    if program_error(path):
        return
    split = path.index("ƒ") if "ƒ" in path else len(path)

    def section(tokens):
        result, condition = [], None
        offset, count = 0, 1
        # An implicit end keeps existing programs valid.
        for token in [*tokens, "end"]:
            if token in REPEATS:
                offset, count = len(result), REPEATS[token]
            elif token == "end":
                result.extend(result[offset:] * (count-1))
                count = 1
            elif token in TESTS:
                condition = token
            else:
                result.append((condition, token))
                condition = None
        return result

    return section(path[:split]), section(path[split+1:])


def execute(board, code, sub):
    pos, facing = board["start"], board["facing"]
    cargo = False
    trace = [(pos, facing, cargo, None)]
    pending = deque(code)
    for _ in range(512):
        if not pending:
            return trace, "end"
        condition, action = pending.popleft()
        ahead = pos + STEP[facing]
        wall = ahead not in board["floor"]
        if condition and not {"?▧": wall, "?●": pos in board["turns"],
                              "?◆": pos == board["box"] and not cargo, "?★": pos == board["goal"],
                              "?↑": not wall, "?+": cargo,
                              "?←": pos + STEP[(facing-1) % 4] in board["floor"],
                              "?→": pos + STEP[(facing+1) % 4] in board["floor"]}[condition]:
            continue
        if action == "F":
            pending.extendleft(reversed(sub))
            continue
        if action == "↑":
            if wall:
                return trace, "wall"
            pos = ahead
        elif action in ("↶", "↷"):
            facing = (facing + (1 if action == "↷" else -1)) % 4
        elif action == "↺":
            facing = (facing + 2) % 4
        elif action == "+":
            if cargo or pos != board["box"]:
                return trace, "pickup"
            cargo = True
        elif action == "−":
            if not cargo or pos != board["goal"]:
                return trace, "drop"
            cargo = False
        trace.append((pos, facing, cargo, action))
        if pos == board["goal"] and (board["box"] is None or action == "−"):
            return trace, "ok"
    return trace, "limit" if pending else "end"


def run_program(view, path):
    if len(path) > view["budget"]:
        return []
    compiled = compile_program(path)
    return [execute(board, *compiled) for board in view["boards"]] if compiled else []


def robot_board(rng, hard, turn):
    # Carve a self-avoiding walk. Keep the cell ahead of every forced bend blocked.
    cells = [9*r+c for r in range(1, 8) for c in range(1, 8)]
    for _ in range(500):
        facing = direction = rng.randrange(4)
        path, turns, walls = [rng.choice(cells)], [], set()
        for _ in range(rng.randint(14, 23) if hard else rng.randint(10, 17)):
            pos = path[-1]
            options = [0] if len(path) == 1 else [0, 0, turn, -turn]
            rng.shuffle(options)
            for change in options:
                new = (direction + change) % 4
                dest = pos + STEP[new]
                if dest not in cells or dest in path or dest in walls:
                    continue
                if change == turn:
                    ahead = pos + STEP[direction]
                    if ahead in path:
                        continue
                    walls.add(ahead)
                elif change:
                    turns.append(pos)
                direction = new
                path.append(dest)
                break
            else:
                break
        else:
            if not turns or not walls:
                continue
            candidates = [p for p in path[1:-1] if p not in turns]
            if hard and not candidates:
                continue
            box = rng.choice(candidates) if hard else None
            floor = path + [p for p in cells if p not in path and p not in walls and rng.random() < .32]
            return dict(start=path[0], facing=facing, floor=floor, turns=turns, box=box, goal=path[-1])
    raise LogicalProofMissing("Kein Roboterfeld gefunden.")


def robot(seed, level):
    rng = random.Random(seed)
    hard = level == "schwer"
    turn = rng.choice((-1, 1))
    launch = rng.choice(([], ["↷"], ["↶"], ["↷", "↷"]))
    boards = [robot_board(rng, hard, turn) for _ in range(4 if hard else 2)]
    for board in boards:
        board["facing"] = (board["facing"] - launch.count("↷") + launch.count("↶")) % 4
    path = launch + ["×32", "?●", "↶" if turn == 1 else "↷", "?▧", "↷" if turn == 1 else "↶", "↑"]
    if hard:
        path.extend(["?◆", "+", "?★", "−"])
    return make(ROBOT, seed, level, path, boards=boards, budget=12 if hard else 8, turn=turn, launch=launch)


def time_step(v, positions, action, actor):
    pos = positions[actor]
    if action == "·":
        return pos
    dest = pos + STEP[ARROWS.index(action)]
    if dest not in v["floor"]:
        return None
    if dest in v["doors"] and v["plates"][v["doors"].index(dest)] not in positions:
        return None
    return dest


def replay(v, path, *, advance=True):
    """Simulate all actors from t=0. Only the active actor can finish a loop."""
    loops = [path[i:i+TICKS] for i in range(0, len(path), TICKS)] or [[]]
    if advance and len(loops[-1]) == TICKS and len(loops) < v["loops"]:
        loops.append([])
    positions = [v["start"]] * len(loops)
    key = False
    won = False
    for tick in range(TICKS):
        if tick == len(loops[-1]):
            break
        positions = [time_step(v, positions, moves[tick], i) for i, moves in enumerate(loops)]
        if None in positions:
            return None
        key |= positions[-1] == v["key"]
        won = key and positions[-1] == v["goal"]
    return positions, key, won, len(loops[-1])


def time_route(v, path, target):
    """Shortest continuation for the current actor, accounting for the ghosts' schedule."""
    positions, key, _, tick = replay(v, path)
    start = len(path)-tick
    queue = deque([(positions, key, tick, "")])
    seen = set()
    while queue:
        positions, key, t, moves = queue.popleft()
        if positions[-1] == target and (target != v["goal"] or key):
            return moves
        if t == TICKS or (t, positions[-1], key) in seen:
            continue
        seen.add((t, positions[-1], key))
        ghosts = [time_step(v, positions, path[i+t], i//TICKS) for i in range(0, start, TICKS)]
        for action in "·" + ARROWS:
            dest = time_step(v, positions, action, -1)
            if dest is not None:
                queue.append((ghosts + [dest], key or dest == v["key"], t+1, moves+action))


def paradox(seed, level):
    rng = random.Random(seed)
    hard = level == "schwer"
    bands = [(3, 4), (5, 6), (7, 8), (10, 12)] if hard else [(3, 5), (6, 8), (9, 12)]
    cells = [9*r+c for r in range(1, 8) for c in range(1, 8)]
    for _ in range(300):
        start = rng.choice(cells)
        paths = {start: [start]}
        # A tree makes each door a genuine bottleneck, even on a detour.
        while True:
            frontier = []
            for p in cells:
                if p not in paths:
                    adjacent = [p+d for d in STEP if p+d in paths]
                    if len(adjacent) == 1:
                        frontier.append((p, adjacent[0]))
            if not frontier:
                break
            p, parent = rng.choice(frontier)
            paths[p] = paths[parent] + [p]
        selected = []
        for low, high in bands:
            choices = [route for route in paths.values() if low <= len(route)-1 <= high
                       and all(prev[-1] not in route and route[-2] not in prev for prev in selected)]
            if not choices:
                break
            selected.append(rng.choice(choices))
        else:
            plates = [p[-1] for p in selected[:-1]]
            doors = []
            for route in selected[1:]:
                # A gate may guard multiple branches, never a plate required to open it.
                options = [p for p in route[1:-1] if all(p not in prev for prev in selected[:len(doors)+1])
                           and p not in doors]
                if not options:
                    break
                doors.append(rng.choice(options))
            if len(doors) != len(plates) or any(abs(a-b) in (1, 9) for a, b in zip(plates, doors)):
                continue
            # On hard prefer a key one step off the exit route.
            keys = [p for p in selected[-1][1:-1] if p not in doors]
            if hard and len(selected[-1]) <= 11:
                detours = [p for p, route in paths.items() if p != start and p not in selected[-1]
                           and p not in plates + doors and route[-2] in selected[-1][:-1]]
                if detours:
                    keys = detours
            if not keys:
                continue
            v = dict(start=start, floor=list(paths), plates=plates, doors=doors,
                     goal=selected[-1][-1], key=rng.choice(keys), loops=len(bands))
            path = []
            for target in [*plates, v["goal"]]:
                moves = time_route(v, path, target)
                if moves is None:
                    break
                path.extend(moves if target == v["goal"] else moves.ljust(TICKS, "·"))
            else:
                return make(TIME, seed, level, path, **v)
    raise LogicalProofMissing("Keine passende Zeitschleife gefunden.")


GENERATORS = {ROBOT: robot, TIME: paradox, LADDER: ladder}
