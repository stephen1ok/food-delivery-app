# Food Ordering App

A Glovo-style food ordering desktop app built with **Python**, **PyQt5**, and **Qt Designer**. The design is inspired by the FoodRush mobile app, using an orange and white theme.

## Features

- Browse a food menu with prices in naira (₦)
- Choose a quantity with a spin box (resets to 1 after each add)
- Add foods to a cart
- Remove a selected item from the cart
- Clear the whole cart with one click
- Automatic **Subtotal**, **Delivery Fee** (₦500), and **Total**
- **Place Order** button that is only enabled when the cart has items
- Order confirmation pop-up

## Screenshot

Add a screenshot of the app here:

![App screenshot](screenshot.png)

## Requirements

- Python 3.10 or newer
- PyQt5

Install PyQt5 with:

pip install PyQt5

## How to Run

1. Download or clone this project.
2. Make sure `main.py` and `food_order.ui` are in the same folder.
3. Open a terminal in that folder and run:

```
py main.py
```

## Project Files

| File | Purpose |
|------|---------|
| `main.py` | Python code: menu, cart logic, totals, and styling |
| `food_order.ui` | Window design made in Qt Designer |

## How It Works

- The window layout is designed in Qt Designer and loaded with `uic.loadUi()`.
- The menu is stored in a Python dictionary (food name and price).
- Each cart line stores the food, quantity, and cost. The subtotal is calculated by adding up every cart line.
- The delivery fee is only added when the cart has items.

## Planned Improvements

- Save each order to a file
- Ask for the customer's name, phone number, and delivery address
- Search bar to filter the menu
- Food photos and a more modern layout
- Promo code box

