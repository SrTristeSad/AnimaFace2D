"""Editor de fitting manual e prévia de movimentos, sem modificar a imagem original."""
from __future__ import annotations

from dataclasses import replace
from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QComboBox, QFormLayout, QHBoxLayout,
    QLabel, QPushButton, QSlider, QSplitter, QVBoxLayout, QWidget, QScrollArea,
)

from animaface2d.core.errors import ProjectError
from animaface2d.core.face import FaceRig, FacePose, NAMES
from animaface2d.ui.stage import StageView, qimage_from_pil


class FittingStage(StageView):
    moved = Signal(int, object)
    selected = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.mesh = None
        self.active_point = 0
        self._point_drag = None

    def set_mesh(self, mesh):
        self.mesh = mesh
        self.update()

    def _screen(self, point):
        return self._origin + QPointF(point[0]*self._image.width()*self.zoom,
                                      point[1]*self._image.height()*self.zoom)

    def mousePressEvent(self, event):
        if self.mesh is not None and self._image is not None and event.button() == Qt.MouseButton.LeftButton:
            distances = [(self._screen(p)-event.position()).manhattanLength()
                         for p in self.mesh.rig.points]
            index = min(range(len(distances)), key=distances.__getitem__)
            if distances[index] <= 14:
                self._point_drag = index
                self.selected.emit(index)
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._point_drag is None:
            return super().mouseMoveEvent(event)
        normalized = self._to_image(event.position())
        x, y = normalized.x()/self._image.width(), normalized.y()/self._image.height()
        self.moved.emit(self._point_drag, (min(.998,max(.002,x)), min(.998,max(.002,y))))

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._point_drag is not None:
            self._point_drag = None
            return
        super().mouseReleaseEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.mesh is None or self._image is None:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(50,220,230,145),1))
        for a,b,c in self.mesh.triangles:
            points = [self._screen(self.mesh.vertices[i]) for i in (a,b,c)]
            painter.drawLine(points[0], points[1])
            painter.drawLine(points[1], points[2])
            painter.drawLine(points[2], points[0])
        for i,point in enumerate(self.mesh.rig.points):
            painter.setBrush(QColor("#ffbc47" if i == self.active_point else "#41dce2"))
            painter.setPen(QPen(QColor("#172126"),1))
            painter.drawEllipse(self._screen(point), 5, 5)
        painter.end()


class FaceEditorDialog(QDialog):
    """Fitting editável sobre a origem e controles de diagnóstico. Salva só o rig."""
    CONTROLS = (
        ("mouth_open","Mandíbula",0), ("smile","Sorriso / tristeza",-100),
        ("brows","Sobrancelhas",-100), ("blink_left","Pálpebra E",0),
        ("blink_right","Pálpebra D",0), ("turn","Virada aparente",-100),
        ("tilt","Inclinação",-100),
        ("gaze_left_x","Olhar E horizontal",-100),("gaze_left_y","Olhar E vertical",-100),
        ("gaze_right_x","Olhar D horizontal",-100),("gaze_right_y","Olhar D vertical",-100),
        ("mouth_round","Arredondar lábios",0),("mouth_wide","Alargar lábios",0),
    )

    def __init__(self, controller, layer, error_log, parent=None):
        super().__init__(parent)
        self.controller, self.error_log = controller, error_log
        self.rig = layer.face_rig or FaceRig()
        self.source = controller.face_editor_source(layer.id)
        self.preview_source = controller.face_editor_source(layer.id, max_side=512)
        self.setWindowTitle(f"Configuração facial — {layer.name}")
        self.resize(1050, 680)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Ajuste as guias iniciais ao rosto (não são detectadas automaticamente). Arraste fora dos pontos para mover a vista; roda para zoom."))
        bar = QHBoxLayout()
        bar.addWidget(QLabel("Ponto selecionado:"))
        self.points = QComboBox()
        self.points.addItems(NAMES)
        bar.addWidget(self.points)
        fit_btn = QPushButton("Enquadrar")
        fit_btn.clicked.connect(self._fit)
        bar.addWidget(fit_btn)
        reset = QPushButton("Restaurar pontos iniciais")
        reset.clicked.connect(self._reset_rig)
        bar.addWidget(reset)
        appearance=QPushButton("Olhos e boca virtuais…")
        appearance.clicked.connect(self._appearance)
        bar.addWidget(appearance)
        sync=QPushButton("Testar lip-sync…");sync.clicked.connect(self._lip_sync);bar.addWidget(sync)
        bar.addStretch()
        layout.addLayout(bar)
        split = QSplitter(Qt.Orientation.Horizontal)
        left, right = QWidget(), QWidget()
        left_layout, right_layout = QVBoxLayout(left), QVBoxLayout(right)
        left_layout.addWidget(QLabel("Ajuste manual — imagem de origem"))
        self.fitting = FittingStage()
        self.fitting.set_image(qimage_from_pil(self.source))
        left_layout.addWidget(self.fitting, 1)
        right_layout.addWidget(QLabel("Teste de deformação — prévia"))
        self.preview = StageView()
        self.preview.set_image(qimage_from_pil(self.preview_source))
        right_layout.addWidget(self.preview, 1)
        split.addWidget(left)
        split.addWidget(right)
        split.setSizes([500,500])
        layout.addWidget(split, 1)
        control_widget=QWidget()
        controls = QFormLayout(control_widget)
        self.sliders = {}
        for key, label, low in self.CONTROLS + (("intensity","Intensidade geral",0),):
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(low,100)
            slider.setValue(100 if key == "intensity" else 0)
            slider.valueChanged.connect(self._render)
            self.sliders[key] = slider
            controls.addRow(label, slider)
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(control_widget);scroll.setMaximumHeight(230)
        layout.addWidget(scroll)
        from animaface2d.core.expression_library import EXPRESSIONS
        preset_row=QHBoxLayout()
        preset_row.addWidget(QLabel("Testar expressão"))
        self.expression_presets=QComboBox();self.expression_presets.addItems(list(EXPRESSIONS));preset_row.addWidget(self.expression_presets)
        preset_button=QPushButton("Aplicar à prévia");preset_button.clicked.connect(self._apply_expression);preset_row.addWidget(preset_button);preset_row.addStretch()
        layout.addLayout(preset_row)
        self.status = QLabel("Valores de teste não são salvos como animação.")
        layout.addWidget(self.status)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Salvar configuração facial")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.points.currentIndexChanged.connect(self._select)
        self.fitting.selected.connect(self.points.setCurrentIndex)
        self.fitting.moved.connect(self._move)
        self._update_mesh()

    def showEvent(self,event):
        super().showEvent(event)
        self._fit()

    def _fit(self):
        self.fitting.fit_to_view()
        self.preview.fit_to_view()

    def _select(self, index):
        self.fitting.active_point = index
        self.fitting.update()

    def _reset_rig(self):
        self.rig = replace(FaceRig(),appearance=self.rig.appearance)
        self._update_mesh()

    def _lip_sync(self):
        from animaface2d.ui.lipsync_dialog import LipSyncDialog
        dlg=LipSyncDialog(self.controller,self.rig,self.preview_source,self.error_log,self)
        dlg.apply.hide()  # bancada do ajuste de rig; timeline fica na janela principal
        dlg.exec()

    def _appearance(self):
        from animaface2d.ui.appearance_editor import AppearanceDialog
        dlg=AppearanceDialog(self.rig.appearance,self)
        if dlg.exec():
            self.rig=replace(self.rig,appearance=dlg.appearance)
            self._update_mesh()

    def _move(self,index,point):
        try:
            candidate = self.rig.moved(index,point)
            mesh = self.controller.face_mesh(candidate)
        except ProjectError as exc:
            self.status.setText(str(exc))
            return
        self.rig = candidate
        self.fitting.set_mesh(mesh)
        self._render()

    def _update_mesh(self):
        self.fitting.set_mesh(self.controller.face_mesh(self.rig))
        self._render()

    def _apply_expression(self):
        from animaface2d.core.expression_library import EXPRESSIONS
        pose=EXPRESSIONS[self.expression_presets.currentText()]
        for key,_,_ in self.CONTROLS:
            slider=self.sliders[key];slider.blockSignals(True);slider.setValue(round(getattr(pose,key)*100));slider.blockSignals(False)
        self._render()

    def _render(self, *_):
        try:
            pose = FacePose(**{key:self.sliders[key].value()/100 for key, _, _ in self.CONTROLS})
            image = self.controller.preview_face(self.preview_source, self.rig, pose, self.sliders["intensity"].value()/100)
            self.preview.replace_image(qimage_from_pil(image))
            self.status.setText("Prévia de teste; pontos são salvos, a pose de teste não.")
        except ProjectError as exc:
            self.error_log.record("prévia facial",exc)
            self.status.setText(str(exc))
