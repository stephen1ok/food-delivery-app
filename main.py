import sys
from PyQt5 import QtWidgets, uic

class FoodOrderApp(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi("food_order.ui", self)

        self.menu_items = {
            "Jollof Rice": 2500,
            "Fried Rice": 2500,
            "Chicken & Chips": 3500,
            "Shawarma": 3000,
            "Pizza": 4000,
            "Burger": 3500,
            "Coca-Cola": 800,
        }

        for name, price in self.menu_items.items():
            self.menuList.addItem(f"{name} - ₦{price}")

        self.spinBox.setMinimum(1)
        self.delivery_fee = 500
        self.label.setGeometry(46, 350, 241, 80)
        self.label.setStyleSheet("font-size: 16px; font-weight: bold;")

        self.setStyleSheet("""
            QMainWindow { background-color: white; }
            QPushButton {
                background-color: #FF6B00;
                color: white;
                border-radius: 8px;
                padding: 6px;
                font-weight: bold;
            }
            QPushButton:disabled { background-color: #CCCCCC; }
            QListWidget {
                border: 2px solid #FF6B00;
                padding: 4px;
            }
        """)

        self.addButton.clicked.connect(self.add_to_cart)
        self.removeButton.clicked.connect(self.remove_from_cart)
        self.pushButton.clicked.connect(self.place_order)
        self.pushButton.setEnabled(False)
        self.clear_cartButton.clicked.connect(self.clear_cart)
        self.update_total()

    def add_to_cart(self):
        item = self.menuList.currentItem()
        if item is None:
            return
        name = item.text().split(" - ")[0]
        qty = self.spinBox.value()
        cost = self.menu_items[name] * qty
        self.cartList.addItem(f"{name} x{qty} - ₦{cost}")
        self.update_total()
        self.spinBox.setValue(1)

    def remove_from_cart(self):
        row = self.cartList.currentRow()
        if row == -1:
            return
        self.cartList.takeItem(row)
        self.update_total()

    def clear_cart(self):
        self.cartList.clear()
        self.update_total()

    def update_total(self):
        subtotal = 0
        for i in range(self.cartList.count()):
            cost = int(self.cartList.item(i).text().split("₦")[1])
            subtotal += cost

        fee = self.delivery_fee if self.cartList.count() > 0 else 0
        total = subtotal + fee

        self.label.setText(
            f"Subtotal: ₦{subtotal}\nDelivery Fee: ₦{fee}\nTotal: ₦{total}"
        )
        self.pushButton.setEnabled(self.cartList.count() > 0)

    def place_order(self):
        total = self.label.text()
        QtWidgets.QMessageBox.information(
            self, "Order Placed", f"Your order has been placed!\n{total}"
        )
        self.cartList.clear()
        self.update_total()

app = QtWidgets.QApplication(sys.argv)
window = FoodOrderApp()
window.show()
sys.exit(app.exec_())