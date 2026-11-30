import sys
from PyQt5.QtCore import QPoint, Qt, QTimer
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QMessageBox, QSpinBox, QPushButton, QLabel,
    QDialog, QVBoxLayout, QComboBox, QFileDialog, QLineEdit, QGridLayout,
    QLayout
)
from PyQt5 import uic

PER_ROW = 3


class FoodOrderApp(QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi("food_order.ui", self)

        # Menu in the same order as on screen. It is a list that can change.
        self.menu = [
            ["Jollof Rice",     2500],
            ["Fried Rice",      2500],
            ["Chicken & Chips", 3500],
            ["Shawarma",        3000],
            ["Pizza",           4000],
            ["Burger",          3500],
            ["Coca-Cola",        800],
            ["Egusi & Fufu",    2000],
            ["Amala & Ewedu",   2000],
            ["Suya",            1500],
        ]

        self.cart = {}
        self.orders = []
        self.new_picture_path = ""   # picture chosen in Settings
        self.card_widgets = []       # parts of each food card (filled later)
        self.price_labels = []       # price label of each food (filled later)

        self.total_label = next(
            (l for l in self.findChildren(QLabel) if l.text().startswith("Total")),
            None,
        )

        spins = self.sort_by_screen_position(self.findChildren(QSpinBox))
        self.add_buttons = self.sort_by_screen_position(
            [b for b in self.findChildren(QPushButton) if b.text() == "Add to Cart"]
        )

        if len(spins) != len(self.menu) or len(self.add_buttons) != len(self.menu):
            print("Warning: found", len(spins), "spin boxes and",
                  len(self.add_buttons), "buttons, but the menu has",
                  len(self.menu), "items")

        # Find the grid that holds the food cards, so new cards can be added to it
        self.menu_grid = None
        if self.add_buttons:
            parent = self.add_buttons[-1].parentWidget()
            if parent is not None and isinstance(parent.layout(), QGridLayout):
                self.menu_grid = parent.layout()
        if self.menu_grid is None:
            print("Warning: could not find the grid layout of the food cards")

        # i is the position of the food in self.menu
        for i, (spin, button) in enumerate(zip(spins, self.add_buttons)):
            button.clicked.connect(
                lambda checked, i=i, s=spin: self.add_to_cart(i, s)
            )

        # Search box: the text box in the design (the highest one on the screen)
        line_edits = sorted(
            self.findChildren(QLineEdit), key=lambda e: e.mapTo(self, QPoint(0, 0)).y()
        )
        self.search_edit = line_edits[0] if line_edits else None
        if self.search_edit:
            self.search_edit.setPlaceholderText("Search food...")
            self.search_edit.textChanged.connect(self.search_menu)
            self.SearchButtons.clicked.connect(
                lambda: self.search_menu(self.search_edit.text())
            )
        else:
            print("Warning: could not find the search text box")

        self.removeButton.clicked.connect(self.remove_from_cart)
        self.clear_cartButton.clicked.connect(self.clear_cart)
        self.pushButton.clicked.connect(self.place_order)      # Place Order
        self.pushButton_2.clicked.connect(self.show_orders)    # My Orders
        self.pushButton_6.clicked.connect(self.open_settings)  # Settings

        self.refresh_cart()

        # Group the card parts AFTER the window is shown and the layout is ready
        QTimer.singleShot(0, self.setup_cards)

    def sort_by_screen_position(self, widgets):
        """Sort widgets top to bottom, then left to right inside each row."""
        items = [(w.mapTo(self, QPoint(0, 0)), w) for w in widgets]
        items.sort(key=lambda item: item[0].y())
        ordered = []
        for i in range(0, len(items), PER_ROW):
            row = sorted(items[i:i + PER_ROW], key=lambda item: item[0].x())
            ordered.extend(w for _, w in row)
        return ordered

    # ---------- Cards and Search ----------
    def layout_widgets(self, layout):
        """Every widget inside a layout, including inside smaller layouts."""
        found = []
        for i in range(layout.count()):
            item = layout.itemAt(i)
            if item.widget() is not None:
                found.append(item.widget())
            elif item.layout() is not None:
                found += self.layout_widgets(item.layout())
        return found

    def setup_cards(self):
        """For each Add to Cart button, find the layout that holds its whole card."""
        layouts = self.findChildren(QLayout)

        groups = []
        for button in self.add_buttons:
            best = [button]
            for layout in layouts:
                widgets = self.layout_widgets(layout)
                if button not in widgets:
                    continue
                # a layout with 2 or more Add buttons is the whole menu, not a card
                buttons_inside = [w for w in widgets if w in self.add_buttons]
                if len(buttons_inside) != 1:
                    continue
                if len(widgets) > len(best):
                    best = widgets
            groups.append(best)

        self.card_widgets = groups
        self.price_labels = [
            next((w for w in g if isinstance(w, QLabel) and w.text().startswith("₦")),
                 None)
            for g in groups
        ]

        # Show what was found, so mistakes are easy to see
        for i, group in enumerate(groups):
            parts = [
                (w.text() if isinstance(w, (QLabel, QPushButton)) else type(w).__name__)
                for w in group
            ]
            name = self.menu[i][0] if i < len(self.menu) else "?"
            print("Card", i + 1, name, "->", len(group), "parts:", parts)
            if len(group) < 5:
                print("   Warning: this card has fewer than 5 parts")

    def search_menu(self, text):
        text = text.strip().lower()
        for i, (name, price) in enumerate(self.menu):
            show = text in name.lower()      # empty text shows everything
            if i < len(self.card_widgets):
                for widget in self.card_widgets[i]:
                    widget.setVisible(show)

    # ---------- Cart ----------
    def add_to_cart(self, index, spin):
        name, price = self.menu[index]   # always reads the CURRENT price
        qty = spin.value()
        if qty == 0:
            QMessageBox.information(self, "Cart", "Choose a quantity first.")
            return
        if name in self.cart:
            self.cart[name]["qty"] += qty
        else:
            self.cart[name] = {"price": price, "qty": qty}
        spin.setValue(0)
        self.refresh_cart()

    def remove_from_cart(self):
        row = self.cartList.currentRow()
        names = list(self.cart.keys())
        if row < 0 or row >= len(names):
            QMessageBox.information(self, "Cart", "Select an item to remove.")
            return
        del self.cart[names[row]]
        self.refresh_cart()

    def clear_cart(self):
        self.cart.clear()
        self.refresh_cart()

    def total(self):
        return sum(i["price"] * i["qty"] for i in self.cart.values())

    def refresh_cart(self):
        self.cartList.clear()
        for name, item in self.cart.items():
            line_total = item["price"] * item["qty"]
            self.cartList.addItem(f"{name} x{item['qty']}  -  ₦{line_total:,}")
        if self.total_label:
            self.total_label.setText(f"Total: ₦{self.total():,}")

    # ---------- Orders ----------
    def place_order(self):
        if not self.cart:
            QMessageBox.warning(self, "Order", "Your cart is empty.")
            return
        order_items = [f"{name} x{item['qty']}" for name, item in self.cart.items()]
        self.orders.append({"items": order_items, "total": self.total()})
        QMessageBox.information(
            self, "Order placed", f"Order placed! Total: ₦{self.total():,}"
        )
        self.clear_cart()

    def show_orders(self):
        if not self.orders:
            QMessageBox.information(self, "My Orders", "You have no orders yet.")
            return
        text = ""
        for number, order in enumerate(self.orders, start=1):
            text += f"Order {number}: {', '.join(order['items'])}\n"
            text += f"   Total: ₦{order['total']:,}\n\n"
        QMessageBox.information(self, "My Orders", text)

    # ---------- Settings ----------
    def open_settings(self):
        self.new_picture_path = ""   # start with no picture chosen

        dialog = QDialog(self)
        dialog.setWindowTitle("Settings")
        layout = QVBoxLayout(dialog)

        # --- Part 1: change a price ---
        layout.addWidget(QLabel("CHANGE PRICE"))
        layout.addWidget(QLabel("Choose a food:"))
        food_box = QComboBox()
        for name, price in self.menu:
            food_box.addItem(name)
        layout.addWidget(food_box)

        layout.addWidget(QLabel("New price:"))
        price_box = QSpinBox()
        price_box.setRange(0, 1000000)
        price_box.setSingleStep(100)
        price_box.setPrefix("₦")
        price_box.setValue(self.menu[0][1])
        layout.addWidget(price_box)

        food_box.currentIndexChanged.connect(
            lambda i: price_box.setValue(self.menu[i][1])
        )

        save_button = QPushButton("Save Price")
        save_button.clicked.connect(
            lambda: self.save_price(food_box.currentIndex(), price_box.value())
        )
        layout.addWidget(save_button)

        # --- Part 2: add a new food ---
        layout.addWidget(QLabel(""))
        layout.addWidget(QLabel("ADD NEW FOOD"))

        layout.addWidget(QLabel("Food name:"))
        name_edit = QLineEdit()
        layout.addWidget(name_edit)

        layout.addWidget(QLabel("Price:"))
        new_price_box = QSpinBox()
        new_price_box.setRange(0, 1000000)
        new_price_box.setSingleStep(100)
        new_price_box.setPrefix("₦")
        layout.addWidget(new_price_box)

        picture_label = QLabel("No picture chosen")
        picture_button = QPushButton("Choose Picture")
        picture_button.clicked.connect(lambda: self.choose_picture(picture_label))
        layout.addWidget(picture_button)
        layout.addWidget(picture_label)

        add_button = QPushButton("Add Food")
        add_button.clicked.connect(
            lambda: self.add_new_food(
                name_edit.text().strip(), new_price_box.value(), dialog
            )
        )
        layout.addWidget(add_button)

        dialog.exec_()

    def save_price(self, index, new_price):
        self.menu[index][1] = new_price
        if index < len(self.price_labels) and self.price_labels[index] is not None:
            self.price_labels[index].setText(f"₦{new_price:,}")
        QMessageBox.information(
            self, "Settings", f"{self.menu[index][0]} is now ₦{new_price:,}."
        )

    def choose_picture(self, picture_label):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Choose a food picture", "", "Images (*.png *.jpg *.jpeg)"
        )
        if file_path:
            self.new_picture_path = file_path
            picture_label.setText("Picture: " + file_path.split("/")[-1])

    def add_new_food(self, name, price, dialog):
        if not name:
            QMessageBox.warning(self, "Add Food", "Type the food name first.")
            return
        if price <= 0:
            QMessageBox.warning(self, "Add Food", "Enter a price above 0.")
            return
        if self.menu_grid is None:
            QMessageBox.warning(
                self, "Add Food", "Could not find the menu grid in your design."
            )
            return

        # 1. Save the food in the menu list
        self.menu.append([name, price])
        index = len(self.menu) - 1

        # 2. Build the new card (same parts as the other cards)
        card = QVBoxLayout()

        picture = QLabel()
        picture.setMinimumSize(200, 150)
        picture.setAlignment(Qt.AlignCenter)
        if self.new_picture_path:
            pixmap = QPixmap(self.new_picture_path).scaled(
                200, 150, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            picture.setPixmap(pixmap)
        else:
            picture.setText("No picture")
        card.addWidget(picture)

        name_label = QLabel(name)
        name_label.setStyleSheet("font-weight: bold;")
        card.addWidget(name_label)

        price_label = QLabel(f"₦{price:,}")
        price_label.setStyleSheet("font-weight: bold;")
        card.addWidget(price_label)
        self.price_labels.append(price_label)

        spin = QSpinBox()
        card.addWidget(spin)

        button = QPushButton("Add to Cart")
        button.clicked.connect(lambda checked: self.add_to_cart(index, spin))
        card.addWidget(button)

        # 3. Put the card in the next free place in the grid
        row = index // PER_ROW
        col = index % PER_ROW
        self.menu_grid.addLayout(card, row, col)

        # 4. Let search know about the new card
        self.card_widgets.append([picture, name_label, price_label, spin, button])
        if self.search_edit:
            self.search_menu(self.search_edit.text())

        QMessageBox.information(self, "Add Food", f"{name} added to the menu.")
        dialog.accept()   # close the Settings window


app = QApplication(sys.argv)
window = FoodOrderApp()
window.show()
sys.exit(app.exec_())