from PySide6.QtWidgets import QApplication, QGraphicsView, QGraphicsScene, QGraphicsRectItem, QGraphicsPixmapItem
from PySide6.QtGui import QPixmap, QMouseEvent, QPen, QColor, QWheelEvent
from PySide6.QtCore import QRectF, Qt, Signal
from icecream import ic
from components.resource_path_helper import resource_path

class FrameViewport(QGraphicsView):
    placeholder_list_changed = Signal(dict)
    qr_code_placeholder_added = Signal(dict)

    def __init__(self, img_path=None):
        super().__init__()

        self.scene = QGraphicsScene()
        self.setScene(self.scene)

        self.pixmap_item = QGraphicsPixmapItem()
        self.scene.addItem(self.pixmap_item)

        self.start_point = None
        self.current_rect_item = None

        self.qr_code_min_size = 50  # Minimum size for the QR code box
        self.qr_code_rect_item = None  # To track the single QR code box
        self.is_qr_code_mode = False

        if img_path:
            self.set_pixmap(img_path)
        self.rectangles = []
        self.current_placeholder_id = 1

        self.zoom_factor = 1.05
    
    def set_is_qr_code_mode(self, state:bool):
        self.is_qr_code_mode = state

    def qrCodeMode(self):
        return self.is_qr_code_mode
    
    def set_pixmap(self, img_path:str):
        if img_path:
            self.pixmap = QPixmap(img_path)
        else:
            self.pixmap = QPixmap(resource_path("assets/imgs/Rectangle.png"))
        self.pixmap_item.setPixmap(self.pixmap)
        self.setSceneRect(0, 0, self.pixmap.width(), self.pixmap.height())
        self.fitInView(self.pixmap_item, aspectRadioMode=Qt.KeepAspectRatio)

    def setQRCodePlaceholderOnViewport(self, placeholder:dict):

        self.resetTransform()
        rect = QRectF(
            placeholder["x"], 
            placeholder["y"], 
            placeholder["width"], 
            placeholder["height"]
        )
        rect_item = QGraphicsRectItem(rect)
        self.scene.removeItem(rect_item)
        self.qr_code_rect_item = rect_item
        self.scene.addItem(self.qr_code_rect_item)
        
    def setPlaceholderList(self, placeholders:list):
        # clear the scene of placeholders of previous preset
        for placeholder_item in self.rectangles:
            self.scene.removeItem(placeholder_item["rect"])

        self.rectangles.clear()
        self.current_placeholder_id = 1
        self.resetTransform()

        # go through all the new placeholders in the list
        for placeholder in placeholders:
            adjusted_rect = QRectF(
                placeholder["x"], 
                placeholder["y"], 
                placeholder["width"], 
                placeholder["height"]
                )
            # print(f'after: real values: {placeholder} adjusted values: {adjusted_rect}')
            self.rectangles.append({"id": self.current_placeholder_id, "rect": QGraphicsRectItem(adjusted_rect)})

        # and add them to the scene
        for placeholder in self.rectangles:
            self.scene.addItem(placeholder["rect"])


    def wheelEvent(self, event: QWheelEvent):
        """Handle zooming with the mouse wheel."""
        if event.angleDelta().y() > 0:  # Zoom in
            self.scale(self.zoom_factor, self.zoom_factor)
        else:  # Zoom out
            self.scale(1 / self.zoom_factor, 1 / self.zoom_factor)

    def mousePressEvent(self, event: QMouseEvent):
        scene_pos = self.mapToScene(event.pos())
        if event.button() == Qt.LeftButton:
            self.start_point = self.mapToScene(event.pos())

            self.start_point.setX(max(0, min(self.start_point.x(), self.pixmap.width())))
            self.start_point.setY(max(0, min(self.start_point.y(), self.pixmap.height())))

            self.current_rect_item = QGraphicsRectItem()
            self.current_rect_item.setPen(QPen(QColor("blue" if self.is_qr_code_mode else "red")))
            self.scene.addItem(self.current_rect_item)

        elif event.button() == Qt.RightButton:
            # Check if a rectangle was clicked, and remove it if so
            for rect_item in self.rectangles:
                if rect_item["rect"].rect().contains(scene_pos):
                    # remove in placeholders list
                    # we need to find a way to identify the rectangle being removed
                    self.placeholder_list_changed.emit({"placeholder_id": rect_item["id"], "action": "delete"})

                    # remove in the scene
                    self.scene.removeItem(rect_item["rect"])
                    self.rectangles.remove(rect_item)
                    break

    def mouseMoveEvent(self, event: QMouseEvent):
        if self.start_point and self.current_rect_item:
            # Update the rectangle size as the mouse moves, ensuring it stays inside the image bounds
            current_point = self.mapToScene(event.pos())
            current_point.setX(max(0, min(current_point.x(), self.pixmap.width())))
            current_point.setY(max(0, min(current_point.y(), self.pixmap.height())))

            rect = QRectF(self.start_point, current_point).normalized()
            if self.is_qr_code_mode:
                # Enforce 1:1 aspect ratio for the QR code box
                side_length = max(rect.width(), rect.height())
                rect.setWidth(side_length)
                rect.setHeight(side_length)

                # Enforce minimum size for the QR code box
                if rect.width() < self.qr_code_min_size or rect.height() < self.qr_code_min_size:
                    rect.setWidth(self.qr_code_min_size)
                    rect.setHeight(self.qr_code_min_size)

            self.current_rect_item.setRect(rect)

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton and self.start_point and self.current_rect_item:
            # Finalize the rectangle and print its coordinates relative to the image
            rect = self.current_rect_item.rect()
            if rect.width() < 10 or rect.height() < 10:
                if self.current_rect_item and self.current_rect_item.scene() == self.scene:
                    self.scene.removeItem(self.current_rect_item)
                return
            
            scale_x =  self.pixmap.width() / self.scene.width()
            scale_y = self.pixmap.height() / self.scene.height()

            scale_factor_x = self.scene.width() / self.pixmap.width()
            scale_factor_y = self.scene.height() / self.pixmap.height() 
            print(f"self.scene.width(): {self.scene.width()} | self.scene.height(): {self.scene.height()}")
            print(f"self.pixmap.width(): {self.pixmap.width()} | self.pixmap.height(): {self.pixmap.height()}")
            print(f"scale_x: {scale_x} | scale_y: {scale_y}")
            print(f"scale_factor_x: {scale_factor_x} | scale_factor_y: {scale_factor_y}")

            # Apply linear interpolation to scale the rectangle coordinates and dimensions
            scaled_rect = QRectF(
                rect.x() * scale_x * scale_factor_x, 
                rect.y() * scale_y * scale_factor_y,
                rect.width() * scale_x * scale_factor_x,
                rect.height() * scale_y * scale_factor_y
            )
            if self.is_qr_code_mode:
                # Remove the previous QR code box, if any
                if self.qr_code_rect_item:
                    self.scene.removeItem(self.qr_code_rect_item)

                # Keep only the new QR code box
                self.qr_code_rect_item = self.current_rect_item
                qr_code_placeholder_dict = {
                    "x": scaled_rect.x(),
                    "y": scaled_rect.y(),
                    "width": scaled_rect.width(),
                    "height": scaled_rect.height(),
                }
                self.qr_code_placeholder_added.emit(qr_code_placeholder_dict)
                # print(f"QR Code Box: {scaled_rect}")
            else:
                self.rectangles.append({"id": self.current_placeholder_id, "rect": self.current_rect_item})
                placeholder_dict = {
                    "placeholder_id": str(self.current_placeholder_id),
                    "action": "add",
                    "x": scaled_rect.x(), 
                    "y": scaled_rect.y(), 
                    "width": scaled_rect.width(), 
                    "height": scaled_rect.height()
                    }
                # print(f"before: Rectangle coordinates relative to the image (real resolution): {placeholder_dict}")
                self.placeholder_list_changed.emit(placeholder_dict)
                self.current_placeholder_id += 1 # increase the "id" for the placeholders each add new one, to have a unique identifier

            self.start_point = None
            self.current_rect_item = None
