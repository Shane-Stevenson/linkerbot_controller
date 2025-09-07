import threading, queue, time
from enum import Enum, auto
from queue import Queue, Empty

from RobotHand import RobotHand07

from dataclasses import dataclass

class MessageType(Enum):
    WRITE_REGISTER  = auto()
    READ_REGISTER   = auto()

@dataclass(frozen=True)
class Message:
    type: MessageType
    payload: list

class RobotWorker(threading.Thread):
    def __init__(self, robot_hand):
        super().__init__()
        self.cmd_q = queue.Queue(maxsize=512)     # GUI -> worker
        self.evt_q = queue.Queue(maxsize=2048)    # worker -> GUI
        self.robot_hand = robot_hand

        self.stop_event = threading.Event()

        self._dispatch = {
            MessageType.WRITE_REGISTER: self.robot_hand.write_register,
            MessageType.READ_REGISTER: self.robot_hand.read_register,
        }

    def run(self):
        while not self.stop_event.is_set():
            try:
                msg: Message = self.cmd_q.get(timeout=0.05)
            except Empty:
                continue
            try:
                if msg.type == MessageType.WRITE_REGISTER:
                    self._dispatch[msg.type](*msg.payload)
                if msg.type == MessageType.READ_REGISTER:
                    self.evt_q.put(self._dispatch[msg.type](*msg.payload))
            except Exception as e:
                print("failed to call robot hand set or read: ", e)
    
            