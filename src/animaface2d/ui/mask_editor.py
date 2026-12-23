"""Pincel de máscara manual, restaurador e navegação; edição local até confirmar."""
from PySide6.QtCore import Qt, Signal, QPointF
from PySide6.QtGui import QPainter, QPen, QColor
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QHBoxLayout, QVBoxLayout, QLabel,
    QComboBox, QSlider, QPushButton, QCheckBox,
)

from animaface2d.core.errors import ProjectError
from animaface2d.core.mask import LayerMask, MaskStroke, MAX_STROKE_POINTS
from animaface2d.ui.stage import StageView, qimage_from_pil


class MaskStage(StageView):
    painted=Signal(object)

    def __init__(self):
        super().__init__()
        self.pan=False
        self.radius=.03
        self.points=[]

    def _normalized(self,event):
        p=self._to_image(event.position())
        return p.x()/self._image.width(),p.y()/self._image.height()

    def mousePressEvent(self,event):
        if self.pan or self._image is None or event.button()!=Qt.MouseButton.LeftButton:
            return super().mousePressEvent(event)
        self.points=[self._normalized(event)]
        self.update()

    def mouseMoveEvent(self,event):
        if not self.points:
            return super().mouseMoveEvent(event)
        p=self._normalized(event)
        if len(self.points)<MAX_STROKE_POINTS and p!=self.points[-1]:
            self.points.append(p)
            self.update()

    def mouseReleaseEvent(self,event):
        if self.points and event.button()==Qt.MouseButton.LeftButton:
            points=tuple(self.points)
            self.points=[]
            self.painted.emit(points)
            self.update()
            return
        super().mouseReleaseEvent(event)

    def paintEvent(self,event):
        super().paintEvent(event)
        if not self.points or not self._image:
            return
        painter=QPainter(self)
        pen=QPen(QColor(40,200,230,120),max(1.,2*self.radius*min(self._image.width(),self._image.height())*self.zoom),
                 Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        points=[self._origin+QPointF(x*self._image.width()*self.zoom,y*self._image.height()*self.zoom) for x,y in self.points]
        painter.drawPoint(points[0])
        for a,b in zip(points,points[1:]):
            painter.drawLine(a,b)
        painter.end()


class MaskEditorDialog(QDialog):
    def __init__(self,controller,layer,error_log,parent=None):
        super().__init__(parent)
        self.controller,self.error_log=controller,error_log
        self.source=controller.mask_editor_source(layer.id)
        self.mask=layer.mask or LayerMask()
        self.redo_stack=[]
        self.setWindowTitle(f"Máscara — {layer.name}")
        self.resize(850,640)
        layout=QVBoxLayout(self)
        layout.addWidget(QLabel("Pinte para ocultar áreas. Restaure para recuperar a transparência original."))
        bar=QHBoxLayout()
        self.tool=QComboBox()
        self.tool.addItems(["Ocultar","Restaurar","Mover vista"])
        self.tool.currentIndexChanged.connect(self._tool)
        bar.addWidget(self.tool)
        bar.addWidget(QLabel("Tamanho"))
        self.radius=QSlider(Qt.Orientation.Horizontal)
        self.radius.setRange(1,150); self.radius.setValue(30)
        bar.addWidget(self.radius)
        bar.addWidget(QLabel("Opacidade"))
        self.opacity=QSlider(Qt.Orientation.Horizontal)
        self.opacity.setRange(1,100);self.opacity.setValue(100)
        bar.addWidget(self.opacity)
        layout.addLayout(bar)
        self.stage=MaskStage()
        self.stage.painted.connect(self._paint)
        self.radius.valueChanged.connect(lambda value:setattr(self.stage,"radius",value/1000))
        layout.addWidget(self.stage,1)
        bar2=QHBoxLayout()
        self.undo_btn=QPushButton("Desfazer traço");self.undo_btn.clicked.connect(self._undo);bar2.addWidget(self.undo_btn)
        self.redo_btn=QPushButton("Refazer traço");self.redo_btn.clicked.connect(self._redo);bar2.addWidget(self.redo_btn)
        clear=QPushButton("Limpar máscara"); clear.clicked.connect(self._clear);bar2.addWidget(clear)
        fit=QPushButton("Enquadrar");fit.clicked.connect(self.stage.fit_to_view);bar2.addWidget(fit)
        self.original=QCheckBox("Ver original");self.original.toggled.connect(self._refresh);bar2.addWidget(self.original)
        layout.addLayout(bar2)
        self.status=QLabel();layout.addWidget(self.status)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Aplicar máscara")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self.accept);buttons.rejected.connect(self.reject);layout.addWidget(buttons)
        self._refresh()

    def showEvent(self,event):
        super().showEvent(event)
        self.stage.fit_to_view()

    def _tool(self,index):
        self.stage.pan=index==2

    def _paint(self,points):
        try:
            self.mask=self.mask.appended(MaskStroke(points,self.radius.value()/1000,self.opacity.value()/100,self.tool.currentIndex()==1))
            self.redo_stack.clear()
            self._refresh()
        except ProjectError as exc:
            self.error_log.record("pincel de máscara",exc)
            self.status.setText(str(exc))

    def _undo(self):
        if self.mask.strokes:
            self.redo_stack.append(self.mask.strokes[-1])
            self.mask=LayerMask(self.mask.strokes[:-1])
            self._refresh()

    def _redo(self):
        if self.redo_stack:
            self.mask=self.mask.appended(self.redo_stack.pop())
            self._refresh()

    def _clear(self):
        self.mask=LayerMask()
        self.redo_stack.clear()
        self._refresh()

    def _refresh(self,*_):
        try:
            image=self.source if self.original.isChecked() else self.controller.preview_mask(self.source,self.mask)
            self.stage.replace_image(qimage_from_pil(image))
            self.undo_btn.setEnabled(bool(self.mask.strokes))
            self.redo_btn.setEnabled(bool(self.redo_stack))
            self.status.setText(f"{len(self.mask.strokes)} traços — a imagem original não será alterada.")
        except ProjectError as exc:
            self.error_log.record("prévia de máscara",exc)
            self.status.setText(str(exc))
