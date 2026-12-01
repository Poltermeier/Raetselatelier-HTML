"""Small graph puzzles with exact checks for connections and integer flows."""
from collections import deque
from itertools import product
from math import cos, pi, sin
from random import Random

from .generators import finish
from .puzzle import LogicalProofMissing
from .solver import Model, Table, deduce

NETWORK_TITLES = {"netzwerktopologie": "Netzwerktopologie", "stromnetz": "Stromnetz"}


def edge_key(a, b):
    return f"{a}–{b}"


def graph_neighbors(nodes, edges):
    graph = {node: set() for node in nodes}
    for a, b in edges:
        graph[a].add(b)
        graph[b].add(a)
    return graph


def graph_distances(graph, start, removed=None):
    distances = {start: 0}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for other in graph[node]:
            if other not in distances and frozenset((node, other)) != removed:
                distances[other] = distances[node] + 1
                queue.append(other)
    return distances


def resilient(graph, edges):
    start = next(iter(graph))
    return bool(edges) and all(len(graph_distances(graph, start, frozenset(edge))) == len(graph) for edge in edges)


def topology_facts(graph, edges):
    facts = {("count",): len(edges)}
    nodes = tuple(graph)
    for i, a in enumerate(nodes):
        distances = graph_distances(graph, a)
        facts[("degree", a)] = len(graph[a])
        for b in nodes[i+1:]:
            facts[("distance", a, b)] = distances[b]
    return facts


def topology(seed, difficulty):
    rng = Random(seed)
    rim = "ABCDE" if difficulty == "mittel" else "ABCDEFG"
    hub = chr(ord(rim[-1])+1)
    nodes = rim + hub
    possible = [(a, rim[(i+1) % len(rim)]) for i, a in enumerate(rim)] + [(a, hub) for a in rim]
    keys = tuple(edge_key(a, b) for a, b in possible)
    positions = {a: (260+169*cos(angle), 214+146*sin(angle))
                 for i, a in enumerate(rim) for angle in (-pi/2+2*pi*i/len(rim),)}
    positions[hub] = (260, 214)
    rim_required = 3 if difficulty == "mittel" else 4
    fixed = set(rng.sample(range(len(rim)), rim_required))
    fixed.add(rng.randrange(len(rim), len(possible)))
    editable = [i for i in range(len(possible)) if i not in fixed]
    candidates = []
    for bits in product((0, 1), repeat=len(editable)):
        row = dict(zip(editable, bits)) | dict.fromkeys(fixed, 1)
        edges = [edge for i, edge in enumerate(possible) if row[i]]
        graph = graph_neighbors(nodes, edges)
        if resilient(graph, edges):
            candidates.append((tuple(row[i] for i in range(len(keys))), topology_facts(graph, edges)))
    if len(candidates) < 4:
        raise LogicalProofMissing("Zu wenige mögliche Netzwerke.")
    targets = [candidate for candidate in candidates if 2 <= sum(candidate[0][i] for i in editable) <= len(editable)-2]
    if not targets:
        raise LogicalProofMissing("Kein passendes Zielnetzwerk.")
    solution, target = rng.choice(targets)
    degree = rng.choice([fact for fact in target if fact[0] == "degree"])
    distance = rng.choice([fact for fact in target if fact[0] == "distance" and target[fact] >= 2])
    selected = [degree, distance]
    remaining = [row for row in candidates if all(row[1][fact] == target[fact] for fact in selected)]
    while len(remaining) > 1:
        available = [fact for fact in target if fact not in selected and any(row[1][fact] != target[fact] for row in remaining)]
        if not available:
            raise LogicalProofMissing("Die Hinweise unterscheiden die Netze nicht eindeutig.")
        rng.shuffle(available)
        fact = min(available, key=lambda value: sum(row[1][value] == target[value] for row in remaining))
        selected.append(fact)
        remaining = [row for row in remaining if row[1][fact] == target[fact]]

    def text(fact):
        value = target[fact]
        if fact[0] == "count":
            return f"Das Netz hat genau {value} Verbindungen."
        if fact[0] == "degree":
            return f"{fact[1]} hat genau {value} direkte Nachbarn."
        return f"Der kürzeste Weg von {fact[1]} nach {fact[2]} hat genau {value} Verbindungen."

    clues = [text(fact) for fact in selected]
    clues.append("Auch beim Ausfall einer beliebigen Verbindung bleibt das ganze Netz verbunden.")
    # Keep one constraint per condition so the proof can identify which test eliminates an edge.
    constraints = [Table(keys, tuple(row for row, _ in candidates))]
    constraints.extend(Table(keys, tuple(row for row, facts in candidates if facts[fact] == target[fact]))
                       for fact in selected)
    # One table projects the intersection of the displayed conditions during deduction.
    constraints.append(Table(keys, tuple(row for row, _ in remaining)))
    return finish("netzwerktopologie", NETWORK_TITLES["netzwerktopologie"],
                  "Schalte die gestrichelten Verbindungen ein oder aus. Die dicken Verbindungen sind fest. "
                  "Alle Bedingungen müssen gleichzeitig gelten. Ein kürzester Weg zählt die Kanten und die Ausfallsicherheit "
                  "prüft jede aktive Verbindung einzeln.",
                  Model(dict.fromkeys(keys, {0, 1}), constraints), dict(zip(keys, solution)),
                  {keys[i]: 1 for i in fixed},
                  dict(kind="activity", mode="netzwerktopologie", positions=positions, edges=possible, clues=clues),
                  seed, difficulty)


def flow_model(edges, capacities, balances):
    keys = tuple(edge_key(*edge) for edge in edges)
    domains = {key: set(range(capacities[key]+1)) for key in keys}
    constraints = []
    for node, balance in balances.items():
        connections = [(key, 1 if node == a else -1) for (a, b), key in zip(edges, keys) if node in (a, b)]
        values = tuple(key for key, _ in connections)
        allowed = tuple(row for row in product(*(sorted(domains[key]) for key in values))
                        if sum(amount*direction for amount, (_, direction) in zip(row, connections)) == balance)
        constraints.append(Table(values, allowed))
    return Model(domains, constraints)


def power_grid(seed, difficulty):
    rng = Random(seed)
    hard = difficulty == "schwer"
    positions = {"A": (110 if hard else 260, 64), "C": (115, 218), "D": (405, 218),
                 "E": (60, 377), "F": (260, 377), "G": (460, 377)}
    sources = "AB" if hard else "A"
    consumers = "EFG"
    if hard:
        positions["B"] = (410, 64)
    routes = [(a, r, b) for a in sources for r in "CD" for b in consumers
              if not (r == "C" and b == "G" or r == "D" and b == "E")]
    edges = list(dict.fromkeys(edge for a, r, b in routes for edge in ((a, r), (r, b))))
    flows = dict.fromkeys((edge_key(*edge) for edge in edges), 0)
    balances = dict.fromkeys(positions, 0)
    for b in consumers:
        for _ in range(rng.randint(2, 4 if hard else 3)):
            a, r, _ = rng.choice([route for route in routes if route[2] == b])
            flows[edge_key(a, r)] += 1
            flows[edge_key(r, b)] += 1
            balances[a] += 1
            balances[b] -= 1
    if any(not balances[a] for a in sources):
        raise LogicalProofMissing("Ein Kraftwerk liefert keinen Strom.")
    capacities = {key: amount+rng.randint(1, 3) for key, amount in flows.items()}
    keys = list(capacities)
    rng.shuffle(keys)
    for key in (*keys, None):
        model = flow_model(edges, capacities, balances)
        proof = deduce(model, trace=False, seconds=.5)
        if proof.solved:
            break
        if key is not None:
            capacities[key] = flows[key]
    else:
        raise LogicalProofMissing("Kein eindeutig lösbares Stromnetz.")
    if sum(value > 0 for value in capacities.values()) < 4 or sum(capacities[key] > flows[key] for key in capacities) < 2:
        raise LogicalProofMissing("Zu wenige Entscheidungen im Stromnetz.")
    # A line with zero capacity is omitted. Its fixed zero remains part of the proof.
    givens = {key: 0 for key, value in capacities.items() if not value}
    return finish("stromnetz", NETWORK_TITLES["stromnetz"],
                  "Stelle für jede Leitung eine Strommenge in Pfeilrichtung ein. Die zweite Zahl gibt die Höchstmenge an. "
                  "Kraftwerke liefern die angegebene Menge. Verteiler geben alles weiter, was bei ihnen ankommt. "
                  "Verbraucher müssen genau ihren Bedarf erhalten.",
                  model, flows, givens,
                  dict(kind="activity", mode="stromnetz", positions=positions, edges=edges, capacities=capacities,
                       balances=balances),
                  seed, difficulty)
