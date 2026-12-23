from PIL import Image
import pytest
from animaface2d.core.mask import LayerMask, MaskStroke
from animaface2d.core.errors import ProjectDataError
from animaface2d.engine.mask import apply_mask
from animaface2d.app.controller import ProjectController
from animaface2d.io.error_log import ErrorLog
from animaface2d.ui.mask_editor import MaskEditorDialog


def test_mask_hides_and_restores_without_revealing_original_alpha():
    source=Image.new("RGBA",(100,100),(50,80,90,130))
    erase=MaskStroke(((.5,.5),),.1)
    mask=LayerMask((erase,))
    result=apply_mask(source,mask)
    assert result.getpixel((50,50))[3]==0
    assert result.getpixel((0,0))[3]==130
    restored=apply_mask(source,mask.appended(MaskStroke(((.5,.5),),.1,restore=True)))
    assert restored.getpixel((50,50))==source.getpixel((50,50))
    assert source.getpixel((50,50))[3]==130
    assert LayerMask.from_dict(mask.to_dict())==mask


def test_mask_rejects_bad_stroke():
    with pytest.raises(ProjectDataError):
        MaskStroke(((.5,2.),),.1)


def test_mask_persists_and_undo_works(tmp_path):
    path=tmp_path/"a.png";Image.new("RGBA",(100,100),"red").save(path)
    c=ProjectController();layer=c.import_image(path)
    mask=LayerMask((MaskStroke(((.5,.5),),.1),))
    c.set_mask(layer.id,mask)
    assert c.render_layer(layer.id).getpixel((50,50))[3]==0
    assert c.render_preview(layer.id).getpixel((50,50))[3]==0
    assert c.render_source(layer.id).getpixel((50,50))[3]==255
    c.undo();assert c.render_layer(layer.id).getpixel((50,50))[3]==255
    c.redo()
    project=tmp_path/"a.af2d";c.save_as(project)
    d=ProjectController();d.open(project)
    assert d.project.layers[0].mask==mask
    assert d.render_layer(layer.id).getpixel((50,50))[3]==0


def test_mask_dialog_paint_undo_redo_and_cancel(qapp,tmp_path):
    path=tmp_path/"a.png";Image.new("RGBA",(100,100),"red").save(path)
    c=ProjectController();layer=c.import_image(path)
    dlg=MaskEditorDialog(c,layer,ErrorLog(tmp_path))
    dlg._paint(((.5,.5),))
    assert dlg.stage._image.pixelColor(50,50).alpha()==0
    dlg._undo();assert dlg.stage._image.pixelColor(50,50).alpha()==255
    dlg._redo();assert dlg.stage._image.pixelColor(50,50).alpha()==0
    dlg.reject();assert c.project.layers[0].mask is None


def test_mask_mouse_stroke(qapp,tmp_path):
    from PySide6.QtCore import Qt,QPoint
    from PySide6.QtTest import QTest
    path=tmp_path/"a.png";Image.new("RGBA",(100,100),"red").save(path)
    c=ProjectController();layer=c.import_image(path)
    dlg=MaskEditorDialog(c,layer,ErrorLog(tmp_path))
    dlg.show();qapp.processEvents()
    stage=dlg.stage
    p=(stage.origin).toPoint()+QPoint(50,50)
    QTest.mousePress(stage,Qt.MouseButton.LeftButton,pos=p)
    QTest.mouseMove(stage,p+QPoint(5,5))
    QTest.mouseRelease(stage,Qt.MouseButton.LeftButton,pos=p+QPoint(5,5))
    assert len(dlg.mask.strokes)==1
    assert dlg.stage._image.pixelColor(50,50).alpha()==0
    dlg.reject()
