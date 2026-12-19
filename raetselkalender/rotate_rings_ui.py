"""Interlocked rings on a board: tap to turn, buttons for keyboard play, replayable solution."""
from math import cos, hypot, radians, sin

from .assistance_ui import BLUE, TIP
from .rotate_rings import (GAP_HALF, SLOTS, STEP, SPACING, TOP, angle_at, blockers, gaps, next_release,
                           turn, turnable)

INK, MUTED, ACCENT = "#233a32", "#63736a", "#27644c"
RING_COLORS = ("#2f7d5b", "#1f6aa5", "#c0672c", "#7a4f9a", "#b23a4f", "#2a8c95", "#8a7a1f", "#4e5fb8")
RIGID, ROD, BOLT = "#8d9691", "#76604a", "#4b3d30"
LOCK_COLORS = ("#c9962b", "#c2447a")
BAND = 9


def steps_text(steps, german=True):
    count = abs(steps)
    if german:
        direction = "im Uhrzeigersinn" if steps > 0 else "gegen den Uhrzeigersinn"
        return f"einen Schritt {direction}" if count == 1 else f"{count} Schritte {direction}"
    direction = "clockwise" if steps > 0 else "counterclockwise"
    return f"one step {direction}" if count == 1 else f"{count} steps {direction}"


def signed_turns(current, target):
    """Clockwise steps (negative: counter-clockwise) from one orientation to another."""
    ahead = (current - target) % SLOTS
    return ahead if ahead <= SLOTS // 2 else ahead - SLOTS


class RotateRingsUI:
    def rings_board_bottom(self):
        return TOP + (self.puzzle.view["rows"]-1)*SPACING + self.puzzle.view["radius"] + 26

    def render_rotate_rings(self):
        self.rings_step = 0
        self.rings_replay = ()
        self.rings_selected = 0
        y = self.rings_board_bottom() + 26
        self.ring_controls = {
            name: self.activity_button(glyph, command, x, y, 52, height=40, style="TButton", tags=("rings-play",))
            for name, glyph, command, x in (
                ("previous", "◀", lambda: self.select_ring(-1), 86),
                ("next", "▶", lambda: self.select_ring(1), 146),
                ("counter", "↺", lambda: self.turn_ring(self.rings_selected, -1), 266),
                ("clockwise", "↻", lambda: self.turn_ring(self.rings_selected, 1), 326),
            )}
        self.rings_navigation = [
            self.activity_button(label, lambda op=op: self.navigate_rings(op), 59+i*98, y, 88,
                                 tags=("rings-replay",), style="TButton")
            for i, (label, op) in enumerate((("Anfang", 0), ("Zurück", -1), ("Weiter", 1), ("Ziel", 2)))
        ]
        self.canvas.bind("<Button-1>", self.click_rings)
        self.canvas.bind("<Button-3>", lambda event: self.click_rings(event, direction=-1))
        self.paint_rotate_rings()

    # -- interaction -------------------------------------------------------
    def rings_state(self):
        if self.showing_solution:
            return self.rings_replay[self.rings_step]
        return self.activity_state["orient"], self.activity_state["present"]

    def ring_at(self, event):
        view = self.puzzle.view
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        _, present = self.rings_state()
        options = [(abs(hypot(x-ring["x"], y-ring["y"]) - view["radius"]), hypot(x-ring["x"], y-ring["y"]), i)
                   for i, ring in enumerate(view["rings"]) if present[i]]
        band = [option for option in options if option[0] <= 12]
        if band:
            return min(band)[2]
        inside = [option for option in options if option[1] <= view["radius"]*.7]
        return min(inside, key=lambda option: option[1])[2] if inside else None

    def click_rings(self, event, direction=1):
        if self.busy or self.showing_solution:
            return
        ring = self.ring_at(event)
        if ring is not None:
            self.rings_selected = ring
            self.turn_ring(ring, direction)

    def select_ring(self, offset, paint=True):
        if self.busy or self.showing_solution:
            return
        present = self.activity_state["present"]
        index = self.rings_selected
        for _ in range(len(present)):
            index = (index + offset) % len(present)
            if present[index]:
                self.rings_selected = index
                break
        if paint:
            self.paint_activity()

    def turn_ring(self, index, direction):
        state = self.activity_state
        if self.busy or self.showing_solution or not state["present"][index]:
            return
        view = self.puzzle.view
        step = turn(view, state["orient"], state["present"], index, direction)
        if step is None:
            ring = view["rings"][index]
            name = ring["name"]
            if ring["kind"] == "locked":
                key = view["rings"][ring["key"]]["name"]
                text = self.discovery_text(
                    f"Ring {name} ist noch verschlossen. Sein Schlüssel steckt in Ring {key}.",
                    f"Ring {name} is still locked. Its key is inside ring {key}.")
            else:
                text = self.discovery_text(f"Ring {name} ist starr und lässt sich nicht drehen.",
                                           f"Ring {name} is rigid and cannot be turned.")
            self.paint_activity()
            self.status.configure(text=text, foreground=INK)
            return
        state["orient"], state["present"] = list(step[0]), list(step[1])
        state["moves"].append([index, direction])
        if not state["present"][index] and any(state["present"]):
            self.select_ring(1, paint=False)
        self.on_change()

    def prepare_rings_solution(self):
        view = self.puzzle.view
        orient, present = list(view["initial"]), [True]*len(view["rings"])
        replay = [(orient, present)]
        for ring, direction in self.puzzle.solution.values():
            orient, present = turn(view, orient, present, ring, direction)
            replay.append((orient, present))
        self.rings_replay = tuple(replay)
        self.rings_step = 0

    def navigate_rings(self, operator):
        last = len(self.rings_replay)-1
        if self.showing_solution and not self.busy:
            self.rings_step = {0: 0, -1: max(0, self.rings_step-1), 1: min(last, self.rings_step+1), 2: last}[operator]
            self.paint_activity()
            self.status.configure(text=f"Lösungsweg · {self.rings_step} von {last} Drehungen", foreground=INK)

    # -- drawing -----------------------------------------------------------
    def ring_color(self, index):
        ring = self.puzzle.view["rings"][index]
        return RIGID if ring["kind"] == "rigid" else RING_COLORS[index % len(RING_COLORS)]

    def draw_ring_band(self, index, orient, tags):
        view = self.puzzle.view
        ring, radius = view["rings"][index], view["radius"]
        x, y = ring["x"], ring["y"]
        openings = sorted(gaps(ring, orient[index]))
        color = self.ring_color(index)
        if len(openings) == 1:
            spans = [(openings[0]*STEP + GAP_HALF, 360 - 2*GAP_HALF)]
        else:
            spans = [(a*STEP + GAP_HALF, 180 - 2*GAP_HALF) for a in openings]
        for start, extent in spans:
            self.canvas.create_arc(x-radius, y-radius, x+radius, y+radius, start=start, extent=extent,
                                   style="arc", outline=color, width=BAND, tags=(*tags, f"ring:{index}"))
        if ring["kind"] == "gear":
            for k in range(SLOTS):
                a = radians(k*STEP + STEP/2)
                inner, outer = radius + BAND/2 - 1, radius + BAND/2 + 4
                self.canvas.create_line(x + inner*cos(a), y - inner*sin(a), x + outer*cos(a), y - outer*sin(a),
                                        fill=color, width=4, tags=tags)
        if ring["kind"] == "double":
            inner = radius - BAND/2 - 3
            for start, extent in spans:
                self.canvas.create_arc(x-inner, y-inner, x+inner, y+inner, start=start, extent=extent,
                                       style="arc", outline=color, width=2, tags=tags)

    def ring_segment(self, index, angle, orient, tags):
        """A short piece of a ring drawn on top, so crossings look interlocked."""
        view = self.puzzle.view
        ring, radius = view["rings"][index], view["radius"]
        if any(abs((g*STEP - angle + 180) % 360 - 180) <= GAP_HALF + 8 for g in gaps(ring, orient[index])):
            return
        x, y = ring["x"], ring["y"]
        self.canvas.create_arc(x-radius, y-radius, x+radius, y+radius, start=angle-11, extent=22, style="arc",
                               outline=self.ring_color(index), width=BAND, tags=tags)

    def draw_lock(self, x, y, color, tags):
        self.canvas.create_arc(x-6, y-13, x+6, y-1, start=0, extent=180, style="arc", outline=color, width=3,
                               tags=tags)
        self.canvas.create_rectangle(x-9, y-6, x+9, y+7, fill=color, outline="", tags=tags)
        self.canvas.create_oval(x-2, y-2, x+2, y+2, fill="#fffef9", outline="", tags=tags)

    def draw_key(self, x, y, color, tags):
        self.canvas.create_oval(x-12, y-5, x-2, y+5, outline=color, width=3, tags=tags)
        self.canvas.create_line(x-2, y, x+12, y, fill=color, width=3, tags=tags)
        self.canvas.create_line(x+7, y, x+7, y+6, fill=color, width=3, tags=tags)
        self.canvas.create_line(x+11, y, x+11, y+5, fill=color, width=3, tags=tags)

    def paint_rotate_rings(self):
        view = self.puzzle.view
        orient, present = self.rings_state()
        tags = ("activity-board",)
        radius = view["radius"]
        bottom = self.rings_board_bottom()
        self.canvas.create_rectangle(10, 4, 402, bottom-2, fill="#f2f0e6", outline="#d9d3bf", width=2, tags=tags)
        rods = [rod for rod in view["rods"] if any(present[i] for i in rod["rings"])]
        for rod in rods:
            x1, y1, x2, y2 = rod["line"]
            self.canvas.create_line(x1, y1, x2, y2, fill=ROD, width=7, capstyle="round", tags=tags)
            for x, y in ((x1, y1), (x2, y2)):
                self.canvas.create_oval(x-7, y-7, x+7, y+7, fill=BOLT, outline="", tags=tags)
        for index in range(len(present)):
            if present[index]:
                self.draw_ring_band(index, orient, tags)
        rings = view["rings"]
        for link in view["links"]:
            i, j = link["rings"]
            if present[i] and present[j]:
                first, second = link["points"]
                self.ring_segment(i, angle_at((rings[i]["x"], rings[i]["y"]), first), orient, tags)
                self.ring_segment(j, angle_at((rings[j]["x"], rings[j]["y"]), second), orient, tags)
        for rod in rods:
            x1, y1, x2, y2 = rod["line"]
            for index in rod["rings"]:
                if not present[index]:
                    continue
                ring = rings[index]
                # The rod passes over the ring on its left or upper side.
                if y1 == y2 and 6 not in gaps(ring, orient[index]):
                    self.canvas.create_line(ring["x"]-radius-7, y1, ring["x"]-radius+7, y1, fill=ROD, width=7,
                                            tags=tags)
                elif x1 == x2 and 3 not in gaps(ring, orient[index]):
                    self.canvas.create_line(x1, ring["y"]-radius-7, x1, ring["y"]-radius+7, fill=ROD, width=7,
                                            tags=tags)
        locks = sorted(i for i, ring in enumerate(rings) if ring["kind"] == "locked")
        for index, ring in enumerate(rings):
            if not present[index]:
                continue
            x, y = ring["x"], ring["y"]
            if ring["kind"] == "locked" and present[ring["key"]]:
                self.draw_lock(x, y+12, LOCK_COLORS[locks.index(index) % 2], tags)
            if ring["kind"] == "key":
                self.draw_key(x, y+12, LOCK_COLORS[locks.index(ring["lock"]) % 2], tags)
            if ring["kind"] == "rigid":
                self.canvas.create_oval(x-6, y+6, x+6, y+18, fill=BOLT, outline="", tags=tags)
                self.canvas.create_line(x-4, y+12, x+4, y+12, fill="#d8d2c4", width=2, tags=tags)
            self.canvas.create_oval(x-9, y-17, x+9, y+1, fill="#fffef9", outline="", tags=tags)
            self.canvas.create_text(x, y-8, text=ring["name"], fill=INK, font=("Helvetica", 11, "bold"),
                                    tags=(*tags, f"ring-name:{index}"))
        outer = radius + BAND/2 + 6
        if not self.showing_solution and any(present) and present[self.rings_selected]:
            ring = rings[self.rings_selected]
            self.canvas.create_oval(ring["x"]-outer, ring["y"]-outer, ring["x"]+outer, ring["y"]+outer,
                                    outline="#17619b", width=2, dash=(5, 3), tags=tags)
        following = None
        if self.showing_solution and self.rings_step < len(self.rings_replay)-1:
            following = self.puzzle.solution[str(self.rings_step)]
            ring = rings[following[0]]
            self.canvas.create_oval(ring["x"]-outer, ring["y"]-outer, ring["x"]+outer, ring["y"]+outer,
                                    outline="#17619b", width=3, tags=tags)
        if not any(present):
            self.canvas.create_text(206, bottom/2, text="★", fill="#c9962b", font=("Helvetica", 54, "bold"),
                                    tags=tags)
        self.update_activity_controls()
        self.canvas.itemconfigure("rings-play", state="hidden" if self.showing_solution else "normal")
        self.update_activity_solution_navigation("rings-replay", self.rings_navigation,
                                                 self.rings_step, len(self.rings_replay)-1)
        if not any(present) and not self.showing_solution:
            for control in self.ring_controls.values():
                control.configure(state="disabled")
        y = bottom + 58
        if self.showing_solution:
            text = f"Lösungsweg · {self.rings_step} von {len(self.rings_replay)-1} Drehungen"
            if following:
                text += f" · als Nächstes Ring {rings[following[0]]['name']} {'↻' if following[1] > 0 else '↺'}"
            self.word_text(22, y, text, size=12, color=MUTED)
        elif any(present):
            self.canvas.create_text(206, bottom+26, text=rings[self.rings_selected]["name"], fill=INK,
                                    font=("Helvetica", 15, "bold"), tags=tags)
            self.word_text(22, y, self.discovery_text(
                "Tippe einen Ring an, um ihn im Uhrzeigersinn zu drehen, oder wähle ihn mit ◀ ▶.",
                "Tap a ring to turn it clockwise, or choose it with ◀ ▶."), size=10, color=MUTED, width=370)
        self.label_ring_controls()
        self.canvas.configure(scrollregion=(0, 0, 412, y+40), cursor="hand2")

    def label_ring_controls(self):
        pass

    # -- status and hints --------------------------------------------------
    def rings_status(self):
        present = self.activity_state["present"]
        moves = len(self.activity_state["moves"])
        removed = len(present) - sum(present)
        return self.discovery_text(
            f"{moves} {'Drehung' if moves == 1 else 'Drehungen'} · {removed} von {len(present)} Ringen gelöst",
            f"{moves} {'turn' if moves == 1 else 'turns'} · {removed} of {len(present)} rings freed")

    def rings_hint(self):
        view = self.puzzle.view
        orient, present = self.activity_state["orient"], self.activity_state["present"]
        if not any(present):
            return self.discovery_text("Alle Ringe sind gelöst.", "Every ring is free.")
        found = next_release(view, orient, present)
        if found is None:
            return None
        _, index, plan = found
        rings = view["rings"]
        name = rings[index]["name"]
        for marked in plan if self.hint_stage else (index,):
            ring = rings[marked]
            outer = view["radius"] + BAND/2 + 3
            self.canvas.create_oval(ring["x"]-outer, ring["y"]-outer, ring["x"]+outer, ring["y"]+outer,
                                    outline=BLUE, width=3, tags=(TIP,))
        holding = blockers(view, orient, present, index)
        partners = sorted(rings[other]["name"] for kind, other in holding if kind == "link")
        on_rod = any(index in rod["rings"] for rod in view["rods"])
        if not self.hint_stage:
            de, en = f"Ring {name} kann als Nächstes frei werden.", f"Ring {name} can be freed next."
            if len(partners) == 1:
                de += f" Er ist noch mit {partners[0]} verhakt. Auf eine der beiden Kreuzungen gehört eine Lücke."
                en += f" It is still hooked into {partners[0]}. One of their two crossings needs a gap."
            elif partners:
                de += (f" Er ist noch mit {', '.join(partners)} verhakt. "
                       "Zu jedem dieser Ringe braucht er eine offene Kreuzung.")
                en += (f" It is still hooked into {', '.join(partners)}. "
                       "Each of these rings needs an open crossing with it.")
            if on_rod:
                de += " Von der Stange kommt er nur mit seiner eigenen Lücke los."
                en += " Only its own gap gets it off the rod."
            if not turnable(view, present, index):
                de += " Er selbst lässt sich nicht drehen, also müssen sich die Nachbarn öffnen."
                en += " It cannot turn itself, so its neighbors must open towards it."
            return self.discovery_text(de, en)
        steps_de, steps_en = [], []
        for other in sorted(plan, key=lambda i: (rings[i]["kind"] != "gear", i != index, i)):
            steps = signed_turns(orient[other], plan[other])
            if not steps:
                continue
            if other == index:
                covered = [rings[link["rings"][link["rings"][0] == index]]["name"] for link in view["links"]
                           if index in link["rings"]
                           and gaps(rings[index], plan[index]) & set(link["cover"][link["rings"].index(index)])]
                why_de, why_en = (("Lücke auf die Stange", "gap onto the rod") if on_rod else
                                  (f"Lücke zur Kreuzung mit {covered[0]}", f"gap onto the crossing with {covered[0]}")
                                  if covered else ("Lücke auf eine Kreuzung", "gap onto a crossing"))
            else:
                why_de, why_en = f"Lücke zur Kreuzung mit {name}", f"gap onto the crossing with {name}"
            steps_de.append(f"Ring {rings[other]['name']} {steps_text(steps)} ({why_de})")
            steps_en.append(f"ring {rings[other]['name']} {steps_text(steps, False)} ({why_en})")
        de = f"Drehe {', dann '.join(steps_de)}. Danach gleitet Ring {name} heraus."
        en = f"Turn {', then '.join(steps_en)}. Ring {name} then slides off."
        if len(steps_de) > 1 and any(rings[i]["kind"] == "gear" and signed_turns(orient[i], plan[i]) for i in plan):
            de += " Den Zahnring zuerst, weil er seine Nachbarn mitdreht."
            en += " Turn the gear ring first, as it moves its neighbors."
        return self.discovery_text(de, en)
