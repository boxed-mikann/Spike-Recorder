import socket
import struct
import numpy as np

UDP_IP = "127.0.0.1"
UDP_PORT = 5000

HEADER_FORMAT = "<4sBBBBIIQHH"
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)

SOURCE_NAMES = {
    1: "audio",
    2: "serial",
    3: "hid",
    4: "file",
}

sock = socket.socket(
    socket.AF_INET,
    socket.SOCK_DGRAM
)

sock.bind((UDP_IP, UDP_PORT))

print(
    f"Listening on {UDP_IP}:{UDP_PORT}, "
    f"header size={HEADER_SIZE}"
)

expected_sequence = None

while True:
    data, address = sock.recvfrom(65535)

    if len(data) < HEADER_SIZE:
        print("Short packet:", len(data))
        continue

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
    ) = struct.unpack_from(
        HEADER_FORMAT,
        data,
        0
    )

    if magic != b"BYB1":
        print("Unknown packet:", magic)
        continue

    if version != 1:
        print("Unsupported version:", version)
        continue

    if header_size != HEADER_SIZE:
        print(
            "Unexpected header size:",
            header_size
        )
        continue

    if sample_format != 1:
        print(
            "Unsupported sample format:",
            sample_format
        )
        continue

    expected_payload_bytes = (
        frame_count *
        channel_count *
        2
    )

    payload = data[header_size:]

    if len(payload) != expected_payload_bytes:
        print(
            "Payload size mismatch:",
            len(payload),
            expected_payload_bytes
        )
        continue

    if (
        expected_sequence is not None and
        sequence != expected_sequence
    ):
        print(
            f"Packet loss/reorder: "
            f"expected={expected_sequence} "
            f"received={sequence}"
        )

    expected_sequence = (sequence + 1) & 0xFFFFFFFF

    samples = np.frombuffer(
        payload,
        dtype="<i2"
    )

    samples = samples.reshape(
        frame_count,
        channel_count
    )

    source_name = SOURCE_NAMES.get(
        source_type,
        f"unknown({source_type})"
    )

    print(
        f"from={address} "
        f"source={source_name} "
        f"seq={sequence} "
        f"rate={sample_rate} "
        f"channels={channel_count} "
        f"frames={frame_count} "
        f"firstIndex={first_sample_index} "
        f"ch0First={samples[0, 0]} "
        f"ch0Last={samples[-1, 0]}"
    )

    if channel_count >= 2:
        print(
            f"  ch1First={samples[0, 1]} "
            f"ch1Last={samples[-1, 1]}"
        )