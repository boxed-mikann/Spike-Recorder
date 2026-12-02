from byb_stream import SignalReceiver

receiver = SignalReceiver(port=5000)
receiver.start()

packet = receiver.get()
print(packet.sample_rate)
print(packet.samples.shape)

receiver.stop()