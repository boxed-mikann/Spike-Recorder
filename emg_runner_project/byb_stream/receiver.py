from __future__ import annotations
from dataclasses import dataclass
import queue
import socket
import threading
from typing import Optional
from .protocol import PacketDecodeError, SignalPacket, decode_packet

@dataclass(frozen=True)
class ReceiverStats:
    received_packets: int
    lost_packets: int
    invalid_packets: int
    queue_drops: int

class SignalReceiver:
    def __init__(self, host: str = "127.0.0.1", port: int = 5000, queue_size: int = 512):
        self.host, self.port = host, port
        self._queue: queue.Queue[SignalPacket] = queue.Queue(maxsize=queue_size)
        self._socket: Optional[socket.socket] = None
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._expected_sequence: Optional[int] = None
        self._received = self._lost = self._invalid = self._drops = 0

    @property
    def stats(self) -> ReceiverStats:
        return ReceiverStats(self._received, self._lost, self._invalid, self._drops)

    def start(self) -> None:
        if self._thread is not None:
            return
        self._stop_event.clear()
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._socket.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
        self._socket.settimeout(0.2)
        self._socket.bind((self.host, self.port))
        self._thread = threading.Thread(target=self._loop, name="BYB-UDP-Receiver", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=1.0)
            self._thread = None
        if self._socket is not None:
            self._socket.close()
            self._socket = None

    def get(self, timeout: Optional[float] = None) -> SignalPacket:
        return self._queue.get(timeout=timeout)

    def get_nowait(self) -> SignalPacket:
        return self._queue.get_nowait()

    def drain(self) -> list[SignalPacket]:
        result = []
        while True:
            try:
                result.append(self._queue.get_nowait())
            except queue.Empty:
                return result

    def __enter__(self):
        self.start(); return self

    def __exit__(self, exc_type, exc, tb):
        self.stop()

    def _loop(self) -> None:
        assert self._socket is not None
        while not self._stop_event.is_set():
            try:
                data, _ = self._socket.recvfrom(65535)
            except socket.timeout:
                continue
            except OSError:
                break
            try:
                packet = decode_packet(data)
            except PacketDecodeError:
                self._invalid += 1
                continue
            if self._expected_sequence is not None:
                difference = (packet.sequence - self._expected_sequence) & 0xFFFFFFFF
                if 0 < difference < 0x80000000:
                    self._lost += difference
            self._expected_sequence = (packet.sequence + 1) & 0xFFFFFFFF
            self._received += 1
            try:
                self._queue.put_nowait(packet)
            except queue.Full:
                try: self._queue.get_nowait()
                except queue.Empty: pass
                self._drops += 1
                try: self._queue.put_nowait(packet)
                except queue.Full: pass
