"""Native controls for Gruppen and Ermittlungsakte."""
import random
import tkinter as tk
from tkinter import messagebox, ttk

from .case_clues import COLUMNS
from .ermittlungsakte import MODE as CASE, ROLES
from .gruppen import MODE as GROUPS

MODES = (GROUPS, CASE)
BOARD_WIDTH = 458
INK, MUTED, ERROR = "#233a32", "#63736a", "#94412d"
GROUP_COLORS = ("#d5e8df", "#e7edd1", "#e0e9f1", "#ecdff0")
CASE_FILTERS = ("Alle Spuren", "Ungelesen", "Markiert")
CASE_COLORS = {
    "red": ("Rot", "#f7d8d5", "#9d3e42"),
    "yellow": ("Gelb", "#f8eabd", "#84620f"),
    "blue": ("Blau", "#d9e8f7", "#2a6293"),
    "green": ("Grün", "#d5eddb", "#1b7048"),
}
CASE_TERMS = (
    "Orientierung\nSpalten A bis D laufen senkrecht, Reihen 1 bis 5 waagerecht. Links und rechts beziehen sich auf dieselbe Reihe, "
    "darüber und darunter auf dieselbe Spalte. „Direkt“ meint das nächste Feld.\n\n"
    "Nachbarschaft\nNachbarn sitzen auch diagonal. Gemeinsame Nachbarn grenzen an beide Personen an. Die beiden Personen selbst zählen dabei nicht. "
    "„Zwischen“ meint die Felder ohne die beiden Endpunkte. Eine verbundene Gruppe bildet eine lückenlose waagerechte oder senkrechte Kette. "
    "Auch eine Person kann eine Gruppe bilden. Die vier Ecken zählen zum Rand.\n\n"
    "Aussagen\nZahlen sind genau gemeint, sofern nichts anderes dasteht. Null zählt als gerade. Alle Personen sagen die Wahrheit. "
    "Aus einem Beruf allein folgt keine Rolle."
)


class DeductionUI:
    def initial_deduction_state(self):
        if self.puzzle.view["mode"] == GROUPS:
            return dict(words=list(self.puzzle.view["words"]), selected=[], found=[])
        return dict(entries={}, colors={})

    def render_deduction(self):
        if self.puzzle.view["mode"] == GROUPS:
            self.render_groups()
        else:
            self.render_case()
        self.paint_activity()

    def update_deduction_tile(self, button, text, *, selected=False, related=False, resolved=False, disabled=False):
        if selected:
            style = "DeductionSelected.TButton"
        elif related:
            style = "DeductionLinked.TButton"
        elif resolved:
            style = "DeductionResolved.TButton"
        else:
            style = "Deduction.TButton"
        button.configure(text=text, style=style, state="disabled" if disabled else "normal")

    def render_groups(self):
        self.group_feedback = ""
        self.group_buttons = {
            word: self.activity_button(word, lambda word=word: self.pick_group_word(word),
                                       73 + index % 4 * 104, 90 + index // 4 * 62, 96,
                                       height=54, style="Deduction.TButton",
                                       tags=("group-tile", f"group-word:{word}"))
            for index, word in enumerate(self.activity_state["words"])
        }
        self.group_clear = self.activity_button("Auswahl leeren", self.clear_group, 95, 337, 140, height=48,
                                               tags=("group-actions",), style="TButton")
        self.group_shuffle = self.activity_button("Mischen", self.shuffle_group_words, 224, 337, 102, height=48,
                                                 tags=("group-actions",), style="TButton")
        self.group_submit = self.activity_button("Gruppe prüfen", self.submit_group, 358, 337, 150, height=48,
                                                tags=("group-actions",))

    def group_finished(self):
        return len(self.activity_state["found"]) == 4

    def group_owners(self):
        found = range(4) if self.showing_solution else self.activity_state["found"]
        return {word: number for number, group in enumerate(found, 1) for word in self.puzzle.groups[group][1]}

    def pick_group_word(self, word):
        if self.busy or self.showing_solution or self.group_finished() or word in self.group_owners():
            return
        selected = self.activity_state["selected"]
        if word in selected:
            selected.remove(word)
        elif len(selected) < 4:
            selected.append(word)
        else:
            return
        self.group_feedback = ""
        self.update_group_selection()

    def clear_group(self):
        if self.busy or self.showing_solution:
            return
        self.activity_state["selected"].clear()
        self.group_feedback = ""
        self.update_group_selection()

    def update_group_selection(self):
        self.clear_hint()
        self.paint_activity()
        self.refresh_assist_review()
        self.status.configure(text=f'{len(self.activity_state["selected"])} von 4 Wörtern ausgewählt.', foreground=INK)

    def shuffle_group_words(self):
        if self.busy or self.showing_solution or self.group_finished():
            return
        words = self.activity_state["words"]
        owners = self.group_owners()
        positions = [index for index, word in enumerate(words) if word not in owners]
        remaining = [words[index] for index in positions]
        random.shuffle(remaining)
        for index, word in zip(positions, remaining):
            words[index] = word
        self.activity_state["selected"].clear()
        self.on_change()

    def submit_group(self):
        if self.busy or self.showing_solution or self.group_finished():
            return
        chosen = self.activity_state["selected"]
        if len(chosen) != 4:
            return
        match = self.puzzle.check_group(chosen)
        if match is None:
            nearly = any(len(set(chosen).intersection(words)) == 3 for _, words in self.puzzle.groups)
            self.group_feedback = "Ein Wort passt noch nicht." if nearly else "Diese vier Wörter bilden keine Gruppe."
            self.paint_activity()
            self.status.configure(text=self.group_feedback, foreground=ERROR)
            return
        self.activity_state["found"].append(match)
        chosen.clear()
        self.on_change()

    def paint_groups(self):
        state = self.activity_state
        owners = self.group_owners()
        disabled = self.busy or self.showing_solution or self.group_finished()
        found = list(range(4)) if self.showing_solution else state["found"]
        index = 0
        for word in state["words"]:
            tag = f"group-word:{word}"
            if word in owners:
                self.canvas.itemconfigure(tag, state="hidden")
                continue
            self.canvas.coords(tag, 73+index%4*104, 90+(len(found)+index//4)*62)
            self.canvas.itemconfigure(tag, state="normal")
            self.update_deduction_tile(self.group_buttons[word], word, selected=word in state["selected"], disabled=disabled)
            index += 1
        complete = self.showing_solution or self.group_finished()
        self.canvas.itemconfigure("group-actions", state="hidden" if complete else "normal")
        self.group_clear.configure(state="normal" if state["selected"] and not disabled else "disabled")
        self.group_submit.configure(state="normal" if len(state["selected"]) == 4 and not disabled else "disabled")
        self.group_shuffle.configure(state="disabled" if disabled else "normal")
        heading = "Alle Gruppen" if self.showing_solution else f"{len(found)} von 4 Gruppen gefunden"
        self.word_text(25, 22, heading, size=14, bold=True)
        for index, group in enumerate(found):
            theme, members = self.puzzle.groups[group]
            y = 63 + index*62
            self.canvas.create_rectangle(25, y, 433, y+54, fill=GROUP_COLORS[group],
                                         outline="#9caf9f", tags=("activity-board",))
            self.word_text(36, y+5, theme, size=12, bold=True, width=386)
            self.word_text(36, y+27, " · ".join(members), size=10, width=386, tags=("group-words",))
        if self.group_feedback and not self.showing_solution:
            self.word_text(25, 368, self.group_feedback, size=11, color=ERROR, width=408)
        self.canvas.configure(scrollregion=(0, 0, BOARD_WIDTH, 312 if complete else 397))

    def render_case(self):
        self.case_clue_index = 0
        self.case_paint = None
        self.case_read = set()
        self.case_bookmarks = set()
        self.case_expanded = False
        self.case_solution_index = 0
        self.case_feedback = ""
        self.case_tip = None
        self.case_tip_person = None
        self.case_heading = tk.Label(self.canvas, text="", anchor="w", font=("Helvetica", 12, "bold"),
                                     background="#fffef9", foreground=INK)
        self.case_clue = tk.Label(self.canvas, text="", anchor="w", justify="left", wraplength=398,
                                  font=("Helvetica", 12), background="#eef3ec", foreground=INK, padx=9)
        self.case_prompt = tk.Label(self.canvas, text="", anchor="w", justify="left", wraplength=402,
                                    font=("Helvetica", 11), background="#fffef9", foreground=INK)
        self.extra_widgets.extend((self.case_heading, self.case_clue, self.case_prompt))
        self.canvas.create_window(25, 17, window=self.case_heading, width=408, height=24, anchor="nw")
        self.canvas.create_window(25, 47, window=self.case_clue, width=408, height=94, anchor="nw")
        self.canvas.create_window(25, 245, window=self.case_prompt, width=408, height=33,
                                  anchor="nw", tags=("case-actions",))
        self.case_previous = self.activity_button("Vorige Spur", lambda: self.turn_case_clue(-1), 90, 168, 130,
                                                  height=44, style="TButton")
        self.case_next = self.activity_button("Nächste Spur", lambda: self.turn_case_clue(1), 226, 168, 130,
                                              height=44, style="TButton")
        self.activity_button("Begriffe", self.show_case_terms, 354, 168, 114, height=44, style="TButton")
        self.case_filter = ttk.Combobox(self.canvas, values=CASE_FILTERS, state="readonly")
        self.case_filter.current(0)
        self.case_filter.bind("<<ComboboxSelected>>", self.filter_case_clues)
        self.extra_widgets.append(self.case_filter)
        self.canvas.create_window(95, 217, window=self.case_filter, width=140, height=39, tags=("case-actions",))
        self.case_bookmark = self.activity_button("Spur markieren", self.bookmark_case_clue, 235, 217, 132,
                                                 height=39, tags=("case-actions",), style="TButton")
        self.case_fold = self.activity_button("Einklappen", self.fold_case_clue, 367, 217, 132,
                                             height=39, tags=("case-actions",), style="TButton")
        self.case_roles = [
            self.activity_button(role, lambda value=value: self.mark_case_person(value),
                                 128 + value * 202, 305, 194, tags=("case-actions",),
                                 height=48, style="TButton")
            for value, role in enumerate(ROLES)
        ]
        self.case_palette = {
            None: self.activity_button("Person wählen", lambda: self.choose_case_color(None),
                                       82, 357, 114, height=39, tags=("case-actions",), style="TButton"),
        }
        for i, (color, (label, _, _)) in enumerate(CASE_COLORS.items()):
            self.case_palette[color] = self.activity_button(
                label, lambda color=color: self.choose_case_color(color), 175+69*i, 357, 63,
                height=39, tags=("case-actions",), style="TButton",
            )
        self.case_people = {}
        self.case_coordinates = []
        view = self.puzzle.view
        stride = 390 / len(COLUMNS)
        left, first_y, row_height = 38, 438, 63
        for column, letter in enumerate(COLUMNS):
            label = tk.Label(self.canvas, text=letter, justify="center", font=("Helvetica", 11, "bold"),
                             background="#eef3ec", foreground=INK)
            self.extra_widgets.append(label)
            self.case_coordinates.append(label)
            self.canvas.create_window(left + (column + .5) * stride, 394, window=label, width=stride - 5, height=22)
        for row, people in enumerate(view["people"]):
            y = first_y + row * row_height
            label = tk.Label(self.canvas, text=str(row+1), anchor="center", font=("Helvetica", 11, "bold"),
                             background="#eef3ec", foreground=INK)
            self.extra_widgets.append(label)
            self.case_coordinates.append(label)
            self.canvas.create_window(23, y, window=label, width=23, height=28)
            for column, name in enumerate(people):
                self.case_people[name] = self.activity_button(
                    name, lambda person=name: self.select_case_person(person),
                    left + (column + .5) * stride, y, stride - 5, height=58,
                    style="Deduction.TButton", tags=("case-person",),
                )

    def show_case_terms(self):
        messagebox.showinfo("Ermittlungsakte · Begriffe", CASE_TERMS, parent=self.root)

    def next_case_tip(self):
        if self.case_tip is None:
            self.case_tip = self.puzzle.next_hint(self.activity_state["entries"])
            if self.case_tip is None:
                return ("Alle Personen sind zugeordnet." if len(self.activity_state["entries"]) == len(self.case_people)
                        else "Für diese Stellung konnte gerade kein Tipp geprüft werden.")
            _, indices = self.case_tip
            self.open_case_clue(indices[0])
            self.paint_activity()
            if indices == (0,):
                return "Prüfe zuerst die Startspur."
            numbers = ", ".join(str(i+1) for i in indices)
            label = "die Spur" if len(indices) == 1 else "die Spuren"
            return f"Prüfe zuerst {label} {numbers}."
        person, _ = self.case_tip
        self.case_tip_person = person
        self.paint_activity()
        return f"Die markierte Person {person} lässt sich mit diesen Spuren eindeutig zuordnen."

    def case_clues(self):
        confirmed = ((step["person"] for step in self.puzzle.logical_steps)
                     if self.showing_solution else self.activity_state["entries"])
        return self.puzzle.revealed_clues(confirmed)

    def visible_case_clues(self, clues):
        indices = range(len(clues))
        if self.showing_solution:
            return list(indices)
        index = self.case_filter.current()
        if index == 1:
            return [i for i in indices if clues[i][0] not in self.case_read]
        if index == 2:
            return [i for i in indices if clues[i][0] in self.case_bookmarks]
        return list(indices)

    def filter_case_clues(self, event=None):
        self.case_expanded = False
        self.paint_activity()

    def open_case_clue(self, index):
        self.case_filter.current(0)
        self.case_clue_index = index
        self.case_expanded = True

    def bookmark_case_clue(self):
        source = self.case_clues()[self.case_clue_index][0]
        self.case_bookmarks.symmetric_difference_update({source})
        self.paint_activity()

    def fold_case_clue(self):
        source = self.case_clues()[self.case_clue_index][0]
        self.case_expanded = source in self.case_read and not self.case_expanded
        self.case_read.add(source)
        self.paint_activity()

    def turn_case_clue(self, step):
        if self.busy:
            return
        clues = self.case_clues()
        visible = self.visible_case_clues(clues)
        index_attr = "case_solution_index" if self.showing_solution else "case_clue_index"
        current = getattr(self, index_attr)
        if current not in visible:
            return
        next_position = visible.index(current) + step
        if not 0 <= next_position < len(visible):
            return
        if not self.showing_solution:
            self.case_read.add(clues[current][0])
            self.case_expanded = False
        setattr(self, index_attr, visible[next_position])
        self.paint_activity()

    def choose_case_color(self, color):
        if self.busy or self.showing_solution:
            return
        self.case_paint = None if self.case_paint == color else color
        self.paint_activity()

    def set_case_color(self, button, color, *, palette=False, pressed=False):
        if color is not None:
            button.configure(style=f"Case{color.title()}{'Active' if pressed else ''}.TButton")
        elif palette:
            button.configure(style="Accent.TButton" if pressed else "TButton")

    def select_case_person(self, name):
        if self.busy or self.showing_solution:
            return
        if self.case_paint is not None:
            colors = self.activity_state.setdefault("colors", {})
            if colors.get(name) == self.case_paint:
                del colors[name]
            else:
                colors[name] = self.case_paint
            self.record_history()
            self.paint_activity()
            return
        had_feedback = bool(self.case_feedback)
        self.case_feedback = ""
        entries = self.activity_state["entries"]
        if name in entries:
            self.open_case_clue(list(entries).index(name) + 1)
            self.activity_selected = None
        else:
            self.activity_selected = None if self.activity_selected == name else name
        self.paint_activity()
        if had_feedback:
            self.status.configure(text=f"{len(entries)} von {len(self.case_people)} Personen zugeordnet.", foreground=INK)

    def mark_case_person(self, value):
        name = self.activity_selected
        if self.busy or self.showing_solution or name is None or self.case_paint is not None:
            return
        entries = self.activity_state["entries"]
        result = self.puzzle.classify(name, value, entries)
        if result == "correct":
            entries[name] = value
            self.activity_selected = None
            clues = self.case_clues()
            if self.case_clue_index in self.visible_case_clues(clues):
                self.case_read.add(clues[self.case_clue_index][0])
            self.open_case_clue(len(entries))
            self.on_change()
            return
        if result == "invalid":
            return
        self.case_feedback = {
            "wrong": "Die Spuren belegen die andere Rolle.",
            "undetermined": "Die offenen Spuren lassen beide Rollen zu.",
            "unproven": "Die Ableitung konnte gerade nicht geprüft werden.",
        }[result]
        self.paint_activity()
        self.status.configure(text=self.case_feedback, foreground=ERROR)

    def paint_case(self):
        clues = self.case_clues()
        index_attr = "case_solution_index" if self.showing_solution else "case_clue_index"
        visible = self.visible_case_clues(clues)
        index = getattr(self, index_attr)
        if index not in visible:
            index = visible[0] if visible else 0
            setattr(self, index_attr, index)
            if not self.showing_solution:
                self.case_expanded = False
        source, clue = clues[index]
        collapsed = not self.showing_solution and source in self.case_read and not self.case_expanded
        heading = f"Spur von {source}" if source else "Startspur"
        cue = " · Tipp" if not self.showing_solution and self.case_tip and index in self.case_tip[1] else ""
        star = " ★" if source in self.case_bookmarks else ""
        self.case_heading.configure(text=f"{heading} · {index+1}/{len(clues)}{star}{cue}" if visible else "Keine passenden Spuren")
        text = ("Gelesen · Spur ist eingeklappt." if collapsed else clue.text) if visible else ""
        if self.case_clue.cget("text") != text:
            self.case_clue.configure(text=text)
        position = visible.index(index) if visible else 0
        self.case_previous.configure(state="normal" if not self.busy and position > 0 else "disabled")
        self.case_next.configure(state="normal" if not self.busy and position+1 < len(visible) else "disabled")
        clue_state = "normal" if visible and not self.busy and not self.showing_solution else "disabled"
        self.case_bookmark.configure(text="Markierung lösen" if star else "Spur markieren", state=clue_state)
        self.case_fold.configure(text="Spur öffnen" if collapsed else "Einklappen", state=clue_state)
        entries = self.puzzle.solution if self.showing_solution else self.activity_state["entries"]
        references = set(clue.anchors) if visible and not collapsed else set()
        if not self.showing_solution and self.case_tip_person:
            references.add(self.case_tip_person)
        colors = {} if self.showing_solution else self.activity_state.get("colors", {})
        for name, button in self.case_people.items():
            known = name in entries
            role = ROLES[entries[name]] if known else "Offen"
            self.update_deduction_tile(
                button, f"{name}\n{self.puzzle.view['jobs'][name]}\n{role}", selected=self.activity_selected == name,
                related=name in references, resolved=known, disabled=self.busy or self.showing_solution,
            )
            self.set_case_color(button, colors.get(name))
        self.canvas.itemconfigure("case-actions", state="hidden" if self.showing_solution else "normal")
        editing = not self.busy and not self.showing_solution and self.activity_selected is not None and self.case_paint is None
        for color, button in self.case_palette.items():
            button.configure(state="disabled" if self.busy or self.showing_solution else "normal")
            self.set_case_color(button, color, palette=True, pressed=self.case_paint == color)
        for button in self.case_roles:
            button.configure(state="normal" if editing else "disabled")
        if not self.showing_solution:
            done, total = len(entries), len(self.case_people)
            if self.case_paint is not None:
                prompt = f"{CASE_COLORS[self.case_paint][0]} · Feld antippen, erneut zum Löschen."
            elif self.activity_selected:
                prompt = f"Gewählt: {self.activity_selected}"
            else:
                prompt = "Akte abgeschlossen." if done == total else f"{done}/{total} geklärt · wähle eine Person."
            feedback = self.case_feedback if self.case_paint is None else ""
            self.case_prompt.configure(text=feedback or prompt, foreground=ERROR if feedback else INK)
        self.canvas.configure(scrollregion=(0, 0, 440, 738))

    def paint_deduction(self):
        if self.puzzle.view["mode"] == GROUPS:
            self.paint_groups()
        else:
            self.paint_case()

    def on_deduction_change(self):
        state = self.activity_state
        if self.puzzle.view["mode"] == GROUPS:
            self.group_feedback = ""
            finished = self.group_finished()
            text = f'{len(state["found"])} von 4 Gruppen gefunden.'
        else:
            self.case_feedback = ""
            self.case_tip = None
            self.case_tip_person = None
            assigned = len(state["entries"])
            total = len(self.case_people)
            finished = assigned == total
            text = f"{assigned} von {total} Personen zugeordnet."
            if assigned:
                text += f" Spur von {next(reversed(state['entries']))} freigeschaltet."
        self.paint_activity()
        if finished:
            self.show_success()
        else:
            self.hide_success(reset=True)
            self.dismiss_error(reset=True)
            self.status.configure(text=text, foreground=INK)
