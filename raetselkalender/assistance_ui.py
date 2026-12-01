"""Hints and reversible visual checks for the current player inputs."""
from ast import Add, BinOp, Constant, Div, Mult, Pow, Sub, parse, unparse, walk
from itertools import combinations_with_replacement, product
from tkinter import ttk

from .assistance import (SPECIAL_HINTS, assistance_available, field_name, jump_distances,
                         model_hint, numbers, sum_product_step, wrong_answers)
from .calendar_generators import lock_score
from .card_code_matches import code_feedback
from .hashi_ui import bridge_segments
from .moving_games import PEG_CELLS, PEG_HOPS, water_search
from .new_puzzles import distance_paths
from .pouring import ACTIONS, LETTERS, shortest_graph
from .solver import SearchLimit
from .spatial_ui import BOARD_MODES
from .word_games import display_word, normalize_word
from .workshop_games import shift_board

RED, PALE_RED, BLUE = "#a62531", "#ffe6e7", "#17619b"
MARK = "assist-error"
TIP = "assist-tip"
CELL_TAGS = ("box-cell", "camping-cell", "cheese-cell", "nest-cell", "mine-cell", "symbol-cell", "cell")
MODEL_ACTIVITIES = {"circuit", "pipes"}


class AssistanceUI:
    def setup_assistance(self):
        self.assist_review = False
        self.assist_fields = {}
        self.assist_marks = False
        self.assist_review_visible = True
        self.assist_panel = ttk.Frame(self.main)
        buttons = ttk.Frame(self.assist_panel)
        buttons.pack(anchor="w")
        self.hint_button = ttk.Button(buttons, text="Tipp", command=self.show_hint)
        self.hint_button.pack(side="left", padx=(0, 6))
        self.review_button = ttk.Button(buttons, text="Falsche anzeigen", command=self.toggle_assist_review)
        self.review_button.pack(side="left")
        self.hint_message = ttk.Label(self.assist_panel, text="", foreground=BLUE, justify="left", wraplength=700)
        self.review_message = ttk.Label(self.assist_panel, text="", justify="left", wraplength=700)

    def update_assist_buttons(self):
        hint, review = assistance_available(self.puzzle)
        enabled = not self.busy and not self.showing_solution and self.nonogram_lives != 0
        if hint or review:
            self.assist_panel.pack(fill="x", pady=(0, 10), before=self.board_holder)
        else:
            self.assist_panel.pack_forget()
        if hint:
            options = {"before": self.review_button} if self.assist_review_visible else {}
            self.hint_button.pack(side="left", padx=(0, 6), **options)
        else:
            self.hint_button.pack_forget()
        if review:
            self.review_button.pack(side="left")
        else:
            self.review_button.pack_forget()
        self.assist_review_visible = review
        self.hint_button.configure(state="normal" if enabled else "disabled")
        self.review_button.configure(state="normal" if enabled else "disabled",
                                     text="Falsche ausblenden" if self.assist_review else "Falsche anzeigen")

    def clear_hint(self):
        if self.hint_message.cget("text"):
            self.hint_message.configure(text="")
            self.hint_message.pack_forget()
            self.canvas.delete(TIP)

    def clear_assist_marks(self):
        if self.assist_marks:
            self.canvas.delete(MARK)
            self.assist_marks = False
        for entry, (key, options) in self.assist_fields.items():
            if entry.winfo_exists():
                entry.configure(**options)
                self.set_assist_invalid(entry, False)
                self.refresh_diagonal_entry(key)
        self.assist_fields.clear()

    def close_assistance(self):
        self.clear_hint()
        self.clear_assist_marks()
        self.assist_review = False
        self.review_message.pack_forget()
        self.update_assist_buttons()

    def set_assist_invalid(self, entry, invalid):
        pass  # The browser adapter exposes the visual error to assistive technologies.

    def mark_assist_entry(self, key, entry):
        if entry in self.assist_fields:
            return
        options = {option: entry.cget(option) for option in ("bg", "fg", "readonlybackground", "highlightbackground")}
        self.assist_fields[entry] = (key, options)
        entry.configure(bg=PALE_RED, fg=RED, readonlybackground=PALE_RED, highlightbackground=RED)
        self.set_assist_invalid(entry, True)
        self.refresh_diagonal_entry(key)

    def assist_answers(self):
        p = self.puzzle
        kind, mode = p.view["kind"], p.view.get("mode")
        if mode == "einsteinraetsel":
            return {}  # The grid checks the player's pair marks directly.
        if kind == "activity":
            if mode in BOARD_MODES:
                return self.activity_state["placed"].copy()
            if mode not in MODEL_ACTIVITIES:
                return {}
            values = self.workshop_entries()
            if mode == "pipes":
                values = {key: value for key, value in values.items() if value != p.view["initial"][key]}
            return values
        if kind == "lock":
            code = self.vars["Code"].get().strip()
            return dict(zip(p.view["code_keys"], map(int, code))) if code.isdecimal() else {}
        if kind in ("rectangles", "jump", "chess", "pouring"):
            return {}
        answers = {}
        for key, var in self.vars.items():
            text = var.get().strip()
            if text:
                try:
                    answers[key] = int(text)
                except ValueError:
                    answers[key] = text
        return answers

    def outline_assist(self, box, *, hint=False, line=False):
        if not box or len(box) != 4:
            return
        color, tag = (BLUE, TIP) if hint else (RED, MARK)
        if line:
            self.canvas.create_line(*box, fill=color, width=4, capstyle="round",
                                    dash=(6, 3) if hint else (), tags=(tag,))
        else:
            a, b, c, d = box
            self.canvas.create_rectangle(a+2, b+2, c-2, d-2, outline=color, width=3, tags=(tag,))
        if not hint:
            self.assist_marks = True

    def assist_position(self, key, value=None, *, hint=False):
        kind = self.puzzle.view["kind"]
        entry = self.entries.get(key)
        if entry is not None and not hint:
            self.mark_assist_entry(key, entry)
            return
        if kind == "logic-lab":
            self.position_logic_lab(key, value, hint=hint)
            return
        if kind == "routes":
            self.outline_assist(self.route_segments.get(key), hint=hint, line=True)
            return
        if kind == "hashi":
            _, a, b = next(edge for edge in self.puzzle.view["edges"] if edge[0] == key)
            for segment in bridge_segments(self.hashi_xy(a), self.hashi_xy(b), value if value in (1, 2, 3) else 1):
                self.outline_assist(segment, hint=hint, line=True)
            return
        if kind in ("cats", "matrix"):
            row = self.matrix_keys.index(key)
            left, top, step = self.matrix_geometry
            box = (left, top+row*step, left+self.puzzle.view["size"]*step, top+(row+1)*step)
            if isinstance(value, int) and value in self.puzzle.model.domains[key]:
                box = (left+(value-1)*step, box[1], left+value*step, box[3])
            self.outline_assist(box, hint=hint)
            return
        if kind == "activity" and self.puzzle.view.get("mode") in BOARD_MODES:
            edge = self.canvas.find_withtag(f"spatial-edge:{key}")
            if edge:
                self.outline_assist(self.canvas.coords(edge[0]), hint=hint, line=True)
            else:
                self.mark_hint_target("spatial-cell", key, hint=hint)
            return
        tags = [f"assist-field:{key}", *(f"{prefix}:{key}" for prefix in CELL_TAGS),
                f"pipe-cell:{key}", f"circuit-input:{key}"]
        box = next((self.canvas.bbox(tag) for tag in tags if self.canvas.find_withtag(tag)), None)
        if box and entry is not None:
            a, b, c, d = box
            box = a-6, b-6, c+6, d+6  # Keep the outline outside the native input.
        self.outline_assist(box, hint=hint)

    def finish_validation_before_assistance(self):
        if self.input_open and self.puzzle.check(self.assist_answers())[0] == "correct":
            self.commit_answer()
        else:
            self.cancel_validation()
        return self.success_visible

    def toggle_assist_review(self):
        if self.busy or self.showing_solution or not assistance_available(self.puzzle)[1]:
            return
        if self.finish_validation_before_assistance():
            return
        self.assist_review = not self.assist_review
        self.update_assist_buttons()
        self.clear_assist_marks()
        if self.assist_review:
            self.dismiss_error()
            self.paint_assist_review()
            self.review_message.pack(anchor="w", pady=(4, 0))
        else:
            self.review_message.pack_forget()

    def paint_assist_review(self):
        p = self.puzzle
        kind, mode = p.view["kind"], p.view.get("mode")
        wrong = wrong_answers(p, self.assist_answers())
        count, extra = len(wrong), ""
        if kind == "lock" and count:
            self.assist_position("Code")
            positions = [str(i+1) for i, key in enumerate(p.view["code_keys"]) if key in wrong]
            extra = " Falsche Stellen im Code: " + ", ".join(positions) + "."
        else:
            for key, value in wrong.items():
                self.assist_position(key, value)
        if kind == "rectangles":
            for edge in self.borders - self.solution_borders():
                self.outline_assist(self.canvas.coords(self.border_items[edge]), line=True)
                count += 1
        elif mode in ("h2o", "schachaufstellung"):
            for key, value in self.activity_state["placed"].items():
                if p.solution.get(key) != value:
                    cell = key if mode == "h2o" else value
                    self.mark_hint_target("placement-cell", cell, hint=False)
                    count += 1
        elif mode == "einsteinraetsel":
            wrong_pairs = self.wrong_einstein_marks()
            for pair in wrong_pairs:
                self.outline_assist(self.canvas.bbox(self.einstein_cell_tag(pair)))
            count = len(wrong_pairs)
        if count:
            text = ("1 Fehler gefunden." if count == 1 else f"{count} Fehler gefunden.") + extra
        else:
            text = "Keine falschen Eingaben gefunden."
        self.review_message.configure(text=text, foreground=RED if count else "#63736a")

    def refresh_assist_review(self):
        if (self.assist_review and not self.busy and not self.showing_solution
                and assistance_available(self.puzzle)[1]):
            self.clear_assist_marks()
            self.paint_assist_review()

    def mark_hint_target(self, prefix, key, *, hint=True):
        self.outline_assist(self.canvas.bbox(f"{prefix}:{key}"), hint=hint)

    def show_hint(self):
        if (self.busy or self.showing_solution or self.nonogram_lives == 0
                or not assistance_available(self.puzzle)[0]):
            return
        if self.finish_validation_before_assistance():
            return
        self.clear_hint()
        p = self.puzzle
        answers = self.assist_answers()
        wrong = wrong_answers(p, answers) if p.analysis.get("unique") and (
            p.view["kind"] != "logic-lab" or assistance_available(p)[1]) else {}
        if wrong:
            key = next(iter(wrong))
            if p.type_id == "kombinationsschloss":
                self.assist_position("Code", hint=True)
                text = f"{key} im bisherigen Code passt nicht zu den Testcodes. Prüfe die Treffer an dieser Position."
            else:
                self.assist_position(key, wrong[key], hint=True)
                text = "Die markierte Eingabe widerspricht den Vorgaben. Prüfe oder entferne sie zuerst."
        elif p.type_id in SPECIAL_HINTS:
            text = getattr(self, SPECIAL_HINTS[p.type_id])()
        elif set(p.editable) - answers.keys():
            step = model_hint(p, answers)
            text = self.display_hint_step(step)
        else:
            text = "Alle Felder sind ausgefüllt und stimmen."
        if not text:
            text = "Für den aktuellen Stand habe ich gerade keinen begründeten nächsten Schritt."
        self.hint_message.configure(text="Tipp · " + text)
        self.hint_message.pack(anchor="w", pady=(4, 0))

    def display_hint_step(self, step):
        if step:
            key, text = step
            self.assist_position(key, hint=True)
            return text

    def jump_hint(self):
        p = self.puzzle
        current = self.jump_path[-1]
        distances = jump_distances(p)
        if current == p.view["goal"] and p.check_path(self.jump_path) == "correct":
            return "Das Ziel ist erreicht."
        if current not in distances or (p.view["require_shortest"] and
                len(self.jump_path)-1 + distances[current] > p.view["par"]):
            return "Von hier reicht die Zugzahl nicht mehr. Nimm den letzten Sprung zurück und prüfe eine andere Abzweigung."
        next_step = next(target for target in p.targets(current)
                         if distances.get(target) == distances[current]-1)
        self.mark_hint_target("jump-cell", next_step)
        return f"Springe zum markierten Feld. Von dort sind es noch {distances[next_step]} Sprünge bis zum Ziel."

    def best_move_hint(self):
        p = self.puzzle
        square = p.best_move[:2]
        self.mark_hint_target("chess-cell", square)
        if p.view["task"] == "mate":
            return f"Untersuche die Schachs und Mattdrohungen der Figur auf {square}. Welche Fluchtfelder bleiben dem gegnerischen König?"
        return f"Untersuche die Figur auf {square}. Rechne nach einem möglichen Zug zuerst die stärkste gegnerische Antwort."

    def pour_hint(self):
        p = self.puzzle
        moves, states, blocked = self.preview_pours()
        if blocked:
            offset = (blocked - 1) * 50
            self.outline_assist((69, 375+offset, 428, 425+offset), hint=True)
            return f"Prüfe Zeile {blocked}. Das Quellgefäß braucht Flüssigkeit und im Zielgefäß muss Platz frei sein."
        state = states[-1]
        target = tuple(p.view["target"])
        distances, parents, _ = shortest_graph(p.view["capacities"], state)
        if len(moves) + distances.get(target, float("inf")) > p.analysis["minimum_moves"]:
            return "Mit diesen Füllständen ist der kürzeste Weg nicht mehr möglich. Nimm den letzten Umfüllvorgang zurück."
        if state == target:
            return "Das Ziel ist erreicht. Wähle Fertig, um die Zugfolge zu prüfen."
        next_state = target
        while next_state != state:
            next_state, action = parents[next_state][0]
        source, destination = ACTIONS[action]
        return f"Fülle als Nächstes von {LETTERS[source]} nach {LETTERS[destination]} um. Danach bleiben noch {distances[target]-1} Schritte."

    def sum_product_hint(self):
        return self.display_hint_step(sum_product_step(self.puzzle, self.assist_answers()))

    def distance_hint(self):
        points = self.puzzle.view["points"]
        known = self.assist_answers()
        path, = distance_paths(points)
        for number, index in enumerate(path, 1):
            x, y = points[index]
            key = f"{y},{x}"
            if key not in known:
                self.assist_position(key, hint=True)
                if number == 1:
                    return "Beginne die Kette am markierten Kreis. Vergleiche von dort zuerst die kürzeren Abstände zu noch freien Kreisen."
                if number == 2:
                    return "Prüfe den Abstand von Kreis 1 zum markierten Kreis für die 2. Alle folgenden Abstände müssen länger sein."
                return (f"Vergleiche den Abstand vom Kreis {number-1} zum markierten Kreis mit der Strecke "
                        f"zwischen {number-2} und {number-1}. Die neue Strecke ist länger, auch wenn du sie diagonal misst.")
        return "Alle Kreise sind richtig nummeriert."

    def fillomino_hint(self):
        p = self.puzzle
        values = p.givens | self.assist_answers()
        unvisited = set(values)
        while unvisited:
            first = min(unvisited)
            value = values[first]
            region, todo, border = {first}, [first], set()
            while todo:
                r, c = map(int, todo.pop().split(","))
                for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    neighbor = f"{r+dr},{c+dc}"
                    if neighbor not in p.model.domains or neighbor in region:
                        continue
                    if neighbor not in values:
                        border.add(neighbor)
                    elif values[neighbor] == value:
                        region.add(neighbor)
                        todo.append(neighbor)
            unvisited -= region
            if not border:
                continue
            if len(region) == value:
                key = min(border)
                return self.display_hint_step((key, f"Die benachbarte {value}er-Gruppe bei {field_name(first)} ist vollständig. "
                                                     f"Streiche {value} als Kandidaten für das markierte Feld."))
            if len(region) + len(border) == value and len(border) == 1:
                key, = border
                return self.display_hint_step((key, f"Der {value}er-Gruppe bei {field_name(first)} fehlt ein Feld. "
                                                     "Sie kann nur auf das markierte Feld wachsen."))
        if set(p.editable) <= values.keys():
            return "Alle Felder sind richtig ausgefüllt."

    def lock_hint(self):
        p = self.puzzle
        view = p.view
        known = self.assist_answers()
        if len(known) == len(view["code_keys"]):
            return "Alle Stellen im Code stimmen."
        candidates = [code if view["increasing"] else code[::-1]
                      for code in combinations_with_replacement(range(10), 4)
                      if sum(code) == view["total"] and
                      (view["distinct"] is None or len(set(code)) == view["distinct"])]
        self.assist_position("Code", hint=True)
        guess, score = view["lock_clues"][0]
        candidates = [code for code in candidates if lock_score(code, guess) == tuple(score) and
                      all(code[i] == known[key] for i, key in enumerate(view["code_keys"]) if key in known)]
        for i, key in enumerate(view["code_keys"]):
            if key not in known:
                digits = {code[i] for code in candidates}
                second = "".join(map(str, view["lock_clues"][1][0]))
                first = "".join(map(str, guess))
                return (f"Teste {first} zusammen mit Ziffernsumme und Reihenfolge. "
                        f"Für {key.lower()} bleiben {numbers(digits)}. Grenze sie mit {second} weiter ein.")

    def rectangle_hint(self):
        p = self.puzzle
        invalid = self.borders - self.solution_borders()
        if invalid:
            self.outline_assist(self.canvas.coords(self.border_items[min(invalid)]), hint=True, line=True)
            return "Entferne die markierte Grenze. Sie schneidet ein Rechteck, das eine zusammenhängende Parzelle bilden muss."
        open_clues = []
        for key, r, c, value in p.view["clues"]:
            candidates = []
            for y, x, h, w in p.view["candidates"][key]:
                if any((axis == "v" and y <= row < y+h and x < col < x+w) or
                       (axis == "h" and y < row < y+h and x <= col < x+w)
                       for axis, row, col in self.borders):
                    continue
                candidates.append((y, x, h, w))
            if candidates and not any(self.rectangle_frame(candidate)[0] <= self.borders for candidate in candidates):
                open_clues.append((len(candidates), r, c, value, candidates))
        if open_clues:
            count, r, c, value, candidates = min(open_clues)
            self.mark_hint_target("rectangle-clue", f"{r},{c}")
            if count == 1:
                y, x, h, w = candidates[0]
                top, left = 28 + y*52, 28 + x*52
                self.outline_assist((left, top, left+w*52, top+h*52), hint=True)
                return f"Für die markierte {value} passt nur das umrandete Rechteck mit {h} Zeilen und {w} Spalten."
            sizes = ", ".join(f"{h} × {w}" for h, w in sorted({(h, w) for _, _, h, w in candidates}))
            return f"Für die markierte {value} bleiben {count} Lagen ({sizes}, Höhe × Breite). Prüfe, welche Nachbarfelder allein damit abgedeckt werden können."
        return "Alle Parzellen sind bereits umrandet."

    def group_hint(self):
        state = self.activity_state
        selected = set(state["selected"])
        groups = [(name, words) for index, (name, words) in enumerate(self.puzzle.groups)
                  if index not in state["found"]]
        if not groups:
            return "Alle Gruppen sind gefunden."
        theme, words = max(groups, key=lambda group: len(selected.intersection(group[1])))
        match = len(selected.intersection(words))
        suffix = f" In deiner Auswahl passen {match} dazu." if selected else ""
        return f"Suche unter den übrigen Wörtern vier zum Thema „{theme}“." + suffix

    def set_hint(self):
        p, state = self.puzzle, self.activity_state
        remaining = p.view["required_sets"] - len(state["found"])
        if not remaining:
            return "Alle benötigten Sets sind gefunden."
        used = {index for group in state["found"] for index in group}
        available = [group for group in p.sets if not used.intersection(group)]
        if remaining > 1:
            available = [group for group in available if any(set(group).isdisjoint(other) for other in available)]
        if not available:
            return "Mit den bereits abgelegten Karten gibt es kein weiteres Set. Nimm das letzte Set zurück."
        draft = set(state["draft"])
        group = max(available, key=lambda candidate: len(draft.intersection(candidate)))
        if not draft.issubset(group):
            return "Die aktuelle Auswahl lässt sich so nicht zu einem Set ergänzen. Entferne eine der ausgewählten Karten."
        index = next((i for i in group if i not in draft), None)
        if index is None:
            return "Die drei ausgewählten Karten bilden ein Set. Bestätige die Auswahl."
        self.mark_hint_target("set-card", index)
        return "Die markierte Karte passt zu deiner Auswahl." if draft else "Beginne mit der markierten Karte. Vergleiche ihre vier Merkmale mit den übrigen Karten."

    def ring_hint(self):
        p = self.puzzle
        count = p.view["length"]
        path = self.activity_state["path"]
        indices = [(p.ring_start + p.ring_direction * i) % count for i in range(count)]
        if path and list(path) != indices[:len(path)]:
            return "Die bisherige Leserichtung oder der Startpunkt führt vom Themenwort weg. Setze die Auswahl zurück."
        if len(path) >= count:
            return "Alle Buchstaben sind in der passenden Reihenfolge gewählt."
        self.mark_hint_target("ring-letter", indices[len(path)])
        return ("Lies vom markierten Buchstaben aus in beide Richtungen. Welche ergibt einen Anfang zum Thema?"
                if not path else "Der markierte Nachbar ist der nächste Buchstabe. Lies ab hier in derselben Richtung weiter.")

    def spelling_hint(self):
        p, state = self.puzzle, self.activity_state
        if p.is_solved(state["words"]):
            return "Du hast die benötigte Zahl an Wörtern gefunden."
        unused = set(p.answer_words) - set(state["words"])
        if not unused:
            return "Alle Wörter der Liste sind gefunden."
        draft = normalize_word(state["draft"])
        matches = [word for word in unused if word.startswith(draft)]
        if not matches:
            return "Die aktuelle Buchstabenfolge ist kein Anfang eines noch offenen Worts. Entferne den letzten Buchstaben und probiere eine andere Fortsetzung."
        word = min(matches, key=lambda candidate: (len(candidate), candidate))
        if word == draft:
            return "Die aktuelle Folge ergibt ein gültiges Wort. Bestätige die Eingabe."
        count = len(draft)+1 if draft else 2
        prefix = display_word(word[:count])
        return f"Ein noch offenes Wort mit {len(word)} Buchstaben beginnt mit „{prefix}“."

    def mastermind_hint(self):
        p, state = self.puzzle, self.activity_state
        if len(state["guesses"]) == p.view["attempt_limit"]:
            return "Alle Versuche sind verbraucht. Nimm einen Versuch zurück, um weiterzuspielen."
        if not state["guesses"]:
            return "Teste zuerst Rot, Blau, Grün und Gelb. Die Rückmeldung verrät, wie viele dieser vier Farben im Code vorkommen."
        feedback = [(guess, p.feedback(guess)) for guess in state["guesses"]]
        if feedback[-1][1] == (4, 0):
            return "Dein letzter Versuch hat den Code geknackt."
        candidates = [code for code in product(range(6), repeat=4)
                      if (p.view["duplicates"] or len(set(code)) == 4)
                      and all(code_feedback(code, guess) == marks for guess, marks in feedback)]
        names = p.view["color_names"]
        draft = state["draft"]
        for position, color in enumerate(draft):
            if color >= 0 and all(code[position] != color for code in candidates):
                return f"{names[color]} scheidet für Stelle {position+1} aus. Vergleiche die Rückmeldungen zu deinen bisherigen Versuchen."
        for position, color in enumerate(draft):
            choices = {code[position] for code in candidates}
            if len(choices) == 1 and color not in choices:
                return f"Aus den bisherigen Rückmeldungen bleibt für Stelle {position+1} nur {names[next(iter(choices))]}."
        guess = max(candidates, key=lambda code: sum(a == b for a, b in zip(code, draft)))
        return "Ein Versuch passt zu allen bisherigen Rückmeldungen. Teste " + " – ".join(names[c] for c in guess) + "."

    def pentomino_hint(self):
        p = self.puzzle
        placed = self.activity_state["placements"]
        if len(placed) == len(p.view["shapes"]):
            return "Alle Teile liegen auf dem Brett."
        if any(p.solution[name] != index for name, index in placed.items()):
            return "Für diese Belegung habe ich keinen geprüften Folgezug. Vergleiche zuerst die freie Fläche: Welches noch fehlende Teil passt in eine ihrer schmalsten Ecken?"
        name = self.activity_selected
        if name is None or name in placed:
            name = next(piece for piece in p.solution if piece not in placed)
        left, top, step = self.workshop_geometry
        for point in p.options[name][p.solution[name]]:
            row, col = divmod(point, p.view["cols"])
            x, y = left+col*step, top+row*step
            self.outline_assist((x, y, x+step, y+step), hint=True)
        return f"Drehe oder spiegle Teil {name}, bis es in die markierte Fläche passt. Von dort aus lässt sich die Belegung vervollständigen."

    def expression_hint(self):
        p = self.puzzle
        draft = self.activity_state["expression"].strip()
        if draft:
            status, feedback = p.check_expression(draft)
            if status == "correct":
                return "Dein Ausdruck stimmt. Bestätige ihn mit dem Prüfen-Knopf."
            if status == "invalid" and not any(symbol in draft for symbol in "+-−×*/÷^:"):
                return feedback
        expression = p.result.translate(str.maketrans("−×÷", "-*/")).replace("^", "**")
        root = parse(expression, mode="eval").body
        operation = {Add: "Addition", Sub: "Subtraktion", Mult: "Multiplikation", Div: "Division", Pow: "Potenz"}
        sub = next((node for node in walk(root)
                    if node is not root and isinstance(node, BinOp)
                    and isinstance(node.left, Constant) and isinstance(node.right, Constant)), None)
        if sub is None:
            kind = operation.get(type(root.op), "Vorzeichenwechsel")
            return f"Eine gültige Rechnung verwendet als letzten Rechenschritt {kind}. Überlege, welche zwei Teilergebnisse dafür zur Zielzahl führen."
        operands = [unparse(sub.left), unparse(sub.right)]
        symbol = {Add: "+", Sub: "−", Mult: "×", Div: "÷", Pow: "^"}[type(sub.op)]
        return f"Beginne mit {operands[0]} {symbol} {operands[1]}. Verwende das Zwischenergebnis zusammen mit den übrigen Zahlen."

    def replay_hint(self):
        p, state = self.puzzle, self.activity_state
        mode = p.view["mode"]
        moves = tuple(p.solution.values())
        if mode == "water-sort":
            return self.water_sort_hint()
        board = state["board"]
        if mode == "solitaire":
            _, states = p.check_moves(moves)
        elif mode == "row-shift":
            board = tuple(board)
            states = [tuple(p.view["initial"])]
            for move in moves:
                states.append(tuple(shift_board(states[-1], p.view["size"], move)))
        else:
            states = [self.initial_tabletop_state()["board"]]
            for move in moves:
                states.append(self.tabletop_move(states[-1], move))
        if board == states[-1]:
            return "Das Ziel ist erreicht."
        if board not in states:
            return "Für diese Stellung habe ich keinen geprüften Weg. Nimm einen Zug zurück, um eine andere Fortsetzung zu versuchen."
        move = moves[states.index(board)]
        if mode == "solitaire":
            source, _, destination = PEG_HOPS[move]
            for index in (source, destination):
                self.mark_hint_target("peg-hole", index)
            squares = [f"{chr(65+PEG_CELLS[i][1])}{PEG_CELLS[i][0]+1}" for i in (source, destination)]
            return f"Springe mit dem markierten Stein von {squares[0]} in das freie Loch {squares[1]}."
        if mode == "row-shift":
            self.mark_hint_target("shift-cell", move)
            return f"Schiebe den markierten Stein {board[move]} in die Lücke."
        if mode == "mahjong":
            for index in move:
                self.mark_hint_target("mahjong-tile", index)
            return "Entferne das markierte freie Paar. Danach bleibt ein geprüfter Weg zum leeren Brett."
        return self.freecell_hint(board, move)

    def water_sort_hint(self):
        p = self.puzzle
        board = tuple(map(tuple, self.activity_state["tubes"]))
        try:
            route, _ = water_search(board, p.view["capacity"], max_states=16000)
        except ValueError:
            return "Die aktuelle Anordnung führt nicht mehr zum Ziel. Nimm einen Umfüllvorgang zurück."
        except SearchLimit:
            return "Für diese Anordnung habe ich in der verfügbaren Suche keinen Weg gefunden. Probiere nach Rückgängig einen anderen Umfüllvorgang."
        if not route:
            return "Alle Farben sind fertig sortiert."
        source, destination = route[0]
        for index in (source, destination):
            self.mark_hint_target("sort-vessel", index)
        return f"Gieße die obere Farbschicht von Gefäß {source+1} nach Gefäß {destination+1}."

    def freecell_hint(self, board, move):
        source, destination, length = move
        for location, offset in ((source, length), (destination, 1)):
            column = board.columns[location] if location < 8 else ()
            if column:
                self.mark_hint_target("freecell-card", f"{location}:{column[-offset]}")
            else:
                self.mark_hint_target("freecell-slot", location)
        card = "die markierte Karte" if length == 1 else f"den Stapel mit {length} Karten ab der Markierung"
        target = (f"Spalte {destination+1}" if destination < 8 else
                  f"freie Zelle {destination-7}" if destination < 12 else "den markierten Zielstapel")
        return f"Verschiebe {card} auf {target}."
