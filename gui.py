import yaml
from queue import Empty
from pathlib import Path

from RobotHand import RobotHand07, Register
from RobotWorker import Message, MessageType

import tkinter as tk
from tkinter import ttk, simpledialog, messagebox

JOINTS = [
    ("Thumb Pitch", 0, Register.THUMB_PITCH),
    ("Thumb Yaw",   0, Register.THUMB_YAW),
    ("Thumb Roll",  0, Register.THUMB_ROLL),
    ("Index Pitch", 0, Register.INDEX_PITCH),
    ("Middle Pitch",0, Register.MIDDLE_PITCH),
    ("Ring Pitch",  0, Register.RING_PITCH),
    ("Little Pitch",0, Register.LITTLE_PITCH),
]

class HandSliders(tk.Tk):
    def __init__(self, cmd_q, evt_q, positions_yaml):
        super().__init__()
        self.title("Robot Hand — Sliders (no I/O)")
        self.geometry("720x320")
        self.resizable(True, False)

        self.cmd_q = cmd_q
        self.evt_q = evt_q

        self.positions_yaml = Path(positions_yaml)

        self.vars = {}
        self.value_labels = {}
        self.name_to_register = {}

        # Make the slider column expand
        self.grid_columnconfigure(1, weight=1)

        for row, (name, default, register) in enumerate(JOINTS):
            ttk.Label(self, text=name).grid(row=row, column=0, sticky="w", padx=12, pady=6)

            var = tk.DoubleVar(value=default)
            self.vars[name] = var

            self.name_to_register[name] = register

            # Slider: 0..180 degrees (adjust as you like)
            slider = ttk.Scale(
                self, from_=0, to=255, orient="horizontal", variable=var,
                command=lambda v, key=name, reg=register: self._on_change(key, float(v), reg)
            )
            slider.grid(row=row, column=1, sticky="ew", padx=12)

            # Value label
            lbl = ttk.Label(self, width=6, anchor="e", text=f"{default:.0f}")
            lbl.grid(row=row, column=2, sticky="e", padx=12)
            self.value_labels[name] = lbl
            
            slider.set(255)

        # Buttons
        btns = ttk.Frame(self)
        btns.grid(row=len(JOINTS), column=0, columnspan=3, pady=(12, 8), padx=12, sticky="ew")
        ttk.Button(btns, text="Reset to 255", command=self.reset).pack(side="left")
        ttk.Button(btns, text="Quit", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="Save position", command=self._ask_and_save_pos).pack(side="left")
        ttk.Button(btns, text="load_position", command=self._ask_and_load_pos).pack(side="left")

    def _on_change(self, key: str, value: float, register):
        self.value_labels[key].config(text=f"{value:.0f}")
        self.cmd_q.put(Message(MessageType.WRITE_REGISTER, [register, value]))

    def reset(self):
        for name, var in self.vars.items():
            var.set(255)
            self.value_labels[name].config(text="255")
            self._on_change(name, var.get(), self.name_to_register[name])

    def _ask_and_save_pos(self):
        position_name = simpledialog.askstring("Save position", "Name this position:")
        if position_name is None:
            messagebox.showwarning("Invalid name", "Please enter a non-empty name.")
            return
        position_name = position_name.strip()
        position = {}
        for _, (joint_name, default, register) in enumerate(JOINTS):
            self.cmd_q.put(Message(MessageType.READ_REGISTER, [register]))
            try:
                position[joint_name] = self.evt_q.get()
            except Empty:
                print(f"Event queue did not get populated with {joint_name} position during save")

        # self._upsert_position(position_name, position)

        existing = {"positions": {}}

        with open(self.positions_yaml, "r", encoding="utf-8") as f:
            docs = list(yaml.safe_load_all(f))
        for doc in docs:
            if not doc:
                continue
            pos = doc.get("positions") if isinstance(doc, dict) else None
            if isinstance(pos, dict):
                existing["positions"].update(pos)

        existing["positions"][position_name] = position

        tmp = self.positions_yaml.with_suffix(self.positions_yaml.suffix + ".tmp")
        with tmp.open("w", encoding="utf-8") as f:
            yaml.safe_dump(existing, f, sort_keys=False, indent=2, allow_unicode=True)
        tmp.replace(self.positions_yaml)

    def _ask_and_load_pos(self):
        position_name = simpledialog.askstring("Save position", "Name this position:")
        if position_name is None:
            return
        position_name = position_name.strip()
        with open(self.positions_yaml, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            position = data["positions"][position_name]
        for _, (joint_name, default, register) in enumerate(JOINTS):
            self.cmd_q.put(Message(MessageType.WRITE_REGISTER, [register, position[joint_name]]))
            self.vars[joint_name].set(position[joint_name])
            self.value_labels[joint_name].config(text=position[joint_name])

    def upsert_position(path: str | Path, name: str, pose: dict) -> None:
        """Read positions.yaml, merge/update pose by name, and write back."""
        path = Path(path)
        existing = {"positions": {}}

        if path.exists() and path.stat().st_size > 0:
            with path.open("r", encoding="utf-8") as f:
                docs = list(yaml.safe_load_all(f))
            for doc in docs:
                if not doc:
                    continue
                pos = doc.get("positions") if isinstance(doc, dict) else None
                if isinstance(pos, dict):
                    existing["positions"].update(pos)

        existing["positions"][name] = pose

        tmp = path.with_suffix(path.suffix + ".tmp")
        with tmp.open("w", encoding="utf-8") as f:
            yaml.safe_dump(existing, f, sort_keys=False, indent=2, allow_unicode=True)
        tmp.replace(path)