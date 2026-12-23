from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QSize
from PySide6.QtGui import QAction, QCloseEvent, QKeySequence
from PySide6.QtWidgets import QDockWidget, QListWidget, QMainWindow, QPushButton, QVBoxLayout, QHBoxLayout, QWidget, QToolBar, QStyle, QScrollArea, QLabel

from animaface2d.app.controller import ProjectController
from animaface2d.core.errors import ProjectError
from animaface2d.core.image_adjustments import Crop, ImageAdjustments
from animaface2d.core.image_asset import PREVIEW_MAX_SIDE, ImageLayer, derive_layer_name
from animaface2d.io.error_log import ErrorLog
from animaface2d.io.project_file import FILE_EXTENSION
from animaface2d.ui.adjustments_panel import AdjustmentsPanel
from animaface2d.ui.services import DialogServices
from animaface2d.ui.stage import StageView, qimage_from_pil


APP_TITLE = "AnimaFace2D"
# Intervalo mínimo entre atualizações da prévia durante o arraste (TD-016, proposta).
PREVIEW_INTERVAL_MS = 40
# Rascunho durante o arraste, menor que a prévia final (TD-016). A prévia final sai quando a mudança para.
PREVIEW_DRAFT_MAX_SIDE = 1024
PREVIEW_SETTLE_MS = 150


class MainWindow(QMainWindow):
    def __init__(
        self,
        controller: ProjectController | None = None,
        services: DialogServices | None = None,
        error_log: ErrorLog | None = None,
    ) -> None:
        super().__init__()
        self._controller = controller or ProjectController()
        self._services = services or DialogServices()
        self._errors = error_log if error_log is not None else ErrorLog()
        self._active_layer_id: str | None = None
        self.setMinimumSize(960, 600)
        from animaface2d.ui.theme import apply_theme
        apply_theme(self)
        self._build_central()
        self._build_panel()
        self._build_layers_dock()
        self._build_menus()
        self._build_toolbar()
        from animaface2d.ui.timeline_dock import TimelinePanel
        self._timeline = TimelinePanel(self)
        self._timeline_dock = QDockWidget("Timeline", self)
        self._timeline_dock.setWidget(self._timeline)
        self._timeline_dock.setMinimumHeight(self._timeline.minimumSizeHint().height()+26)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self._timeline_dock)
        self.setCorner(Qt.Corner.BottomLeftCorner,Qt.DockWidgetArea.BottomDockWidgetArea)
        self.setCorner(Qt.Corner.BottomRightCorner,Qt.DockWidgetArea.BottomDockWidgetArea)
        self.menuBar().actions()[-1].menu().addAction(self._timeline_dock.toggleViewAction())
        self._refresh(stage_changed=True)
        self.resize(1280,800)
        self.resizeDocks([self._layers_dock,self._dock],[210,245],Qt.Orientation.Horizontal)
        from animaface2d.ui.recovery import RecoverySession
        self._recovery=RecoverySession(self)

    def showEvent(self,event):
        super().showEvent(event)
        if not getattr(self,"_initial_fit",False):
            self._initial_fit=True;QTimer.singleShot(0,self._fit_workspace)

    def _fit_workspace(self):
        self.resizeDocks([self._timeline_dock],[self._timeline.minimumSizeHint().height()+26],Qt.Orientation.Vertical)
        self._stage.fit_to_view()

    # --- construção -------------------------------------------------------

    def _build_menus(self) -> None:
        file_menu = self.menuBar().addMenu("&Arquivo")
        self.act_new = self._action("&Novo projeto", "Ctrl+N", self.new_project)
        self.act_open = self._action("&Abrir...", "Ctrl+O", self.open_project)
        self.act_save = self._action("&Salvar", "Ctrl+S", self.save_project)
        self.act_save_as = self._action("Salvar &como...", "Ctrl+Shift+S", self.save_project_as)
        self.act_import = self._action("&Importar imagem...", "Ctrl+I", self.import_image)
        self.act_export=self._action("Exportar PNG / sequência / MP4…",None,self.export_media)
        self.act_quit = self._action("&Sair", "Ctrl+Q", self.close)
        groups = (
            (self.act_new, self.act_open),
            (self.act_save, self.act_save_as,
             self._action("Criar cópia de recuperação agora",None,self.autosave_now),
             self._action("Recuperar projetos…",None,self.recover_projects)),
            (self.act_import,self.act_export),
            (self.act_quit,),
        )
        for index, group in enumerate(groups):
            if index:
                file_menu.addSeparator()
            for action in group:
                file_menu.addAction(action)

        edit_menu = self.menuBar().addMenu("&Editar")
        self.act_undo = self._action("&Desfazer", "Ctrl+Z", self.undo_edit)
        self.act_redo = self._action("&Refazer", "Ctrl+Shift+Z", self.redo_edit)
        edit_menu.addAction(self.act_undo)
        edit_menu.addAction(self.act_redo)

        project_menu = self.menuBar().addMenu("&Projeto")
        self.act_rename = self._action("&Renomear...", None, self.rename_project)
        project_menu.addAction(self.act_rename)
        self.act_face = self._action("Configurar rosto...", "Ctrl+Shift+F", self.edit_face)
        project_menu.addAction(self.act_face)
        self.act_mask = self._action("Editar máscara...", "Ctrl+Shift+M", self.edit_mask)
        project_menu.addAction(self.act_mask)
        self.act_characters=self._action("Biblioteca de personagens…","F4",self.character_library)
        project_menu.addAction(self.act_characters)
        self.act_resources=self._action("Gerenciar recursos…",None,self.resource_manager)
        project_menu.addAction(self.act_resources)

        view_menu = self.menuBar().addMenu("&Exibir")
        self.act_zoom_in = self._action("Aproximar", "Ctrl+=", self._stage_zoom_in)
        self.act_zoom_out = self._action("Afastar", "Ctrl+-", self._stage_zoom_out)
        self.act_actual = self._action("Tamanho real", "Ctrl+1", self._stage_actual_size)
        self.act_fit = self._action("Ajustar à janela", "Ctrl+0", self._stage_fit)
        for action in (self.act_zoom_in, self.act_zoom_out, self.act_actual, self.act_fit):
            view_menu.addAction(action)
        view_menu.addSeparator()
        view_menu.addAction(self._layers_dock.toggleViewAction())
        view_menu.addAction(self._dock.toggleViewAction())

    def _build_toolbar(self):
        toolbar=QToolBar("Ferramentas principais",self);toolbar.setObjectName("principal")
        toolbar.setMovable(False);toolbar.setIconSize(QSize(18,18))
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.addToolBar(toolbar)
        groups=(
            ((self.act_new,"Novo",QStyle.StandardPixmap.SP_FileIcon),
             (self.act_open,"Abrir",QStyle.StandardPixmap.SP_DialogOpenButton),
             (self.act_save,"Salvar",QStyle.StandardPixmap.SP_DialogSaveButton)),
            ((self.act_import,"Importar",QStyle.StandardPixmap.SP_DirOpenIcon),
             (self.act_face,"Rosto",None),(self.act_mask,"Máscara",None),
             (self.act_characters,"Personagens",None),(self.act_resources,"Recursos",None)),
            ((self.act_export,"Exportar",QStyle.StandardPixmap.SP_DialogApplyButton),),
        )
        for index,group in enumerate(groups):
            if index:toolbar.addSeparator()
            for action,label,icon in group:
                if icon is not None:action.setIcon(self.style().standardIcon(icon))
                action.setIconText(label);toolbar.addAction(action)
        self._toolbar=toolbar

    def _action(self, text: str, shortcut: str | None, handler) -> QAction:
        action = QAction(text, self)
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
        action.triggered.connect(handler)
        self.addAction(action)
        return action

    def _build_central(self) -> None:
        self._stage = StageView(self)
        self._stage.setMinimumHeight(140)
        self.setCentralWidget(self._stage)

    def _build_layers_dock(self) -> None:
        self._layers_list = QListWidget(self)
        self._layers_list.setObjectName("lista_camadas")
        self._layers_list.currentRowChanged.connect(self._on_layer_row_changed)
        self._rename_layer_button = QPushButton("Renomear...")
        self._remove_layer_button = QPushButton("Remover")
        self._duplicate_layer_button=QPushButton("Duplicar camada")
        self._duplicate_layer_button.clicked.connect(self.duplicate_layer)
        self._rename_layer_button.clicked.connect(self.rename_layer)
        self._remove_layer_button.clicked.connect(self.remove_layer)
        container = QWidget(self)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(7,6,7,6);layout.setSpacing(4)
        self._layers_list.setMinimumHeight(45);layout.addWidget(self._layers_list,1)
        row=QHBoxLayout();row.setSpacing(4);row.addWidget(self._rename_layer_button);row.addWidget(self._remove_layer_button);layout.addLayout(row)
        layout.addWidget(self._duplicate_layer_button)
        self._layers_dock = QDockWidget("Camadas", self)
        self._layers_dock.setObjectName("painel_camadas")
        self._layers_dock.setWidget(container)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self._layers_dock)

    def _build_panel(self) -> None:
        self._panel = AdjustmentsPanel(self)
        self._panel.changed.connect(self._on_adjustments_changed)
        self._panel.gesture_finished.connect(self._on_gesture_finished)
        self._preview_pending = False
        self._preview_timer = QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.setInterval(PREVIEW_INTERVAL_MS)
        self._preview_timer.timeout.connect(self._draft_preview)
        self._settle_timer = QTimer(self)
        self._settle_timer.setSingleShot(True)
        self._settle_timer.setInterval(PREVIEW_SETTLE_MS)
        self._settle_timer.timeout.connect(self._final_preview)
        self._panel.crop_button.clicked.connect(self.begin_crop)
        self._panel.apply_crop_button.clicked.connect(self.apply_crop)
        self._panel.cancel_crop_button.clicked.connect(self.cancel_crop)
        self._panel.remove_crop_button.clicked.connect(self.remove_crop)
        self._dock = QDockWidget("Ajustes", self)
        self._dock.setObjectName("painel_ajustes")
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(self._panel)
        self._dock.setWidget(scroll)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self._dock)

    # --- estado visível ---------------------------------------------------

    def _refresh(self, stage_changed: bool = False) -> None:
        """Atualiza título, barra de status e menus. Redesenha a imagem só quando `stage_changed`."""
        dirty = self._controller.is_dirty
        marker = " *" if dirty else ""
        self.setWindowTitle(f"{APP_TITLE} — {self._controller.display_name}{marker}")
        location = str(self._controller.path) if self._controller.path else "Sem arquivo"
        self.statusBar().showMessage(f"Arquivo: {location}")
        self.act_undo.setEnabled(self._controller.can_undo)
        self.act_redo.setEnabled(self._controller.can_redo)
        self.act_export.setEnabled(self._active_layer() is not None)
        if stage_changed:
            if self._stage.crop_mode:
                self._finish_crop()
            self._choose_active_layer()
            self._preview_pending = False
            self._stage.set_image(self._current_image())
            self._sync_panel()

    def _active_layer(self) -> ImageLayer | None:
        return next((layer for layer in self._controller.project.layers if layer.id == self._active_layer_id), None)

    def _choose_active_layer(self) -> None:
        layers = self._controller.project.layers
        if any(layer.id == self._active_layer_id for layer in layers):
            return
        self._active_layer_id = layers[0].id if layers else None

    def _report(self, title: str, context: str, exc: Exception) -> None:
        """Registra a falha no arquivo de erros e mostra a mensagem ao usuário."""
        self._errors.record(context, exc)
        self._services.show_error(self, title, str(exc))

    def _current_image(self, max_side: int = PREVIEW_MAX_SIDE):
        if self._active_layer_id is None:
            return None
        try:
            return qimage_from_pil(self._controller.render_preview(self._active_layer_id, max_side=max_side))
        except ProjectError as exc:
            self._errors.record("exibir camada", exc)
            return None

    def _sync_panel(self) -> None:
        """Atualiza a lista de camadas e o painel de ajustes com a camada ativa."""
        layers = self._controller.project.layers
        active = self._active_layer()
        self._layers_list.blockSignals(True)
        self._layers_list.clear()
        for layer in layers:
            self._layers_list.addItem(layer.name)
        self._layers_list.setCurrentRow(layers.index(active) if active else -1)
        self._layers_list.blockSignals(False)
        self._panel.setEnabled(active is not None)
        self.act_face.setEnabled(active is not None)
        self.act_export.setEnabled(active is not None)
        self.act_mask.setEnabled(active is not None)
        self._panel.set_adjustments(active.adjustments if active else ImageAdjustments())
        if hasattr(self,"_timeline"): self._timeline.refresh()
        self._rename_layer_button.setEnabled(active is not None)
        self._remove_layer_button.setEnabled(active is not None)
        self._duplicate_layer_button.setEnabled(active is not None)

    def _on_layer_row_changed(self, row: int) -> None:
        layers = self._controller.project.layers
        if not 0 <= row < len(layers) or layers[row].id == self._active_layer_id:
            return
        if self._stage.crop_mode:
            self._finish_crop()
        self._active_layer_id = layers[row].id
        self._stage.set_image(self._current_image())
        self._sync_panel()
        self._refresh()

    def _after_edit(self) -> None:
        """Atualiza tela e painel depois de desfazer, refazer ou mudar o recorte."""
        self._choose_active_layer()
        self._preview_pending = False
        self._stage.replace_image(self._current_image())
        self._sync_panel()
        self._refresh()

    def _on_adjustments_changed(self, adjustments: ImageAdjustments) -> None:
        if self._stage.crop_mode or self._active_layer_id is None:
            return
        try:
            self._controller.set_adjustments(self._active_layer_id, adjustments, coalesce=True)
        except ProjectError as exc:
            self._report("Ajuste recusado", "ajustar camada", exc)
            self._sync_panel()
            return
        self._timeline.player.pause();self._timeline.invalidate_render()
        # O modelo muda a cada evento. Durante a mudança, o palco mostra um rascunho no máximo a cada
        # PREVIEW_INTERVAL_MS. Quando a mudança para (PREVIEW_SETTLE_MS) ou o controle é solto, sai a prévia final.
        self._preview_pending = True
        if not self._preview_timer.isActive():
            self._preview_timer.start()
        self._settle_timer.start()
        self._refresh()

    def _draft_preview(self) -> None:
        if not self._preview_pending or self._stage.crop_mode:
            return
        self._stage.replace_image(self._current_image(PREVIEW_DRAFT_MAX_SIDE))

    def _final_preview(self) -> None:
        self._preview_timer.stop()
        self._settle_timer.stop()
        if not self._preview_pending or self._stage.crop_mode:
            return
        self._preview_pending = False
        self._stage.replace_image(self._current_image(PREVIEW_MAX_SIDE))

    def _on_gesture_finished(self) -> None:
        """Soltar o controle fecha o passo do histórico e mostra a prévia final sem esperar."""
        self._controller.end_gesture()
        self._final_preview()

    # --- ações ------------------------------------------------------------

    def new_project(self) -> None:
        if not self._confirm_discard():
            return
        self._controller.new()
        self._recovery.clear()
        self._refresh(stage_changed=True)

    def open_project(self) -> None:
        if not self._confirm_discard():
            return
        path = self._services.choose_open_path(self)
        if not path:
            return
        try:
            self._controller.open(path)
        except ProjectError as exc:
            self._report("Não foi possível abrir o projeto", f"abrir projeto {path}", exc)
            return
        self._recovery.clear()
        self._refresh(stage_changed=True)

    def save_project(self) -> bool:
        if self._controller.path is None:
            return self.save_project_as()
        return self._save(lambda: self._controller.save())

    def save_project_as(self) -> bool:
        suggested = f"{self._controller.display_name}{FILE_EXTENSION}"
        path = self._services.choose_save_path(self, suggested)
        if not path:
            return False
        target = Path(path)
        if target.suffix.lower() != FILE_EXTENSION:
            target = target.with_name(target.name + FILE_EXTENSION)
        return self._save(lambda: self._controller.save_as(target))

    def export_media(self):
        if self._active_layer():
            from animaface2d.ui.export_dialog import ExportDialog
            ExportDialog(self).run()
        else:self.statusBar().showMessage("Selecione uma camada para exportar.",5000)

    def rename_project(self) -> None:
        text = self._services.ask_text(self, "Renomear projeto", "Nome do projeto:", self._controller.display_name)
        if text is None:
            return
        try:
            self._controller.rename(text)
        except ProjectError as exc:
            self._report("Nome inválido", "renomear projeto", exc)
            return
        self._refresh()

    def import_image(self) -> None:
        path = self._services.choose_image_path(self)
        if not path:
            return
        try:
            layer = self._controller.import_image(path)
        except (ProjectError, OSError) as exc:
            self._report("Não foi possível importar a imagem", f"importar imagem {path}", exc)
            return
        self._active_layer_id = layer.id
        self._refresh(stage_changed=True)
        if derive_layer_name(Path(path).name)[1]:
            self.statusBar().showMessage(
                "O nome da camada foi abreviado para caber no limite. O nome completo do arquivo está guardado na imagem.",
                10000,
            )

    def edit_mask(self) -> None:
        layer = self._active_layer()
        if layer is None:
            return
        if self._stage.crop_mode:
            self.cancel_crop()
        self._on_gesture_finished()
        from animaface2d.ui.mask_editor import MaskEditorDialog
        try:
            dialog = MaskEditorDialog(self._controller, layer, self._errors, self)
            if dialog.exec():
                self._controller.set_mask(layer.id, dialog.mask)
                self._after_edit()
        except ProjectError as exc:
            self._report("Não foi possível editar a máscara", "máscara", exc)

    def edit_face(self) -> None:
        layer = self._active_layer()
        if layer is None:
            return
        if self._stage.crop_mode:
            self.cancel_crop()
        self._on_gesture_finished()
        from animaface2d.ui.face_editor import FaceEditorDialog
        try:
            dialog = FaceEditorDialog(self._controller, layer, self._errors, self)
            if dialog.exec():
                self._controller.set_face_rig(layer.id, dialog.rig)
                self._after_edit()
        except ProjectError as exc:
            self._report("Não foi possível configurar o rosto", "fitting facial", exc)

    def rename_layer(self) -> None:
        layer = self._active_layer()
        if layer is None:
            return
        text = self._services.ask_text(self, "Renomear camada", "Nome da camada:", layer.name)
        if text is None:
            return
        if self._stage.crop_mode:
            self._finish_crop()
        try:
            self._controller.rename_layer(layer.id, text)
        except ProjectError as exc:
            self._report("Nome inválido", "renomear camada", exc)
            return
        self._after_edit()

    def remove_layer(self) -> None:
        layer = self._active_layer()
        if layer is None:
            return
        if self._stage.crop_mode:
            self._finish_crop()
        try:self._controller.remove_layer(layer.id)
        except ProjectError as exc:
            self._report("Não foi possível remover a camada","remover camada",exc);return
        self._active_layer_id = None
        self._after_edit()

    def duplicate_layer(self):
        layer=self._active_layer()
        if not layer:return
        try:
            new=self._controller.duplicate_layer(layer.id)
            self._active_layer_id=new.id;self._refresh(stage_changed=True)
        except ProjectError as exc:self._report("Duplicar camada","duplicar camada",exc)

    def character_library(self):
        from animaface2d.ui.character_dialog import CharacterDialog
        try:CharacterDialog(self).exec()
        except (ProjectError,OSError) as exc:self._report("Biblioteca","abrir biblioteca",exc)

    def resource_manager(self):
        from animaface2d.ui.resource_dialog import ResourceDialog
        ResourceDialog(self).exec()

    def autosave_now(self):
        self._recovery.request(force=True)

    def recover_projects(self):
        from animaface2d.ui.recovery import RecoveryDialog
        try:
            dialog=RecoveryDialog(self._recovery,self)
            if dialog.exec() and self._confirm_discard():
                self._recovery.recover(dialog.selected)
                self._refresh(stage_changed=True)
        except (ProjectError,OSError) as exc:self._report("Não foi possível recuperar","recuperar projeto",exc)

    def offer_recovery(self):
        try:
            if self._recovery.candidates():self.recover_projects()
        except (ProjectError,OSError) as exc:self._report("Recuperação","consultar cópias",exc)

    def undo_edit(self) -> None:
        if self._stage.crop_mode:
            self._finish_crop()
        if self._controller.undo():
            self._after_edit()

    def redo_edit(self) -> None:
        if self._stage.crop_mode:
            self._finish_crop()
        if self._controller.redo():
            self._after_edit()

    # --- recorte ----------------------------------------------------------

    def begin_crop(self) -> None:
        layer = self._active_layer()
        if layer is None:
            return
        try:
            source = qimage_from_pil(self._controller.render_source(layer.id))
        except ProjectError as exc:
            self._report("Não foi possível recortar", "aplicar recorte", exc)
            return
        crop = layer.adjustments.crop
        initial = (crop.x, crop.y, crop.width, crop.height) if crop else None
        self._controller.end_gesture()
        self._preview_timer.stop()
        self._settle_timer.stop()
        self._preview_pending = False
        self._stage.begin_crop(source, initial)
        self._panel.set_crop_mode(True)
        self.statusBar().showMessage("Arraste na imagem para escolher a área. Depois, Aplicar recorte.", 8000)

    def apply_crop(self) -> None:
        rect = self._stage.crop_rect()
        if rect is None:
            self.statusBar().showMessage("Escolha uma área de pelo menos 1 pixel antes de aplicar.", 5000)
            return
        layer = self._active_layer()
        if layer is None:
            self._finish_crop()
            return
        x, y, width, height = rect
        try:
            self._controller.set_adjustments(layer.id, replace(layer.adjustments, crop=Crop(x, y, width, height)))
        except ProjectError as exc:
            self._report("Recorte recusado", "aplicar recorte", exc)
            return
        self._finish_crop()
        self._after_edit()

    def cancel_crop(self) -> None:
        self._finish_crop()
        self._after_edit()

    def remove_crop(self) -> None:
        layer = self._active_layer()
        if layer is None or layer.adjustments.crop is None:
            return
        try:
            self._controller.set_adjustments(layer.id, replace(layer.adjustments, crop=None))
        except ProjectError as exc:
            self._report("Recorte recusado", "remover recorte", exc)
            return
        self._after_edit()

    def _finish_crop(self) -> None:
        self._stage.end_crop()
        self._panel.set_crop_mode(False)

    # --- zoom (menu Exibir) -----------------------------------------------

    def _stage_zoom_in(self) -> None:
        self._stage.zoom_in()

    def _stage_zoom_out(self) -> None:
        self._stage.zoom_out()

    def _stage_actual_size(self) -> None:
        self._stage.actual_size()

    def _stage_fit(self) -> None:
        self._stage.fit_to_view()

    # --- apoio ------------------------------------------------------------

    def _save(self, action) -> bool:
        try:
            action()
        except ProjectError as exc:
            self._report("Não foi possível salvar o projeto", "salvar projeto", exc)
            return False
        self._recovery.clear()
        self._refresh()
        return True

    def _confirm_discard(self) -> bool:
        """True quando é seguro substituir o projeto atual."""
        if not self._controller.is_dirty:
            return True
        choice = self._services.ask_save_changes(self)
        if choice == "save":
            return self.save_project()
        return choice == "discard"

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._confirm_discard():
            self._recovery.close()
            self._timeline.shutdown()
            event.accept()
        else:
            event.ignore()
