"""Palco: mostra a imagem da camada com zoom, deslocamento e seleção de recorte. Não altera a imagem."""

from __future__ import annotations

from PIL import Image
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QImage, QMouseEvent, QPainter, QPen, QPixmap, QWheelEvent
from PySide6.QtWidgets import QWidget

ZOOM_MIN = 0.05
ZOOM_MAX = 16.0
ZOOM_STEP = 1.25
CHECK_SIZE = 8
CROP_MIN_PIXELS = 1
EMPTY_HINT = "Nenhuma imagem no projeto.\nUse Arquivo > Importar imagem (Ctrl+I)."


def qimage_from_pil(image: Image.Image) -> QImage:
    """Copia a imagem para um QImage próprio. Não depende do buffer do Pillow depois."""
    rgba = image if image.mode=="RGBA" else image.convert("RGBA")
    data = rgba.tobytes("raw", "RGBA")
    qimage = QImage(data, rgba.width, rgba.height, rgba.width * 4, QImage.Format.Format_RGBA8888)
    return qimage.copy()


def _checkerboard() -> QPixmap:
    tile = QPixmap(CHECK_SIZE * 2, CHECK_SIZE * 2)
    tile.fill(QColor("#d9d9d9"))
    painter = QPainter(tile)
    painter.fillRect(0, 0, CHECK_SIZE, CHECK_SIZE, QColor("#ffffff"))
    painter.fillRect(CHECK_SIZE, CHECK_SIZE, CHECK_SIZE, CHECK_SIZE, QColor("#ffffff"))
    painter.end()
    return tile


class StageView(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._image: QImage | None = None
        self._display_size=None
        self._zoom = 1.0
        self._origin = QPointF(0.0, 0.0)  # canto superior esquerdo da imagem, em coordenadas do widget
        self._drag_from: QPointF | None = None
        self._crop_mode = False
        self._crop_rect: QRectF | None = None  # em pixels da imagem mostrada
        self._crop_anchor: QPointF | None = None
        self._checker = QBrush(_checkerboard())
        self.setMinimumSize(240, 180)
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    # --- estado -------------------------------------------------------------

    @property
    def zoom(self) -> float:
        return self._zoom

    @property
    def has_image(self) -> bool:
        return self._image is not None

    @property
    def origin(self) -> QPointF:
        return QPointF(self._origin)

    @property
    def crop_mode(self) -> bool:
        return self._crop_mode

    def set_image(self, image: QImage | None) -> None:
        """Troca a imagem exibida e ajusta à janela. Use `replace_image` para manter a vista atual."""
        self._image = image
        self._display_size=image.size() if image is not None else None
        self.fit_to_view()

    def replace_image(self, image: QImage | None, preserve_extent: bool = False) -> None:
        """Troca a imagem mantendo zoom e posição. Usado quando um ajuste muda a imagem."""
        if self._image is None and image is not None:
            self.set_image(image)
            return
        self._image = image
        if not preserve_extent or self._display_size is None:self._display_size=image.size() if image is not None else None
        self.update()

    def fit_to_view(self) -> None:
        if self._image is None:
            self.update()
            return
        width, height = self._display_size.width(), self._display_size.height()
        if width == 0 or height == 0:
            return
        fit = min(self.width() / width, self.height() / height)
        self._zoom = max(ZOOM_MIN, min(fit, 1.0))
        self._centre()

    def actual_size(self) -> None:
        self._set_zoom_at(1.0, self._view_centre())

    def zoom_in(self) -> None:
        self._set_zoom_at(self._zoom * ZOOM_STEP, self._view_centre())

    def zoom_out(self) -> None:
        self._set_zoom_at(self._zoom / ZOOM_STEP, self._view_centre())

    # --- recorte ------------------------------------------------------------

    def begin_crop(self, source: QImage, initial: tuple[int, int, int, int] | None) -> None:
        """Mostra a imagem original para escolher a área. `initial` é (x, y, largura, altura) em pixels."""
        had_image = self._image is not None
        self._image = source
        self._display_size=source.size()
        self._crop_mode = True
        self._crop_rect = QRectF(*initial) if initial else None
        self._crop_anchor = None
        self.setCursor(Qt.CursorShape.CrossCursor)
        if had_image:
            self.update()
        else:
            self.fit_to_view()

    def end_crop(self) -> None:
        self._crop_mode = False
        self._crop_rect = None
        self._crop_anchor = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.update()

    def crop_rect(self) -> tuple[int, int, int, int] | None:
        """Área escolhida como (x, y, largura, altura) em pixels inteiros, ou None se não houver área válida."""
        if not self._crop_mode or self._crop_rect is None or self._image is None:
            return None
        width, height = self._image.width(), self._image.height()
        rect = self._crop_rect.normalized()
        left = max(0, min(width, round(rect.left())))
        right = max(0, min(width, round(rect.right())))
        top = max(0, min(height, round(rect.top())))
        bottom = max(0, min(height, round(rect.bottom())))
        if right - left < CROP_MIN_PIXELS or bottom - top < CROP_MIN_PIXELS:
            return None
        return (left, top, right - left, bottom - top)

    # --- apoio --------------------------------------------------------------

    def _view_centre(self) -> QPointF:
        return QPointF(self.width() / 2, self.height() / 2)

    def _centre(self) -> None:
        if self._image is None:
            return
        shown_w = self._display_size.width() * self._zoom
        shown_h = self._display_size.height() * self._zoom
        self._origin = QPointF((self.width() - shown_w) / 2, (self.height() - shown_h) / 2)
        self.update()

    def _set_zoom_at(self, value: float, anchor: QPointF) -> None:
        """Muda o zoom mantendo fixo o ponto do widget indicado por `anchor`."""
        if self._image is None:
            return
        new_zoom = max(ZOOM_MIN, min(value, ZOOM_MAX))
        if self._zoom:
            ratio = new_zoom / self._zoom
            self._origin = anchor - (anchor - self._origin) * ratio
        self._zoom = new_zoom
        self.update()

    def _to_image(self, pos: QPointF) -> QPointF:
        x = (pos.x() - self._origin.x()) / self._zoom
        y = (pos.y() - self._origin.y()) / self._zoom
        return QPointF(max(0.0, min(float(self._image.width()), x)),
                       max(0.0, min(float(self._image.height()), y)))

    # --- eventos ------------------------------------------------------------

    def resizeEvent(self,event):
        if self._image is not None:
            old=event.oldSize();new=event.size()
            if not old.isValid():self.fit_to_view()
            else:self._origin+=QPointF((new.width()-old.width())/2,(new.height()-old.height())/2)
        super().resizeEvent(event)

    def wheelEvent(self, event: QWheelEvent) -> None:
        if self._image is None:
            return
        steps = event.angleDelta().y()
        if steps == 0:
            return
        factor = ZOOM_STEP if steps > 0 else 1 / ZOOM_STEP
        self._set_zoom_at(self._zoom * factor, event.position())
        event.accept()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton or self._image is None:
            return
        if self._crop_mode:
            anchor = self._to_image(event.position())
            self._crop_anchor = anchor
            self._crop_rect = QRectF(anchor, anchor)
            self.update()
            return
        self._drag_from = event.position()
        self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._crop_mode:
            if self._crop_anchor is not None:
                self._crop_rect = QRectF(self._crop_anchor, self._to_image(event.position())).normalized()
                self.update()
            return
        if self._drag_from is None:
            return
        delta = event.position() - self._drag_from
        self._origin = self._origin + delta
        self._drag_from = event.position()
        self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if self._crop_mode:
            self._crop_anchor = None
            return
        self._drag_from = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#181c22"))
        if self._image is None:
            painter.setPen(QColor("#bdbdbd"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, EMPTY_HINT)
            painter.end()
            return
        target = QRectF(
            self._origin.x(),
            self._origin.y(),
            self._display_size.width() * self._zoom,
            self._display_size.height() * self._zoom,
        )
        painter.fillRect(target, self._checker)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, self._zoom < 1.0)
        painter.drawImage(target, self._image)
        if self._crop_mode:
            painter.fillRect(target, QColor(0, 0, 0, 140))
            rect = self._crop_rect.normalized() if self._crop_rect is not None else None
            if rect is not None and rect.width() > 0 and rect.height() > 0:
                shown = QRectF(
                    self._origin.x() + rect.x() * self._zoom,
                    self._origin.y() + rect.y() * self._zoom,
                    rect.width() * self._zoom,
                    rect.height() * self._zoom,
                )
                painter.drawImage(shown, self._image, rect)
                painter.setPen(QPen(QColor("#ffd54a"), 2))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRect(shown)
        painter.end()
