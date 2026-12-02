from __future__ import annotations
from dataclasses import dataclass
import struct
import numpy as np

HEADER_FORMAT = "<4sBBBBIIQHH"
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)
MAGIC = b"BYB1"
SOURCE_NAMES = {1: "audio", 2: "serial", 3: "hid", 4: "file"}

class PacketDecodeError(ValueError):
    pass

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
        return SOURCE_NAMES.get(self.source_type, f"unknown-{self.source_type}")

def decode_packet(data: bytes) -> SignalPacket:
    if len(data) < HEADER_SIZE:
        raise PacketDecodeError(f"Packet too short: {len(data)} bytes")
    fields = struct.unpack_from(HEADER_FORMAT, data, 0)
    magic, version, source_type, channel_count, sample_format, sample_rate, sequence, first_index, frame_count, header_size = fields
    if magic != MAGIC:
        raise PacketDecodeError(f"Invalid magic: {magic!r}")
    if version != 1:
        raise PacketDecodeError(f"Unsupported version: {version}")
    if header_size != HEADER_SIZE:
        raise PacketDecodeError(f"Header size mismatch: {header_size} != {HEADER_SIZE}")
    if sample_format != 1:
        raise PacketDecodeError(f"Unsupported sample format: {sample_format}")
    if channel_count < 1 or sample_rate < 1:
        raise PacketDecodeError("Invalid channel count or sample rate")
    payload = data[header_size:]
    expected = frame_count * channel_count * 2
    if len(payload) != expected:
        raise PacketDecodeError(f"Payload size mismatch: {len(payload)} != {expected}")
    samples = np.frombuffer(payload, dtype="<i2").reshape(frame_count, channel_count).copy()
    return SignalPacket(version, source_type, channel_count, sample_format, sample_rate,
                        sequence, first_index, frame_count, samples)
