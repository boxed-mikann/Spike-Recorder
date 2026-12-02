from __future__ import annotations
import sys
from collections import deque
import numpy as np
import pyqtgraph as pg
from PySide6 import QtCore, QtWidgets
from byb_stream import SignalReceiver, SignalPipeline, SlidingFeatureExtractor

class Viewer(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("BYB EMG Waveform Viewer"); self.resize(1100, 800)
        self.receiver=SignalReceiver(); self.receiver.start(); self.rate=None; self.channels=None
        self.pipeline=None; self.extractor=None; self.seconds=5; self.channel=0
        self.raw=deque(); self.centered=deque(); self.envelope=deque(); self.total=0; self.latest=None
        central=QtWidgets.QWidget(); self.setCentralWidget(central); layout=QtWidgets.QVBoxLayout(central)
        self.info=QtWidgets.QLabel("Waiting for UDP on 127.0.0.1:5000"); layout.addWidget(self.info)
        self.plot=pg.GraphicsLayoutWidget(); layout.addWidget(self.plot)
        self.raw_plot=self.plot.addPlot(title="Spike Recorder output"); self.raw_curve=self.raw_plot.plot(pen='c')
        self.plot.nextRow(); self.center_plot=self.plot.addPlot(title="Offset removed"); self.center_curve=self.center_plot.plot(pen='y')
        self.plot.nextRow(); self.env_plot=self.plot.addPlot(title="Full-wave rectified + 50 ms moving average"); self.env_curve=self.env_plot.plot(pen='m')
        self.timer=QtCore.QTimer(self); self.timer.timeout.connect(self.update_data); self.timer.start(30)

    def reset(self, packet):
        self.rate=packet.sample_rate; self.channels=packet.channel_count
        self.pipeline=SignalPipeline(self.rate,self.channels); self.extractor=SlidingFeatureExtractor(self.rate,self.channels)
        maxlen=self.rate*self.seconds
        self.raw=deque(maxlen=maxlen); self.centered=deque(maxlen=maxlen); self.envelope=deque(maxlen=maxlen); self.latest=None

    def update_data(self):
        for p in self.receiver.drain():
            if self.rate != p.sample_rate or self.channels != p.channel_count: self.reset(p)
            c, _, e=self.pipeline.transform(p.samples)
            self.raw.extend(p.samples[:,self.channel]); self.centered.extend(c[:,self.channel]); self.envelope.extend(e[:,self.channel])
            fs=self.extractor.add(p.samples,p.first_sample_index)
            if fs: self.latest=fs[-1]
        if not self.raw: return
        stride=max(1,len(self.raw)//3000)
        self.raw_curve.setData(np.asarray(self.raw)[::stride]); self.center_curve.setData(np.asarray(self.centered)[::stride]); self.env_curve.setData(np.asarray(self.envelope)[::stride])
        st=self.receiver.stats; feature=""
        if self.latest is not None:
            feature=(f" RMS={self.latest.rms[self.channel]:.1f} MAV={self.latest.mav[self.channel]:.1f} "
                     f"VAR={self.latest.variance[self.channel]:.1f} WL={self.latest.waveform_length[self.channel]:.1f}")
        self.info.setText(f"rate={self.rate} Hz channels={self.channels} received={st.received_packets} lost={st.lost_packets}{feature}")

    def closeEvent(self,event): self.receiver.stop(); event.accept()

def main():
    app=QtWidgets.QApplication(sys.argv); w=Viewer(); w.show(); sys.exit(app.exec())
if __name__ == '__main__': main()
