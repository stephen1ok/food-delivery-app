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
            "Egusi & Fufu": 2000,
            "Amala & Ewedu": 2000,
            "Suya": 1500,
        }

        # Setup that runs ONE time only
        self.delivery_fee = 500
        self.spinBox.setMinimum(1)
        self.resize(900, 650)

        for name, price in self.menu_items.items():
            self.menuList.addItem(f"{name} - ₦{price}")

        # Remember each picture + name and where they start
        self.setup_food_cards()

        # Total label: subtotal, delivery fee and total all show here
        self.totallabel.setGeometry(46, 540, 300, 100)
        self.totallabel.setStyleSheet("font-size: 14px; font-weight: bold;")
        self.totallabel.raise_()

        # Button connections
        self.addButton.clicked.connect(self.add_to_cart)
        self.removeButton.clicked.connect(self.remove_from_cart)
        self.pushButton.clicked.connect(self.place_order)
        self.clear_cartButton.clicked.connect(self.clear_cart)
        self.SearchButtons.clicked.connect(self.search_food)

        # Search when Enter is pressed and while typing
        self.searchInput.returnPressed.connect(self.search_food)
        self.searchInput.textChanged.connect(self.search_food)

        self.pushButton.setEnabled(False)
        self.update_total()

    # SAVE EACH FOOD PICTURE + NAME AND THEIR STARTING POSITIONS
    def setup_food_cards(self):
        self.food_cards = {}
        self.card_order = []
        self.slots = []

        for name in self.menu_items:
            for caption in self.findChildren(QtWidgets.QLineEdit):
                if caption.text().strip() != name:
                    continue

                c = caption.geometry()
                for pic in self.findChildren(QtWidgets.QLabel):
                    g = pic.geometry()
                    is_above = 0 <= c.top() - g.bottom() < 40
                    same_column = g.left() < c.right() and g.right() > c.left()
                    if is_above and same_column:
                        self.food_cards[name] = (pic, caption)
                        self.card_order.append(name)
                        self.slots.append((pic.pos(), caption.pos()))

    # SEARCH FOOD
    def search_food(self):
        search_text = self.searchInput.text().lower().strip()

        # 1. Filter the list
        for i in range(self.menuList.count()):
            item = self.menuList.item(i)
            item.setHidden(search_text not in item.text().lower())

        # 2. Hide all pictures and names first
        for name in self.card_order:
            pic, caption = self.food_cards[name]
            pic.hide()
            caption.hide()

        # 3. Move the matching ones into the first slots
        matches = [n for n in self.card_order if search_text in n.lower()]

        for index, name in enumerate(matches):
            pic, caption = self.food_cards[name]
            pic_pos, caption_pos = self.slots[index]
            pic.move(pic_pos)
            caption.move(caption_pos)
            pic.show()
            caption.show()

    # ADD TO CART
    def add_to_cart(self):
        item = self.menuList.currentItem()

        if item is None:
            return

        name, price_text = item.text().rsplit(" - ", 1)
        price = int(price_text.replace("₦", ""))
        qty = self.spinBox.value()
        cost = price * qty

        self.cartList.addItem(f"{name} x{qty} - ₦{cost}")

        self.update_total()
        self.spinBox.setValue(1)

    # REMOVE FROM CART
    def remove_from_cart(self):
        row = self.cartList.currentRow()

        if row == -1:
            return

        self.cartList.takeItem(row)
        self.update_total()

    # CLEAR CART
    def clear_cart(self):
        self.cartList.clear()
        self.update_total()

    # UPDATE TOTAL
    def update_total(self):
        subtotal = 0

        for i in range(self.cartList.count()):
            cost = int(self.cartList.item(i).text().split("₦")[1])
            subtotal += cost

        fee = self.delivery_fee if self.cartList.count() > 0 else 0
        total = subtotal + fee

        self.totallabel.setText(
            f"Subtotal: ₦{subtotal}\n"
            f"Delivery Fee: ₦{fee}\n"
            f"Total: ₦{total}"
        )

        self.pushButton.setEnabled(self.cartList.count() > 0)

    # PLACE ORDER
    def place_order(self):
        total = self.totallabel.text()

        QtWidgets.QMessageBox.information(
            self,
            "Order Placed",
            f"Your order has been placed!\n{total}"
        )

        self.cartList.clear()
        self.update_total()


app = QtWidgets.QApplication(sys.argv)
window = FoodOrderApp()
window.show()
sys.exit(app.exec_())