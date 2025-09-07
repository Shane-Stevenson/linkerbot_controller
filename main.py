from gui import HandSliders
from RobotHand import RobotHand07, Register
from RobotWorker import RobotWorker, Message, MessageType

if __name__ == "__main__":
    RIGHT_HAND=0x27
    hand = RobotHand07('/dev/ttyUSB2', RIGHT_HAND)

    worker = RobotWorker(hand)

    worker.start()
    # worker.cmd_q.put(Message(MessageType.WRITE_REGISTER, [Register.LITTLE_PITCH, 0]))
    # worker.cmd_q.put(Message(MessageType.WRITE_REGISTER, [Register.LITTLE_PITCH, 0]))
    # worker.cmd_q.put(Message(MessageType.WRITE_REGISTER, [Register.RING_PITCH, 80]))
    # worker.cmd_q.put(Message(MessageType.WRITE_REGISTER, [Register.MIDDLE_PITCH, 150]))
    # worker.cmd_q.put(Message(MessageType.WRITE_REGISTER, [Register.INDEX_PITCH, 200]))

    app = HandSliders(worker.cmd_q, worker.evt_q, "hand.yaml")
    app.mainloop()

    worker.stop_event.set()
    worker.join()

