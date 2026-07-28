from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from musicclean.widgets import ClickSlider


def test_click_slider_emits_seek_for_clicked_position() -> None:
    app = QApplication.instance() or QApplication([])
    slider = ClickSlider(Qt.Orientation.Horizontal)
    slider.resize(200, 30)
    slider.setRange(0, 1000)
    requested: list[int] = []
    slider.seek_requested.connect(requested.append)
    slider.show()
    app.processEvents()

    QTest.mouseClick(slider, Qt.MouseButton.LeftButton, pos=QPoint(150, 15))

    assert requested
    assert 700 <= requested[-1] <= 800
    assert slider.value() == requested[-1]
