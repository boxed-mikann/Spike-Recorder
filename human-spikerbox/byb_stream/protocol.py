from __future__ import annotations

from dataclasses import dataclass
import struct

import numpy as np


HEADER_FORMAT = "<4sBBBBIIQHH"
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)
MAGIC = b"BYB1"

SOURCE_NAMES = {
    1: "audio",
    2: "serial",
    3: "hid",
    4: "file",
}


@dataclass(frozen=True)
class SignalPacket:
    version: int
    source_type: int
    channel_count: int
    sample_format: int
    sample_rate: int
    sequence: int
    first_sample_index: int
    frame_count: int
    samples: np.ndarray

    @property
    def source_name(self) -> str:
        return SOURCE_NAMES.get(
            self.source_type,
            f"unknown-{self.source_type}",
        )


class PacketDecodeError(ValueError):
    pass


def decode_packet(data: bytes) -> SignalPacket:
    if len(data) < HEADER_SIZE:
        raise PacketDecodeError(
            f"Packet too short: {len(data)} bytes"
        )

    (
        magic,
        version,
        source_type,
        channel_count,
        sample_format,
        sample_rate,
        sequence,
        first_sample_index,
        frame_count,
        header_size,
    ) = struct.unpack_from(HEADER_FORMAT, data, 0)

    if magic != MAGIC:
        raise PacketDecodeError(
            f"Invalid magic: {magic!r}"
        )

    if version != 1:
        raise PacketDecodeError(
            f"Unsupported version: {version}"
        )

    if header_size != HEADER_SIZE:
        raise PacketDecodeError(
            f"Header size mismatch: "
            f"{header_size} != {HEADER_SIZE}"
        )

    if sample_format != 1:
        raise PacketDecodeError(
            f"Unsupported sample format: "
            f"{sample_format}"
        )

    if channel_count < 1:
        raise PacketDecodeError(
            "Channel count must be positive"
        )

    expected_sample_count = (
        frame_count * channel_count
    )
    expected_payload_size = (
        expected_sample_count *
        np.dtype("<i2").itemsize
    )

    payload = data[header_size:]

    if len(payload) != expected_payload_size:
        raise PacketDecodeError(
            f"Payload size mismatch: "
            f"{len(payload)} != "
            f"{expected_payload_size}"
        )

    samples = np.frombuffer(
        payload,
        dtype="<i2",
    ).reshape(frame_count, channel_count)

    # recvfromのバッファは次回受信で再利用され得るため、
    # ライブラリ外へ渡す配列はコピーして独立させる。
    samples = samples.copy()

    return SignalPacket(
        version=version,
        source_type=source_type,
        channel_count=channel_count,
        sample_format=sample_format,
        sample_rate=sample_rate,
        sequence=sequence,
        first_sample_index=first_sample_index,
        frame_count=frame_count,
        samples=samples,
    )