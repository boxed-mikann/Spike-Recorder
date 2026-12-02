import serial
from serial.tools import list_ports

for port in list_ports.comports():
    print(port.device, port.description)

port_name = input("COMポートを入力してください (例: COM5): ").strip()

try:
    with serial.Serial(port_name, 500000, timeout=1) as ser:
        print("接続しました。Ctrl+Cで終了します。")

        while True:
            data = ser.read(256)
            if data:
                print(f"{len(data)} bytes: {data[:64].hex(' ')}")

except KeyboardInterrupt:
    print("\n終了しました。")
except serial.SerialException as e:
    print(f"シリアル通信エラー: {e}")