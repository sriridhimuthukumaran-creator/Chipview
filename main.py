import sys, math, random
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QTreeWidget, QTreeWidgetItem, QSplitter, QFileDialog, QLabel,
    QFrame, QTextEdit, QStatusBar, QTabWidget, QTableWidget,
    QTableWidgetItem, QHeaderView, QMessageBox, QScrollArea, QLineEdit
)
from PySide6.QtCore import Qt, QPointF, QRectF, QEvent, Signal
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont, QAction,
    QLinearGradient, QPainterPath, QTransform, QWheelEvent,
    QMouseEvent, QFontMetrics
)
from parser import VerilogParser, Module

# ── Palette ────────────────────────────────────────────────────────────────────
C = {
    'bg':         QColor("#0a0e17"),       # very dark canvas bg
    'grid':       QColor("#ffffff05"),     # barely visible grid
    'grid2':      QColor("#ffffff0a"),     # coarse grid, still subtle
    'chip_bg':    QColor("#0d1520"),       # chip body
    'chip_border':QColor("#3a7bd5"),       # chip boundary — calm blue
    'header':     QColor("#3a7bd5"),
    'mod_bg':     QColor("#111e2e"),
    'mod_border': QColor("#3a7bd5"),
    'mod_sel':    QColor("#ffffff"),
    'hard_bg':    QColor("#1a1200"),
    'hard_border':QColor("#c8960c"),       # amber, visible on dark
    'hard_fill':  QColor("#c8960c44"),
    'wire':       QColor("#3a7bd533"),
    'wire_hi':    QColor("#3a7bd599"),
    'pin_in':     QColor("#29d98a"),       # green — input
    'pin_out':    QColor("#d94f4f"),       # red — output
    'text':       QColor("#d0d8e8"),
    'text_dim':   QColor("#4a5570"),
    'text_hi':    QColor("#ffffff"),
    'accent':     QColor("#3a7bd5"),
}

# Each module gets a unique dark background + a distinct border color
# Dark enough that white text is always readable
MODULE_COLORS = [
    QColor("#0e1f35"),   # dark navy
    QColor("#0e2218"),   # dark forest green
    QColor("#1e1030"),   # dark purple
    QColor("#1a1a10"),   # dark olive
    QColor("#0e2828"),   # dark teal
    QColor("#28100e"),   # dark burgundy
    QColor("#101828"),   # dark slate blue
    QColor("#1c1c0e"),   # dark khaki
]
MODULE_BORDERS = [
    QColor("#3a7bd5"),   # blue
    QColor("#27ae60"),   # green
    QColor("#8e44ad"),   # purple
    QColor("#b8a600"),   # olive/gold
    QColor("#16a085"),   # teal
    QColor("#c0392b"),   # dark red
    QColor("#2980b9"),   # steel blue
    QColor("#7f8c00"),   # yellow-green
]


# ── Floating Popup Widget ──────────────────────────────────────────────────────
class FloatingPopup(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.SubWindow)
        self.setFixedWidth(260)
        self.setStyleSheet("""
            QFrame {
                background: #0d1730;
                border: 1px solid #4a9eff;
                border-radius: 10px;
            }
            QLabel#title {
                color: #ffffff;
                font-family: 'Courier New';
                font-size: 12px;
                font-weight: bold;
                padding: 0px;
            }
            QLabel#sub {
                color: #4a9eff;
                font-family: 'Courier New';
                font-size: 10px;
                padding: 0px;
            }
            QLabel#key {
                color: #6a7090;
                font-family: 'Courier New';
                font-size: 10px;
                padding: 0px;
            }
            QLabel#val {
                color: #eaeaea;
                font-family: 'Courier New';
                font-size: 10px;
                padding: 0px;
            }
            QLabel#conn {
                color: #4a9effcc;
                font-family: 'Courier New';
                font-size: 10px;
                padding: 0px 0px 0px 6px;
            }
            QLabel#head {
                color: #888aaa;
                font-family: 'Courier New';
                font-size: 10px;
                font-weight: bold;
                padding: 0px;
            }
            QLabel#close {
                color: #3a7bd5;
                font-family: 'Courier New';
                font-size: 11px;
                font-weight: bold;
                padding: 0px 4px;
            }
            QLabel#close:hover { color: #ff6b6b; }
            QScrollArea {
                border: none;
                background: transparent;
            }
            QScrollBar:vertical {
                background: #0d1117;
                width: 6px;
                border-radius: 3px;
            }
            QScrollBar::handle:vertical {
                background: #4a9eff66;
                border-radius: 3px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover { background: #4a9effaa; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
        """)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Header bar (title + close button)
        self._header = QWidget()
        self._header.setStyleSheet("background: #0f1e38; border-radius: 10px;")
        hl = QHBoxLayout(self._header)
        hl.setContentsMargins(12, 8, 8, 8)
        self._title_lbl = QLabel()
        self._title_lbl.setObjectName("title")
        hl.addWidget(self._title_lbl, stretch=1)
        close_btn = QLabel("✕")
        close_btn.setObjectName("close")
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.mousePressEvent = lambda e: self.hide()
        hl.addWidget(close_btn)
        outer.addWidget(self._header)

        # Accent line
        line = QFrame(); line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("color: #4a9eff; margin: 0px;")
        outer.addWidget(line)

        # Scrollable content area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        self._content = QWidget()
        self._content.setStyleSheet("background: transparent;")
        self._content_layout = QVBoxLayout(self._content)
        self._content_layout.setContentsMargins(12, 8, 8, 10)
        self._content_layout.setSpacing(3)

        scroll.setWidget(self._content)
        outer.addWidget(scroll)

        self.hide()

    def _clear_content(self):
        while self._content_layout.count():
            item = self._content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def show_module(self, inst_name, inst, mod, connections, accent_color):
        self._clear_content()
        self._title_lbl.setText(f"  {inst_name}")
        self.setStyleSheet(self.styleSheet().replace(
            "border: 1px solid #4a9eff", f"border: 1px solid {accent_color.name()}"))

        cl = self._content_layout

        # Subtitle
        sub = QLabel(f"({inst.cell_type})")
        sub.setObjectName("sub")
        cl.addWidget(sub)
        cl.addWidget(self._divider())

        # Stats rows
        for key, val in [
            ("Inputs",      str(len(mod.inputs))),
            ("Outputs",     str(len(mod.outputs))),
            ("Cells",       str(len(mod.instances))),
            ("Hard macros", str(mod.hard_macro_count)),
            ("Wires",       str(len(mod.wires))),
        ]:
            cl.addWidget(self._kv_row(key, val))

        # Connections
        if connections:
            cl.addWidget(self._divider())
            head = QLabel(f"Connections  ({len(connections)})")
            head.setObjectName("head")
            cl.addWidget(head)
            for (a, b), wires in sorted(connections.items(),
                                        key=lambda x: -x[1]):
                other = b if a == inst_name else a
                arrow = "→" if a == inst_name else "←"
                lbl = QLabel(f"  {arrow} {other}  ({wires} wire{'s' if wires>1 else ''})")
                lbl.setObjectName("conn")
                cl.addWidget(lbl)

        cl.addStretch()
        self._resize_and_show()

    def show_pin(self, port, accent_color):
        self._clear_content()
        icon = "▶" if port.direction == 'input' else "◀"
        self._title_lbl.setText(f"{icon}  {port.name}")

        cl = self._content_layout
        cl.addWidget(self._divider())
        w = "scalar" if port.width == 1 else f"{port.width}-bit [{port.msb}:{port.lsb}]"
        for key, val in [
            ("Direction", port.direction.upper()),
            ("Width",     w),
        ]:
            cl.addWidget(self._kv_row(key, val))
        cl.addStretch()
        self._resize_and_show()

    def _kv_row(self, key, val):
        row = QWidget(); row.setStyleSheet("background: transparent;")
        rl = QHBoxLayout(row); rl.setContentsMargins(0,0,0,0); rl.setSpacing(4)
        k = QLabel(key); k.setObjectName("key"); k.setFixedWidth(90)
        v = QLabel(val); v.setObjectName("val")
        rl.addWidget(k); rl.addWidget(v, stretch=1)
        return row

    def _divider(self):
        f = QFrame(); f.setFrameShape(QFrame.HLine)
        f.setStyleSheet("color: #ffffff15; margin: 2px 0px;")
        return f

    def _resize_and_show(self):
        self._content.adjustSize()
        content_h = self._content.sizeHint().height()
        max_h = 420
        total_h = min(content_h + 80, max_h)  # 80 for header + padding
        self.setFixedHeight(total_h)
        self.show()

    def place_near(self, click_pos, canvas_size):
        """Position popup near click, keep fully on screen."""
        x = int(click_pos.x()) + 16
        y = int(click_pos.y()) - self.height() // 2
        # Clamp to screen
        x = min(x, canvas_size.width()  - self.width()  - 8)
        y = max(y, 8)
        y = min(y, canvas_size.height() - self.height() - 8)
        self.move(x, y)
        self.raise_()


# ── Canvas ─────────────────────────────────────────────────────────────────────
class FloorplanCanvas(QWidget):
    zoom_changed = Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(700, 550)
        self.setStyleSheet(f"background: {C['bg'].name()};")
        self.setMouseTracking(True)

        # State
        self._scale     = 1.0
        self._offset    = QPointF(0, 0)
        self._drag_start= None
        self._drag_off  = None
        self._selected  = None
        self._hovered   = None

        # Floating popup widget (child of canvas so it overlays)
        self._popup = FloatingPopup(self)

        # Data
        self.top_module  = None
        self.all_modules = {}
        self.layout      = {}    # name -> QRectF (in canvas coords)
        self.connections = {}    # (a,b) -> wire count

    # ── Public API ─────────────────────────────────────────────────────────────
    def load(self, top_module: Module, all_modules: dict):
        self.top_module  = top_module
        self.all_modules = all_modules
        self._selected   = None
        self._compute_layout()
        self.fit()

    def fit(self):
        """Fit everything to window."""
        if not self.layout:
            return
        # find bounding rect of chip
        chip_r = self.layout.get('__chip__')
        if chip_r:
            pad = 60
            sw, sh = self.width(), self.height()
            sx = (sw - 2*pad) / chip_r.width()
            sy = (sh - 2*pad) / chip_r.height()
            self._scale = min(sx, sy, 2.0)
            cx = chip_r.center().x()
            cy = chip_r.center().y()
            self._offset = QPointF(
                sw/2 - cx * self._scale,
                sh/2 - cy * self._scale
            )
        self.update()

    # ── Layout computation ─────────────────────────────────────────────────────
    def _compute_layout(self):
        self.layout = {}
        if not self.top_module:
            return

        known = set(self.all_modules.keys())
        children = [inst for inst in self.top_module.instances
                    if inst.cell_type in known]

        # Chip boundary
        n = len(children)
        if n == 0:
            self.layout['__chip__'] = QRectF(0, 0, 600, 400)
            return

        # Grid layout: figure cols/rows
        cols  = max(1, math.ceil(math.sqrt(n)))
        rows  = math.ceil(n / cols)
        pad   = 60    # chip padding
        gap   = 30    # gap between modules
        mw    = 200   # module width
        mh    = 160   # module height

        chip_w = cols * mw + (cols+1) * gap + 2*pad
        chip_h = rows * mh + (rows+1) * gap + 2*pad + 60  # +60 for chip header

        self.layout['__chip__'] = QRectF(0, 0, chip_w, chip_h)

        # Place each child module
        self.connections = self.top_module.connectivity(known)

        for idx, inst in enumerate(children):
            col = idx % cols
            row = idx // cols
            x = pad + gap + col * (mw + gap)
            y = pad + 60 + gap + row * (mh + gap)  # 60 for chip header
            self.layout[inst.instance_name] = QRectF(x, y, mw, mh)

    # ── Coordinate helpers ─────────────────────────────────────────────────────
    def _to_screen(self, pt: QPointF) -> QPointF:
        return QPointF(pt.x() * self._scale + self._offset.x(),
                       pt.y() * self._scale + self._offset.y())

    def _rect_to_screen(self, r: QRectF) -> QRectF:
        tl = self._to_screen(r.topLeft())
        return QRectF(tl.x(), tl.y(),
                      r.width() * self._scale, r.height() * self._scale)

    def _from_screen(self, pt: QPointF) -> QPointF:
        return QPointF((pt.x() - self._offset.x()) / self._scale,
                       (pt.y() - self._offset.y()) / self._scale)

    def _hit_test(self, pos: QPointF):
        """Returns ('module', inst_name) or ('pin', port, screen_pos) or None."""
        # Check pins first (small targets, check before blocks)
        if self.top_module and '__chip__' in self.layout:
            chip_r  = self._rect_to_screen(self.layout['__chip__'])
            pin_r   = max(5, 7 * self._scale)
            inputs  = self.top_module.inputs[:10]
            outputs = self.top_module.outputs[:10]

            for i, p in enumerate(inputs):
                py = chip_r.y() + chip_r.height() * (i+1) / (len(inputs)+1)
                pin_pos = QPointF(chip_r.x(), py)
                if (pos - pin_pos).manhattanLength() < pin_r + 6:
                    return ('pin', p, pos)

            for i, p in enumerate(outputs):
                py = chip_r.y() + chip_r.height() * (i+1) / (len(outputs)+1)
                pin_pos = QPointF(chip_r.right(), py)
                if (pos - pin_pos).manhattanLength() < pin_r + 6:
                    return ('pin', p, pos)

        # Check module blocks
        canvas_pos = self._from_screen(pos)
        for name, rect in self.layout.items():
            if name == '__chip__':
                continue
            if rect.contains(canvas_pos):
                return ('module', name, pos)
        return None

    # ── Mouse ──────────────────────────────────────────────────────────────────
    def wheelEvent(self, e: QWheelEvent):
        delta  = e.angleDelta().y()
        factor = 1.12 if delta > 0 else 1/1.12
        self._scale = max(0.15, min(8.0, self._scale * factor))
        mpos = e.position()
        self._offset = QPointF(
            mpos.x() - (mpos.x() - self._offset.x()) * factor,
            mpos.y() - (mpos.y() - self._offset.y()) * factor,
        )
        self.zoom_changed.emit(self._scale)
        self.update()

    def mousePressEvent(self, e: QMouseEvent):
        if e.button() == Qt.LeftButton:
            hit = self._hit_test(e.position())
            if hit is None:
                self._selected = None
                self._popup.hide()
            elif hit[0] == 'module':
                _, inst_name, click_pos = hit
                self._selected = inst_name
                self._show_module_popup(inst_name, click_pos)
                if hasattr(self.parent(), 'on_module_selected'):
                    self.parent().on_module_selected(inst_name)
            elif hit[0] == 'pin':
                _, port, click_pos = hit
                self._selected = None
                self._show_pin_popup(port, click_pos)
            self.update()
        if e.button() in (Qt.MiddleButton, Qt.RightButton):
            self._drag_start = e.position()
            self._drag_off   = QPointF(self._offset)
            self._popup.hide()
            self.update()

    def mouseMoveEvent(self, e: QMouseEvent):
        if self._drag_start and e.buttons() & (Qt.MiddleButton | Qt.RightButton):
            delta = e.position() - self._drag_start
            self._offset = self._drag_off + delta
            self.update()
        else:
            hit = self._hit_test(e.position())
            new_hov = hit[1] if hit and hit[0] == 'module' else None
            if new_hov != self._hovered:
                self._hovered = new_hov
                self.update()

    def mouseReleaseEvent(self, e):
        self._drag_start = None

    # ── Popup helpers ──────────────────────────────────────────────────────────
    def _show_module_popup(self, inst_name: str, pos: QPointF):
        known = set(self.all_modules.keys())
        inst  = next((i for i in self.top_module.instances
                      if i.instance_name == inst_name), None)
        if not inst:
            return
        mod = self.all_modules.get(inst.cell_type)
        if not mod:
            return

        # Filter connections involving this instance
        inst_conns = {k: v for k, v in self.connections.items()
                      if inst_name in k}

        # Pick accent color matching module color
        known_children = [i for i in self.top_module.instances if i.cell_type in known]
        idx = next((i for i, x in enumerate(known_children)
                    if x.instance_name == inst_name), 0)
        accent = MODULE_BORDERS[idx % len(MODULE_BORDERS)]

        self._popup.show_module(inst_name, inst, mod, inst_conns, accent)
        self._popup.place_near(pos, self.size())

    def _show_pin_popup(self, port, pos: QPointF):
        color = C['pin_in'] if port.direction == 'input' else C['pin_out']
        self._popup.show_pin(port, color)
        self._popup.place_near(pos, self.size())

    # ── Paint ──────────────────────────────────────────────────────────────────
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)
        painter.fillRect(self.rect(), C['bg'])

        self._draw_grid(painter)

        if not self.top_module or '__chip__' not in self.layout:
            self._draw_placeholder(painter)
            return

        self._draw_chip(painter)
        self._draw_connections(painter)
        self._draw_modules(painter)
        self._draw_chip_pins(painter)
        self._draw_hud(painter)

    def _draw_grid(self, painter):
        step_fine  = 20 * self._scale
        step_coarse= 100 * self._scale
        w, h = self.width(), self.height()

        if step_fine > 6:
            painter.setPen(QPen(C['grid'], 1))
            x = self._offset.x() % step_fine
            while x < w:
                painter.drawLine(int(x), 0, int(x), h)
                x += step_fine
            y = self._offset.y() % step_fine
            while y < h:
                painter.drawLine(0, int(y), w, int(y))
                y += step_fine

        painter.setPen(QPen(C['grid2'], 1))
        x = self._offset.x() % step_coarse
        while x < w:
            painter.drawLine(int(x), 0, int(x), h)
            x += step_coarse
        y = self._offset.y() % step_coarse
        while y < h:
            painter.drawLine(0, int(y), w, int(y))
            y += step_coarse

    def _draw_placeholder(self, painter):
        painter.setPen(QPen(C['text_dim']))
        painter.setFont(QFont("Courier New", 13))
        painter.drawText(self.rect(), Qt.AlignCenter,
                         "Load a Verilog netlist to begin\n\nFile → Open Netlist")

    def _draw_chip(self, painter):
        chip_r = self._rect_to_screen(self.layout['__chip__'])

        # Shadow
        shadow = QPainterPath()
        shadow.addRoundedRect(chip_r.adjusted(8,8,8,8), 14, 14)
        painter.fillPath(shadow, QColor("#00000099"))

        # Body
        grad = QLinearGradient(chip_r.topLeft(), chip_r.bottomLeft())
        grad.setColorAt(0, QColor("#0f1e38"))
        grad.setColorAt(1, QColor("#080e1c"))
        path = QPainterPath()
        path.addRoundedRect(chip_r, 14, 14)
        painter.fillPath(path, QBrush(grad))

        # Border
        painter.setPen(QPen(C['chip_border'], 2))
        painter.drawRoundedRect(chip_r, 14, 14)

        # Header band
        hh = max(36, 44 * self._scale)
        header_r = QRectF(chip_r.x(), chip_r.y(), chip_r.width(), hh)
        hp = QPainterPath()
        hp.addRoundedRect(header_r, 14, 14)
        hp.addRect(chip_r.x(), chip_r.y()+hh/2, chip_r.width(), hh/2)
        painter.fillPath(hp, QColor("#3a7bd518"))

        painter.setPen(QPen(C['text_hi']))
        fs = max(9, min(14, int(13 * self._scale)))
        painter.setFont(QFont("Courier New", fs, QFont.Bold))
        painter.drawText(header_r, Qt.AlignCenter, self.top_module.name)

        painter.setPen(QPen(C['chip_border'], 1))
        painter.drawLine(int(chip_r.x()), int(chip_r.y()+hh),
                         int(chip_r.right()), int(chip_r.y()+hh))

    def _draw_connections(self, painter):
        if not self.connections:
            return

        known = set(self.all_modules.keys())
        inst_map = {inst.instance_name: inst
                    for inst in self.top_module.instances
                    if inst.cell_type in known}

        max_weight = max(self.connections.values()) if self.connections else 1

        for (a, b), weight in self.connections.items():
            if a not in self.layout or b not in self.layout:
                continue
            ra = self._rect_to_screen(self.layout[a])
            rb = self._rect_to_screen(self.layout[b])

            ca = ra.center()
            cb = rb.center()

            # Line thickness proportional to wire count
            thickness = max(1, min(4, weight / max_weight * 4))
            is_hi = (self._selected in (a, b))

            color = C['wire_hi'] if is_hi else C['wire']
            painter.setPen(QPen(color, thickness, Qt.SolidLine, Qt.RoundCap))

            # Curved connection
            path = QPainterPath(ca)
            mx = (ca.x() + cb.x()) / 2
            my = (ca.y() + cb.y()) / 2 - 30
            path.quadTo(QPointF(mx, my), cb)
            painter.drawPath(path)

            # Wire count label at midpoint
            if self._scale > 0.5 and weight > 1:
                mid = QPointF((ca.x()+cb.x())/2, (ca.y()+cb.y())/2 - 14)
                painter.setPen(QPen(QColor("#4a9effcc")))
                painter.setFont(QFont("Courier New", max(7, int(8*self._scale))))
                painter.drawText(int(mid.x())-16, int(mid.y())-8, 32, 16,
                                 Qt.AlignCenter, str(weight))

    def _draw_modules(self, painter):
        known = set(self.all_modules.keys())
        children = [inst for inst in self.top_module.instances
                    if inst.cell_type in known]

        for idx, inst in enumerate(children):
            if inst.instance_name not in self.layout:
                continue

            mod   = self.all_modules[inst.cell_type]
            rect  = self._rect_to_screen(self.layout[inst.instance_name])
            is_sel= (self._selected == inst.instance_name)
            is_hov= (self._hovered  == inst.instance_name)
            color_idx = idx % len(MODULE_COLORS)
            bg    = MODULE_COLORS[color_idx]
            border= MODULE_BORDERS[color_idx]

            # Shadow
            shadow = QPainterPath()
            shadow.addRoundedRect(rect.adjusted(4,4,4,4), 8, 8)
            painter.fillPath(shadow, QColor("#00000066"))

            # Body
            body = QPainterPath()
            body.addRoundedRect(rect, 8, 8)
            fill_color = bg.lighter(130) if is_hov else bg
            painter.fillPath(body, fill_color)

            # Border
            pen_color = QColor("#ffffff") if is_sel else (border.lighter(140) if is_hov else border)
            pen_w = 2.5 if is_sel else 1.5
            painter.setPen(QPen(pen_color, pen_w))
            painter.drawRoundedRect(rect, 8, 8)

            # Selection glow
            if is_sel:
                glow_pen = QPen(pen_color, 6)
                glow_pen.setColor(QColor(pen_color.red(), pen_color.green(),
                                         pen_color.blue(), 60))
                painter.setPen(glow_pen)
                painter.drawRoundedRect(rect.adjusted(-3,-3,3,3), 10, 10)

            # Header line
            hh = max(22, 28 * self._scale)
            painter.setPen(QPen(border, 1))
            painter.drawLine(int(rect.x()), int(rect.y()+hh),
                             int(rect.right()), int(rect.y()+hh))

            # Module label
            fs = max(7, min(11, int(10 * self._scale)))
            painter.setPen(QPen(C['text_hi']))
            painter.setFont(QFont("Courier New", fs, QFont.Bold))
            label = inst.instance_name
            painter.drawText(rect.adjusted(6, 2, -6, 0).toRect(),
                             Qt.AlignTop | Qt.AlignHCenter, label)

            # Cell type subtitle
            fs2 = max(6, min(9, int(8 * self._scale)))
            painter.setPen(QPen(border))
            painter.setFont(QFont("Courier New", fs2))
            painter.drawText(rect.adjusted(6, hh+2, -6, 0).toRect(),
                             Qt.AlignTop | Qt.AlignHCenter, f"({inst.cell_type})")

            # Hard macros inside this submodule
            if self._scale > 0.4:
                self._draw_hard_macros_in_module(painter, mod, rect, hh)

            # Stats (only when zoomed in enough)
            if self._scale > 0.6:
                self._draw_module_stats(painter, mod, rect, fs2)

            # Port pins on edges
            if self._scale > 0.5:
                self._draw_module_pins(painter, mod, rect)

    def _draw_hard_macros_in_module(self, painter, mod, rect, hh):
        hard = [i for i in mod.instances if i.is_hard_macro]
        if not hard:
            return
        n = len(hard)
        inner = rect.adjusted(6, hh+22, -6, -6)
        cols  = max(1, min(n, 2))
        rows  = math.ceil(n / cols)
        mw    = inner.width() / cols - 4
        mh    = min(inner.height() / rows - 4, mw * 0.6)
        if mw < 8 or mh < 8:
            return

        for i, inst in enumerate(hard):
            col = i % cols
            row = i // cols
            x   = inner.x() + col * (mw + 4)
            y   = inner.y() + row * (mh + 4)
            mr  = QRectF(x, y, mw, mh)

            # Hard macro block (filled, black box feel)
            painter.fillRect(mr, C['hard_fill'])
            painter.setPen(QPen(C['hard_border'], 1.5))
            painter.drawRect(mr)

            # Label if big enough
            if mw > 30 and mh > 14:
                fs = max(5, min(7, int(6 * self._scale)))
                painter.setPen(QPen(C['hard_border']))
                painter.setFont(QFont("Courier New", fs))
                painter.drawText(mr.toRect(), Qt.AlignCenter,
                                 inst.cell_type[:10])

    def _draw_module_stats(self, painter, mod, rect, fs):
        painter.setPen(QPen(C['text_dim']))
        painter.setFont(QFont("Courier New", max(6, fs-1)))
        stats = f"in:{len(mod.inputs)}  out:{len(mod.outputs)}  cells:{len(mod.instances)}"
        painter.drawText(rect.adjusted(4, 0, -4, -4).toRect(),
                         Qt.AlignBottom | Qt.AlignHCenter, stats)

    def _draw_module_pins(self, painter, mod, rect):
        inputs  = mod.inputs[:4]
        outputs = mod.outputs[:4]
        n_in    = len(inputs)
        n_out   = len(outputs)
        pin_r   = max(2, 3 * self._scale)

        for i, p in enumerate(inputs):
            py = rect.y() + rect.height() * (i+1) / (n_in+1)
            painter.setBrush(QBrush(C['pin_in']))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPointF(rect.x(), py), pin_r, pin_r)

        for i, p in enumerate(outputs):
            py = rect.y() + rect.height() * (i+1) / (n_out+1)
            painter.setBrush(QBrush(C['pin_out']))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPointF(rect.right(), py), pin_r, pin_r)

    def _draw_chip_pins(self, painter):
        """Draw top-level module I/O pins on chip boundary."""
        if not self.top_module:
            return
        chip_r = self._rect_to_screen(self.layout['__chip__'])
        inputs  = self.top_module.inputs[:10]
        outputs = self.top_module.outputs[:10]
        pin_r   = max(3, 4 * self._scale)
        fs      = max(7, int(8 * self._scale))

        # Left side — inputs
        for i, p in enumerate(inputs):
            py = chip_r.y() + chip_r.height() * (i+1) / (len(inputs)+1)
            painter.setBrush(QBrush(C['pin_in']))
            painter.setPen(QPen(C['pin_in'], 1))
            painter.drawEllipse(QPointF(chip_r.x(), py), pin_r, pin_r)
            if self._scale > 0.4:
                painter.setPen(QPen(C['pin_in']))
                painter.setFont(QFont("Courier New", fs))
                label = p.name if p.width == 1 else f"{p.name}[{p.msb}:{p.lsb}]"
                painter.drawText(int(chip_r.x()) - 130, int(py) - 8,
                                 124, 16, Qt.AlignRight | Qt.AlignVCenter, label)

        # Right side — outputs
        for i, p in enumerate(outputs):
            py = chip_r.y() + chip_r.height() * (i+1) / (len(outputs)+1)
            painter.setBrush(QBrush(C['pin_out']))
            painter.setPen(QPen(C['pin_out'], 1))
            painter.drawEllipse(QPointF(chip_r.right(), py), pin_r, pin_r)
            if self._scale > 0.4:
                painter.setPen(QPen(C['pin_out']))
                painter.setFont(QFont("Courier New", fs))
                label = p.name if p.width == 1 else f"{p.name}[{p.msb}:{p.lsb}]"
                painter.drawText(int(chip_r.right()) + 6, int(py) - 8,
                                 130, 16, Qt.AlignLeft | Qt.AlignVCenter, label)

    def _draw_hud(self, painter):
        """Top-left HUD — zoom level, controls hint."""
        painter.setPen(QPen(C['text_dim']))
        painter.setFont(QFont("Courier New", 9))
        hints = [
            f"Zoom: {self._scale:.2f}x",
            "Scroll: zoom  |  RMB drag: pan  |  Click: select",
        ]
        for i, h in enumerate(hints):
            painter.drawText(10, 20 + i*16, h)

        # Legend bottom-left
        lx, ly = 12, self.height() - 70
        for col, lbl, dy in [
            (C['pin_in'],    "Input pin",   0),
            (C['pin_out'],   "Output pin",  20),
            (C['hard_border'],"Hard macro", 40),
        ]:
            painter.setPen(QPen(col, 2))
            painter.drawLine(lx, ly+dy, lx+16, ly+dy)
            painter.setPen(QPen(C['text_dim']))
            painter.drawText(lx+22, ly+dy-7, 120, 16, Qt.AlignLeft, lbl)


# ── Sidebar ─────────────────────────────────────────────────────────────────────
STYLE = """
QWidget{background:#16213e;color:#eaeaea;}
QTreeWidget{background:#16213e;color:#eaeaea;border:none;font-family:'Courier New';font-size:12px;}
QTreeWidget::item:hover{background:#0f3460;}
QTreeWidget::item:selected{background:#3a7bd533;color:#3a7bd5;}
QTableWidget{background:#0d1117;color:#eaeaea;border:none;font-family:'Courier New';font-size:11px;gridline-color:#0f3460;}
QHeaderView::section{background:#0f3460;color:#3a7bd5;font-family:'Courier New';font-size:11px;border:none;padding:4px;}
QTabWidget::pane{border:1px solid #0f3460;}
QTabBar::tab{background:#16213e;color:#888aaa;font-family:'Courier New';font-size:11px;padding:6px 12px;border:1px solid #0f3460;}
QTabBar::tab:selected{background:#0f3460;color:#3a7bd5;}
QTextEdit{background:#0d1117;color:#888aaa;border:none;font-family:'Courier New';font-size:11px;padding:8px;}
QLabel{color:#888aaa;font-family:'Courier New';font-size:11px;padding:2px 6px;}
QScrollBar:vertical{background:#0d1117;width:8px;}
QScrollBar::handle:vertical{background:#0f3460;border-radius:4px;}
"""

def hdr(text):
    l = QLabel(f"  {text}")
    l.setStyleSheet("background:#0f3460;color:#3a7bd5;font-family:'Courier New';"
                    "font-size:12px;font-weight:bold;padding:10px 8px;border-bottom:1px solid #3a7bd5;")
    return l


class Sidebar(QWidget):
    module_selected = None  # callback

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(260); self.setMaximumWidth(360)
        self.setStyleSheet(STYLE)
        lo = QVBoxLayout(self)
        lo.setContentsMargins(0,0,0,0); lo.setSpacing(0)
        lo.addWidget(hdr("NETLIST EXPLORER"))

        self.tabs = QTabWidget()
        lo.addWidget(self.tabs, stretch=1)

        # Hierarchy tab
        tw = QWidget(); tl = QVBoxLayout(tw); tl.setContentsMargins(0,0,0,0); tl.setSpacing(0)

        # Search box
        self.search = QLineEdit()
        self.search.setPlaceholderText("  Search modules...")
        self.search.setStyleSheet("""
            QLineEdit {
                background: #0a0e17;
                color: #d0d8e8;
                border: none;
                border-bottom: 1px solid #1e3a5a;
                font-family: 'Courier New';
                font-size: 11px;
                padding: 6px 8px;
            }
            QLineEdit:focus { border-bottom: 1px solid #3a7bd5; }
        """)
        self.search.textChanged.connect(self._on_search)
        tl.addWidget(self.search)

        self.tree = QTreeWidget(); self.tree.setHeaderHidden(True); self.tree.setIndentation(14)
        tl.addWidget(self.tree); self.tabs.addTab(tw, "Hierarchy")

        # Cells tab
        cw = QWidget(); cl = QVBoxLayout(cw); cl.setContentsMargins(0,0,0,0)
        self.ctable = QTableWidget(); self.ctable.setColumnCount(3)
        self.ctable.setHorizontalHeaderLabels(["Cell Type","Count","Category"])
        self.ctable.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.ctable.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.ctable.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.ctable.setEditTriggers(QTableWidget.NoEditTriggers)
        self.ctable.setSelectionBehavior(QTableWidget.SelectRows)
        self.ctable.verticalHeader().setVisible(False)
        cl.addWidget(self.ctable); self.tabs.addTab(cw, "Cells")

        # Properties
        div = QFrame(); div.setFrameShape(QFrame.HLine); div.setStyleSheet("color:#0f3460;")
        lo.addWidget(div); lo.addWidget(hdr("PROPERTIES"))
        self.props = QTextEdit(); self.props.setReadOnly(True)
        self.props.setMaximumHeight(170)
        self.props.setPlaceholderText("Click a module to see details...")
        lo.addWidget(self.props)

        self.tree.itemClicked.connect(self._on_click)

    def populate(self, modules: dict, top: Module):
        self.tree.clear(); self.ctable.setRowCount(0)
        HARD = ('spram','sram','dram','rom','pll','serdes','fifo')

        def add_module(mod, parent_item):
            item = QTreeWidgetItem([f"  {mod.name}"])
            item.setForeground(0, C['text'])
            item.setFont(0, QFont("Courier New", 11, QFont.Bold))
            item.setData(0, Qt.UserRole, ('module', mod))

            # Inputs
            ii = QTreeWidgetItem([f"▶  Inputs ({len(mod.inputs)})"])
            ii.setForeground(0, C['pin_in'])
            for p in mod.inputs:
                lbl = p.name if p.width==1 else f"{p.name} [{p.msb}:{p.lsb}]"
                ch = QTreeWidgetItem([f"   {lbl}"])
                ch.setForeground(0, QColor("#aaffee"))
                ch.setData(0, Qt.UserRole, ('port', p))
                ii.addChild(ch)
            item.addChild(ii); ii.setExpanded(True)

            # Outputs
            oi = QTreeWidgetItem([f"◀  Outputs ({len(mod.outputs)})"])
            oi.setForeground(0, C['pin_out'])
            for p in mod.outputs:
                lbl = p.name if p.width==1 else f"{p.name} [{p.msb}:{p.lsb}]"
                ch = QTreeWidgetItem([f"   {lbl}"])
                ch.setForeground(0, QColor("#ffaaaa"))
                ch.setData(0, Qt.UserRole, ('port', p))
                oi.addChild(ch)
            item.addChild(oi); oi.setExpanded(True)

            # Wires
            wi = QTreeWidgetItem([f"〰  Wires ({len(mod.wires)})"])
            wi.setForeground(0, QColor("#9b8ec4"))
            for w in mod.wires[:15]:
                ch = QTreeWidgetItem([f"   {w}"])
                ch.setForeground(0, QColor("#776fa0"))
                wi.addChild(ch)
            if len(mod.wires) > 15:
                wi.addChild(QTreeWidgetItem([f"   ... +{len(mod.wires)-15} more"]))
            item.addChild(wi)

            # Cells
            cc = mod.cell_counts()
            ci = QTreeWidgetItem([f"⬡  Cells ({len(mod.instances)})"])
            ci.setForeground(0, QColor("#e5a83a"))
            for ct, cnt in sorted(cc.items()):
                ch = QTreeWidgetItem([f"   {ct}  ×{cnt}"])
                ch.setForeground(0, C['hard_border'] if ct.lower().startswith(HARD) else QColor("#c4973a"))
                ci.addChild(ch)
            item.addChild(ci)

            # Recurse into submodules
            for sub_name in mod.submodules:
                if sub_name in modules:
                    add_module(modules[sub_name], item)

            if parent_item:
                parent_item.addChild(item)
            else:
                self.tree.addTopLevelItem(item)
            item.setExpanded(True)
            return item

        add_module(top, None)

        # Cell table for top module
        cc = top.cell_counts()
        rows = sorted(cc.items(), key=lambda x: (-x[1], x[0]))
        self.ctable.setRowCount(len(rows))
        for row, (ct, cnt) in enumerate(rows):
            is_h = ct.lower().startswith(HARD)
            cat  = "Hard Macro" if is_h else "Std Cell"
            cc2  = C['hard_border'] if is_h else QColor("#aaaaaa")
            for col, val in enumerate([ct, str(cnt), cat]):
                it = QTableWidgetItem(val)
                it.setForeground(cc2 if col==2 else C['text'])
                it.setTextAlignment(Qt.AlignCenter if col>0 else Qt.AlignLeft|Qt.AlignVCenter)
                self.ctable.setItem(row, col, it)

    def highlight_module(self, inst_name: str):
        """Called when a module is selected on canvas."""
        pass  # could expand tree to that item

    def _on_search(self, text: str):
        """Filter tree — show only items matching search text."""
        text = text.strip().lower()

        def match_item(item) -> bool:
            """Returns True if this item or any child matches."""
            label = item.text(0).lower()
            self_match = text in label if text else True
            child_match = any(match_item(item.child(i))
                              for i in range(item.childCount()))
            visible = self_match or child_match
            item.setHidden(not visible)
            # Highlight matching items
            if text and self_match:
                item.setBackground(0, QColor("#1e3a5a"))
            else:
                item.setBackground(0, QColor("transparent"))
            if visible and child_match:
                item.setExpanded(True)
            return visible

        for i in range(self.tree.topLevelItemCount()):
            match_item(self.tree.topLevelItem(i))

    def _on_click(self, item, col):
        data = item.data(0, Qt.UserRole)
        if not data:
            return
        kind, obj = data
        if kind == 'module':
            cc = obj.cell_counts()
            hard = obj.hard_macro_count
            self.props.setText(
                f"MODULE : {obj.name}\n{'─'*30}\n"
                f"Inputs      : {len(obj.inputs)}\n"
                f"Outputs     : {len(obj.outputs)}\n"
                f"Wires       : {len(obj.wires)}\n"
                f"Total cells : {len(obj.instances)}\n"
                f"Cell types  : {len(cc)}\n"
                f"Hard macros : {hard}\n"
                f"Submodules  : {len(obj.submodules)}\n"
            )
        elif kind == 'port':
            w = "scalar" if obj.width==1 else f"{obj.width}-bit [{obj.msb}:{obj.lsb}]"
            self.props.setText(
                f"PORT : {obj.name}\n{'─'*30}\n"
                f"Direction : {obj.direction.upper()}\n"
                f"Width     : {w}\n"
            )


# ── Main Window ────────────────────────────────────────────────────────────────
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ChipView")
        self.resize(1200, 760)
        self.parser = VerilogParser()
        self._apply_style()
        self._build_ui()
        self._build_menus()

    def _apply_style(self):
        self.setStyleSheet("""
            QMainWindow{background:#0d1117;}
            QMenuBar{background:#16213e;color:#eaeaea;font-family:'Courier New';font-size:12px;border-bottom:1px solid #0f3460;}
            QMenuBar::item:selected{background:#0f3460;color:#3a7bd5;}
            QMenu{background:#16213e;color:#eaeaea;font-family:'Courier New';border:1px solid #0f3460;}
            QMenu::item:selected{background:#0f3460;color:#3a7bd5;}
            QStatusBar{background:#16213e;color:#6a7090;font-family:'Courier New';font-size:11px;}
            QSplitter::handle{background:#0f3460;width:2px;}
        """)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        lo = QHBoxLayout(central)
        lo.setContentsMargins(0,0,0,0); lo.setSpacing(0)

        self.splitter = QSplitter(Qt.Horizontal)
        self.sidebar  = Sidebar()
        self.canvas   = FloorplanCanvas()

        self.splitter.addWidget(self.sidebar)
        self.splitter.addWidget(self.canvas)
        self.splitter.setSizes([300, 900])
        lo.addWidget(self.splitter)

        self.status = QStatusBar()
        self.setStatusBar(self.status)

        # Permanent right-side status widgets
        self._stat_zoom   = QLabel("Zoom: 1.00x")
        self._stat_module = QLabel("No file loaded")
        self._stat_cells  = QLabel("")
        for w in [self._stat_cells, self._stat_module, self._stat_zoom]:
            w.setStyleSheet("color: #4a6a9a; font-family: 'Courier New'; "
                            "font-size: 11px; padding: 0px 10px;")
            self.status.addPermanentWidget(w)

        self.status.showMessage("Ready  —  File → Open Netlist")

        # Connect canvas zoom changes to status bar
        self.canvas.zoom_changed.connect(self._update_zoom_status)

    def _build_menus(self):
        mb = self.menuBar()

        fm = mb.addMenu("File")
        a = QAction("Open Netlist...", self); a.setShortcut("Ctrl+O")
        a.triggered.connect(self._open); fm.addAction(a)
        fm.addSeparator()
        exp = QAction("Export Canvas as PNG...", self); exp.setShortcut("Ctrl+E")
        exp.triggered.connect(self._export_png); fm.addAction(exp)
        fm.addSeparator()
        a2 = QAction("Exit", self); a2.setShortcut("Ctrl+Q")
        a2.triggered.connect(self.close); fm.addAction(a2)

        vm = mb.addMenu("View")
        fa = QAction("Fit to Window", self); fa.setShortcut("Ctrl+F")
        fa.triggered.connect(self.canvas.fit); vm.addAction(fa)

        hm = mb.addMenu("Help")
        ab = QAction("About", self); ab.triggered.connect(self._about)
        hm.addAction(ab)

    def _open(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Verilog Netlist", "",
            "Verilog Files (*.v *.sv);;All Files (*)")
        if not path:
            return
        try:
            modules = self.parser.parse_file(path)
            top     = self.parser.get_top_module()
            if not top:
                top = next(iter(modules.values()))
            self.sidebar.populate(modules, top)
            self.canvas.load(top, modules)
            fname   = path.replace("\\","/").split("/")[-1]
            n_sub   = len(top.submodules)
            n_cells = sum(len(m.instances) for m in modules.values())
            n_hard  = sum(m.hard_macro_count for m in modules.values())
            self.status.showMessage(
                f"Loaded: {fname}  —  {len(modules)} modules  |  Top: {top.name}")
            self._stat_module.setText(f"Top: {top.name}  |  Submodules: {n_sub}")
            self._stat_cells.setText(f"Cells: {n_cells}  |  Hard macros: {n_hard}")
        except Exception as e:
            self.status.showMessage(f"Error: {e}")
            raise

    def _export_png(self):
        if not self.canvas.top_module:
            self.status.showMessage("No netlist loaded — nothing to export.")
            return
        default_name = f"{self.canvas.top_module.name}_floorplan.png"
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Canvas as PNG", default_name,
            "PNG Image (*.png);;All Files (*)")
        if not path:
            return
        # Grab the canvas widget as a pixmap
        from PySide6.QtGui import QPixmap
        pixmap = self.canvas.grab()
        if pixmap.save(path, "PNG"):
            self.status.showMessage(f"Exported: {path}")
        else:
            self.status.showMessage("Export failed — could not save file.")

    def _update_zoom_status(self, scale: float):
        self._stat_zoom.setText(f"Zoom: {scale:.2f}x")

    def on_module_selected(self, inst_name: str):
        self.sidebar.highlight_module(inst_name)
        self.status.showMessage(f"Selected: {inst_name}")

    def _about(self):
        QMessageBox.information(self, "About",
            "Chip Floorplanning Tool\nPython + PySide6\n\nIITM Internship Project\n"
            "Multi-module canvas with zoom/pan, connectivity, hard macro visualization")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Chip Floorplanner")
    w = MainWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
