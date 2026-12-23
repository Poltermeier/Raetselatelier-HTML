"""Circular and three-by-three color-sequence boards."""
from secrets import randbits
from tkinter import ttk
from typing import NamedTuple

from .puzzle import Puzzle
from .sequence_game import ColorSequence, WIN_LENGTH
from .solver import Model

SEQUENCE_TITLES = {"farbfolge": "Farbfolge", "farbfolge-extrem": "Farbfolge Extrem"}



class Pad(NamedTuple):
    name: str
    color: str
    ink: str
    frequency: float
    flash: str


PADS = (
    Pad("Türkis", "#18c5b4", "#083a37", 261.63, "#83ffeb"),
    Pad("Orange", "#fa832b", "#4b2108", 329.63, "#ffd394"),
    Pad("Violett", "#ae74fa", "#291548", 392.00, "#ead0ff"),
    Pad("Pink", "#f264ac", "#4b0d35", 466.16, "#ffc0e1"),
    Pad("Blau", "#53a9ff", "#102650", 523.25, "#b6e2ff"),
    Pad("Limette", "#afce28", "#293609", 311.13, "#e9ff82"),
    Pad("Rot", "#f46154", "#4e1511", 369.99, "#ffb5a7"),
    Pad("Gelb", "#ffd22e", "#483104", 440.00, "#fff59d"),
    Pad("Schieferblau", "#8f9ace", "#1e274c", 587.33, "#d5deff"),
)
DIAL_CENTER = (170, 236)
DIAL_RADIUS = 102
DIAL_PAD_LENGTH, DIAL_PAD_DEPTH = 150, 94
ROUND_PAUSE = 1200
INPUT_FLASH = 175
SPEEDS = {"0.50×": .5, "0.75×": .75, "1×": 1, "1.25×": 1.25, "1.50×": 1.5, "2×": 2}
INK = "#233a32"
ERROR = "#943b34"


class SequenceUI:
    def configure_sequence_styles(self, style):
        for index, pad in enumerate(PADS):
            for lit, background in ((False, pad.color), (True, pad.flash)):
                name = self.sequence_pad_style(index, lit)
                style.configure(name, background=background, foreground=pad.ink, font=("Helvetica", 22, "bold"))
                style.map(name, background=[("active", background), ("disabled", background)],
                          foreground=[("disabled", pad.ink)])

    @staticmethod
    def sequence_pad_style(index, lit):
        return f"Sequence{index}{'Lit' if lit else 'Idle'}.TButton"

    def start_sequence(self, seed, variant):
        size = 3 if variant == "farbfolge-extrem" else 2
        rules = ("Merke dir die Felder, die nacheinander aufleuchten, und tippe sie in derselben Reihenfolge an. "
                 "Nach jeder richtigen Folge wächst sie um ein Feld und du bekommst einen Punkt. "
                 f"Mit einer richtigen Folge aus {WIN_LENGTH} Feldern gewinnst du. Beim Weiterspielen wird die nächste "
                 "gesamte Folge einmal langsamer gezeigt. "
                 "Im normalen Spiel endet die Partie beim ersten Fehler. Im Training kannst du jede Folge erneut abspielen.")
        view = {"kind": "sequence", "size": size}
        puzzle = Puzzle(variant, SEQUENCE_TITLES[variant], rules, Model({}, []), {}, {},
                        view, randbits(48) if seed is None else seed, "")
        self.load_puzzle(puzzle)

    def sequence_meta(self):
        layout = "4 Felder im Kreis" if self.puzzle.view["size"] == 2 else "3 × 3 Felder"
        return f"{layout} · Seed {self.puzzle.seed}"

    def render_sequence(self):
        size = self.puzzle.view["size"]
        self.sequence_game = ColorSequence(self.puzzle.seed, size * size)
        self.sequence_phase = "preview"
        self.sequence_lit = None
        self.sequence_slow_replay = False
        self.activity_controls = []
        self.sequence_buttons = []
        speed = getattr(self, "sequence_speed", "1×")
        self.sequence_training = False
        self.sequence_training_button = self.activity_button("Training starten", self.toggle_sequence_training,
                                                             100, 426, 158, height=39, style="TButton")
        speed_label = ttk.Label(self.canvas, text="Tempo", anchor="e")
        self.canvas.create_window(230, 426, window=speed_label, width=58)
        chooser = ttk.Combobox(self.canvas, values=list(SPEEDS), state="readonly")
        chooser.set(speed)
        chooser.bind("<<ComboboxSelected>>", lambda event: setattr(self, "sequence_speed", chooser.get()))
        self.extra_widgets.extend((speed_label, chooser))
        self.canvas.create_window(292, 426, window=chooser, width=62, height=39)
        if size == 2:
            x, y = DIAL_CENTER
            radius = DIAL_RADIUS
            bezel = 155
            self.canvas.create_oval(x - bezel, y - bezel, x + bezel, y + bezel,
                                    fill="#284840", outline="#18352f", width=2, tags=("sequence-dial",))
            hub = 49
            self.canvas.create_oval(x - hub, y - hub, x + hub, y + hub, fill="#e9f3ed", outline="#b3cfc3", width=2)
            self.sequence_score_text = self.canvas.create_text(x, y - 11, fill=INK, font=("Helvetica", 28, "bold"))
            self.canvas.create_text(x, y + 20, text="Punkte", fill=INK, font=("Helvetica", 10, "bold"))
            self.sequence_instruction = self.canvas.create_text(170, 39, fill=INK, font=("Helvetica", 11))
            length, depth = DIAL_PAD_LENGTH, DIAL_PAD_DEPTH
            pads = ((x, y - radius, length, depth), (x + radius, y, depth, length),
                    (x, y + radius, length, depth), (x - radius, y, depth, length))
        else:
            self.sequence_score_text = self.canvas.create_text(16, 18, anchor="nw", fill=INK, font=("Helvetica", 17, "bold"))
            self.sequence_instruction = self.canvas.create_text(16, 53, anchor="nw", fill=INK, font=("Helvetica", 11))
            gap = 10
            width = (308 - gap * (size - 1)) / size
            pads = tuple((16 + width / 2 + col * (width + gap), 82 + width / 2 + row * (width + gap), width, width)
                         for row in range(size) for col in range(size))
        for index, (x, y, width, height) in enumerate(pads):
            button = self.activity_button(
                str(index + 1), lambda i=index: self.choose_sequence_field(i), x, y,
                width, height=height, style=self.sequence_pad_style(index, False),
            )
            self.sequence_buttons.append(button)
            self.set_sequence_pad(button, index, False)
        self.activity_button("Neue Partie", lambda: self.start_sequence(None, self.puzzle.type_id),
                             170, 477, tags=("sequence-restart",))
        self.sequence_replay = self.activity_button("Folge wiederholen", self.replay_sequence, 170, 477, 190,
                                                    tags=("sequence-replay",))
        self.canvas.itemconfigure("sequence-replay", state="hidden")
        self.canvas.itemconfigure("sequence-restart", state="hidden")
        self.canvas.configure(scrollregion=(0, 0, 340, 505))
        self.update_sequence_status("Bereit · Runde 1 startet gleich")
        self.schedule_sequence(ROUND_PAUSE, lambda: self.show_sequence_step(0))

    def toggle_sequence_training(self):
        if self.busy or self.sequence_phase == "victory":
            return
        self.sequence_training = not self.sequence_training
        self.sequence_training_button.configure(text="Training beenden" if self.sequence_training else "Training starten")
        self.sequence_game = ColorSequence(self.puzzle.seed, self.puzzle.view["size"] ** 2,
                                           training=self.sequence_training)
        self.canvas.itemconfigure("sequence-restart", state="hidden")
        self.canvas.itemconfigure("sequence-replay", state="normal" if self.sequence_training else "hidden")
        self.replay_sequence()

    def replay_sequence(self, *, slow=False):
        if self.busy:
            return
        self.sequence_game.entered = 0
        self.sequence_phase = "preview"
        self.sequence_slow_replay = slow
        self.sequence_replay.configure(state="disabled")
        self.light_sequence_pad()
        self.update_sequence_status(f"Bereit · Runde {self.sequence_game.score + 1} startet gleich")
        self.schedule_sequence(ROUND_PAUSE, lambda: self.show_sequence_step(0))

    def set_sequence_pad(self, button, index, lit):
        button.configure(style=self.sequence_pad_style(index, lit))

    def sequence_playback_speed(self):
        return SPEEDS[getattr(self, "sequence_speed", "1×")] * (.6 if self.sequence_slow_replay else 1)

    def light_sequence_pad(self, index=None):
        if self.sequence_lit is not None:
            old = self.sequence_lit
            self.set_sequence_pad(self.sequence_buttons[old], old, False)
        self.sequence_lit = index
        if index is not None:
            self.set_sequence_pad(self.sequence_buttons[index], index, True)
            self.victory_sound.play(self.preferences["volume"], frequency=PADS[index].frequency,
                                    duration=min(.19, .23 / self.sequence_playback_speed()))

    def cancel_sequence_job(self):
        if getattr(self, "sequence_job", None) is not None:
            self.root.after_cancel(self.sequence_job)
        self.sequence_job = None

    def schedule_sequence(self, delay, callback):
        self.cancel_sequence_job()

        def advance():
            self.sequence_job = None
            if self.busy:
                self.schedule_sequence(100, callback)
            else:
                callback()

        self.sequence_job = self.root.after(delay, advance)

    def show_sequence_step(self, step):
        if step == len(self.sequence_game.pattern):
            self.sequence_phase = "answer"
            self.sequence_slow_replay = False
            self.sequence_replay.configure(state="normal")
            self.update_sequence_status(f"Du bist dran · 0 von {step} Feldern")
            return
        if step == 0:
            self.update_sequence_status(f"Schau zu · Runde {self.sequence_game.score + 1}")
        self.light_sequence_pad(self.sequence_game.pattern[step])
        self.schedule_sequence(round(310 / self.sequence_playback_speed()), lambda: self.pause_before_sequence_step(step + 1))

    def pause_before_sequence_step(self, step, delay=None):
        self.light_sequence_pad()
        if delay is None:
            delay = round(150 / self.sequence_playback_speed())
        self.schedule_sequence(delay, lambda: self.show_sequence_step(step))

    def choose_sequence_field(self, index):
        if self.busy or self.sequence_phase != "answer":
            return
        result = self.sequence_game.choose(index)
        self.light_sequence_pad(index)
        if result == "retry":
            self.replay_sequence()
            self.update_sequence_status("Falsches Feld · Folge wird wiederholt")
        elif result == "lost":
            self.sequence_phase = "finished"
            self.update_sequence_status("Partie beendet", finished=True)
            self.canvas.itemconfigure("sequence-restart", state="normal")
            self.schedule_sequence(180, self.light_sequence_pad)
        elif result == "won":
            self.sequence_replay.configure(state="disabled")
            self.sequence_phase = "victory"
            self.schedule_sequence(INPUT_FLASH, self.light_sequence_pad)
            self.show_sequence_victory()
        elif result == "round":
            self.sequence_replay.configure(state="disabled")
            self.sequence_phase = "preview"
            self.update_sequence_status(f"Richtig · Runde {self.sequence_game.score + 1} startet gleich")
            self.schedule_sequence(INPUT_FLASH, lambda: self.pause_before_sequence_step(0, ROUND_PAUSE - INPUT_FLASH))
        else:
            game = self.sequence_game
            self.update_sequence_status(f"Du bist dran · {game.entered} von {len(game.pattern)} Feldern")
            self.schedule_sequence(140, self.light_sequence_pad)

    def show_sequence_victory(self):
        extreme = self.puzzle.type_id == "farbfolge-extrem"
        title = "Fantastisch gespielt!" if extreme else "Farbfolge gewonnen!"
        message = ("Du hast dir 20 Signale auf neun Feldern gemerkt. Das ist eine außergewöhnliche Gedächtnisleistung!"
                   if extreme else "Du hast die ganze Folge mit 20 Feldern richtig wiederholt.")
        self.show_success(title=title, status=title,
                          explanation=f"{message} Wenn du weiterspielst, siehst du die nächste Folge einmal langsamer.",
                          continue_action=self.continue_sequence, on_dismiss=self.finish_sequence_victory)

    def continue_sequence(self):
        if not self.busy and self.sequence_phase == "victory":
            self.hide_success()
            self.replay_sequence(slow=True)

    def finish_sequence_victory(self):
        self.sequence_phase = "finished"
        self.update_sequence_status("Gewonnen!")
        self.canvas.itemconfigure("sequence-replay", state="hidden")
        self.canvas.itemconfigure("sequence-restart", state="normal")

    def update_sequence_status(self, message, *, finished=False):
        prefix = "Erreichter Punktestand" if finished else "Punktestand"
        score = f"{prefix}: {self.sequence_game.score}"
        color = ERROR if finished else INK
        board_score = str(self.sequence_game.score) if self.puzzle.view["size"] == 2 else score
        self.canvas.itemconfigure(self.sequence_score_text, text=board_score, fill=color)
        self.canvas.itemconfigure(self.sequence_instruction, text=message, fill=color)
        self.status.configure(text=f"{score} · {message}", foreground=color)
