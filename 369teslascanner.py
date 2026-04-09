import MetaTrader5 as mt5
import requests
import time
import threading
import sys
import winsound
from datetime import datetime
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QLabel, 
                             QComboBox, QTableWidget, QTableWidgetItem, 
                             QPushButton, QHBoxLayout, QHeaderView)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QColor, QBrush

# --- SYSTEM CONFIGURATION ---
TELEGRAM_TOKEN = "8789880781:AAHPC2pEJK7OMQTiOf6cRo4brfmhd7K9eDk"
CHAT_ID = "5711650116"
TESLA_BLUE = "#00BFFF"

# Full Tesla Theory Node Designations
TESLA_THEORY = {
    1: {"name": "1: THE ORIGIN (MIND)", "emoji": "◆"},
    2: {"name": "2: THE POLARITY (BODY)", "emoji": "◆"},
    3: {"name": "3: THE SOURCE (PIVOT)", "emoji": "🔵"}, 
    4: {"name": "4: THE STABILITY (EARTH)", "emoji": "◆"},
    5: {"name": "5: THE EXPANSION (VOID)", "emoji": "◆"},
    6: {"name": "6: THE ACTIVATION (FORCE)", "emoji": "🔥"}, 
    7: {"name": "7: THE VIBRATION (OSCILLATION)", "emoji": "◆"},
    8: {"name": "8: THE INFINITY (STRUCTURE)", "emoji": "◆"},
    9: {"name": "9: THE COMPLETION (DIVINE)", "emoji": "👑"}
}

def play_tesla_alert(bias):
    """Directional Audio Frequencies."""
    try:
        freq = 1300 if bias == "BULLISH" else 600 if bias == "BEARISH" else 900
        winsound.Beep(freq, 800) 
    except:
        pass

class ScannerThread(QThread):
    signal_update = pyqtSignal(str, str, str, str) 
    spin_control = pyqtSignal(bool)

    def __init__(self, symbol):
        super().__init__()
        self.symbol = symbol
        self._is_running = True

    def stop(self):
        self._is_running = False

    def detect_patterns(self):
        """Candlestick Logic synced with MT5 M1 Frequency."""
        rates = mt5.copy_rates_from_pos(self.symbol, mt5.TIMEFRAME_M1, 0, 10)
        if rates is None or len(rates) < 5: 
            return "SYNCING", "WAIT", "Accessing Data Stream...", "⚪"

        c2, c3, c4 = rates[-2], rates[-3], rates[-4]
        body2 = abs(c2['close'] - c2['open'])
        wick_h2 = c2['high'] - max(c2['open'], c2['close'])
        wick_l2 = min(c2['open'], c2['close']) - c2['low']
        range2 = c2['high'] - c2['low']
        
        # Pattern Triggers
        if wick_l2 > body2 * 2 and body2 > 0: return "PIN BAR", "BULLISH", "Low Rejection", "🟢"
        if wick_h2 > body2 * 2 and body2 > 0: return "PIN BAR", "BEARISH", "High Rejection", "🔴"
        
        # Trinity Star Logic
        if c4['close'] < c4['open'] and abs(c3['close'] - c3['open']) < (abs(c4['close'] - c4['open']) * 0.4):
            if c2['close'] > c2['open']: return "MORNING STAR", "BULLISH", "Trinity Up", "🟢"
        if c4['close'] > c4['open'] and abs(c3['close'] - c3['open']) < (abs(c4['close'] - c4['open']) * 0.4):
            if c2['close'] < c2['open']: return "EVENING STAR", "BEARISH", "Trinity Down", "🔴"
            
        if range2 > 0 and body2 <= range2 * 0.1: return "DOJI", "NEUTRAL", "Zero-Point Balance", "⚪"

        return "CANDLE", "NEUTRAL", "Observing Flow", "⚪"

    def run(self):
        if not mt5.initialize():
            self.signal_update.emit(datetime.now().strftime("%H:%M"), "ERR", "MT5 Terminal Not Found", "NEUTRAL")
            return

        # Ensure symbol is visible in Market Watch
        mt5.symbol_select(self.symbol, True)

        while self._is_running:
            tick = mt5.symbol_info_tick(self.symbol)
            if tick:
                price = tick.bid
                # Digital Root (3-6-9 calculation)
                price_str = "{:.5f}".format(price).replace('.', '').replace('0', '')
                root = sum(int(d) for d in price_str) % 9 or 9
                
                pattern, bias, reason, b_emoji = self.detect_patterns()
                node = TESLA_THEORY.get(root, {"emoji": "?", "name": "UNKNOWN NODE"})
                
                # Update UI
                timestamp = datetime.now().strftime("%H:%M:%S")
                self.signal_update.emit(timestamp, 
                                        f"{node['emoji']} {node['name']}", 
                                        f"{b_emoji} {pattern} | {reason} @ {price}", bias)
                
                # Signal Logic: Nodes 3, 6, 9
                if root in [3, 6, 9]:
                    self.spin_control.emit(True)
                    threading.Thread(target=play_tesla_alert, args=(bias,), daemon=True).start()
                    
                    telegram_text = (f"⚡ *LEEDON'S LAW Fx*\nASSET: {self.symbol}\n"
                                     f"THEORY: {node['name']}\nSIGNAL: {pattern}\n"
                                     f"BIAS: {bias}\nPRICE: {price}")
                    try:
                        requests.post(f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage", 
                                      data={"chat_id": CHAT_ID, "text": telegram_text, "parse_mode": "Markdown"}, timeout=2)
                    except: pass
                else:
                    self.spin_control.emit(False)

            # Sleep Logic (Responsive to Stop button)
            for _ in range(30):
                if not self._is_running: break
                time.sleep(1)
        
        mt5.shutdown()

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.scanner = None
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("LEEDON'S LAW Fx - Tesla Theory Terminal")
        self.setMinimumSize(1000, 700)
        self.setStyleSheet(f"QWidget {{ background-color: #000; color: {TESLA_BLUE}; font-family: 'Consolas'; }}")
        
        layout = QVBoxLayout()
        header = QLabel("LEEDON'S LAW Fx")
        header.setStyleSheet("font-size: 40px; font-weight: bold; margin-top: 10px;")
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(header)

        # Control Panel
        ctrl_layout = QHBoxLayout()
        self.asset_box = QComboBox()
        self.asset_box.addItems(["XAUUSD", "EURUSD", "GBPUSD", "BTCUSD", "USDJPY"])
        self.asset_box.setStyleSheet(f"background: #111; border: 1px solid {TESLA_BLUE}; padding: 8px; font-size: 14px;")
        
        self.start_btn = QPushButton("START CIRCUIT")
        self.start_btn.setStyleSheet("background: #004400; color: white; padding: 10px; font-weight: bold;")
        self.start_btn.clicked.connect(self.start_system)

        self.stop_btn = QPushButton("STOP CIRCUIT")
        self.stop_btn.setStyleSheet("background: #440000; color: white; padding: 10px; font-weight: bold;")
        self.stop_btn.clicked.connect(self.stop_system)
        self.stop_btn.setEnabled(False)

        ctrl_layout.addWidget(self.asset_box)
        ctrl_layout.addWidget(self.start_btn)
        ctrl_layout.addWidget(self.stop_btn)
        layout.addLayout(ctrl_layout)

        self.status_label = QLabel("STATUS: IDLE")
        self.status_label.setStyleSheet(f"color: {TESLA_BLUE}; font-size: 12px; margin: 5px;")
        layout.addWidget(self.status_label)

        # Table
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(['TIME', 'NODE', 'DESIGNATION', 'ISOLATED ANALYSIS'])
        self.table.setStyleSheet(f"QHeaderView::section {{ background-color: #111; color: {TESLA_BLUE}; }}")
        self.table.setWordWrap(True)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(1, 120)
        self.table.setColumnWidth(2, 240)
        layout.addWidget(self.table)

        self.setLayout(layout)

    def start_system(self):
        self.table.setRowCount(0)
        symbol = self.asset_box.currentText()
        self.scanner = ScannerThread(symbol)
        self.scanner.signal_update.connect(self.update_log)
        self.scanner.spin_control.connect(self.handle_spin)
        self.scanner.start()
        
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.asset_box.setEnabled(False)

    def stop_system(self):
        if self.scanner:
            self.scanner.stop()
            self.scanner.wait()
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.asset_box.setEnabled(True)
        self.status_label.setText("STATUS: IDLE")

    def update_log(self, t, e, m, bias):
        row = self.table.rowCount()
        self.table.insertRow(row)
        
        emoji = ""
        node_number = ""
        designation_text = e
        if " " in e:
            emoji, rest = e.split(" ", 1)
            if ":" in rest:
                node_number_raw, rest_text = rest.split(":", 1)
                node_number = node_number_raw.strip()
                designation_text = rest_text.strip()
                if "(" in designation_text and designation_text.endswith(")"):
                    title, alias = designation_text.split("(", 1)
                    designation_text = f"{title.strip()}\n({alias.strip().rstrip(')')})"
        
        time_item = QTableWidgetItem(t)
        node_item = QTableWidgetItem(f"{emoji} {node_number}" if node_number else e)
        designation_item = QTableWidgetItem(designation_text)
        message_item = QTableWidgetItem(m)
        bg = QColor(0, 40, 0) if bias == "BULLISH" else QColor(60, 0, 0) if bias == "BEARISH" else QColor(20, 20, 20)
        
        for item in [time_item, node_item, designation_item, message_item]:
            item.setBackground(QBrush(bg))
            item.setForeground(QBrush(QColor("white")))
            item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        
        self.table.setItem(row, 0, time_item)
        self.table.setItem(row, 1, node_item)
        self.table.setItem(row, 2, designation_item)
        self.table.setItem(row, 3, message_item)
        self.table.resizeRowToContents(row)
        self.table.scrollToBottom()

    def handle_spin(self, active):
        self.status_label.setText("STATUS: ⚡ ACTIVE NODE DETECTED" if active else "STATUS: SCANNING FLOW")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())