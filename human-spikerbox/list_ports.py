from serial.tools import list_ports

for port in list_ports.comports():
    print(
        f"Port: {port.device}",
        f"Name: {port.description}",
        f"VID:PID: {port.vid}:{port.pid}"
    )