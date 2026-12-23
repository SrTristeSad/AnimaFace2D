"""Editor de marcações da direção facial, com intervalo e roteiro explícito."""
from dataclasses import replace
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog,QFormLayout,QComboBox,QDoubleSpinBox,
    QPushButton,QDialogButtonBox,QPlainTextEdit,QLabel,QCheckBox,QMessageBox)
from animaface2d.core.direction import (PRESETS,LABELS,DirectionCue,sorted_cues,
    cues_from_script,script_from_cues)
from animaface2d.core.errors import ProjectError

class DirectionDialog(QDialog):
    def __init__(self,timeline,start,end=None,index=None,parent=None):
        super().__init__(parent);self.timeline=timeline;self.cues=timeline.direction
        self.default_start=max(0.,min(start,max(0.,timeline.lip.duration-.001)))
        self.default_end=min(timeline.lip.duration,end if end is not None else self.default_start+1.)
        if self.default_end<=self.default_start:self.default_end=timeline.lip.duration
        self.setWindowTitle("Direção Facial — marcação")
        form=QFormLayout(self)
        self.choice=QComboBox();self.choice.addItem("Nova marcação")
        for c in self.cues:self.choice.addItem(f"{LABELS[c.tag]} • {c.start:.3f}–{c.end:.3f} s ({c.source})")
        form.addRow("Marcação",self.choice)
        self.tag=QComboBox()
        for key,label in LABELS.items():self.tag.addItem(label,key)
        form.addRow("Atuação",self.tag)
        self.start=QDoubleSpinBox();self.end=QDoubleSpinBox()
        for v in (self.start,self.end):v.setDecimals(6);v.setRange(0,timeline.lip.duration);v.setSingleStep(.1)
        form.addRow("Início (s)",self.start);form.addRow("Fim (s)",self.end)
        self.strength=QDoubleSpinBox();self.strength.setRange(0,1);self.strength.setSingleStep(.1);form.addRow("Intensidade",self.strength)
        self.fade=QDoubleSpinBox();self.fade.setRange(0,2);self.fade.setSingleStep(.05);form.addRow("Transição (s)",self.fade)
        self.note=QLabel("");self.note.setTextFormat(Qt.TextFormat.PlainText);self.note.setWordWrap(True);form.addRow(self.note)
        self.error=QLabel("");self.error.setTextFormat(Qt.TextFormat.PlainText);self.error.setWordWrap(True);form.addRow(self.error)
        self.remove=QPushButton("Remover marcação selecionada");self.remove.clicked.connect(self.delete);form.addRow(self.remove)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(self.save);buttons.rejected.connect(self.reject);form.addRow(buttons)
        self.choice.currentIndexChanged.connect(self.select)
        self.choice.setCurrentIndex(index+1 if index is not None else 0);self.select(self.choice.currentIndex())
    def select(self,i):
        c=self.cues[i-1] if i else None
        self.tag.setCurrentIndex(self.tag.findData(c.tag if c else "feliz"))
        self.start.setValue(c.start if c else self.default_start);self.end.setValue(c.end if c else self.default_end)
        self.strength.setValue(c.strength if c else 1.);self.fade.setValue(c.fade if c else .15)
        self.note.setText(c.text if c else "Marcação manual: não altera o áudio nem os visemas.")
        self.remove.setEnabled(i>0);self.error.clear()
    def save(self):
        i=self.choice.currentIndex()-1
        try:
            c=DirectionCue(min(self.start.value(),self.timeline.lip.duration),min(self.end.value(),self.timeline.lip.duration),self.tag.currentData(),self.strength.value(),self.fade.value(),"manual",self.cues[i].text if i>=0 else "")
            result=list(self.cues)
            if i>=0:result[i]=c
            else:result.append(c)
            self.cues=sorted_cues(result,self.timeline.lip.duration);self.accept()
        except ProjectError as exc:self.error.setText(str(exc))
    def delete(self):
        i=self.choice.currentIndex()-1
        if i>=0:self.cues=tuple(c for j,c in enumerate(self.cues) if j!=i);self.accept()

class DirectionScriptDialog(QDialog):
    def __init__(self,timeline,parent=None):
        super().__init__(parent);self.timeline=timeline;self.cues=timeline.direction
        self.setWindowTitle("Direção Facial — roteiro");self.resize(650,420)
        form=QFormLayout(self)
        help=QLabel("Use [feliz] Olá! ou [risada:0.8@2.0-3.0~0.15] com tempos explícitos. Para alinhar palavras reais, use Reanalisar voz com o modelo PT-BR. Os tempos abaixo são editáveis.")
        help.setWordWrap(True);form.addRow(help)
        self.editor=QPlainTextEdit(script_from_cues(self.cues));form.addRow(self.editor)
        self.estimate=QCheckBox("Estimar tempos proporcionalmente às palavras (sem reconhecimento)");form.addRow(self.estimate)
        self.error=QLabel("");self.error.setTextFormat(Qt.TextFormat.PlainText);self.error.setWordWrap(True);form.addRow(self.error)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(self.save);buttons.rejected.connect(self.reject);form.addRow(buttons)
    def save(self):
        try:
            cues,warnings=cues_from_script(self.editor.toPlainText(),self.timeline.lip.duration,estimate=self.estimate.isChecked())
            if warnings:
                self.error.setText("; ".join(warnings[:6]))
                if not cues:return
                if QMessageBox.question(self,"Marcações pendentes","Algumas marcações estão sem tempos reconhecidos ou são estimadas. Aplicar somente as marcações disponíveis?")!=QMessageBox.StandardButton.Yes:return
            if self.cues and not cues:
                if QMessageBox.question(self,"Limpar direção facial","Remover todas as marcações?")!=QMessageBox.StandardButton.Yes:return
            self.cues=cues;self.accept()
        except ProjectError as exc:self.error.setText(str(exc))
