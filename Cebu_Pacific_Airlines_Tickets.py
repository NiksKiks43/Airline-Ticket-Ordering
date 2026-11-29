"""
Cebu Pacific Airlines Tickets - Airline Ticket Ordering System
T1012L Computer Programming Concepts 2 (team project)

Enhanced version:
- Modern flat design: card layout, clickable destination tiles,
  seat-class toggle, order summary panel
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


# --- GUI (modern flat design) ---
BG = "#F3F6FB"          # app background
CARD = "#FFFFFF"        # card background
BORDER = "#E3E8F0"      # card border
PRIMARY = "#0B63CE"     # main blue
PRIMARY_DARK = "#084C9E"
PRIMARY_SOFT = "#E3EEFC"
ACCENT = "#FFC72C"      # yellow
ACCENT_DARK = "#F2B200"
TEXT = "#1B2430"
MUTED = "#6B7787"
DANGER = "#E5484D"
DANGER_DARK = "#C9363B"
FONT = "Segoe UI"


class TicketApp:
    def __init__(self, root):
        self.root = root
        self.order = OrderLine()
        self.tiles = {}

        initialize_ticket_price_list()
        self.products = load_products_from_csv()

        root.title("Cebu Pacific Airlines Tickets")
        root.geometry("1120x780")
        root.minsize(1020, 720)
        root.configure(bg=BG)

        self._style()
        self._build_header()
        self._build_body()
        self._build_statusbar()
        self._bind_keys()
        self.refresh_order_table()

        root.protocol("WM_DELETE_WINDOW", self.exit_app)
        if not self.products:
            messagebox.showerror("Price List", "No tickets found in price_list.csv.")

    # ---------- styles ----------
    def _style(self):
        s = ttk.Style(self.root)
        try:
            s.theme_use("clam")
        except tk.TclError:
            pass
        s.configure(".", font=(FONT, 10), background=CARD, foreground=TEXT)

        # Buttons
        def button(name, bg, fg, active, pad=(16, 9), size=10):
            s.configure(name, background=bg, foreground=fg, borderwidth=0, focusthickness=0,
                        focuscolor=bg, padding=pad, font=(FONT, size, "bold"),
                        lightcolor=bg, darkcolor=bg, bordercolor=bg, relief="flat")
            s.map(name, background=[("pressed", active), ("active", active)],
                  lightcolor=[("active", active)], darkcolor=[("active", active)],
                  bordercolor=[("active", active)])
        button("Primary.TButton", PRIMARY, "white", PRIMARY_DARK)
        button("Big.TButton", PRIMARY, "white", PRIMARY_DARK, pad=(18, 12), size=12)
        button("Accent.TButton", ACCENT, TEXT, ACCENT_DARK)
        button("Danger.TButton", DANGER, "white", DANGER_DARK, pad=(14, 9))
        button("Ghost.TButton", PRIMARY_SOFT, PRIMARY, "#D2E3FA", pad=(12, 8), size=9)
        button("Header.TButton", PRIMARY_DARK, "white", "#063B7C", pad=(12, 7), size=9)

        # Inputs
        field = dict(fieldbackground="#F8FAFD", background="#F8FAFD", bordercolor=BORDER,
                     lightcolor=BORDER, darkcolor=BORDER, padding=7, foreground=TEXT)
        s.configure("TEntry", **field)
        s.map("TEntry", bordercolor=[("focus", PRIMARY)], lightcolor=[("focus", PRIMARY)])
        s.configure("TCombobox", arrowcolor=MUTED, **field)
        s.map("TCombobox", fieldbackground=[("readonly", "#F8FAFD")],
              bordercolor=[("focus", PRIMARY)], lightcolor=[("focus", PRIMARY)],
              selectbackground=[("readonly", "#F8FAFD")], selectforeground=[("readonly", TEXT)])
        s.configure("TSpinbox", arrowcolor=MUTED, **field)
        s.map("TSpinbox", bordercolor=[("focus", PRIMARY)], lightcolor=[("focus", PRIMARY)])

        # Table
        s.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=TEXT,
                    rowheight=32, borderwidth=0, font=(FONT, 10))
        s.configure("Treeview.Heading", background="#F1F4F9", foreground=MUTED, relief="flat",
                    borderwidth=0, padding=(6, 8), font=(FONT, 9, "bold"))
        s.map("Treeview", background=[("selected", PRIMARY_SOFT)], foreground=[("selected", TEXT)])
        s.map("Treeview.Heading", background=[("active", "#E8EDF5")])
        s.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])  # no outer border
        s.configure("Vertical.TScrollbar", background="#DDE3EC", troughcolor=CARD,
                    bordercolor=CARD, arrowcolor=MUTED, lightcolor="#DDE3EC", darkcolor="#DDE3EC")

    # ---------- small builders ----------
    def card(self, parent, title, subtitle=""):
        outer = tk.Frame(parent, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        head = tk.Frame(outer, bg=CARD)
        head.pack(fill="x", padx=18, pady=(14, 8))
        tk.Label(head, text=title, bg=CARD, fg=TEXT, font=(FONT, 12, "bold")).pack(anchor="w")
        if subtitle:
            tk.Label(head, text=subtitle, bg=CARD, fg=MUTED, font=(FONT, 9)).pack(anchor="w")
        body = tk.Frame(outer, bg=CARD)
        body.pack(fill="both", expand=True, padx=18, pady=(0, 16))
        return outer, body

    def label(self, parent, text, row, col=0):
        tk.Label(parent, text=text, bg=CARD, fg=MUTED, font=(FONT, 9, "bold")
                 ).grid(row=row, column=col, sticky="w", pady=(6, 2))

    def entry(self, parent, row, col=0, **kw):
        e = ttk.Entry(parent, font=(FONT, 10), **kw)
        e.grid(row=row, column=col, sticky="ew", padx=(0, 10) if col == 0 else 0)
        return e

    # ---------- layout ----------
    def _build_header(self):
        bar = tk.Frame(self.root, bg=PRIMARY, height=70)
        bar.pack(fill="x")
        left = tk.Frame(bar, bg=PRIMARY)
        left.pack(side="left", padx=22, pady=12)
        logo = tk.Label(left, text="✈", bg=ACCENT, fg=PRIMARY_DARK, font=(FONT, 16, "bold"), width=2)
        logo.pack(side="left", padx=(0, 12), ipady=2)
        titles = tk.Frame(left, bg=PRIMARY)
        titles.pack(side="left")
        tk.Label(titles, text="Cebu Pacific Airlines", bg=PRIMARY, fg="white",
                 font=(FONT, 16, "bold")).pack(anchor="w")
        tk.Label(titles, text="Ticket Ordering System", bg=PRIMARY, fg="#CFE0F7",
                 font=(FONT, 9)).pack(anchor="w")

        right = tk.Frame(bar, bg=PRIMARY)
        right.pack(side="right", padx=22)
        ttk.Button(right, text="Order History", style="Header.TButton",
                   command=self.show_history).pack(side="right", padx=(10, 0))
        self.order_no_var = tk.StringVar()
        for var_text in (None, f"📅  {datetime.today().strftime('%b %d, %Y')}"):
            pill = tk.Label(right, bg=PRIMARY_DARK, fg="white", font=(FONT, 9, "bold"), padx=12, pady=5)
            if var_text is None:
                pill.configure(textvariable=self.order_no_var)
            else:
                pill.configure(text=var_text)
            pill.pack(side="right", padx=(10, 0))
        self.refresh_order_number()

    def _build_body(self):
        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=20, pady=16)
        body.columnconfigure(0, weight=5, uniform="c")
        body.columnconfigure(1, weight=6, uniform="c")
        body.rowconfigure(1, weight=1)

        # --- Left column ---
        pax_card, pax = self.card(body, "Passenger details", "Who is flying?")
        pax_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=(0, 14))
        pax.columnconfigure(0, weight=1)
        pax.columnconfigure(1, weight=1)
        self.label(pax, "FULL NAME", 0)
        self.entry_name = ttk.Entry(pax, font=(FONT, 10))
        self.entry_name.grid(row=1, column=0, columnspan=2, sticky="ew")
        self.label(pax, "ADDRESS", 2)
        self.entry_address = ttk.Entry(pax, font=(FONT, 10))
        self.entry_address.grid(row=3, column=0, columnspan=2, sticky="ew")
        self.label(pax, "CONTACT NO.", 4, 0)
        self.label(pax, "DISCOUNT", 4, 1)
        self.entry_contact = self.entry(pax, 5, 0)
        self.discount_var = tk.StringVar(value="None")
        cb_disc = ttk.Combobox(pax, textvariable=self.discount_var, values=list(DISCOUNTS),
                               state="readonly", font=(FONT, 10))
        cb_disc.grid(row=5, column=1, sticky="ew")
        cb_disc.bind("<<ComboboxSelected>>", lambda e: self.update_total())
        tk.Label(pax, text="Format 09XXXXXXXXX · Valid ID needed for discounts", bg=CARD, fg=MUTED,
                 font=(FONT, 8)).grid(row=6, column=0, columnspan=2, sticky="w", pady=(6, 0))

        book_card, book = self.card(body, "Book a flight", "Pick a destination, class and date")
        book_card.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        book.columnconfigure(0, weight=1)
        book.columnconfigure(1, weight=1)

        # Destination tiles
        tiles = tk.Frame(book, bg=CARD)
        tiles.grid(row=0, column=0, columnspan=2, sticky="ew")
        for i, p in enumerate(self.products):
            self._tile(tiles, p, i // 2, i % 2)
        tiles.columnconfigure(0, weight=1)
        tiles.columnconfigure(1, weight=1)
        self.dest_var = tk.StringVar()

        # Seat class segmented control
        self.label(book, "SEAT CLASS", 1)
        seg = tk.Frame(book, bg="#EEF2F7", padx=3, pady=3)
        seg.grid(row=2, column=0, columnspan=2, sticky="ew")
        self.class_var = tk.StringVar(value="Economy")
        for i, name in enumerate(SEAT_CLASSES):
            rb = tk.Radiobutton(seg, text=name, value=name, variable=self.class_var, indicatoron=0,
                                bg="#EEF2F7", fg=TEXT, selectcolor=CARD, activebackground="#E2E8F0",
                                relief="flat", bd=0, offrelief="flat", font=(FONT, 9, "bold"),
                                pady=6, cursor="hand2", command=self.update_price_preview)
            rb.grid(row=0, column=i, sticky="ew", padx=1)
            seg.columnconfigure(i, weight=1)

        self.label(book, "TRAVEL DATE (YYYY-MM-DD)", 3, 0)
        self.label(book, "PASSENGERS", 3, 1)
        self.date_var = tk.StringVar(value=(date.today() + timedelta(days=7)).strftime("%Y-%m-%d"))
        self.entry_date = self.entry(book, 4, 0, textvariable=self.date_var)
        self.qty_var = tk.StringVar(value="1")
        self.spin_qty = ttk.Spinbox(book, from_=1, to=MAX_QTY, textvariable=self.qty_var,
                                    font=(FONT, 10), command=self.update_price_preview)
        self.spin_qty.grid(row=4, column=1, sticky="ew")
        self.qty_var.trace_add("write", lambda *a: self.update_price_preview())

        foot = tk.Frame(book, bg=CARD)
        foot.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        self.preview_var = tk.StringVar()
        tk.Label(foot, textvariable=self.preview_var, bg=CARD, fg=PRIMARY,
                 font=(FONT, 11, "bold")).pack(side="left")
        ttk.Button(foot, text="＋  Add to order", style="Primary.TButton",
                   command=self.add_to_order, cursor="hand2").pack(side="right")

        # --- Right column: order ---
        order_card, order = self.card(body, "Your order", "Review tickets before buying")
        order_card.grid(row=0, column=1, rowspan=2, sticky="nsew", padx=(10, 0))
        order.rowconfigure(0, weight=1)
        order.columnconfigure(0, weight=1)

        table_wrap = tk.Frame(order, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        table_wrap.grid(row=0, column=0, sticky="nsew")
        cols = ("Destination", "Class", "Travel", "Qty", "Amount")
        self.order_table = ttk.Treeview(table_wrap, columns=cols, show="headings", selectmode="extended")
        widths = (110, 130, 100, 50, 110)
        anchors = ("w", "w", "center", "center", "e")
        for col, w, a in zip(cols, widths, anchors):
            self.order_table.heading(col, text=col.upper(), anchor=a)
            self.order_table.column(col, width=w, anchor=a, minwidth=40)
        self.order_table.tag_configure("odd", background="#FAFBFD")
        sb = ttk.Scrollbar(table_wrap, orient="vertical", command=self.order_table.yview)
        self.order_table.configure(yscrollcommand=sb.set)
        self.order_table.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        self.empty_label = tk.Label(table_wrap, text="✈\nNo tickets yet\nPick a destination and click Add to order",
                                    bg=CARD, fg=MUTED, font=(FONT, 10), justify="center")

        actions = tk.Frame(order, bg=CARD)
        actions.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        ttk.Button(actions, text="Remove selected", style="Ghost.TButton",
                   command=self.remove_selected, cursor="hand2").pack(side="left")
        ttk.Button(actions, text="Clear order", style="Ghost.TButton",
                   command=self.confirm_clear, cursor="hand2").pack(side="left", padx=8)

        summary = tk.Frame(order, bg="#F7F9FC", padx=16, pady=12)
        summary.grid(row=2, column=0, sticky="ew", pady=(14, 0))
        summary.columnconfigure(1, weight=1)
        self.tickets_var = tk.StringVar()
        self.subtotal_var = tk.StringVar()
        self.discount_amt_var = tk.StringVar()
        self.discount_name_var = tk.StringVar(value="Discount")
        self.total_var = tk.StringVar()
        rows = (("Tickets", self.tickets_var), ("Subtotal", self.subtotal_var))
        for r, (name, var) in enumerate(rows):
            tk.Label(summary, text=name, bg="#F7F9FC", fg=MUTED, font=(FONT, 10)).grid(row=r, column=0, sticky="w", pady=1)
            tk.Label(summary, textvariable=var, bg="#F7F9FC", fg=TEXT, font=(FONT, 10)).grid(row=r, column=1, sticky="e", pady=1)
        tk.Label(summary, textvariable=self.discount_name_var, bg="#F7F9FC", fg=MUTED,
                 font=(FONT, 10)).grid(row=2, column=0, sticky="w", pady=1)
        tk.Label(summary, textvariable=self.discount_amt_var, bg="#F7F9FC", fg="#1E9E5A",
                 font=(FONT, 10)).grid(row=2, column=1, sticky="e", pady=1)
        tk.Frame(summary, bg=BORDER, height=1).grid(row=3, column=0, columnspan=2, sticky="ew", pady=8)
        tk.Label(summary, text="Total", bg="#F7F9FC", fg=TEXT, font=(FONT, 12, "bold")).grid(row=4, column=0, sticky="w")
        tk.Label(summary, textvariable=self.total_var, bg="#F7F9FC", fg=PRIMARY,
                 font=(FONT, 20, "bold")).grid(row=4, column=1, sticky="e")

        bottom = tk.Frame(order, bg=CARD)
        bottom.grid(row=3, column=0, sticky="ew", pady=(14, 0))
        ttk.Button(bottom, text="Exit", style="Danger.TButton",
                   command=self.exit_app, cursor="hand2").pack(side="left")
        ttk.Button(bottom, text="Buy ticket  →", style="Big.TButton",
                   command=self.buy_ticket, cursor="hand2").pack(side="right", fill="x", expand=True, padx=(10, 0))

        self.update_price_preview()

    def _tile(self, parent, product, row, col):
        """A clickable destination card."""
        frame = tk.Frame(parent, bg=CARD, highlightthickness=1, highlightbackground=BORDER,
                         cursor="hand2", padx=12, pady=8)
        frame.grid(row=row, column=col, sticky="ew", padx=(0, 8) if col == 0 else (0, 0), pady=(0, 8))
        name = tk.Label(frame, text=product.item_name, bg=CARD, fg=TEXT, font=(FONT, 11, "bold"), cursor="hand2")
        name.pack(anchor="w")
        price = tk.Label(frame, text=f"from {peso(product.price)}", bg=CARD, fg=MUTED, font=(FONT, 9), cursor="hand2")
        price.pack(anchor="w")
        widgets = (frame, name, price)
        self.tiles[product.item_name] = widgets

        def pick(event=None):
            self.select_destination(product.item_name)

        def hover(on):
            if self.dest_var.get() != product.item_name:
                for w in widgets:
                    w.configure(bg="#F5F8FC" if on else CARD)

        for w in widgets:
            w.bind("<Button-1>", pick)
            w.bind("<Enter>", lambda e: hover(True))
            w.bind("<Leave>", lambda e: hover(False))

    def _build_statusbar(self):
        self.status_var = tk.StringVar(value="Ready.  Tip: Enter adds a ticket · Ctrl+B buys · Ctrl+H opens history")
        tk.Label(self.root, textvariable=self.status_var, anchor="w", bg=BG, fg=MUTED,
                 font=(FONT, 9), padx=22, pady=6).pack(fill="x", side="bottom")

    def _bind_keys(self):
        # Enter adds only from the booking fields, Delete only from the order table,
        # so typing in the passenger fields is not affected.
        for widget in (self.spin_qty, self.entry_date):
            widget.bind("<Return>", lambda e: self.add_to_order())
        self.order_table.bind("<Delete>", lambda e: self.remove_selected())
        self.root.bind("<Control-b>", lambda e: self.buy_ticket())
        self.root.bind("<Control-h>", lambda e: self.show_history())
        self.root.bind("<Escape>", lambda e: self.exit_app())

    # ---------- actions ----------
    def set_status(self, text):
        self.status_var.set(text)

    def refresh_order_number(self):
        self.order_no_var.set(f"#  {next_order_number()}")

    def select_destination(self, name):
        self.dest_var.set(name)
        for tile_name, widgets in self.tiles.items():
            selected = tile_name == name
            widgets[0].configure(highlightbackground=PRIMARY if selected else BORDER,
                                 highlightthickness=2 if selected else 1)
            for w in widgets:
                w.configure(bg=PRIMARY_SOFT if selected else CARD)
        self.update_price_preview()

    def update_price_preview(self):
        product = get_product_by_name(self.dest_var.get(), self.products)
        qty = self.qty_var.get()
        if not product:
            self.preview_var.set("Choose a destination")
            return
        if not qty.isdigit() or not 1 <= int(qty) <= MAX_QTY:
            self.preview_var.set(f"Passengers: 1 to {MAX_QTY}")
            return
        unit = product.price * SEAT_CLASSES.get(self.class_var.get(), 1.0)
        self.preview_var.set(f"{qty} × {peso(unit)} = {peso(unit * int(qty))}")

    def update_total(self):
        discount = self.discount_var.get()
        self.tickets_var.set(str(self.order.total_tickets()))
        self.subtotal_var.set(peso(self.order.subtotal()))
        if DISCOUNTS.get(discount, 0):
            self.discount_name_var.set(f"Discount · {discount}")
            self.discount_amt_var.set(f"−{peso(self.order.discount_amount(discount))}")
        else:
            self.discount_name_var.set("Discount")
            self.discount_amt_var.set("—")
        self.total_var.set(peso(self.order.total_amount(discount)))

    def refresh_order_table(self):
        self.order_table.delete(*self.order_table.get_children())
        for i, item in enumerate(self.order.items):
            self.order_table.insert("", "end", tags=("odd",) if i % 2 else (), values=(
                item.product.item_name, item.seat_class, item.travel_date,
                item.quantity, peso(item.line_total)))
        if self.order.items:
            self.empty_label.place_forget()
        else:
            self.empty_label.place(relx=0.5, rely=0.55, anchor="center")
        self.update_total()

    def add_to_order(self):
        product = get_product_by_name(self.dest_var.get(), self.products)
        qty = self.qty_var.get().strip()
        if not product:
            messagebox.showwarning("Invalid Input", "Please choose a destination.")
            return
        if not qty.isdigit() or not 1 <= int(qty) <= MAX_QTY:
            messagebox.showwarning("Invalid Input", f"Passengers must be a whole number from 1 to {MAX_QTY}.")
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

        self.select_destination("")
        self.qty_var.set("1")
        self.set_status(f"Added {qty} {item.seat_class} ticket/s to {product.item_name}.")

    def remove_selected(self):
        selected = self.order_table.selection()
        if not selected:
            self.set_status("Select a line in Your order to remove it.")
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
        self.show_receipt("Review your order", receipt,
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
    def _window(self, title, size=None):
        win = tk.Toplevel(self.root)
        win.title(title)
        win.configure(bg=BG)
        win.transient(self.root)
        if size:
            win.geometry(size)
        return win

    def show_receipt(self, title, text, on_confirm=None):
        win = self._window(title)
        win.grab_set()
        tk.Label(win, text=title, bg=BG, fg=TEXT, font=(FONT, 14, "bold")).pack(anchor="w", padx=20, pady=(16, 4))

        paper = tk.Frame(win, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        paper.pack(padx=20, pady=8, fill="both", expand=True)
        box = tk.Text(paper, width=62, height=26, font=("Consolas", 10), relief="flat",
                      bg=CARD, fg=TEXT, padx=16, pady=14, highlightthickness=0)
        box.insert("1.0", text)
        box.configure(state="disabled")
        box.pack(fill="both", expand=True)

        bar = tk.Frame(win, bg=BG)
        bar.pack(fill="x", padx=20, pady=(4, 16))

        def copy():
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            self.set_status("Receipt copied to clipboard.")

        ttk.Button(bar, text="Copy", style="Ghost.TButton", command=copy).pack(side="left")
        if on_confirm:
            def confirm():
                win.destroy()
                on_confirm()
            ttk.Button(bar, text="Confirm purchase", style="Primary.TButton",
                       command=confirm).pack(side="right")
            ttk.Button(bar, text="Back", style="Ghost.TButton",
                       command=win.destroy).pack(side="right", padx=8)
        else:
            ttk.Button(bar, text="Close", style="Ghost.TButton", command=win.destroy).pack(side="right")

    def show_history(self):
        os.makedirs(ORDERS_DIR, exist_ok=True)
        files = sorted((f for f in os.listdir(ORDERS_DIR) if f.endswith(".txt")), reverse=True)

        win = self._window("Order History", "820x520")
        tk.Label(win, text="Order history", bg=BG, fg=TEXT, font=(FONT, 14, "bold")
                 ).pack(anchor="w", padx=20, pady=(16, 0))
        tk.Label(win, text=f"{len(files)} saved order/s", bg=BG, fg=MUTED, font=(FONT, 9)
                 ).pack(anchor="w", padx=20, pady=(0, 8))

        content = tk.Frame(win, bg=BG)
        content.pack(fill="both", expand=True, padx=20, pady=(0, 18))

        left = tk.Frame(content, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        left.pack(side="left", fill="y")
        listbox = tk.Listbox(left, width=20, font=("Consolas", 10), activestyle="none", relief="flat",
                             bd=0, highlightthickness=0, bg=CARD, fg=TEXT,
                             selectbackground=PRIMARY_SOFT, selectforeground=TEXT)
        listbox.pack(fill="y", expand=True, padx=6, pady=6)
        for f in files:
            listbox.insert("end", f.replace(".txt", ""))

        right = tk.Frame(content, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))
        box = tk.Text(right, font=("Consolas", 10), relief="flat", bg=CARD, fg=TEXT,
                      padx=16, pady=14, highlightthickness=0)
        box.pack(fill="both", expand=True)
        box.insert("1.0", "Select an order on the left to view its receipt."
                   if files else "No orders yet. Buy a ticket to create one.")
        box.configure(state="disabled")

        def show(event=None):
            if not listbox.curselection():
                return
            name = listbox.get(listbox.curselection()[0]) + ".txt"
            try:
                with open(os.path.join(ORDERS_DIR, name), encoding="utf-8") as f:
                    content_text = f.read()
            except (OSError, UnicodeDecodeError) as err:
                content_text = f"Could not open {name}:\n{err}"
            box.configure(state="normal")
            box.delete("1.0", "end")
            box.insert("1.0", content_text)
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
