"""Rings held in sockets: drag a ring round to turn it, tap for one step, buttons for keyboard play."""
from math import cos, hypot, radians, sin

from .assistance_ui import BLUE, TIP
from .rotate_rings import (STEP, WIDTH, angle_at, blockers, gaps, holds, link_open, next_release, signed_steps,
                           turn)

INK, MUTED = "#233a32", "#63736a"
BOARD, DOTS = "#f7f0e3", "#e4d9c4"
RING_COLORS = ("#f2403c", "#ff8a14", "#f5bd00", "#1fb455", "#2f7bff", "#9b4dea", "#ff4fa8", "#0fb3c8")
STEEL, STEEL_DARK = "#8f9cab", "#5d6977"
BAND = 12
GAP_HALF = 27


def mix(color, other, share):
    """Blend two hex colours; share is the weight of the second one."""
    a = [int(color[i:i+2], 16) for i in (1, 3, 5)]
    b = [int(other[i:i+2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x)*share):02x}" for x, y in zip(a, b))


def steps_text(steps, german=True):
    count = abs(steps)
    if german:
        direction = "im Uhrzeigersinn" if steps > 0 else "gegen den Uhrzeigersinn"
        return f"einen Schritt {direction}" if count == 1 else f"{count} Schritte {direction}"
    direction = "clockwise" if steps > 0 else "counterclockwise"
    return f"one step {direction}" if count == 1 else f"{count} steps {direction}"


class RotateRingsUI:
    def rings_board_bottom(self):
        return self.puzzle.view["height"]

    def render_rotate_rings(self):
        self.rings_step = 0
        self.rings_replay = ()
        self.rings_selected = 0
        self.rings_focus = False
        self.rings_drag = None
        bottom = self.rings_board_bottom()
        self.canvas.delete("rings-backdrop")
        self.canvas.create_rectangle(8, 4, WIDTH-8, bottom, fill=BOARD, outline="#e2d6bf", width=2,
                                     tags=("rings-backdrop",))
        for y in range(22, int(bottom) - 6, 26):
            for x in range(22, WIDTH - 12, 26):
                self.canvas.create_oval(x-1.5, y-1.5, x+1.5, y+1.5, fill=DOTS, outline="", tags=("rings-backdrop",))
        y = bottom + 30
        self.ring_controls = {
            name: self.activity_button(glyph, command, x, y, 52, height=40, style="TButton", tags=("rings-play",))
            for name, glyph, command, x in (
                ("previous", "◀", lambda: self.select_ring(-1), 86),
                ("next", "▶", lambda: self.select_ring(1), 146),
                ("counter", "↺", lambda: self.button_turn(-1), 266),
                ("clockwise", "↻", lambda: self.button_turn(1), 326),
            )}
        self.rings_navigation = [
            self.activity_button(label, lambda op=op: self.navigate_rings(op), 59+i*98, y, 88,
                                 tags=("rings-replay",), style="TButton")
            for i, (label, op) in enumerate((("Anfang", 0), ("Zurück", -1), ("Weiter", 1), ("Ziel", 2)))
        ]
        self.canvas.bind("<Button-1>", self.press_rings)
        self.canvas.bind("<B1-Motion>", self.drag_rings)
        self.canvas.bind("<ButtonRelease-1>", self.release_rings)
        self.canvas.bind("<ButtonCancel-1>", self.cancel_rings_drag)
        self.canvas.bind("<Button-3>", self.right_click_rings)
        self.paint_rotate_rings()

    # -- interaction -------------------------------------------------------
    def rings_state(self):
        if self.showing_solution:
            return self.rings_replay[self.rings_step]
        return self.activity_state["orient"], self.activity_state["present"]

    def ring_at(self, x, y):
        view = self.puzzle.view
        _, present = self.rings_state()
        options = [(hypot(x-ring["x"], y-ring["y"]), i) for i, ring in enumerate(view["rings"]) if present[i]]
        options = [option for option in options if option[0] <= view["radius"] + BAND/2 + 14]
        return min(options)[1] if options else None

    def pointer(self, event):
        return self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)

    def press_rings(self, event):
        self.rings_drag = None
        if self.busy or self.showing_solution:
            return
        x, y = self.pointer(event)
        ring = self.ring_at(x, y)
        if ring is None:
            return
        self.rings_selected, self.rings_focus = ring, False
        self.rings_drag = {"ring": ring, "origin": (x, y), "angle": self.drag_angle(ring, x, y), "turned": False}

    def drag_angle(self, ring, x, y):
        center = self.puzzle.view["rings"][ring]
        if hypot(x - center["x"], y - center["y"]) < 12:
            return None  # too close to the centre for a steady angle
        return angle_at((center["x"], center["y"]), (x, y))

    def drag_rings(self, event):
        drag = self.rings_drag
        if drag is None or self.busy or self.showing_solution:
            return
        angle = self.drag_angle(drag["ring"], *self.pointer(event))
        if angle is None:
            return
        if drag["angle"] is None:
            drag["angle"] = angle
            return
        delta = (drag["angle"] - angle + 180) % 360 - 180  # clockwise is positive
        turned = False
        while abs(delta) >= STEP*.55:
            direction = 1 if delta > 0 else -1
            if not self.apply_ring_turn(drag["ring"], direction):
                self.finish_rings_drag()
                return
            drag["turned"] = turned = True
            drag["angle"] = (drag["angle"] - direction*STEP) % 360
            delta -= direction*STEP
            if not self.activity_state["present"][drag["ring"]] or not any(self.activity_state["present"]):
                self.finish_rings_drag()
                return
        if turned:
            self.paint_activity()
            self.status.configure(text=self.rings_status(), foreground=INK)

    def finish_rings_drag(self):
        drag, self.rings_drag = self.rings_drag, None
        if drag and drag["turned"]:
            present = self.activity_state["present"]
            if not present[self.rings_selected] and any(present):
                self.select_ring(1, paint=False)
            self.on_change()

    def release_rings(self, event):
        drag = self.rings_drag
        if drag is None:
            return
        if drag["turned"]:
            self.finish_rings_drag()
            return
        self.rings_drag = None
        x, y = self.pointer(event)
        if hypot(x - drag["origin"][0], y - drag["origin"][1]) < 14:
            self.turn_ring(drag["ring"], 1)

    def cancel_rings_drag(self, event=None):
        if self.rings_drag and self.rings_drag["turned"]:
            self.finish_rings_drag()
        self.rings_drag = None

    def right_click_rings(self, event):
        if self.busy or self.showing_solution:
            return
        ring = self.ring_at(*self.pointer(event))
        if ring is not None:
            self.rings_selected, self.rings_focus = ring, False
            self.turn_ring(ring, -1)

    def button_turn(self, direction):
        self.rings_focus = True
        self.turn_ring(self.rings_selected, direction)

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
            self.rings_focus = True
            self.paint_activity()

    def apply_ring_turn(self, index, direction):
        """Turn one step in the play state; explains and returns False when the ring cannot turn."""
        state = self.activity_state
        view = self.puzzle.view
        step = turn(view, state["orient"], state["present"], index, direction)
        if step is None:
            ring = view["rings"][index]
            name = ring["name"]
            if ring["kind"] == "disc":
                text = self.discovery_text(f"Bonbon {name} dreht sich nie. Die Ringe in seinen Mulden müssen heraus.",
                                           f"Candy {name} never turns. The rings in its sockets have to come out.")
            elif not holds(view, state["present"], index):
                clockwise = ring["spin"] == 1
                text = self.discovery_text(
                    f"Ring {name} dreht sich nur {'im' if clockwise else 'gegen den'} Uhrzeigersinn.",
                    f"Ring {name} only turns {'clockwise' if clockwise else 'counterclockwise'}.")
            else:
                held = ", ".join(view["rings"][other]["name"] for other in holds(view, state["present"], index))
                text = self.discovery_text(f"Ring {name} ist blockiert: In seiner Mulde hängt noch {held}.",
                                           f"Ring {name} is blocked: {held} still hangs in its socket.")
            self.paint_activity()
            self.status.configure(text=text, foreground=INK)
            return False
        state["orient"], state["present"] = list(step[0]), list(step[1])
        state["moves"].append([index, direction])
        return True

    def turn_ring(self, index, direction):
        state = self.activity_state
        if self.busy or self.showing_solution or not state["present"][index]:
            return
        if not self.apply_ring_turn(index, direction):
            return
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
        return RING_COLORS[self.puzzle.view["rings"][index]["color"] % len(RING_COLORS)]

    def arc(self, x, y, radius, start, extent, color, width, tags):
        self.canvas.create_arc(x-radius, y-radius, x+radius, y+radius, start=start, extent=extent, style="arc",
                               outline=color, width=width, tags=tags)

    def draw_ring(self, index, orient, tags):
        view = self.puzzle.view
        ring, radius = view["rings"][index], view["radius"]
        x, y = ring["x"], ring["y"]
        color = self.ring_color(index)
        tags = (*tags, f"ring:{index}")
        if ring["kind"] == "disc":
            outer = radius + BAND/2
            self.canvas.create_oval(x-outer-4, y-outer-4, x+outer+4, y+outer+4, fill=mix(color, BOARD, .7),
                                    outline="", tags=tags)
            self.canvas.create_oval(x-outer, y-outer, x+outer, y+outer, fill=color, outline=mix(color, "#000000", .15),
                                    width=2, tags=tags)
            light = mix(color, "#ffffff", .55)
            for k in range(3):
                self.canvas.create_arc(x-outer+5, y-outer+5, x+outer-5, y+outer-5, start=k*120 + 20, extent=58,
                                       style="pieslice", fill=light, outline="", tags=tags)
            self.canvas.create_oval(x-12, y-12, x+12, y+12, fill=color, outline="", tags=tags)
            self.arc(x, y, outer-3, 100, 70, mix(color, "#ffffff", .75), 3, tags)
            return
        openings = sorted(gaps(ring, orient[index]))
        if len(openings) == 1:
            spans = [(openings[0]*STEP + GAP_HALF, 360 - 2*GAP_HALF)]
        else:
            spans = [(a*STEP + GAP_HALF, 180 - 2*GAP_HALF) for a in openings]
        glow, shade, light = mix(color, BOARD, .68), mix(color, "#000000", .18), mix(color, "#ffffff", .6)
        for start, extent in spans:
            self.arc(x, y, radius, start, extent, glow, BAND + 8, tags)
        for start, extent in spans:
            self.arc(x, y, radius, start, extent, shade, BAND + 2, tags)
            self.arc(x, y, radius, start, extent, color, BAND - 1, tags)
            for end in (start, start + extent):
                a = radians(end)
                cx, cy = x + radius*cos(a), y - radius*sin(a)
                self.canvas.create_oval(cx-BAND/2-1, cy-BAND/2-1, cx+BAND/2+1, cy+BAND/2+1, fill=color,
                                        outline=shade, width=1, tags=tags)
            self.arc(x, y, radius - 2, start + 6, max(1, extent - 12), light, 3, tags)
        if ring["kind"] == "ratchet":
            self.draw_arrows(x, y, radius, openings[0], ring["spin"], shade, tags)

    def draw_arrows(self, x, y, radius, opening, spin, color, tags):
        """White arrowheads on the band that point the only way the ring turns."""
        for k in range(1, 4):
            a = radians(opening*STEP + k*90)
            px, py = x + radius*cos(a), y - radius*sin(a)
            tx, ty = spin*sin(a), spin*cos(a)  # screen tangent of the turning direction
            nx, ny = cos(a), -sin(a)
            points = (px + 9*tx, py + 9*ty, px - 6*tx + 8*nx, py - 6*ty + 8*ny, px - 6*tx - 8*nx, py - 6*ty - 8*ny)
            self.canvas.create_polygon(*points, fill="#ffffff", outline=color, width=2, tags=tags)

    def draw_socket(self, x, y, slot, color, empty, tags):
        """A small rounded socket at a point, turned along the link."""
        a = radians(slot*STEP)
        ux, uy = cos(a), -sin(a)
        vx, vy = -uy, ux
        long, wide = 9, 11
        corners = [(x + sx*long*ux + sy*wide*vx, y + sx*long*uy + sy*wide*vy) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.canvas.create_polygon(*[c for p in corners for c in p], fill=color, outline=mix(color, "#000000", .3),
                                   width=2, smooth=True, tags=tags)
        if empty:
            self.canvas.create_oval(x-4, y-4, x+4, y+4, fill=mix(color, "#000000", .35), outline="", tags=tags)
        else:
            self.canvas.create_line(x + 6*vx, y + 6*vy, x - 6*vx, y - 6*vy, fill=mix(color, "#ffffff", .55),
                                    width=2, tags=tags)

    def paint_rotate_rings(self):
        view = self.puzzle.view
        orient, present = self.rings_state()
        tags = ("activity-board",)
        rings = view["rings"]
        bottom = self.rings_board_bottom()
        live = [link for link in view["links"] if present[link["owner"]] and present[link["runner"]]]
        for rod in view["rods"]:
            x1, y1, x2, y2 = rod["line"]
            self.canvas.create_line(x1, y1, x2, y2, fill=STEEL_DARK, width=12, capstyle="round", tags=tags)
            self.canvas.create_line(x1, y1, x2, y2, fill=STEEL, width=8, capstyle="round", tags=tags)
            self.canvas.create_oval(x2-7, y2-7, x2+7, y2+7, fill=STEEL_DARK, outline="", tags=tags)
            self.canvas.create_oval(x2-3, y2-3, x2+3, y2+3, fill="#d7dde4", outline="", tags=tags)
        for link in live:
            (bx, by), (cx, cy) = link["base"], link["clip"]
            color = self.ring_color(link["owner"])
            self.canvas.create_line(bx, by, cx, cy, fill=mix(color, "#000000", .2), width=7, tags=tags)
            self.canvas.create_line(bx, by, cx, cy, fill=color, width=4, tags=tags)
        for index in range(len(present)):
            if present[index]:
                self.draw_ring(index, orient, tags)
        for link in live:
            self.draw_socket(*link["clip"], link["cover"], self.ring_color(link["owner"]),
                             link_open(view, orient, link), tags)
        for rod in view["rods"]:
            ring = rod["ring"]
            self.draw_socket(rod["line"][0], rod["line"][1], rod["cover"], STEEL,
                             not present[ring] or rod["cover"] in gaps(rings[ring], orient[ring]), tags)
        for index, ring in enumerate(rings):
            if not present[index]:
                continue
            x, y = ring["x"], ring["y"]
            color = self.ring_color(index)
            if ring["kind"] == "disc":
                self.canvas.create_oval(x-9, y-9, x+9, y+9, fill="#fffdf7", outline="", tags=tags)
            self.canvas.create_text(x, y, text=ring["name"], fill=mix(color, "#000000", .35),
                                    font=("Helvetica", 12, "bold"), tags=(*tags, f"ring-name:{index}"))
        outer = view["radius"] + BAND/2 + 8
        if self.rings_focus and not self.showing_solution and any(present) and present[self.rings_selected]:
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
            self.canvas.create_text(206, bottom/2, text="★", fill="#e2a514", font=("Helvetica", 54, "bold"),
                                    tags=tags)
        self.update_activity_controls()
        self.canvas.itemconfigure("rings-play", state="hidden" if self.showing_solution else "normal")
        self.update_activity_solution_navigation("rings-replay", self.rings_navigation,
                                                 self.rings_step, len(self.rings_replay)-1)
        if not any(present) and not self.showing_solution:
            for control in self.ring_controls.values():
                control.configure(state="disabled")
        y = bottom + 62
        if self.showing_solution:
            text = f"Lösungsweg · {self.rings_step} von {len(self.rings_replay)-1} Drehungen"
            if following:
                text += f" · als Nächstes Ring {rings[following[0]]['name']} {'↻' if following[1] > 0 else '↺'}"
            self.word_text(22, y, text, size=12, color=MUTED)
        elif any(present):
            self.canvas.create_text(206, bottom+30, text=rings[self.rings_selected]["name"], fill=INK,
                                    font=("Helvetica", 15, "bold"), tags=tags)
            self.word_text(22, y, self.discovery_text(
                "Ziehe einen Ring im Kreis, um ihn zu drehen. Antippen dreht einen Schritt im Uhrzeigersinn.",
                "Drag a ring around to turn it. A tap turns it one step clockwise."), size=10, color=MUTED, width=370)
        self.label_ring_controls()
        self.canvas.configure(scrollregion=(0, 0, WIDTH, y+40), cursor="hand2")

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
            outer = view["radius"] + BAND/2 + 5
            self.canvas.create_oval(ring["x"]-outer, ring["y"]-outer, ring["x"]+outer, ring["y"]+outer,
                                    outline=BLUE, width=3, tags=(TIP,))
        holding = blockers(view, orient, present, index)
        closed = {other for kind, other in holding if kind == "link"}
        owners = sorted(rings[link["owner"]]["name"] for link in view["links"]
                        if link["runner"] == index and link["owner"] in closed)
        runners = sorted(rings[link["runner"]]["name"] for link in view["links"]
                         if link["owner"] == index and link["runner"] in closed)
        on_rod = any(kind == "rod" for kind, _ in holding)
        if not self.hint_stage:
            de, en = f"Ring {name} kann als Nächstes frei werden.", f"Ring {name} can be freed next."
            if owners:
                de += f" Er läuft noch durch die Mulde von {', '.join(owners)}. Dort muss seine Lücke hin."
                en += f" It still runs through the socket of {', '.join(owners)}. Its gap has to go there."
            if runners:
                de += (f" In seiner Mulde hängt noch {runners[0]}." if len(runners) == 1 else
                       f" In seinen Mulden hängen noch {', '.join(runners)}.")
                de += " Deren Lücke muss in die Mulde." if len(runners) == 1 else " Ihre Lücken müssen in die Mulden."
                en += f" {', '.join(runners)} still {'hangs' if len(runners) == 1 else 'hang'} in its socket"
                en += "." if len(runners) == 1 else "s."
                en += " That gap has to reach the socket." if len(runners) == 1 else " Their gaps have to reach the sockets."
            if on_rod:
                de += " Von der Stange kommt er nur mit seiner eigenen Lücke los."
                en += " Only its own gap gets it off the rod."
            return self.discovery_text(de, en)
        steps_de, steps_en = [], []
        for other in sorted(plan, key=lambda i: (i != index, i)):
            steps = signed_steps(rings[other], orient[other], plan[other])
            if not steps:
                continue
            if other == index:
                why_de, why_en = (("Lücke an die Stange", "gap onto the rod") if on_rod and not owners else
                                  (f"Lücke in die Mulde von {owners[0]}", f"gap into the socket of {owners[0]}")
                                  if owners else ("Lücke in die Mulde", "gap into the socket"))
            else:
                why_de, why_en = f"Lücke in die Mulde von {name}", f"gap into the socket of {name}"
            steps_de.append(f"Ring {rings[other]['name']} {steps_text(steps)} ({why_de})")
            steps_en.append(f"ring {rings[other]['name']} {steps_text(steps, False)} ({why_en})")
        de = f"Drehe {', dann '.join(steps_de)}. Danach gleitet Ring {name} heraus."
        en = f"Turn {', then '.join(steps_en)}. Ring {name} then slides off."
        if not steps_de:
            de = f"Ring {name} ist schon offen und gleitet gleich heraus."
            en = f"Ring {name} is already open and slides off."
        return self.discovery_text(de, en)
