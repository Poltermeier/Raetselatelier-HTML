"""Pulling straight rays out of the number cells of Lichtstrahl."""
from .line_generators import RAY_DIRECTIONS, edge_pair, ray_cells

INK, DONE, LIT, GRAB = "#233a32", "#27644c", "#f6e7ae", "#e8a90f"


class RayUI:
    def is_rays(self):
        return bool(self.puzzle and self.puzzle.view.get("mode") == "lichtstrahl")

    def render_ray_extras(self):
        """A ray is one number, one direction and a length. The links on the board follow from it."""
        view = self.puzzle.view
        lookup = {edge_pair(a, b): key for key, a, b in view["edges"]}
        self.ray_lines, self.ray_links = {}, {}
        for origin in view["labels"]:
            for i, cells in enumerate(ray_cells(origin, view["labels"], view["rows"])):
                self.ray_lines[origin, i] = cells
                self.ray_links[origin, i] = [lookup[edge_pair(a, b)] for a, b in zip((origin, *cells), cells)]
        self.ray_selected = None
        self.ray_message = None

    def ray_state(self):
        """Lengths of all rays and the ray that covers each cell. Links outside a straight ray do not count."""
        values = self.puzzle.givens | {key: var.get() == "1" for key, var in self.vars.items()}
        lengths, owner = {}, {}
        for ray, cells in self.ray_lines.items():
            length = 0
            for cell, link in zip(cells, self.ray_links[ray]):
                if not values[link] or cell in owner:
                    break
                owner[cell] = ray
                length += 1
            lengths[ray] = length
        return lengths, owner

    def ray_total(self, lengths, origin):
        return sum(lengths[origin, i] for i in range(4))

    def ray_reach(self, ray, state):
        """How far a ray can go before it meets another ray or uses up its number."""
        lengths, owner = state
        origin = ray[0]
        rest = int(self.puzzle.view["labels"][origin])-self.ray_total(lengths, origin)+lengths[ray]
        reach = 0
        for cell in self.ray_lines[ray]:
            if reach >= rest or owner.get(cell, ray) != ray:
                break
            reach += 1
        return reach

    def set_rays(self, lengths):
        lit = {link for ray, length in lengths.items() for link in self.ray_links[ray][:length]}
        self.updating = True
        for key, var in self.vars.items():
            value = "1" if key in lit else ""
            if var.get() != value:
                var.set(value)
            if value and self.note_vars[key].get():
                self.note_vars[key].set("")
        self.updating = False
        self.on_change()

    def start_ray_drag(self, event):
        node, _ = self.grid_position(event)
        if node is None:
            return
        self.route_drag_active = True
        self.route_drag_before = self.capture_history()
        self.ray_start, self.ray_moved, self.ray_message = node, False, None
        self.ray_base = self.ray_state()
        self.ray_grabbed = self.ray_base[1].get(node)
        self.ray_target = None
        self.paint_routes()

    def drag_rays(self, event):
        node, (row, col) = self.grid_position(event)
        r, c = map(int, self.ray_start.split(","))
        offset = row-r-.5, col-c-.5
        if not self.ray_moved and max(map(abs, offset)) < .5:
            return
        self.ray_moved, self.ray_selected = True, None
        target = self.pulled_ray(offset, node)
        if target == self.ray_target:
            return
        self.ray_target = target
        lengths = dict(self.ray_base[0])
        if target is not None:
            lengths[target[0]] = target[1]
        self.set_rays(lengths)

    def pulled_ray(self, offset, node):
        """The ray under the finger and its length. None leaves the rays as they were before the drag."""
        def along(i, extra=0):
            dr, dc = RAY_DIRECTIONS[i]
            return max(0, int(offset[0]*dr+offset[1]*dc+extra+.5))

        if self.ray_grabbed is not None:
            ray = self.ray_grabbed
            position = self.ray_lines[ray].index(self.ray_start)+1
            return ray, min(along(ray[1], position), self.ray_reach(ray, self.ray_base))
        strongest = max(range(4), key=lambda i: offset[0]*RAY_DIRECTIONS[i][0]+offset[1]*RAY_DIRECTIONS[i][1])
        if self.ray_start in self.puzzle.view["labels"]:
            if self.ray_target is not None:
                # A shaky finger keeps its direction until it clearly turns or returns to the number.
                current = self.ray_target[0][1]
                dr, dc = RAY_DIRECTIONS[current]
                if along(current) and abs(offset[0]*dc)+abs(offset[1]*dr) < along(current)+.6:
                    strongest = current
            ray = self.ray_start, strongest
            return ray, min(along(strongest), self.ray_reach(ray, self.ray_base))
        # From a dark cell, pull towards a number or continue away from one.
        behind = None
        for ray, cells in self.ray_lines.items():
            if self.ray_start not in cells:
                continue
            distance = cells.index(self.ray_start)+1
            reach = self.ray_reach(ray, self.ray_base)
            if reach < distance:
                continue
            if ray[1] == (strongest+2) % 4 and along(strongest) >= distance:
                return ray, distance
            if ray[1] == strongest:
                behind = ray, min(distance+along(strongest), reach)
        return behind

    def tap_ray(self):
        """A tap shortens a ray, selects a number or lets the only possible number shine to a cell."""
        node, labels = self.ray_start, self.puzzle.view["labels"]
        lengths, owner = self.ray_base
        if node in labels:
            self.ray_selected = None if self.ray_selected == node else node
            if self.ray_selected:
                self.ray_message = self.discovery_text(
                    f"Zahl {labels[node]} gewählt. Ziehe einen Strahl heraus oder tippe auf das Feld, bis zu dem er reichen soll.",
                    f"Number {labels[node]} selected. Pull out a ray or tap the cell it should reach.")
            return
        lengths = dict(lengths)
        if node in owner:
            lengths[owner[node]] = self.ray_lines[owner[node]].index(node)
        else:
            options = [(ray, cells.index(node)+1) for ray, cells in self.ray_lines.items()
                       if node in cells and self.ray_reach(ray, self.ray_base) > cells.index(node)]
            chosen = [option for option in options if option[0][0] == self.ray_selected] or options
            if len(chosen) != 1:
                self.ray_message = self.discovery_text(
                    "Mehrere Zahlen erreichen dieses Feld. Ziehe den Strahl aus der passenden Zahl heraus.",
                    "Several numbers reach this cell. Pull the ray out of the right number.") if chosen else self.discovery_text(
                    "Keine Zahl erreicht dieses Feld. Kürze zuerst einen anderen Strahl.",
                    "No number reaches this cell. Shorten another ray first.")
                return
            lengths[chosen[0][0]] = chosen[0][1]
        self.set_rays(lengths)

    def step_ray(self, node, direction, target):
        """Keyboard pen: lengthen or shorten the ray between two neighboring cells."""
        state = self.ray_state()
        lengths, owner = dict(state[0]), state[1]
        labels = self.puzzle.view["labels"]
        for near, far, i in ((node, target, direction), (target, node, (direction+2) % 4)):
            ray = (near, i) if near in labels else owner.get(near)
            if ray is None or ray[1] != i or far not in self.ray_lines[ray]:
                continue
            length = self.ray_lines[ray].index(far)+1
            if lengths[ray] >= length:
                lengths[ray] = length-1
            elif lengths[ray] == length-1 and self.ray_reach(ray, state) >= length:
                lengths[ray] = length
            else:
                continue
            self.set_rays(lengths)
            return

    def paint_ray_extras(self):
        left, top, step = self.route_geometry
        lengths, owner = self.ray_state()
        for node in owner:
            r, c = map(int, node.split(","))
            self.canvas.create_rectangle(left+c*step+1, top+r*step+1, left+(c+1)*step-1, top+(r+1)*step-1,
                                         fill=LIT, outline="", tags=("route-mark", "ray-light"))
        if owner:
            self.canvas.tag_raise("ray-light", "route-cell")
            for tag in ("route-line", "route-cross"):
                if self.canvas.find_withtag(tag):
                    self.canvas.tag_raise(tag, "ray-light")
        for ray, length in lengths.items():
            if length:
                r, c = map(int, self.ray_lines[ray][length-1].split(","))
                x, y = left+(c+.5)*step, top+(r+.5)*step
                # A dot drawn as a line keeps the color of the ray in the dark theme.
                self.canvas.create_line(x-.1, y, x+.1, y, fill=DONE, width=13, capstyle="round", tags=("route-mark", "ray-end"))
        active = None
        if self.route_drag_active and not self.note_mode:
            active = (self.ray_target or [self.ray_grabbed or [self.ray_start]])[0][0]
        for origin, number in self.puzzle.view["labels"].items():
            complete = self.ray_total(lengths, origin) == int(number)
            grabbed = origin in (active, self.ray_selected)
            self.canvas.itemconfigure(f"ray-clue:{origin}", fill=DONE if complete else INK,
                                      outline=GRAB if grabbed else "#8ea797", width=4 if grabbed else 1)

    def ray_status(self):
        if not self.route_drag_active or self.ray_target is None:
            return None
        origin = self.ray_target[0][0]
        used, number = self.ray_total(self.ray_state()[0], origin), self.puzzle.view["labels"][origin]
        return self.discovery_text(f"Zahl {number}: {used} von {number} Feldern beleuchtet.",
                                   f"Number {number}: {used} of {number} cells lit.")
