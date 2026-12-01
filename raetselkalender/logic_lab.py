"""Generators for the atelier's deduction, arithmetic and visual puzzles."""
from collections import deque
from fractions import Fraction
from itertools import combinations, permutations, product
from math import gcd, prod
from random import Random

from .puzzle import LogicalProofMissing, Puzzle
from .solver import AllDifferent, Model, Table, deduce

TITLES = {
    "einsteinraetsel": "Einsteinrätsel",
    "unbekannte-maschine": "Die unbekannte Maschine",
    "luegnerdorf": "Lügnerdorf",
    "zeitliniendetektiv": "Zeitliniendetektiv",
    "balkenwaage": "Die Balkenwaage",
    "mustervervollstaendigung": "Mustervervollständigung",
    "zahlenaussage": "Zahl gesucht",
    "fehlende-zahl": "Fehlende Zahl",
    "wuerfelnetz": "Würfelnetz",
    "gemeinsamer-teiler": "Gemeinsamer Teiler",
}
DIVISOR_LEVELS = ("leicht", "mittel", "schwer", "profi")
DIVISOR_LEVEL_DESCRIPTIONS = {
    "leicht": "Kleine Zahlen mit bekannten Teilern",
    "mittel": "Größere Zahlen und weniger offensichtliche Teiler",
    "schwer": "Größere Zahlen und mehrere Divisionen mit Rest",
    "profi": "Millionenzahlen mit zusätzlichen gemeinsamen Faktoren in jedem Zahlenpaar",
}
DIVISOR_RANGES = {
    "mittel": (500, 14_999),
    "schwer": (100_001, 999_999),
    "profi": (1_000_000, 15_999_999),
}
DIVISOR_FACTORS = {
    "leicht": (2, 3, 4, 5, 6, 7),
    "mittel": (13, 17, 19, 23, 29, 49, 77, 91, 121, 143),
    "schwer": (29, 37, 43, 59, 73, 97, 143, 169, 221, 247),
    "profi": (59, 73, 97, 101, 127, 149, 173, 221, 247, 323),
}
ROLES = ("Wahrheitssager", "Lügner", "Wechsler")
NAMES = ("Ada", "Amir", "Anouk", "Bela", "Clara", "Dario", "Elif", "Emil", "Fara", "Hanna",
         "Idris", "Jan", "Juna", "Kian", "Lea", "Lino", "Mara", "Mika", "Nora", "Omar",
         "Paul", "Romy", "Samir", "Tara", "Yann")
BALANCE_SYMBOLS = ("Kreis", "Dreieck", "Quadrat", "Raute")
CUBE_SYMBOLS = ("A", "B", "C", "D", "E", "F")


def task(kind, seed, level, rules, *, solution, domains, unique=True, mode=None, givens=None, **view):
    view = dict(view, kind="logic-lab", mode=mode or kind)
    return Puzzle(kind, TITLES[kind], rules, Model(domains, []), solution, givens or {}, view,
                  seed, level, analysis=dict(unique=unique, solution_verified=True))


def numeric_task(kind, seed, level, rules, target, low, high, **view):
    return task(kind, seed, level, rules, solution={"Zahl": target}, domains={"Zahl": set(range(low,high+1))},
                mode="number", bounds=(low,high), **view)


def number_statement(seed, level):
    rng = Random(seed)
    hard = level == "schwer"
    x = rng.randint(3, 60 if hard else 38)
    a, b = rng.randint(2, 8), rng.randint(2, 9)
    if hard and rng.randrange(2):
        c = rng.randint(1, 12)
        output = (x+a)*b-c
        text = (f"Erhöhe die gesuchte Zahl um {a}. Multipliziere das Ergebnis mit {b} "
                f"und ziehe anschließend {c} ab. Dann erhältst du {output}.")
        hint = f"Beginne beim Ergebnis {output} und mache zuerst das Abziehen von {c} rückgängig."
    else:
        q, remainder = divmod(x+a, b)
        if not hard:
            x = b*(q+1)-a
            q, remainder = q+1, 0
        text = (f"Addiere {a} zur gesuchten Zahl und teile das Ergebnis durch {b}. "
                f"Du erhältst {q}" + (f" mit Rest {remainder}." if remainder else " ohne Rest."))
        hint = f"Setze die Zahl vor der Division aus {q} × {b}" + (f" und dem Rest {remainder}" if remainder else "") + " zusammen."
    return numeric_task("zahlenaussage", seed, level, "Finde die ganze Zahl, auf die die Aussage zutrifft.",
                        x, 1, 999, heading="Die Aussage", prompt=text, hint=hint)


def missing_number(seed, level):
    rng = Random(seed)
    x, a, b = rng.randint(2, 21), rng.randint(2, 9), rng.randint(2, 9)
    hard = level == "schwer"
    form = rng.randrange(4 if hard else 2)
    parts = None

    def fraction(value):
        return str(value.numerator) if value.denominator == 1 else (str(value.numerator), str(value.denominator))

    if hard and form == 0:
        c = rng.randint(2, 8)
        parts = [(f"x + {a}", str(b)), " + ", (f"2x − {c}", str(b+1)), " = ",
                 fraction(Fraction(x+a,b)+Fraction(2*x-c,b+1))]
        hint = f"Multipliziere beide Seiten mit {b*(b+1)}. Fasse anschließend die Terme mit x zusammen."
    elif hard and form == 1:
        parts = [(f"x + {a}", f"x + {b+1}"), " = ", fraction(Fraction(x+a,x+b+1))]
        if a == b+1:
            a += 1
            parts[0] = (f"x + {a}", f"x + {b+1}")
            parts[-1] = fraction(Fraction(x+a,x+b+1))
        hint = f"Multipliziere beide Seiten mit x + {b+1}. Dadurch verschwindet x aus dem Nenner."
    elif hard and form == 2:
        parts = [(f"x(x + {a})", str(b)), " − ", ("x", str(b+1)), " = ",
                 fraction(Fraction(x*(x+a),b)-Fraction(x,b+1))]
        hint = f"Beseitige die Nenner mit {b*(b+1)}. Suche anschließend die positive Lösung."
    elif hard:
        text = f"(x + {a})² − x² = {(x+a)**2-x*x}"
        hint = f"Multipliziere die Klammer aus. Die beiden x²-Terme heben sich auf, und übrig bleibt 2 × {a} × x + {a*a}."
    elif form == 1:
        parts = [(f"x + {a}", str(b)), " + x = ", fraction(Fraction(x+a,b)+x)]
        hint = f"Multipliziere beide Seiten mit {b} und sammle alle x-Terme auf einer Seite."
    else:
        text = f"{a} × x + {b} + x = {a*x+b+x}"
        hint = f"Fasse {a} × x und x zusammen. Beide x stehen für dieselbe Zahl."
    if parts:
        text = "".join(part if isinstance(part,str) else f"({part[0]}) ⁄ ({part[1]})" for part in parts)
    return numeric_task("fehlende-zahl", seed, level,
                        "Finde die positive ganze Zahl x. Jedes x in der Gleichung steht für dieselbe Zahl.",
                        x, 1, 999, heading="Die Gleichung", prompt=text, fraction_parts=parts, hint=hint)


class DivisorPuzzle(Puzzle):
    def check(self, entries):
        value = entries.get("Zahl")
        if value is None:
            return "incomplete", []
        if type(value) is int and value > 1 and all(n % value == 0 for n in self.view["numbers"]):
            return "correct", []
        return "wrong", ["Zahl"]


def divisor_easy_multipliers(rng):
    for _ in range(256):
        values = rng.sample(range(2, 17), 6)
        if gcd(*values) == 1:
            return values
    raise LogicalProofMissing("Keine passende Zahlenreihe mit kleinen Teilern gefunden.")


def divisor_divisions(a, b):
    a, b = max(a, b), min(a, b)
    steps = 0
    while b:
        a, b = b, a % b
        steps += 1
    return steps


def divisor_multipliers(rng, low, high, division_range):
    for _ in range(256):
        values = rng.sample(range(low, high+1), 6)
        a, b = values[:2]
        if gcd(a, b) != 1 or divisor_divisions(a, b) not in division_range:
            continue
        if all(y-x >= 3 and y % x for x, y in combinations(sorted(values), 2)):
            return values
    raise LogicalProofMissing("Keine passende Zahlenreihe für die gewünschte Stufe gefunden.")


def divisor_pro_multipliers(rng, low, high):
    # Every pair still shares one of these extra primes. Across all three groups
    # the extra primes cancel out, so the final GCD needs more than two numbers.
    primes = rng.sample((7, 11, 13, 17, 19, 23, 29), 3)
    values = []
    for missing in primes:
        multiple = prod(prime for prime in primes if prime != missing)
        choices = range((low+multiple-1)//multiple, high//multiple+1)
        for _ in range(128):
            a, b = rng.sample(choices, 2)
            if a % missing and b % missing and gcd(a, b) == 1:
                values.extend((multiple*a, multiple*b))
                break
        else:
            raise LogicalProofMissing("Keine Zahlenreihe mit überlappenden Teilern gefunden.")
    rng.shuffle(values)
    return values


def common_divisor(seed, level):
    rng = Random(seed)
    factor = rng.choice(DIVISOR_FACTORS[level])
    if level == "leicht":
        multipliers = divisor_easy_multipliers(rng)
    else:
        smallest, largest = DIVISOR_RANGES[level]
        low, high = (smallest+factor-1)//factor, largest//factor
        if level == "profi":
            multipliers = divisor_pro_multipliers(rng, low, high)
        else:
            steps = range(3, 5) if level == "mittel" else range(5, 9)
            multipliers = divisor_multipliers(rng, low, high, steps)
    values = [value*factor for value in multipliers]
    display = [f"{value:,}".replace(",", " ") for value in values]
    larger, smaller = display[:2] if values[0] > values[1] else display[1::-1]
    if level == "leicht":
        hint = f"Beginne mit den Teilern der kleinsten Zahl {min(values)} und prüfe sie an den übrigen Zahlen."
    elif level == "mittel":
        hint = f"Vergleiche {larger} und {smaller}. Ein gemeinsamer Teiler teilt auch ihre Differenz."
    elif level == "schwer":
        hint = (f"Teile {larger} durch {smaller} mit Rest. "
                "Wiederhole die Division mit dem Divisor und dem Rest.")
    else:
        hint = ("Ein Zahlenpaar kann zusätzliche gemeinsame Faktoren haben. "
                "Bestimme seinen ggT und bilde dann den ggT dieses Ergebnisses mit der nächsten Zahl.")
    p = numeric_task("gemeinsamer-teiler", seed, level,
                     "Finde eine ganze Zahl größer als 1, durch die alle sechs Zahlen ohne Rest teilbar sind. Jeder gemeinsame Teiler größer als 1 ist gültig.",
                     factor, 2, 999, heading="Die sechs Zahlen", prompt="   ·   ".join(display),
                     numbers=values, number_labels=display, hint=hint)
    p.analysis["unique"] = all(factor % divisor for divisor in range(2, factor))
    return DivisorPuzzle(**vars(p))


def relation(keys, size, test):
    return Table(tuple(keys), tuple(vals for vals in product(range(size), repeat=len(keys)) if test(*vals)))


def certified_assignment(p, constraints, clues, rng, keep):
    """Keep only a varied set of clues that still proves every value by propagation."""
    p.model.constraints = list(constraints) + [rule for _, rule in clues]
    if not deduce(p.model, p.givens, trace=False).solved:
        raise LogicalProofMissing("Keine vollständig ableitbare Zuordnung.")
    rng.shuffle(clues)
    # Consider removing each clue once. Further removals cannot make an earlier
    # indispensable clue removable, since the remaining constraints only weaken.
    index = 0
    while index < len(clues) and len(clues) > keep:
        trial = clues[:index]+clues[index+1:]
        p.model.constraints = list(constraints)+[rule for _, rule in trial]
        if deduce(p.model, p.givens, trace=False).solved:
            clues = trial
        else:
            index += 1
    p.model.constraints = list(constraints)+[rule for _, rule in clues]
    proof = deduce(p.model,p.givens)
    if {key: next(iter(values)) for key,values in proof.domains.items()} != p.solution:
        raise LogicalProofMissing("Die Zuordnung passt nicht zum Nachweis.")
    p.logical_steps = proof.steps
    p.analysis["logical_solvable"] = True
    p.view["clues"] = [text for text, _ in clues]
    p.view["first_clue_rule"] = len(constraints)
    return p


def deduction_rows(rng, groups, size):
    solution = {}
    fixed = []
    for group in groups:
        solution.update(zip(group,rng.sample(range(size),size)))
        fixed.append(AllDifferent(tuple(group)))
    return solution,fixed


def einstein(seed, level):
    rng = Random(seed)
    hard = level == "schwer"
    size = 5 if hard else 4
    entries = {
        "Personen": rng.sample(NAMES,size),
        "Getränke": rng.sample(("Tee","Kakao","Saft","Kaffee","Wasser","Limo","Milch"),size),
        "Haustiere": rng.sample(("Hund","Katze","Fisch","Hase","Papagei","Schildkröte","Hamster"),size),
    }
    if hard:
        entries["Hobbys"] = rng.sample(("Lesen","Gärtnern","Tanzen","Malen","Wandern","Musik","Schwimmen"),size)
    groups = list(entries.values())
    solution, fixed = deduction_rows(rng,groups,size)
    clues = [(f"„{key}“ gehört zu Haus {position+1}.",relation((key,), size, lambda a: a == position))
             for key,position in solution.items()]
    for left,right in combinations(groups,2):
        for a,b in product(left,right):
            x,y = solution[a],solution[b]
            if x == y:
                clues.append((f"„{a}“ und „{b}“ gehören zum selben Haus.", relation((a,b),size,lambda u,v:u==v)))
            elif x+1 == y:
                clues.append((f"„{a}“ gehört zum Haus direkt links neben „{b}“.",
                              relation((a,b),size,lambda u,v:u+1==v)))
            elif y+1 == x:
                clues.append((f"„{a}“ und „{b}“ gehören zu benachbarten Häusern.",
                              relation((a,b),size,lambda u,v:abs(u-v)==1)))
            elif x < y and rng.random() < .45:
                clues.append((f"„{a}“ gehört zu einem Haus links von „{b}“.",
                              relation((a,b),size,lambda u,v:u<v)))
    p = task("einsteinraetsel",seed,level,"Ordne alle Eigenschaften den Häusern von links nach rechts zu. "
             "Setze ✓ für ein passendes Paar. Das Raster streicht unvereinbare Felder durch. "
             "Mit × kannst du selbst eine Kombination ausschließen. Klicke eine eigene Markierung erneut an, um sie zu entfernen.",
             solution=solution,domains={key:set(range(size)) for key in solution}, groups=entries,
             columns=[f"Haus {i+1}" for i in range(size)])
    return certified_assignment(p,fixed,clues,rng,0)


def timeline(seed, level):
    rng = Random(seed)
    size = 5 if level == "schwer" else 4
    names = rng.sample(NAMES,size)
    places = rng.sample(("Büro","Bahnhof","Café","Museum","Markt","Park","Kino"),size)
    days = {name:[f"{name} / {place}" for place in places] for name in names}
    clocks = [f"{8+j:02d}:00" for j in range(size)]
    solution, fixed = deduction_rows(rng,list(days.values()),size)
    clues = []
    for name, keys in days.items():
        order = sorted(keys,key=solution.get)
        for key in keys:
            slot = solution[key]
            place = places[keys.index(key)]
            text = f"Eine Zeugin sah {name} um {clocks[slot]} am Ort „{place}“."
            clues.append((text,relation((key,),size,lambda t:t==slot)))
        for a,b in zip(order,order[1:]):
            text = (f"{name} traf eine Stunde nach „{places[keys.index(a)]}“ "
                    f"am Ort „{places[keys.index(b)]}“ ein.")
            clues.append((text,relation((a,b),size,lambda x,y:x+1==y)))
        if size == 5:
            a,b = rng.choice(list(combinations(order,2)))
            clues.append((f"{name} war zuerst bei „{places[keys.index(a)]}“ und später bei „{places[keys.index(b)]}“.",
                          relation((a,b),size,lambda x,y:x<y)))
    for a,b in combinations(names,2):
        for i, place in enumerate(places):
            left,right = days[a][i],days[b][i]
            if solution[left] == solution[right]:
                clues.append((f"{a} und {b} trafen sich am Ort „{place}“.",
                              relation((left,right),size,lambda x,y:x==y)))
            if solution[left]+1 == solution[right]:
                clues.append((f"{b} kam eine Stunde nach {a} am Ort „{place}“ an.",
                              relation((left,right),size,lambda x,y:x+1==y)))
    givens = {}
    for name in rng.sample(names,2 if size == 4 else 1):
        key = rng.choice(days[name])
        givens[key] = solution[key]
    p = task("zeitliniendetektiv",seed,level,
             "Rekonstruiere die Tagesabläufe. Jede Person besucht jeden Ort genau einmal und ist zu jeder angegebenen Uhrzeit an genau einem Ort. "
             "Wähle in der Zeitleiste den Ort für jede offene Uhrzeit.",
             solution=solution, domains={key:set(range(size)) for key in solution}, givens=givens,
             people=names, places=places, times=clocks, events=days)
    return certified_assignment(p,fixed,clues,rng,0)


def statement_value(statement, values):
    operation, a, b = statement
    if operation == "is":
        return values[a] == b
    if operation == "isnt":
        return values[a] != b
    if operation == "same":
        return values[a] == values[b]
    return values[a] != values[b]


def statement_text(statement):
    operation, a, b = statement
    if operation in ("is","isnt"):
        return f"{a} hat " + ("nicht " if operation=="isnt" else "") + f"die Rolle „{ROLES[b]}“."
    return f"{a} und {b} haben " + ("denselben Typ." if operation=="same" else "verschiedene Typen.")


def liar_rule(speaker, statements):
    people = tuple(dict.fromkeys([speaker]+[p for op,a,b in statements for p in ((a,b) if op in ("same","different") else (a,))]))
    rows = []
    for sample in product(range(3),repeat=len(people)):
        values = dict(zip(people,sample))
        truth = tuple(statement_value(clue,values) for clue in statements)
        if sample[0]==0 and all(truth) or sample[0]==1 and not any(truth) or (
                sample[0]==2 and all(a!=b for a,b in zip(truth,truth[1:]))):
            rows.append(sample)
    return Table(people,tuple(rows))


def liar_village(seed, level):
    rng = Random(seed)
    names = rng.sample(NAMES,len(NAMES))
    hard = level == "schwer"
    for _ in range(36):
        roles = rng.sample([0]*9+[1]*8+[2]*8,len(names))
        solution = dict(zip(names,roles))
        statements, rules, anchors = {}, [], {}
        # Several villagers comment on their own type, creating logical anchors
        # without publishing their role. Other statements depend on neighbours.
        self_clues = set(rng.sample(names, 6 if hard else 10))
        for name in names:
            peers = rng.sample([p for p in names if p!=name],3)
            phase = rng.randrange(2)
            role = solution[name]
            number = 3 if hard else 2
            ordered = []
            for i in range(number):
                truth = role==0 or role==2 and (i+phase)%2==0
                a = name if (name in self_clues and i==0 or hard and i==2) else peers[i]
                choices = [(op,a,j) for j in range(3) for op in ("is","isnt")]
                if hard and i==1:
                    choices.extend((op,a,b) for b in peers if a!=b for op in ("same","different"))
                candidates = [item for item in choices if item not in ordered and statement_value(item,solution)==truth]
                ordered.append(rng.choice(candidates))
            statements[name] = [statement_text(item) for item in ordered]
            rules.append(liar_rule(name,ordered))
        model = Model({name:{0,1,2} for name in names},rules)
        for _ in range(5 if hard else 7):
            proof = deduce(model,anchors)
            if proof.solved:
                break
            unresolved = [name for name in names if len(proof.domains[name])>1]
            chosen = rng.choice(unresolved)
            anchors[chosen] = solution[chosen]
        proof = deduce(model,anchors)
        if proof.solved:
            p = task("luegnerdorf",seed,level,
                     "Ordne den 25 Einwohnern ihre Rollen zu. Wahrheitssager sagen immer die Wahrheit, Lügner lügen immer. "
                     "Wechsler wechseln bei den nummerierten Aussagen zwischen Wahrheit und Lüge und können mit beidem beginnen.",
                     solution=solution, domains=model.domains, givens=anchors, people=names,
                     statements=statements, roles=ROLES)
            p.model.constraints = rules
            p.logical_steps = proof.steps
            p.analysis["logical_solvable"] = True
            return p
    raise LogicalProofMissing("Kein vollständig ableitbares Lügnerdorf.")


FUNCTIONS = (
    ("A + B", lambda a,b:a+b),
    ("2 × A + B", lambda a,b:2*a+b),
    ("A + 2 × B", lambda a,b:a+2*b),
    ("A × B", lambda a,b:a*b),
    ("A − B", lambda a,b:a-b),
    ("B − A", lambda a,b:b-a),
    ("A × (B + 1)", lambda a,b:a*(b+1)),
    ("B × (A + 1)", lambda a,b:b*(a+1)),
    ("A² + B", lambda a,b:a*a+b),
    ("A + B²", lambda a,b:a+b*b),
    ("(A + B) × 2", lambda a,b:(a+b)*2),
    ("|A − B| + 1", lambda a,b:abs(a-b)+1),
    ("3 × A − 2 × B", lambda a,b:3*a-2*b),
)


def machine(seed, level):
    rng = Random(seed)
    hard = level == "schwer"
    options = rng.sample(range(len(FUNCTIONS) if hard else 8), 7 if hard else 5)
    choice = rng.choice(options)
    tests = rng.sample([(a,b) for a in range(1,5) for b in range(1,5)], 3)
    # Pick displayed inputs that leave at least one competing rule when possible.
    pool = tuple(dict.fromkeys(tests + [(1,1),(2,2),(0,0),(1,0),(0,1)]))
    samples = max(combinations(pool,2),
                  key=lambda pair: (sum(all(FUNCTIONS[i][1](*ab)==FUNCTIONS[choice][1](*ab) for ab in pair)
                                        for i in options),
                                    abs(FUNCTIONS[choice][1](*pair[0])-FUNCTIONS[choice][1](*pair[1]))))
    return task("unbekannte-maschine",seed,level,
                "Genau eine der vorgegebenen Rechenregeln steckt in der Maschine. Probiere eigene Eingaben für A und B "
                "und identifiziere die Regel mit möglichst wenigen Tests. Die Messwerte müssen alle anderen Regeln ausschließen.",
                solution={"Regel":options.index(choice)},domains={"Regel":set(range(len(options)))},
                options=options, samples=[(a,b,FUNCTIONS[choice][1](a,b)) for a,b in samples])


def machine_candidates(view, measurements):
    samples = [*view["samples"], *measurements]
    return [i for i in view["options"] if all(FUNCTIONS[i][1](a,b)==r for a,b,r in samples)]


def balanced_rows(seed, level):
    def rank(matrix):
        rows = [list(map(Fraction,row)) for row in matrix]
        pivot = 0
        for col in range(n):
            i = next((i for i in range(pivot,len(rows)) if rows[i][col]),None)
            if i is None:
                continue
            rows[i],rows[pivot] = rows[pivot],rows[i]
            for j in range(pivot+1,len(rows)):
                scale = rows[j][col]/rows[pivot][col]
                rows[j] = [a-scale*b for a,b in zip(rows[j],rows[pivot])]
            pivot += 1
        return pivot

    rng = Random(seed)
    hard = level == "schwer"
    n, maximum = (4, 20) if hard else (3, 9)
    weights = rng.sample(range(2,maximum+1),n)
    equations = []
    coefficients = []
    while len(coefficients)<n:
        row = [rng.randint(-2,2) for _ in weights]
        if not min(row)<0<max(row) or sum(k!=0 for k in row) < (3 if hard else 2):
            continue
        if rank(coefficients+[row]) <= len(coefficients):
            continue
        difference = sum(a*b for a,b in zip(row,weights))
        coefficients.append(row)
        # The two strict comparisons bound an integer expression to one value.
        # Independent coefficient rows make the complete system unique.
        for offset, tilt in ((-1,1),(1,-1)):
            threshold = difference+offset
            equations.append(dict(left=[max(a,0) for a in row], right=[max(-a,0) for a in row],
                                  grams_left=max(-threshold,0), grams_right=max(threshold,0), tilt=tilt))
    if hard:
        rng.shuffle(equations)
    symbols = BALANCE_SYMBOLS[:n]
    extra = " Du kannst eigene Kombinationen gegeneinander wiegen." if not hard else ""
    return task("balkenwaage",seed,level,
                "Die tiefer stehende Schale ist schwerer. Ein Stein mit einer g-Angabe ist ein zusätzliches, bekanntes Referenzgewicht. "
                "Bestimme aus den Vergleichen das ganzzahlige Gewicht jedes Symbols in Gramm. "
                f"Jedes Gewicht liegt zwischen 1 und {maximum} g." + extra,
                solution=dict(zip(symbols,weights)),domains={key:set(range(1,maximum+1)) for key in symbols},
                scales=equations, experiment=not hard, symbols=symbols,
                hint="Suche zwei Waagen mit denselben Symbolen auf beiden Schalen, aber unterschiedlichen Referenzgewichten. "
                     "Aus den beiden Neigungen erhältst du eine untere und eine obere Grenze.")


def complete_pattern(seed, level):
    rng = Random(seed)
    hard = level == "schwer"
    size = rng.choice((3,4) if hard else (2,3))
    # Each lane has its own shape and color sequence. The third lane also
    # changes position on hard boards, so it must be tracked across both axes.
    lanes = 3 if hard else 2
    shapes = [rng.sample(range(4),size) for _ in range(lanes)]
    colors = [rng.sample(range(6),size) for _ in range(lanes)]
    offsets = [rng.randrange(size) for _ in range(lanes)]
    direction = rng.choice((-1,1))

    def tile(row,col):
        result = []
        for lane in range(lanes):
            shape = (offsets[lane]+col+(lane+1)*row) % size
            color = (offsets[lane]+row+direction*lane*col) % size
            slot = 0 if lane < 2 else (row+direction*col) % 4
            result.append((shapes[lane][shape], colors[lane][color], slot))
        return tuple(result)

    tiles = [tile(r,c) for r in range(size) for c in range(size)]
    gap = rng.randrange(size*size)
    correct = tiles[gap]
    options = set()
    while len(options) < (5 if hard else 3):
        lane = rng.randrange(lanes)
        shape,color,slot = correct[lane]
        change = rng.randrange(3 if lane==2 else 2)
        variant = (rng.choice([s for s in shapes[lane] if s!=shape]),color,slot) if change==0 else (
                   (shape,rng.choice([c for c in colors[lane] if c!=color]),slot) if change==1 else
                   (shape,color,(slot+rng.randrange(1,4))%4))
        options.add(correct[:lane]+(variant,)+correct[lane+1:])
    options = sorted(options)+[correct]
    rng.shuffle(options)
    tiles[gap] = None
    return task("mustervervollstaendigung",seed,level,
                "Jedes Teil besteht aus mehreren Symbolen. Verfolge Form, Farbe und Position der Symbole "
                "getrennt durch die Zeilen und Spalten. Wähle unten das Teil für die Lücke.",
                solution={"Teil":options.index(correct)},domains={"Teil":set(range(len(options)))},
                size=size, tiles=tiles, options=options, gap=gap)


def negative(vector):
    return tuple(-v for v in vector)


def cross(a,b):
    return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]


def fold_net(cells):
    """Propagate orthogonal face frames; valid nets produce six distinct normals."""
    origin = min(cells)
    frames = {origin:((1,0,0),(0,-1,0),(0,0,1))}
    pending = deque([origin])
    while pending:
        r,c = pending.popleft()
        u,v,n = frames[r,c]
        for pos, frame in (((r,c+1),(negative(n),v,u)), ((r,c-1),(n,v,negative(u))),
                           ((r+1,c),(u,negative(n),v)), ((r-1,c),(u,n,negative(v)))):
            if pos not in cells:
                continue
            if pos in frames:
                if frames[pos]!=frame:
                    return {}
            else:
                frames[pos] = frame
                pending.append(pos)
    normals = {pos:frame[2] for pos,frame in frames.items()}
    return normals if len(set(normals.values()))==6 else {}


def cube_net(seed, level):
    rng = Random(seed)
    for _ in range(300):
        cells = {(0,0)}
        while len(cells)<6:
            y,x = rng.choice(sorted(cells))
            dy,dx = rng.choice(((-1,0),(0,1),(1,0),(0,-1)))
            cells.add((y+dy,x+dx))
        y0,x0 = min(y for y,x in cells),min(x for y,x in cells)
        cells = {(y-y0,x-x0) for y,x in cells}
        normals = fold_net(cells)
        if normals:
            break
    else:
        raise LogicalProofMissing("Kein gültiges Würfelnetz gefunden.")
    marks = dict(zip(sorted(cells),rng.sample(CUBE_SYMBOLS,6)))
    normal = {marks[pos]:direction for pos,direction in normals.items()}
    triples = list(permutations(CUBE_SYMBOLS,3))
    valid = [triple for triple in triples if cross(normal[triple[1]],normal[triple[2]])==normal[triple[0]]]
    correct = rng.choice(valid)
    wrong = [triple for triple in triples if triple not in valid]
    reflected = [(top,right,left) for top,left,right in valid]
    sample = rng.sample(wrong if level=="mittel" else reflected,3 if level=="mittel" else 5)
    options = [correct]+sample
    rng.shuffle(options)
    return task("wuerfelnetz",seed,level,"Falte das Netz gedanklich. Wähle den Würfel, dessen drei markierte "
                "Flächen in derselben Anordnung an einer Ecke zusammentreffen. Der Würfel darf gedreht werden.",
                solution={"Würfel":options.index(correct)},domains={"Würfel":set(range(len(options)))},
                net=[(y,x,marks[y,x]) for y,x in sorted(cells)],options=options)


GENERATORS = {
    "einsteinraetsel":einstein, "unbekannte-maschine":machine, "luegnerdorf":liar_village,
    "zeitliniendetektiv":timeline, "balkenwaage":balanced_rows, "mustervervollstaendigung":complete_pattern,
    "zahlenaussage":number_statement, "fehlende-zahl":missing_number, "wuerfelnetz":cube_net,
    "gemeinsamer-teiler":common_divisor,
}
