from __future__ import annotations

from collections import deque
import queue
import socket
import threading
from typing import Optional

from .protocol import (
    PacketDecodeError,
    SignalPacket,
    decode_packet,
)


class SignalReceiver:
    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 5000,
        queue_size: int = 256,
    ) -> None:
        self.host = host
        self.port = port

        self._queue: queue.Queue[SignalPacket] = (
            queue.Queue(maxsize=queue_size)
        )

        self._socket: Optional[socket.socket] = None
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

        self._expected_sequence: Optional[int] = None

        self.received_packets = 0
        self.lost_packets = 0
        self.invalid_packets = 0
        self.queue_drops = 0

    def start(self) -> None:
        if self._thread is not None:
            return

        self._stop_event.clear()

        self._socket = socket.socket(
            socket.AF_INET,
            socket.SOCK_DGRAM,
        )

        # 終了要求を定期的に確認できるようにする。
        self._socket.settimeout(0.2)
        self._socket.bind((self.host, self.port))

        self._thread = threading.Thread(
            target=self._receive_loop,
            name="BYB-UDP-Receiver",
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()

        if self._thread is not None:
            self._thread.join(timeout=1.0)
            self._thread = None

        if self._socket is not None:
            self._socket.close()
            self._socket = None

    def get(
        self,
        timeout: Optional[float] = None,
    ) -> SignalPacket:
        return self._queue.get(timeout=timeout)

    def get_nowait(self) -> SignalPacket:
        return self._queue.get_nowait()

    def drain(self) -> listpackets: list[SignalPacket] = []

        while True:
            try:
                packets.append(self._queue.get_nowait())
            except queue.Empty:
                return packets

    def _receive_loop(self) -> None:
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
                self.invalid_packets += 1
                continue

            self._update_sequence(packet.sequence)
            self.received_packets += 1

            try:
                self._queue.put_nowait(packet)
            except queue.Full:
                # リアルタイム用途では古いデータを処理し続けるより、
                # 最古を捨てて最新へ追いつく方が適切。
                try:
                    self._queue.get_nowait()
                except queue.Empty:
                    pass

                self.queue_drops += 1

                try:
                    self._queue.put_nowait(packet)
                except queue.Full:
                    pass

    def _update_sequence(
        self,
        sequence: int,
    ) -> None:
        if self._expected_sequence is not None:
            difference = (
                sequence - self._expected_sequence
            ) & 0xFFFFFFFF

            # differenceが小さい正数なら欠落と判断。
            # 非常に大きい場合は並べ替え・再起動の可能性がある。
            if 0 < difference < 0x80000000:
                self.lost_packets += difference

        self._expected_sequence = (
            sequence + 1
        ) & 0xFFFFFFFF