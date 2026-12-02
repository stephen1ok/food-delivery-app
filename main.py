import os
import sys
import json
import shutil
from PyQt5.QtCore import QPoint, QSize, Qt, QTimer
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QMessageBox, QSpinBox, QPushButton, QLabel,
    QDialog, QVBoxLayout, QComboBox, QFileDialog, QLineEdit, QGridLayout,
    QLayout, QRadioButton, QListWidget
)
from PyQt5 import uic

PER_ROW = 3

# Restaurants in each city (add more cities and restaurants here)
RESTAURANTS = {
    "Abuja": ["Chicken Republic", "Street Bukka", "Item7 Go"],
    "Lagos": ["Mr Biggs", "Sweet Sensation", "Domino's Pizza"],
    "Port Harcourt": ["Kilimanjaro", "Tantalizers"],
}

# Where the saved menu changes and the new food pictures are kept
# (next to this Python file)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "menu_data.json")
IMAGE_DIR = os.path.join(BASE_DIR, "food_images")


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

        self.cities = ["Abuja", "Lagos", "Port Harcourt", "Ibadan", "Kano", "Enugu"]
        self.location = "Abuja"      # chosen in Profile (saved to the file)

        self.cart = {}
        self.orders = []
        self.selected_restaurant = ""   # restaurant chosen in Near By Restaurants
        self.new_picture_path = ""   # picture chosen in Settings
        self.extra_foods = []        # foods added from Settings (saved to the file)
        self.card_widgets = []       # parts of each food card (filled later)
        self.card_objs = []          # the grid item (layout or widget) of each card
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
        self.pushButton.clicked.connect(self.open_checkout)    # Place Order
        self.pushButton_2.clicked.connect(self.show_orders)    # My Orders
        self.pushButton_6.clicked.connect(self.open_settings)  # Settings

        # Profile button: found by its text, so you don't need its object name.
        # (If your button says something else, change "profile" below.)
        profile_button = next(
            (b for b in self.findChildren(QPushButton)
             if "profile" in b.text().lower()),
            None,
        )
        if profile_button:
            profile_button.clicked.connect(self.open_profile)
        else:
            print("Warning: could not find a button with 'Profile' in its text")

        # Near By Restaurants button: found by its text
        nearby_button = next(
            (b for b in self.findChildren(QPushButton)
             if "near" in b.text().lower()),
            None,
        )
        if nearby_button:
            nearby_button.clicked.connect(self.choose_restaurant)
        else:
            print("Warning: could not find a button with 'Near' in its text")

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
            next((w for w in g
                  if isinstance(w, (QLabel, QLineEdit)) and w.text().startswith("₦")),
                 None)
            for g in groups
        ]

        # Find which item of the grid holds each card.
        # Search uses this to put the matching cards back from the top left.
        self.card_objs = []
        for button in self.add_buttons:
            found = None
            if self.menu_grid is not None:
                for n in range(self.menu_grid.count()):
                    item = self.menu_grid.itemAt(n)
                    if item.widget() is not None:
                        obj = item.widget()
                        inside = [obj]
                    elif item.layout() is not None:
                        obj = item.layout()
                        inside = self.layout_widgets(obj)
                    else:
                        continue
                    if any(w is button or w.isAncestorOf(button) for w in inside):
                        found = obj
                        break
            self.card_objs.append(found)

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
            if i < len(self.card_objs) and self.card_objs[i] is None:
                print("   Warning: could not find this card in the grid")

        # The cards are ready, so load what was saved last time
        self.load_saved_data()

    def search_menu(self, text):
        text = text.strip().lower()

        # 1. Work out which foods match, and show or hide their parts
        matches = []
        for i, (name, price) in enumerate(self.menu):
            show = text in name.lower()      # empty text shows everything
            if i < len(self.card_widgets):
                for widget in self.card_widgets[i]:
                    widget.setVisible(show)
            if show:
                matches.append(i)

        # 2. Re-pack the grid so matching cards fill the spots from the top left
        if self.menu_grid is None or not self.card_objs:
            return

        while self.menu_grid.count():        # take every card out of the grid
            self.menu_grid.takeAt(0)

        for position, i in enumerate(matches):   # put back only the matches
            obj = self.card_objs[i] if i < len(self.card_objs) else None
            if obj is None:
                continue
            row = position // PER_ROW
            col = position % PER_ROW
            if isinstance(obj, QLayout):
                self.menu_grid.addLayout(obj, row, col)
            else:
                self.menu_grid.addWidget(obj, row, col)

    # ---------- Saving and loading ----------
    def save_data(self):
        """Save all prices and the foods added from Settings into a file."""
        data = {
            "prices": {name: price for name, price in self.menu},
            "extra_foods": self.extra_foods,
            "location": self.location,
        }
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError as error:
            print("Warning: could not save the menu:", error)

    def load_saved_data(self):
        """Load saved prices and added foods when the app starts."""
        if not os.path.exists(DATA_FILE):
            return
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError) as error:
            print("Warning: could not read the saved menu:", error)
            return

        # 0. Saved location
        self.location = data.get("location", self.location)

        # 1. Saved prices for the foods from the design
        prices = data.get("prices", {})
        for i, (name, price) in enumerate(self.menu):
            if name in prices:
                self.menu[i][1] = prices[name]
        # show the real price on every card (this also fixes a wrong label)
        for i, label in enumerate(self.price_labels):
            if label is not None and i < len(self.menu):
                label.setText(f"₦{self.menu[i][1]:,}")

        # 2. Foods that were added from Settings
        for extra in data.get("extra_foods", []):
            name = extra.get("name", "")
            picture = extra.get("picture", "")
            if not name:
                continue
            price = prices.get(name, 0)
            picture_path = os.path.join(IMAGE_DIR, picture) if picture else ""
            self.build_card(name, price, picture_path)
            self.extra_foods.append({"name": name, "picture": picture})

        if self.search_edit:
            self.search_menu(self.search_edit.text())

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

    # ---------- Near By Restaurants ----------
    def choose_restaurant(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Choose a restaurant")
        layout = QVBoxLayout(dialog)

        layout.addWidget(QLabel("Your location:"))
        city_box = QComboBox()
        city_box.addItems(RESTAURANTS.keys())
        layout.addWidget(city_box)

        layout.addWidget(QLabel("Restaurants near you:"))
        restaurant_list = QListWidget()
        layout.addWidget(restaurant_list)

        def show_restaurants():
            restaurant_list.clear()
            restaurant_list.addItems(RESTAURANTS[city_box.currentText()])

        city_box.currentIndexChanged.connect(show_restaurants)
        show_restaurants()

        def select():
            item = restaurant_list.currentItem()
            if item is None:
                QMessageBox.information(dialog, "Restaurant", "Select a restaurant first.")
                return
            self.selected_restaurant = item.text()
            self.setWindowTitle("Ordering from " + self.selected_restaurant)
            dialog.accept()

        select_button = QPushButton("Select")
        select_button.clicked.connect(select)
        layout.addWidget(select_button)

        dialog.exec_()

    # ---------- Checkout ----------
    def open_checkout(self):
        if not self.cart:
            QMessageBox.warning(self, "Order", "Your cart is empty.")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Checkout")
        layout = QVBoxLayout(dialog)

        layout.addWidget(QLabel("ITEM DETAILS"))
        for name, item in self.cart.items():
            line_total = item["price"] * item["qty"]
            layout.addWidget(QLabel(f"{name} x{item['qty']}  -  ₦{line_total:,}"))

        layout.addWidget(QLabel(""))
        layout.addWidget(QLabel("SHIPPING METHOD"))
        delivery_radio = QRadioButton("Delivery: ₦500")
        pickup_radio = QRadioButton("Pickup: FREE")
        delivery_radio.setChecked(True)
        layout.addWidget(delivery_radio)
        layout.addWidget(pickup_radio)

        layout.addWidget(QLabel(""))
        subtotal_label = QLabel()
        fee_label = QLabel()
        order_total_label = QLabel()
        layout.addWidget(subtotal_label)
        layout.addWidget(fee_label)
        layout.addWidget(order_total_label)

        def update_totals():
            fee = 500 if delivery_radio.isChecked() else 0
            subtotal_label.setText(f"Subtotal: ₦{self.total():,}")
            fee_label.setText("Shipping: FREE" if fee == 0 else f"Shipping: ₦{fee:,}")
            order_total_label.setText(f"Order total: ₦{self.total() + fee:,}")

        delivery_radio.toggled.connect(update_totals)
        update_totals()

        submit_button = QPushButton("Submit order")
        submit_button.clicked.connect(lambda: (dialog.accept(), self.place_order()))
        layout.addWidget(submit_button)

        dialog.exec_()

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

    # ---------- Profile ----------
    def open_profile(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Profile")
        layout = QVBoxLayout(dialog)

        layout.addWidget(QLabel("PROFILE"))
        layout.addWidget(QLabel("Choose your location:"))

        city_box = QComboBox()
        city_box.addItems(self.cities)
        city_box.setCurrentText(self.location)   # show the saved city
        layout.addWidget(city_box)

        current_label = QLabel(f"Current location: {self.location}")
        layout.addWidget(current_label)

        def save_location():
            self.location = city_box.currentText()
            self.save_data()
            current_label.setText(f"Current location: {self.location}")

        save_button = QPushButton("Save Location")
        save_button.clicked.connect(save_location)
        layout.addWidget(save_button)

        dialog.exec_()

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
        self.save_data()    # keep the new price for next time
        QMessageBox.information(
            self, "Settings", f"{self.menu[index][0]} is now ₦{new_price:,}."
        )

    def choose_picture(self, picture_label):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Choose a food picture", "", "Images (*.png *.jpg *.jpeg)"
        )
        if file_path:
            self.new_picture_path = file_path
            picture_label.setText("Picture: " + os.path.basename(file_path))

    def copy_style_from_first_card(self, name_label, price_label, spin, button):
        """Make a new card look like the first card in the design."""
        if not self.card_widgets:
            return
        first = self.card_widgets[0]
        first_name = next((w for w in first
                           if isinstance(w, (QLabel, QLineEdit))
                           and w.text() == self.menu[0][0]), None)
        first_price = self.price_labels[0] if self.price_labels else None
        first_spin = next((w for w in first if isinstance(w, QSpinBox)), None)
        first_button = next((w for w in first if isinstance(w, QPushButton)), None)

        for new, old in [(name_label, first_name), (price_label, first_price),
                         (spin, first_spin), (button, first_button)]:
            if old is not None:
                new.setStyleSheet(old.styleSheet())
                new.setFont(old.font())

    def first_picture_size(self):
        """The size of the first card's picture, so new pictures match it."""
        if self.card_widgets:
            for w in self.card_widgets[0]:
                if isinstance(w, QLabel) and w.pixmap() is not None \
                        and not w.pixmap().isNull():
                    return w.size()
        return QSize(200, 150)

    def build_card(self, name, price, picture_path):
        """Add a food to the menu list and build its card in the grid."""
        # 1. Save the food in the menu list
        self.menu.append([name, price])
        index = len(self.menu) - 1

        # 2. Build the new card (same parts as the other cards)
        card = QVBoxLayout()

        # picture: same size as the other pictures, cropped to fill the box
        size = self.first_picture_size()
        picture = QLabel()
        picture.setFixedSize(size)
        picture.setAlignment(Qt.AlignCenter)
        pixmap = QPixmap(picture_path) if picture_path else QPixmap()
        if not pixmap.isNull():
            pixmap = pixmap.scaled(
                size, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
            )
            x = (pixmap.width() - size.width()) // 2
            y = (pixmap.height() - size.height()) // 2
            picture.setPixmap(pixmap.copy(x, y, size.width(), size.height()))
        else:
            picture.setText("No picture")
        card.addWidget(picture)

        # Use a Line Edit (read only) if the first card uses Line Edits
        use_edit = bool(self.price_labels) and isinstance(self.price_labels[0], QLineEdit)

        def make_text_box(text):
            if use_edit:
                box = QLineEdit(text)
                box.setReadOnly(True)
                return box
            return QLabel(text)

        name_label = make_text_box(name)
        card.addWidget(name_label)

        price_label = make_text_box(f"₦{price:,}")
        card.addWidget(price_label)
        self.price_labels.append(price_label)

        spin = QSpinBox()
        card.addWidget(spin)

        button = QPushButton("Add to Cart")
        button.clicked.connect(lambda checked: self.add_to_cart(index, spin))
        card.addWidget(button)

        # copy the look of the first card onto the new card
        self.copy_style_from_first_card(name_label, price_label, spin, button)

        # 3. Put the card in the next free place in the grid
        row = index // PER_ROW
        col = index % PER_ROW
        self.menu_grid.addLayout(card, row, col)

        # 4. Let search know about the new card
        self.card_widgets.append([picture, name_label, price_label, spin, button])
        self.card_objs.append(card)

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
        if any(name.lower() == item[0].lower() for item in self.menu):
            QMessageBox.warning(self, "Add Food", f"{name} is already on the menu.")
            return

        # Copy the chosen picture into the food_images folder, so it is not lost
        # if the original picture is moved or deleted
        stored_picture = ""
        picture_path = ""
        if self.new_picture_path:
            try:
                os.makedirs(IMAGE_DIR, exist_ok=True)
                stored_picture = f"{len(self.menu)}_" + os.path.basename(
                    self.new_picture_path
                )
                picture_path = os.path.join(IMAGE_DIR, stored_picture)
                shutil.copy(self.new_picture_path, picture_path)
            except OSError as error:
                print("Warning: could not copy the picture:", error)
                stored_picture = ""
                picture_path = ""

        self.build_card(name, price, picture_path)

        # Remember this food, and save it to the file
        self.extra_foods.append({"name": name, "picture": stored_picture})
        self.save_data()

        if self.search_edit:
            self.search_menu(self.search_edit.text())

        QMessageBox.information(self, "Add Food", f"{name} added to the menu.")
        dialog.accept()   # close the Settings window


app = QApplication(sys.argv)
window = FoodOrderApp()
window.show()
sys.exit(app.exec_())