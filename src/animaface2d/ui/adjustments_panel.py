"""Painel de ajustes da camada ativa. Emite os valores; não altera a imagem sozinho."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QCheckBox, QLabel, QPushButton, QSlider, QVBoxLayout, QHBoxLayout, QWidget

from animaface2d.core.image_adjustments import (
    COLOR_MAX,
    COLOR_MIN,
    OPACITY_MAX,
    OPACITY_MIN,
    ROTATION_LIMIT,
    SCALE_MAX,
    SCALE_MIN,
    ImageAdjustments,
)

# chave, rótulo, mínimo, máximo, valor inicial
SLIDERS = (
    ("scale", "Escala (%)", int(SCALE_MIN), int(SCALE_MAX), 100),
    ("rotation", "Rotação (graus)", -int(ROTATION_LIMIT), int(ROTATION_LIMIT), 0),
    ("brightness", "Brilho", COLOR_MIN, COLOR_MAX, 0),
    ("contrast", "Contraste", COLOR_MIN, COLOR_MAX, 0),
    ("saturation", "Saturação", COLOR_MIN, COLOR_MAX, 0),
    ("opacity", "Opacidade (%)", OPACITY_MIN, OPACITY_MAX, 100),
)


class AdjustmentsPanel(QWidget):
    """Controles dos ajustes e do recorte. O recorte é escolhido no palco; aqui ficam os botões."""

    changed = Signal(object)  # ImageAdjustments
    gesture_finished = Signal()  # o usuário soltou um controle deslizante

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._crop = None
        self._in_crop_mode = False
        self._sliders: dict[str, QSlider] = {}
        self._value_labels: dict[str, QLabel] = {}
        self._controls: list[QWidget] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10,8,10,8);layout.setSpacing(5)
        for key, title, low, high, default in SLIDERS:
            title_row=QHBoxLayout();title_row.addWidget(QLabel(title));title_row.addStretch(1)
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(low, high)
            slider.setValue(default)
            value_label = QLabel(str(default))
            slider.valueChanged.connect(lambda v, k=key: self._on_slider(k, v))
            slider.sliderReleased.connect(self.gesture_finished.emit)
            value_label.setAlignment(Qt.AlignmentFlag.AlignRight);title_row.addWidget(value_label)
            layout.addLayout(title_row);layout.addWidget(slider)
            self._sliders[key] = slider
            self._value_labels[key] = value_label
            self._controls.append(slider)

        self.flip_horizontal_box = QCheckBox("Espelho horizontal")
        self.flip_vertical_box = QCheckBox("Espelho vertical")
        for box in (self.flip_horizontal_box, self.flip_vertical_box):
            box.toggled.connect(lambda _checked: self._emit())
            layout.addWidget(box)
            self._controls.append(box)

        self.restore_button = QPushButton("Restaurar ajustes")
        self.restore_button.clicked.connect(self._restore)
        layout.addWidget(self.restore_button)
        self._controls.append(self.restore_button)

        layout.addSpacing(6)
        layout.addWidget(QLabel("Recorte"))
        self.crop_button = QPushButton("Recortar...")
        self.apply_crop_button = QPushButton("Aplicar recorte")
        self.cancel_crop_button = QPushButton("Cancelar recorte")
        self.remove_crop_button = QPushButton("Remover recorte")
        for button in (self.crop_button, self.apply_crop_button, self.cancel_crop_button, self.remove_crop_button):
            layout.addWidget(button)
        self.apply_crop_button.setVisible(False)
        self.cancel_crop_button.setVisible(False)
        layout.addStretch(1)

    # --- valores ------------------------------------------------------------

    def slider(self, key: str) -> QSlider:
        return self._sliders[key]

    def current(self) -> ImageAdjustments:
        return ImageAdjustments(
            crop=self._crop,
            rotation_degrees=float(self._sliders["rotation"].value()),
            flip_horizontal=self.flip_horizontal_box.isChecked(),
            flip_vertical=self.flip_vertical_box.isChecked(),
            scale_percent=float(self._sliders["scale"].value()),
            brightness=self._sliders["brightness"].value(),
            contrast=self._sliders["contrast"].value(),
            saturation=self._sliders["saturation"].value(),
            opacity_percent=self._sliders["opacity"].value(),
        )

    def set_adjustments(self, adjustments: ImageAdjustments) -> None:
        """Mostra os valores de uma camada sem emitir `changed`."""
        self._crop = adjustments.crop
        values = {
            "scale": round(adjustments.scale_percent),
            "rotation": round(adjustments.rotation_degrees),
            "brightness": adjustments.brightness,
            "contrast": adjustments.contrast,
            "saturation": adjustments.saturation,
            "opacity": adjustments.opacity_percent,
        }
        for key, value in values.items():
            self._sliders[key].blockSignals(True)
            self._sliders[key].setValue(value)
            self._sliders[key].blockSignals(False)
            self._value_labels[key].setText(str(value))
        for box, checked in ((self.flip_horizontal_box, adjustments.flip_horizontal),
                             (self.flip_vertical_box, adjustments.flip_vertical)):
            box.blockSignals(True)
            box.setChecked(checked)
            box.blockSignals(False)
        self._refresh_crop_buttons()

    def set_crop_mode(self, on: bool) -> None:
        """Enquanto o recorte está aberto, os controles de ajuste ficam bloqueados."""
        self._in_crop_mode = on
        self.crop_button.setVisible(not on)
        self.apply_crop_button.setVisible(on)
        self.cancel_crop_button.setVisible(on)
        for control in self._controls:
            control.setEnabled(not on)
        self._refresh_crop_buttons()

    # --- apoio --------------------------------------------------------------

    def _refresh_crop_buttons(self) -> None:
        self.remove_crop_button.setEnabled(self._crop is not None and not self._in_crop_mode)

    def _on_slider(self, key: str, value: int) -> None:
        self._value_labels[key].setText(str(value))
        self._emit()

    def _emit(self) -> None:
        self.changed.emit(self.current())

    def _restore(self) -> None:
        # Mantém o recorte: ele tem botão próprio.
        self.set_adjustments(ImageAdjustments(crop=self._crop))
        self._emit()
