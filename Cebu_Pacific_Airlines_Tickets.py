"""
Cebu Pacific Airlines Tickets - Airline Ticket Ordering System
T1012L Computer Programming Concepts 2 (team project)

Enhanced version:
- Seat class (Economy / Premium / Business) with price multipliers
- Travel date with validation (today or later)
- Student / Senior / PWD 20% discount
- Read-only destination list and a quantity spinner
- Same destination + class + date lines are merged instead of duplicated
- Receipt preview before confirming a purchase
- Order history viewer for saved receipts
- Order number refreshes after every purchase
- price_list.csv is only created if it does not exist (edits are kept)
- Keyboard shortcuts: Enter (in booking fields) = add,
  Delete (in order table) = remove, Ctrl+B = buy,
  Ctrl+H = history, Esc = exit

Standard library only (tkinter, csv, os, re, datetime).
"""

import tkinter as tk
from tkinter import ttk, messagebox
import csv
import os
import re
from datetime import datetime, date, timedelta

# --- Settings ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PRICE_FILE = os.path.join(BASE_DIR, "price_list.csv")
ORDERS_DIR = os.path.join(BASE_DIR, "orders")

BLUE = "#0078D7"
DARK_BLUE = "#005A9E"
YELLOW = "#FFD200"
LIGHT = "#F4F8FC"
RED = "#D9342B"

SEAT_CLASSES = {          # class name -> price multiplier
    "Economy": 1.0,
    "Premium Economy": 1.5,
    "Business": 2.5,
}
DISCOUNTS = {             # discount name -> rate
    "None": 0.0,
    "Student (20%)": 0.20,
    "Senior Citizen (20%)": 0.20,
    "PWD (20%)": 0.20,
}
MAX_QTY = 9


# --- Core Classes ---
class Product:
    def __init__(self, item_number, item_name, unit, currency, price):
        self.item_number = item_number
        self.item_name = item_name
        self.unit = unit
        self.currency = currency
        self.price = float(price)


class OrderItem:
    def __init__(self, product: Product, quantity: int,
                 seat_class="Economy", travel_date=None):
        self.product = product
        self.quantity = quantity
        self.seat_class = seat_class
        self.travel_date = travel_date or date.today().strftime('%Y-%m-%d')

    @property
    def unit_price(self):
        return self.product.price * SEAT_CLASSES.get(self.seat_class, 1.0)

    @property
    def line_total(self):
        return self.quantity * self.unit_price

    def same_ticket(self, other):
        return (self.product.item_number == other.product.item_number
                and self.seat_class == other.seat_class
                and self.travel_date == other.travel_date)


class OrderHeader:
    def __init__(self, name, address, contact, discount="None"):
        self.name = name
        self.address = address
        self.contact = contact
        self.discount = discount
        self.date = datetime.today().strftime('%Y-%m-%d')


class OrderLine:
    def __init__(self):
        self.items = []

    def add_item(self, order_item: OrderItem):
        """Adds a ticket line. Merges it with a matching line if one exists.
        Returns the index of the line that was added or updated."""
        for i, existing in enumerate(self.items):
            if existing.same_ticket(order_item):
                existing.quantity += order_item.quantity
                return i
        self.items.append(order_item)
        return len(self.items) - 1

    def remove_index(self, index):
        del self.items[index]

    def clear_items(self):
        self.items.clear()

    def total_tickets(self):
        return sum(item.quantity for item in self.items)

    def subtotal(self):
        return sum(item.line_total for item in self.items)

    def discount_amount(self, discount="None"):
        return self.subtotal() * DISCOUNTS.get(discount, 0.0)

    def total_amount(self, discount="None"):
        return self.subtotal() - self.discount_amount(discount)


# --- Helpers ---
def peso(amount):
    return f"₱{amount:,.2f}"


def initialize_ticket_price_list():
    """Creates price_list.csv with default prices only if it is missing,
    so price changes made in the CSV are not overwritten."""
    if os.path.exists(PRICE_FILE):
        return
    tickets = {
        "001": ["Boracay", "Ticket", "PHP", 20000],
        "002": ["Batanes", "Ticket", "PHP", 25000],
        "003": ["Palawan", "Ticket", "PHP", 40000],
        "004": ["Siargao", "Ticket", "PHP", 30000],
    }
    with open(PRICE_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["Item Number", "Item Name", "Unit", "Currency", "Price"])
        for key, value in tickets.items():
            writer.writerow([key] + value)


def load_products_from_csv():
    products = []
    try:
        with open(PRICE_FILE, "r", newline="", encoding="utf-8") as file:
            for row in csv.DictReader(file):
                try:
                    products.append(Product(row["Item Number"], row["Item Name"],
                                            row["Unit"], row["Currency"], row["Price"]))
                except (KeyError, ValueError):
                    continue  # skip broken rows instead of crashing
    except FileNotFoundError:
        print("price_list.csv not found.")
    return products


def get_product_by_name(name, products):
    for p in products:
        if p.item_name == name:
            return p
    return None


def next_order_number():
    """Returns the next free order number, e.g. 251122_000003."""
    today = datetime.today().strftime('%y%m%d')
    os.makedirs(ORDERS_DIR, exist_ok=True)
    count = 1
    while os.path.exists(os.path.join(ORDERS_DIR, f"{today}_{count:06d}.txt")):
        count += 1
    return f"{today}_{count:06d}"


def generate_order_filename():
    return os.path.join(ORDERS_DIR, next_order_number() + ".txt")


def validate_name(name):
    return bool(re.fullmatch(r"[A-Za-zÀ-ÿÑñ .,'-]{2,60}", name))


def validate_contact(contact):
    return contact.isdigit() and len(contact) == 11 and contact.startswith("09")


def parse_travel_date(text):
    """Returns a date if text is YYYY-MM-DD and not in the past, else None."""
    try:
        d = datetime.strptime(text.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None
    if d < date.today() or d > date.today() + timedelta(days=365):
        return None
    return d


def build_receipt(order_number, header: OrderHeader, order: OrderLine):
    line = "=" * 58
    dash = "-" * 58
    out = [
        line,
        "CEBU PACIFIC AIRLINES TICKETS - OFFICIAL RECEIPT".center(58),
        line,
        f"Order Number : {order_number}",
        f"Order Date   : {header.date}",
        f"Passenger    : {header.name}",
        f"Address      : {header.address}",
        f"Contact      : {header.contact}",
        dash,
        f"{'Destination':<12}{'Class':<17}{'Travel':<11}{'Qty':>4}{'Amount':>14}",
        dash,
    ]
    for item in order.items:
        out.append(f"{item.product.item_name:<12}{item.seat_class:<17}"
                   f"{item.travel_date:<11}{item.quantity:>4}{peso(item.line_total):>14}")
        out.append(f"{'':<12}@ {peso(item.unit_price)} each")
    out += [
        dash,
        f"{'Tickets':<30}{order.total_tickets():>28}",
        f"{'Subtotal':<30}{peso(order.subtotal()):>28}",
    ]
    if DISCOUNTS.get(header.discount, 0):
        out.append(f"{('Discount: ' + header.discount):<30}"
                   f"{'-' + peso(order.discount_amount(header.discount)):>28}")
    out += [
        f"{'TOTAL (PHP)':<30}{peso(order.total_amount(header.discount)):>28}",
        line,
        "Thank you for flying with us!".center(58),
        "School project - not an actual airline receipt.".center(58),
        line,
    ]
    return "\n".join(out) + "\n"


# --- GUI ---
class TicketApp:
    def __init__(self, root):
        self.root = root
        self.order = OrderLine()

        initialize_ticket_price_list()
        self.products = load_products_from_csv()

        root.title("Cebu Pacific Airlines Tickets Menu")
        root.geometry("980x760")
        root.minsize(900, 700)
        root.configure(bg=BLUE)

        self._style()
        self._build_header()
        self._build_body()
        self._build_footer()
        self._bind_keys()

        root.protocol("WM_DELETE_WINDOW", self.exit_app)
        if not self.products:
            messagebox.showerror("Price List", "No tickets found in price_list.csv.")

    # ---------- layout ----------
    def _style(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Treeview", rowheight=26, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"),
                        background=DARK_BLUE, foreground="white")
        style.map("Treeview", background=[("selected", BLUE)])
        style.map("Treeview.Heading", background=[("active", BLUE)])
        style.configure("TCombobox", padding=3)
        style.configure("TLabelframe", background=LIGHT)
        style.configure("TLabelframe.Label", background=LIGHT,
                        foreground=DARK_BLUE, font=("Segoe UI", 11, "bold"))

    def _build_header(self):
        header = tk.Frame(self.root, bg=DARK_BLUE)
        header.pack(fill="x")
        tk.Label(header, text="✈  Cebu Pacific Airlines Tickets", font=("Segoe UI", 20, "bold"),
                 fg=YELLOW, bg=DARK_BLUE).pack(side="left", padx=18, pady=12)

        info = tk.Frame(header, bg=DARK_BLUE)
        info.pack(side="right", padx=18)
        tk.Label(info, text=f"Order Date: {datetime.today().strftime('%Y-%m-%d')}",
                 font=("Segoe UI", 10, "bold"), fg="white", bg=DARK_BLUE).pack(anchor="e")
        self.order_no_var = tk.StringVar()
        tk.Label(info, textvariable=self.order_no_var, font=("Segoe UI", 10, "bold"),
                 fg="white", bg=DARK_BLUE).pack(anchor="e")
        self.refresh_order_number()

    def _build_body(self):
        body = tk.Frame(self.root, bg=BLUE)
        body.pack(fill="both", expand=True, padx=14, pady=10)
        body.columnconfigure(0, weight=1, uniform="col")
        body.columnconfigure(1, weight=1, uniform="col")
        body.rowconfigure(1, weight=1)

        # Passenger details
        pax = ttk.LabelFrame(body, text="Passenger Details", padding=10)
        pax.grid(row=0, column=0, sticky="nsew", padx=(0, 7), pady=(0, 10))
        self.entry_name = self._field(pax, "Passenger Name:", 0)
        self.entry_address = self._field(pax, "Address:", 1)
        self.entry_contact = self._field(pax, "Contact No (09XXXXXXXXX):", 2)

        tk.Label(pax, text="Discount:", bg=LIGHT).grid(row=3, column=0, sticky="e", pady=3, padx=(0, 6))
        self.discount_var = tk.StringVar(value="None")
        cb_disc = ttk.Combobox(pax, textvariable=self.discount_var, values=list(DISCOUNTS),
                               state="readonly", width=24)
        cb_disc.grid(row=3, column=1, sticky="w", pady=3)
        cb_disc.bind("<<ComboboxSelected>>", lambda e: self.update_total())
        tk.Label(pax, text="Valid ID must be shown at check-in.", bg=LIGHT, fg="#555",
                 font=("Segoe UI", 8)).grid(row=4, column=1, sticky="w")
        pax.columnconfigure(1, weight=1)

        # Ticket selection
        sel = ttk.LabelFrame(body, text="Book a Flight", padding=10)
        sel.grid(row=0, column=1, sticky="nsew", padx=(7, 0), pady=(0, 10))

        tk.Label(sel, text="Destination:", bg=LIGHT).grid(row=0, column=0, sticky="e", pady=3, padx=(0, 6))
        self.combo_item = ttk.Combobox(sel, values=[p.item_name for p in self.products],
                                       state="readonly", width=22)
        self.combo_item.grid(row=0, column=1, sticky="w", pady=3)
        self.combo_item.bind("<<ComboboxSelected>>", lambda e: self.update_price_preview())

        tk.Label(sel, text="Seat Class:", bg=LIGHT).grid(row=1, column=0, sticky="e", pady=3, padx=(0, 6))
        self.class_var = tk.StringVar(value="Economy")
        cb_class = ttk.Combobox(sel, textvariable=self.class_var, values=list(SEAT_CLASSES),
                                state="readonly", width=22)
        cb_class.grid(row=1, column=1, sticky="w", pady=3)
        cb_class.bind("<<ComboboxSelected>>", lambda e: self.update_price_preview())

        tk.Label(sel, text="Travel Date (YYYY-MM-DD):", bg=LIGHT).grid(row=2, column=0, sticky="e", pady=3, padx=(0, 6))
        self.date_var = tk.StringVar(value=(date.today() + timedelta(days=7)).strftime("%Y-%m-%d"))
        self.entry_date = tk.Entry(sel, textvariable=self.date_var, width=25)
        self.entry_date.grid(row=2, column=1, sticky="w", pady=3)

        tk.Label(sel, text="Quantity:", bg=LIGHT).grid(row=3, column=0, sticky="e", pady=3, padx=(0, 6))
        self.qty_var = tk.StringVar(value="1")
        self.spin_qty = tk.Spinbox(sel, from_=1, to=MAX_QTY, textvariable=self.qty_var, width=6,
                                   command=self.update_price_preview)
        self.spin_qty.grid(row=3, column=1, sticky="w", pady=3)
        self.qty_var.trace_add("write", lambda *a: self.update_price_preview())

        self.preview_var = tk.StringVar(value="Select a destination")
        tk.Label(sel, textvariable=self.preview_var, bg=LIGHT, fg=DARK_BLUE,
                 font=("Segoe UI", 10, "bold")).grid(row=4, column=0, columnspan=2, pady=(6, 4))

        tk.Button(sel, text="Add to Order  (Enter)", bg=YELLOW, font=("Segoe UI", 10, "bold"),
                  relief="flat", cursor="hand2", command=self.add_to_order
                  ).grid(row=5, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        sel.columnconfigure(1, weight=1)

        # Available tickets (menu)
        menu = ttk.LabelFrame(body, text="Available Tickets  (double-click to pick)", padding=8)
        menu.grid(row=1, column=0, sticky="nsew", padx=(0, 7))
        menu_cols = ("No", "Destination", "Economy", "Premium", "Business")
        self.menu_table = ttk.Treeview(menu, columns=menu_cols, show="headings", height=6)
        widths = (45, 110, 95, 95, 95)
        for col, w in zip(menu_cols, widths):
            self.menu_table.heading(col, text=col)
            self.menu_table.column(col, width=w, anchor="center")
        for p in self.products:
            self.menu_table.insert("", "end", values=(
                p.item_number, p.item_name,
                peso(p.price * SEAT_CLASSES["Economy"]),
                peso(p.price * SEAT_CLASSES["Premium Economy"]),
                peso(p.price * SEAT_CLASSES["Business"])))
        self.menu_table.pack(fill="both", expand=True)
        self.menu_table.bind("<Double-1>", self.pick_from_menu)

        # Order table
        orders = ttk.LabelFrame(body, text="Your Order", padding=8)
        orders.grid(row=1, column=1, sticky="nsew", padx=(7, 0))
        cols = ("Destination", "Class", "Travel", "Qty", "Total")
        self.order_table = ttk.Treeview(orders, columns=cols, show="headings", height=6)
        widths = (95, 115, 90, 40, 100)
        for col, w in zip(cols, widths):
            self.order_table.heading(col, text=col)
            self.order_table.column(col, width=w, anchor="center")
        self.order_table.pack(fill="both", expand=True)

        btns = tk.Frame(orders, bg=LIGHT)
        btns.pack(fill="x", pady=(6, 0))
        tk.Button(btns, text="Remove Selected (Del)", bg=YELLOW, relief="flat", cursor="hand2",
                  font=("Segoe UI", 9, "bold"), command=self.remove_selected
                  ).pack(side="left", expand=True, fill="x", padx=(0, 3))
        tk.Button(btns, text="Clear Order", bg=YELLOW, relief="flat", cursor="hand2",
                  font=("Segoe UI", 9, "bold"), command=self.confirm_clear
                  ).pack(side="left", expand=True, fill="x", padx=(3, 0))

    def _field(self, parent, label, row):
        tk.Label(parent, text=label, bg=LIGHT).grid(row=row, column=0, sticky="e", pady=3, padx=(0, 6))
        entry = tk.Entry(parent, width=32)
        entry.grid(row=row, column=1, sticky="ew", pady=3)
        return entry

    def _build_footer(self):
        footer = tk.Frame(self.root, bg=BLUE)
        footer.pack(fill="x", padx=14, pady=(0, 6))

        totals = tk.Frame(footer, bg=BLUE)
        totals.pack(side="left")
        self.subtotal_var = tk.StringVar()
        self.discount_amt_var = tk.StringVar()
        self.total_var = tk.StringVar()
        tk.Label(totals, textvariable=self.subtotal_var, fg="white", bg=BLUE,
                 font=("Segoe UI", 10)).pack(anchor="w")
        tk.Label(totals, textvariable=self.discount_amt_var, fg="white", bg=BLUE,
                 font=("Segoe UI", 10)).pack(anchor="w")
        tk.Label(totals, textvariable=self.total_var, fg=YELLOW, bg=BLUE,
                 font=("Segoe UI", 16, "bold")).pack(anchor="w")

        actions = tk.Frame(footer, bg=BLUE)
        actions.pack(side="right")
        tk.Button(actions, text="Order History", bg="white", fg=DARK_BLUE, relief="flat",
                  font=("Segoe UI", 10, "bold"), cursor="hand2", padx=12, pady=6,
                  command=self.show_history).pack(side="left", padx=4)
        tk.Button(actions, text="Buy Ticket", bg=YELLOW, fg=DARK_BLUE, relief="flat",
                  font=("Segoe UI", 12, "bold"), cursor="hand2", padx=18, pady=6,
                  command=self.buy_ticket).pack(side="left", padx=4)
        tk.Button(actions, text="Exit", bg=RED, fg="white", relief="flat",
                  font=("Segoe UI", 10, "bold"), cursor="hand2", padx=14, pady=6,
                  command=self.exit_app).pack(side="left", padx=4)

        self.status_var = tk.StringVar(value="Ready.")
        tk.Label(self.root, textvariable=self.status_var, anchor="w", bg=DARK_BLUE, fg="white",
                 font=("Segoe UI", 9), padx=10).pack(fill="x", side="bottom")
        self.update_total()

    def _bind_keys(self):
        # Enter adds only from the booking fields, Delete only from the order table,
        # so typing in the passenger fields is not affected.
        for widget in (self.combo_item, self.spin_qty, self.entry_date):
            widget.bind("<Return>", lambda e: self.add_to_order())
        self.order_table.bind("<Delete>", lambda e: self.remove_selected())
        self.root.bind("<Control-b>", lambda e: self.buy_ticket())
        self.root.bind("<Control-h>", lambda e: self.show_history())
        self.root.bind("<Escape>", lambda e: self.exit_app())

    # ---------- actions ----------
    def set_status(self, text):
        self.status_var.set(text)

    def refresh_order_number(self):
        self.order_no_var.set(f"Order Number: {next_order_number()}")

    def update_price_preview(self):
        product = get_product_by_name(self.combo_item.get(), self.products)
        qty = self.qty_var.get()
        if not product:
            self.preview_var.set("Select a destination")
            return
        if not qty.isdigit() or not 1 <= int(qty) <= MAX_QTY:
            self.preview_var.set(f"Quantity must be 1 to {MAX_QTY}")
            return
        unit = product.price * SEAT_CLASSES.get(self.class_var.get(), 1.0)
        self.preview_var.set(f"{qty} × {peso(unit)} = {peso(unit * int(qty))}")

    def update_total(self):
        discount = self.discount_var.get()
        self.subtotal_var.set(f"Subtotal: {peso(self.order.subtotal())}   "
                              f"({self.order.total_tickets()} ticket/s)")
        if DISCOUNTS.get(discount, 0):
            self.discount_amt_var.set(f"Discount ({discount}): -{peso(self.order.discount_amount(discount))}")
        else:
            self.discount_amt_var.set("Discount: none")
        self.total_var.set(f"TOTAL: {peso(self.order.total_amount(discount))} PHP")

    def refresh_order_table(self):
        self.order_table.delete(*self.order_table.get_children())
        for item in self.order.items:
            self.order_table.insert("", "end", values=(
                item.product.item_name, item.seat_class, item.travel_date,
                item.quantity, peso(item.line_total)))
        self.update_total()

    def pick_from_menu(self, event=None):
        selected = self.menu_table.focus()
        if selected:
            name = self.menu_table.item(selected, "values")[1]
            self.combo_item.set(name)
            self.update_price_preview()

    def add_to_order(self):
        product = get_product_by_name(self.combo_item.get(), self.products)
        qty = self.qty_var.get().strip()
        if not product:
            messagebox.showwarning("Invalid Input", "Please select a destination.")
            return
        if not qty.isdigit() or not 1 <= int(qty) <= MAX_QTY:
            messagebox.showwarning("Invalid Input", f"Quantity must be a whole number from 1 to {MAX_QTY}.")
            return
        travel = parse_travel_date(self.date_var.get())
        if not travel:
            messagebox.showwarning("Invalid Date",
                                   "Enter a travel date as YYYY-MM-DD, from today up to one year ahead.")
            return

        item = OrderItem(product, int(qty), self.class_var.get(), travel.strftime("%Y-%m-%d"))
        if self.order.total_tickets() + item.quantity > MAX_QTY * 2:
            messagebox.showwarning("Limit Reached", f"An order can have at most {MAX_QTY * 2} tickets.")
            return
        index = self.order.add_item(item)
        self.refresh_order_table()
        row = self.order_table.get_children()[index]
        self.order_table.selection_set(row)
        self.order_table.see(row)

        self.combo_item.set("")
        self.qty_var.set("1")
        self.update_price_preview()
        self.set_status(f"Added {qty} {item.seat_class} ticket/s to {product.item_name}.")

    def remove_selected(self):
        selected = self.order_table.selection()
        if not selected:
            self.set_status("Select a line in Your Order to remove it.")
            return
        indexes = sorted((self.order_table.index(i) for i in selected), reverse=True)
        for index in indexes:
            self.order.remove_index(index)
        self.refresh_order_table()
        self.set_status(f"Removed {len(indexes)} line/s.")

    def clear_order(self):
        self.order.clear_items()
        self.refresh_order_table()

    def confirm_clear(self):
        if self.order.items and messagebox.askyesno("Clear Order", "Remove all tickets from this order?"):
            self.clear_order()
            self.set_status("Order cleared.")

    def validate_passenger(self):
        name = self.entry_name.get().strip()
        address = self.entry_address.get().strip()
        contact = self.entry_contact.get().strip().replace(" ", "").replace("-", "")

        if not name or not address or not contact:
            messagebox.showwarning("Missing Info", "Please fill out all passenger fields.")
            return None
        if not validate_name(name):
            messagebox.showwarning("Invalid Name", "Name should only contain letters, spaces, and . , ' -")
            self.entry_name.focus_set()
            return None
        if len(address) < 5:
            messagebox.showwarning("Invalid Address", "Please enter a complete address.")
            self.entry_address.focus_set()
            return None
        if not validate_contact(contact):
            messagebox.showwarning("Invalid Contact", "Contact number must be 11 digits and start with 09.")
            self.entry_contact.focus_set()
            return None
        return OrderHeader(name, address, contact, self.discount_var.get())

    def buy_ticket(self):
        header = self.validate_passenger()
        if not header:
            return
        if not self.order.items:
            messagebox.showwarning("Empty Order", "Please add at least one ticket to the order.")
            return
        order_number = next_order_number()
        receipt = build_receipt(order_number, header, self.order)
        self.show_receipt("Review Your Order", receipt,
                          on_confirm=lambda: self.save_order(order_number, receipt, header))

    def save_order(self, order_number, receipt, header):
        filename = os.path.join(ORDERS_DIR, order_number + ".txt")
        if os.path.exists(filename):          # another purchase took this number
            order_number = next_order_number()
            receipt = build_receipt(order_number, header, self.order)
            filename = os.path.join(ORDERS_DIR, order_number + ".txt")
        try:
            with open(filename, "w", encoding="utf-8") as f:
                f.write(receipt)
        except OSError as err:
            messagebox.showerror("Save Failed", f"Could not save the receipt:\n{err}")
            return

        total = self.order.total_amount(header.discount)
        messagebox.showinfo("Purchase Complete",
                            f"Ticket purchased successfully!\n\nOrder Number: {order_number}\n"
                            f"Total: {peso(total)} PHP\n\nReceipt saved to orders/{order_number}.txt")
        for entry in (self.entry_name, self.entry_address, self.entry_contact):
            entry.delete(0, tk.END)
        self.discount_var.set("None")
        self.clear_order()
        self.refresh_order_number()
        self.set_status(f"Order {order_number} saved.")

    # ---------- windows ----------
    def show_receipt(self, title, text, on_confirm=None):
        win = tk.Toplevel(self.root)
        win.title(title)
        win.configure(bg=LIGHT)
        win.transient(self.root)
        win.grab_set()

        box = tk.Text(win, width=62, height=26, font=("Consolas", 10), relief="flat", padx=10, pady=10)
        box.insert("1.0", text)
        box.configure(state="disabled")
        box.pack(padx=12, pady=12, fill="both", expand=True)

        bar = tk.Frame(win, bg=LIGHT)
        bar.pack(fill="x", padx=12, pady=(0, 12))

        def copy():
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            self.set_status("Receipt copied to clipboard.")

        tk.Button(bar, text="Copy", relief="flat", bg="white", command=copy).pack(side="left")
        if on_confirm:
            def confirm():
                win.destroy()
                on_confirm()
            tk.Button(bar, text="Confirm Purchase", bg=YELLOW, fg=DARK_BLUE, relief="flat",
                      font=("Segoe UI", 10, "bold"), padx=12, command=confirm).pack(side="right")
            tk.Button(bar, text="Back", relief="flat", bg="white", padx=12,
                      command=win.destroy).pack(side="right", padx=6)
        else:
            tk.Button(bar, text="Close", relief="flat", bg="white", padx=12,
                      command=win.destroy).pack(side="right")

    def show_history(self):
        os.makedirs(ORDERS_DIR, exist_ok=True)
        files = sorted((f for f in os.listdir(ORDERS_DIR) if f.endswith(".txt")), reverse=True)

        win = tk.Toplevel(self.root)
        win.title("Order History")
        win.geometry("760x480")
        win.configure(bg=LIGHT)
        win.transient(self.root)

        left = tk.Frame(win, bg=LIGHT)
        left.pack(side="left", fill="y", padx=(12, 6), pady=12)
        tk.Label(left, text=f"{len(files)} saved order/s", bg=LIGHT, fg=DARK_BLUE,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        listbox = tk.Listbox(left, width=22, font=("Consolas", 10), activestyle="none")
        listbox.pack(fill="y", expand=True, pady=(4, 0))
        for f in files:
            listbox.insert("end", f.replace(".txt", ""))

        box = tk.Text(win, font=("Consolas", 10), relief="flat", padx=10, pady=10)
        box.pack(side="left", fill="both", expand=True, padx=(6, 12), pady=12)
        box.insert("1.0", "Select an order on the left to view its receipt."
                   if files else "No orders yet. Buy a ticket to create one.")
        box.configure(state="disabled")

        def show(event=None):
            if not listbox.curselection():
                return
            name = listbox.get(listbox.curselection()[0]) + ".txt"
            try:
                with open(os.path.join(ORDERS_DIR, name), encoding="utf-8") as f:
                    content = f.read()
            except (OSError, UnicodeDecodeError) as err:
                content = f"Could not open {name}:\n{err}"
            box.configure(state="normal")
            box.delete("1.0", "end")
            box.insert("1.0", content)
            box.configure(state="disabled")

        listbox.bind("<<ListboxSelect>>", show)

    def exit_app(self):
        if self.order.items and not messagebox.askyesno(
                "Exit", "You have tickets that are not bought yet. Exit anyway?"):
            return
        self.root.destroy()


def main():
    root = tk.Tk()
    TicketApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
