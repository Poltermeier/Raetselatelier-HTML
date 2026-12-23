"""Drawing lines by dragging from place to place, for mouse and touch.

A place is a cell or, in Slitherlink, a corner. Positions count in places, with each centre at .5.
"""
import math

from .route_generators import incident_edges

POINTER = "#e8a90f"
LOOPS = {"slitherlink", "country-road", "abknicker"}
# The pointer is clearly inside a place up to this distance from its centre.
INSIDE = .36


class LineUI:
    def init_lines(self):
        view = self.puzzle.view
        corners = view["mode"] == "slitherlink"
        self.line_links = incident_edges(view["edges"])
        self.line_ends = {key: (a, b) for key, a, b in view["edges"]}
        self.line_size = view["rows"]+corners, view["cols"]+corners
        self.line_shift = .5 if corners else 0
        self.line_terminals = ({view["start"], view["goal"]} if view["mode"] == "gleisbau" else
                               set(view["labels"]) | set(view.get("plates", ())) if view["mode"] in ("numberlink", "contact")
                               else set())
        self.line_path = []

    def line_limit(self, node):
        return 1 if node in self.line_terminals else 2

    def line_point(self, node):
        left, top, step = self.route_geometry
        r, c = map(int, node.split(","))
        return left+(c+.5-self.line_shift)*step, top+(r+.5-self.line_shift)*step

    def line_position(self, event):
        """The place under the pointer and the exact position. The margin counts for the nearest place."""
        left, top, step = self.route_geometry
        rows, cols = self.line_size
        row = (self.canvas.canvasy(event.y)-top)/step+self.line_shift
        col = (self.canvas.canvasx(event.x)-left)/step+self.line_shift
        r, c = max(0, min(rows-1, int(row//1))), max(0, min(cols-1, int(col//1)))
        near = max(abs(row-r-.5), abs(col-c-.5)) < 1.1
        return (f"{r},{c}" if near or self.route_drag_active else None), (row, col)

    def line_link(self, a, b):
        return next((key for key in self.line_links[a] if key in self.line_links.get(b, ())), None)

    def start_line_drag(self, event):
        node, position = self.line_position(event)
        if node is None:
            return
        self.route_drag_active = True
        self.route_drag_before = self.capture_history()
        self.line_path = [node]
        self.line_pointer, self.line_rim = position, None
        self.line_moved = False
        self.line_tapped = None if self.is_track() else self.hit_route(event)
        # A drag that begins on a link includes that link, whichever way it goes.
        between = max(abs(value % 1-.5) for value in position) > INSIDE
        self.line_grip = self.line_tapped if between else None
        self.paint_routes()

    def drag_line(self, event):
        _, position = self.line_position(event)
        (y, x), (yy, xx) = self.line_pointer, position
        self.line_pointer = position
        before = list(self.line_path)
        # Fast pointers skip places, so follow the line between two events.
        parts = max(1, math.ceil(max(abs(yy-y), abs(xx-x))*8))
        for i in range(1, parts+1):
            self.follow_line(y+(yy-y)*i/parts, x+(xx-x)*i/parts)
        if self.line_path == before:
            return False
        self.line_moved = True
        return True

    def follow_line(self, y, x):
        """Enter a place only when the pointer is clearly inside, so grazing a neighbour changes nothing."""
        rows, cols = self.line_size
        r, c = max(0, min(rows-1, int(y//1))), max(0, min(cols-1, int(x//1)))
        inside = max(abs(y-r-.5), abs(x-c-.5)) <= INSIDE or not (0 <= y < rows and 0 <= x < cols)
        if self.line_grip is not None:
            if not inside:
                return
            ends = sorted(self.line_ends[self.line_grip],
                          key=lambda node: math.dist((r, c), tuple(map(int, node.split(",")))))
            self.line_path, self.line_grip = ends[::-1], None
        here = tuple(map(int, self.line_path[-1].split(",")))
        if (r, c) == here:
            self.line_rim = None
            return
        if not inside:
            self.line_rim = r, c
            return
        while here != (r, c):
            dr, dc = r-here[0], c-here[1]
            down, across = (here[0]+(dr > 0)-(dr < 0), here[1]), (here[0], here[1]+(dc > 0)-(dc < 0))
            if dr and dc:
                # A cut corner runs through the neighbour the pointer grazed.
                following = across if self.line_rim == across or self.line_rim != down and abs(dc) > abs(dr) else down
            else:
                following = down if dr else across
            if not self.extend_line(f"{following[0]},{following[1]}"):
                return
            here = following
        self.line_rim = None

    def extend_line(self, node):
        path = self.line_path
        closed = len(path) > 1 and path[0] == path[-1]
        if closed and node != path[-2]:
            # The loop is finished. Only dragging back opens it again.
            return False
        closing = not closed and node == path[0] and len(path) > 3 and self.puzzle.view["mode"] in LOOPS
        if node in path and not closing:
            # Dragging back takes up the last pieces. A line that meets itself is cut off there.
            del path[path.index(node)+1:]
            return True
        key = self.line_link(path[-1], node)
        if key is None:
            return False
        if not self.note_mode and not self.puzzle.givens.get(key):
            for end, earlier in ((path[-1], path[-2:-1]), (node, path[1:2] if closing else [])):
                links = {k for k in self.line_links[end] if self.puzzle.givens.get(k)}
                links |= {self.line_link(end, other) for other in earlier}
                if key in self.puzzle.givens or len(links) >= self.line_limit(end):
                    return False
        path.append(node)
        return True

    def line_side(self, node, key, links):
        """Number of links that hang on one side of a place."""
        seen, queue = {key}, [next(end for end in self.line_ends[key] if end != node)]
        while queue:
            for link in self.line_links[queue.pop()]:
                if link in links and link not in seen:
                    seen.add(link)
                    queue.extend(self.line_ends[link])
        return len(seen)

    def lay_line(self):
        """Lay the dragged path over the lines from before the drag. Older pieces give way to it."""
        path, givens = self.line_path, {key for key, value in self.puzzle.givens.items() if value}
        links = givens | {key for key, value in self.route_drag_before["values"].items() if value == "1"}
        steps = [self.line_link(a, b) for a, b in zip(path, path[1:])]
        lead = next((i for i, key in enumerate(steps) if key not in links), len(steps))
        if lead and path[0] not in self.line_terminals:
            loose = sum(key in links for key in self.line_links[path[0]]) == 1
            erased = set(steps[:lead])-givens
            if loose:
                # Dragging from a loose end back over its line takes that line up. The rest continues from there,
                # unless nothing is left to continue from.
                rest = [key for key in self.line_links[path[lead]] if key in links and key not in erased]
                if rest or path[lead] in self.line_terminals:
                    links, steps = links-erased, steps[lead:]
                elif lead > 1 or lead == len(steps):
                    links, steps = links-erased, []
            elif not self.is_track() and (lead > 1 or lead == len(steps)):
                links, steps = links-(set(steps)-givens), []
        fresh = set(steps)
        links |= fresh
        for node in path if steps else ():
            old = [key for key in self.line_links[node] if key in links and key not in fresh]
            old.sort(key=lambda key: (key in givens, self.line_side(node, key, links)))
            room = self.line_limit(node)-sum(key in fresh for key in self.line_links[node])
            links -= set(old[:max(0, len(old)-room)])-givens
        self.set_lines(links)

    def set_lines(self, links):
        self.updating = True
        for key, var in self.vars.items():
            value = "1" if key in links else ""
            if var.get() != value:
                var.set(value)
        if self.is_track():
            self.sync_track_notes(links)
        self.updating = False
        self.on_change()

    def finish_line_tap(self):
        """A tap without a drag toggles the nearest link."""
        if not self.line_moved and self.line_tapped is not None:
            variable = self.vars[self.line_tapped]
            variable.set("" if variable.get() else "1")

    def paint_line_pointer(self):
        """Show the place under the finger, which hides it on a phone."""
        if not self.route_drag_active or self.note_mode or not self.line_path:
            return
        x, y = self.line_point(self.line_path[-1])
        half = 11 if self.line_shift else self.route_geometry[2]/2-2
        draw = self.canvas.create_oval if self.line_shift else self.canvas.create_rectangle
        draw(x-half, y-half, x+half, y+half, fill="", outline=POINTER, width=4, tags=("route-mark", "line-pointer"))
