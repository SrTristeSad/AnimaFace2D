"""Editor compacto dos componentes virtuais; só confirma as escolhas em OK."""
from dataclasses import replace
from PySide6.QtWidgets import QDialog,QDialogButtonBox,QFormLayout,QCheckBox,QPushButton,QColorDialog,QDoubleSpinBox,QVBoxLayout
from PySide6.QtGui import QColor
from animaface2d.core.appearance import FaceAppearance

class AppearanceDialog(QDialog):
    def __init__(self, appearance, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Componentes virtuais")
        self.appearance=appearance or FaceAppearance()
        layout=QVBoxLayout(self);form=QFormLayout();layout.addLayout(form)
        for key,label in (("eyes","Olhos virtuais"),("mouth","Boca virtual"),("teeth","Dentes superiores/inferiores"),("tongue","Língua")):
            check=QCheckBox();check.setChecked(getattr(self.appearance,key))
            check.toggled.connect(lambda value,key=key:self._set(key,value))
            form.addRow(label,check)
        for key,label in (("iris_left","Íris E"),("iris_right","Íris D"),("sclera","Esclera"),("pupil","Pupila"),("cavity","Interior da boca"),("teeth_color","Dentes"),("tongue_color","Língua")):
            button=QPushButton(getattr(self.appearance,key))
            button.clicked.connect(lambda _,key=key,button=button:self._color(key,button))
            form.addRow(label,button)
        for key,label in (("iris_size","Tamanho da íris"),("pupil_size","Tamanho da pupila")):
            spin=QDoubleSpinBox();spin.setRange(.1,1.);spin.setSingleStep(.05);spin.setValue(getattr(self.appearance,key))
            spin.valueChanged.connect(lambda value,key=key:self._set(key,value))
            form.addRow(label,spin)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Aplicar")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self.accept);buttons.rejected.connect(self.reject);layout.addWidget(buttons)
    def _set(self,key,value):
        self.appearance=replace(self.appearance,**{key:value})
    def _color(self,key,button):
        color=QColorDialog.getColor(QColor(getattr(self.appearance,key)),self)
        if color.isValid():
            self._set(key,color.name());button.setText(color.name())
