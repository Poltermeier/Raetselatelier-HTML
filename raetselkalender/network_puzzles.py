"""Small graph puzzles with exact checks for connections and integer flows."""
from collections import deque
from dataclasses import dataclass
from itertools import product
from math import cos, pi, sin
from random import Random

from .generators import finish
from .puzzle import LogicalProofMissing
from .solver import Contradiction, Model, Sum, restrict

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


def topology_layout(family, hard):
    if family == "grid":
        width = 4 if hard else 3
        nodes = "ABCDEFGH"[:2*width]
        positions = {node: (72+376*(i%width)/(width-1), 110+205*(i//width))
                     for i, node in enumerate(nodes)}
        edges = [(nodes[i], nodes[i+1]) for i in range(2*width) if i%width != width-1]
        edges += [(nodes[i], nodes[i+width]) for i in range(width)]
        edges += [(nodes[i], nodes[i+width+1]) for i in range(width-1)]
    elif family == "clusters":
        nodes = "ABCDEFGH" if hard else "ABCDEF"
        half = len(nodes)//2
        cluster = [(75, 96), (70, 315), (197, 200), (152, 370)][:half]
        positions = {node: (x if i < half else 520-x, y)
                     for i, node in enumerate(nodes) for x, y in (cluster[i%half],)}
        edges = [(nodes[i], nodes[j]) for i in range(len(nodes)) for j in range(i+1, len(nodes))
                 if i//half == j//half]
        edges += [(nodes[i], nodes[i+half]) for i in range(3)]
    elif family == "hierarchy":
        positions = dict(zip("ABCDEFG", ((260, 64), (125, 195), (395, 195), (63, 346),
                                         (185, 346), (335, 346), (457, 346))))
        nodes = "".join(positions)
        edges = [tuple(edge) for edge in ("AB", "AC", "BC", "BD", "BE", "CF", "CG", "DE", "EF", "FG")]
        if hard:
            edges.extend((("B", "F"), ("C", "E")))
    else:
        nodes = "ABCDEFGH" if hard else "ABCDEF"
        positions = {a: (260+179*cos(angle), 210+149*sin(angle))
                     for i, a in enumerate(nodes) for angle in (-pi/2+2*pi*i/len(nodes),)}
        edges = [(a, nodes[(i+1) % len(nodes)]) for i, a in enumerate(nodes)]
        edges += [(nodes[i], nodes[i+2]) for i in range(len(nodes)-2)]
    return nodes, positions, edges


TOPOLOGY_FAMILIES = {
    "grid": "Gitternetz", "clusters": "Vermaschte Cluster",
    "ring": "Ring mit Querverbindungen", "hierarchy": "Hierarchisches Netz",
}


@dataclass(frozen=True)
class TopologyRule:
    keys: tuple[str, ...]
    nodes: str
    edges: tuple[tuple[str, str], ...]
    fact: tuple
    total: int = 0

    def feasible(self, present, possible):
        if self.fact[0] == "resilience":
            return resilient(graph_neighbors(self.nodes, possible), possible)
        _, a, b = self.fact
        return (graph_distances(graph_neighbors(self.nodes, possible), a).get(b, float("inf"))
                <= self.total <= graph_distances(graph_neighbors(self.nodes, present), a).get(b, float("inf")))

    def reduce(self, domains):
        present = [edge for key, edge in zip(self.keys, self.edges) if domains[key] == {1}]
        possible = [edge for key, edge in zip(self.keys, self.edges) if 1 in domains[key]]
        if not self.feasible(present, possible):
            raise Contradiction
        for key, edge in zip(self.keys, self.edges):
            if len(domains[key]) != 2:
                continue
            if not self.feasible(present, [other for other in possible if other != edge]):
                restrict(domains, key, {1})
            elif self.fact[0] == "distance" and not self.feasible([*present, edge], possible):
                restrict(domains, key, {0})


def topology(seed, difficulty, *, family=None):
    rng = Random(seed)
    requested = family
    random_family = rng.choice(tuple(TOPOLOGY_FAMILIES))
    family = requested or random_family
    nodes, positions, possible = topology_layout(family, difficulty == "schwer")
    keys = tuple(edge_key(a, b) for a, b in possible)
    fixed = set(rng.sample(range(len(possible)), 3 if difficulty == "mittel" else 4))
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
    givens = {keys[i]: 1 for i in fixed}
    constraints = [TopologyRule(keys, nodes, tuple(possible), ("resilience",))]
    for fact in selected:
        value = target[fact]
        if fact[0] == "distance":
            constraints.append(TopologyRule(keys, nodes, tuple(possible), fact, value))
        else:
            affected = keys if fact[0] == "count" else tuple(key for key, edge in zip(keys, possible) if fact[1] in edge)
            constraints.append(Sum(affected, value))
    return finish("netzwerktopologie", NETWORK_TITLES["netzwerktopologie"],
                  "Schalte die gestrichelten Verbindungen ein oder aus. Die dicken Verbindungen sind fest. "
                  "Alle Bedingungen müssen gleichzeitig gelten. Ein kürzester Weg zählt die Kanten und die Ausfallsicherheit "
                  "prüft jede aktive Verbindung einzeln.",
                  Model(dict.fromkeys(keys, {0, 1}), constraints), dict(zip(keys, solution)),
                  givens,
                  dict(kind="activity", mode="netzwerktopologie", positions=positions, edges=possible,
                       clues=clues, family=family, family_name=TOPOLOGY_FAMILIES[family], requested_family=requested),
                  seed, difficulty, require_logic=False)


@dataclass(frozen=True)
class FlowBalance:
    nodes: tuple[str, ...]
    outgoing: tuple[str, ...]
    incoming: tuple[str, ...]
    total: int

    @property
    def keys(self):
        return self.outgoing + self.incoming

    def reduce(self, domains):
        signed = {key: domains[key] for key in self.outgoing}
        signed.update({key: {-value for value in domains[key]} for key in self.incoming})
        Sum(self.keys, self.total).reduce(signed)
        for key in self.outgoing:
            domains[key] = signed[key]
        for key in self.incoming:
            domains[key] = {-value for value in signed[key]}


def flow_model(edges, capacities, balances, regions=()):
    domains = {key: set(range(capacity+1)) for key, capacity in capacities.items()}
    constraints = []
    for nodes in (*((node,) for node in balances), *regions):
        outgoing = tuple(edge_key(a, b) for a, b in edges if a in nodes and b not in nodes)
        incoming = tuple(edge_key(a, b) for a, b in edges if b in nodes and a not in nodes)
        constraints.append(FlowBalance(nodes, outgoing, incoming, sum(balances[node] for node in nodes)))
    return Model(domains, constraints)


def power_grid(seed, difficulty):
    rng = Random(seed)
    hard = difficulty == "schwer"
    rows = ("ABC", "DEF", "GHI", "JKL", "MNO") if hard else ("ABC", "DEF", "GHI", "JKL")
    columns = tuple(zip(*rows))
    positions = {node: (72+188*c, 58+138*r)
                 for r, row in enumerate(rows) for c, node in enumerate(row)}
    column_of = {node: c for c, column in enumerate(columns) for node in column}
    row_of = {node: r for r, row in enumerate(rows) for node in row}
    order = rng.sample(range(3), 3)
    paths = [tuple(zip(column, column[1:])) for column in columns]
    flows, capacities = {}, {}
    for path in paths:
        flows.update(dict.fromkeys(path, rng.randint(2, 5)))

    cross = []
    for c in range(2):
        # A diagonal in each gap keeps branches legible and gives both directions across a column boundary.
        directions = [rng.randrange(2) for _ in paths[c]]
        if len(set(directions)) == 1:
            directions[rng.randrange(len(directions))] ^= 1
        cross.extend((rows[r][c+direction], rows[r+1][c+1-direction])
                     for r, direction in enumerate(directions))
    if hard:
        for r in range(1, len(rows)-1):
            c, direction = rng.randrange(2), rng.randrange(2)
            cross.append((rows[r][c+direction], rows[r][c+1-direction]))

    # Across each cut in column order, outgoing lines run at capacity and incoming lines carry zero.
    # Route each positive transfer from its source to its destination without changing junction balances.
    for a, b in cross:
        start, end = column_of[a], column_of[b]
        if order.index(start) < order.index(end):
            amount = rng.randint(1, 4 if hard else 3)
            flows[a, b] = capacities[a, b] = amount
            for edge in (*paths[start][:row_of[a]], *paths[end][row_of[b]:]):
                flows[edge] += amount
        else:
            flows[a, b] = 0
            capacities[a, b] = rng.randint(2, 6 if hard else 4)
    for path in paths:
        capacities.update({edge: flows[edge]+rng.randint(2, 5) for edge in path})

    balances = dict.fromkeys(positions, 0)
    for (a, b), amount in flows.items():
        balances[a] += amount
        balances[b] -= amount
    edges = sorted(flows, key=lambda edge: (row_of[edge[0]], edge))
    solution = {edge_key(*edge): flows[edge] for edge in edges}
    limits = {edge_key(*edge): capacities[edge] for edge in edges}
    # Summing the node balances in a region cancels its internal lines.
    # Its boundary then determines the transfers before the three paths can be solved locally.
    regions = (columns[order[0]], columns[order[0]] + columns[order[1]])
    model = flow_model(edges, limits, balances, regions)
    return finish("stromnetz", NETWORK_TITLES["stromnetz"],
                  "Stelle unter Leitungen die Strommenge in Pfeilrichtung ein. Die zweite Zahl gibt die Höchstmenge an. "
                  "Kraftwerke liefern die angegebene Menge. Verteiler geben alles weiter, was bei ihnen ankommt. "
                  "Verbraucher müssen genau ihren Bedarf erhalten. Du kannst mehrere Knoten zusammen betrachten. "
                  "Für ihre gemeinsame Bilanz zählen nur die Leitungen nach außen.",
                  model, solution, {},
                  dict(kind="activity", mode="stromnetz", positions=positions, edges=edges, capacities=limits,
                       balances=balances),
                  seed, difficulty)
