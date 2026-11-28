import tkinter as tk
from tkinter import ttk, messagebox
import csv
import os
from datetime import datetime

# --- Core Classes ---
class Product:
    def __init__(self, item_number, item_name, unit, currency, price):
        self.item_number = item_number
        self.item_name = item_name
        self.unit = unit
        self.currency = currency
        self.price = float(price)

class OrderItem:
    def __init__(self, product: Product, quantity: int):
        self.product = product
        self.quantity = quantity

    @property
    def line_total(self):
        return self.quantity * self.product.price

class OrderHeader:
    def __init__(self, name, address, contact):
        self.name = name
        self.address = address
        self.contact = contact
        self.date = datetime.today().strftime('%Y-%m-%d')

class OrderLine:
    def __init__(self):
        self.items = []

    def add_item(self, order_item: OrderItem):
        self.items.append(order_item)

    def clear_items(self):
        self.items.clear()

    def total_amount(self):
        return sum(item.line_total for item in self.items)

# --- Load Products from CSV ---
def initialize_ticket_price_list():
    tickets = {
        "001": ["Boracay", "Ticket", "PHP", 20000],
        "002": ["Batanes", "Ticket", "PHP", 25000],
        "003": ["Palawan", "Ticket", "PHP", 40000],
        "004": ["Siargao", "Ticket", "PHP", 30000]
    }
    with open("price_list.csv", "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["Item Number", "Item Name", "Unit", "Currency", "Price"])
        for key, value in tickets.items():
            writer.writerow([key] + value)

def load_products_from_csv():
    products = []
    try:
        with open("price_list.csv", "r") as file:
            reader = csv.DictReader(file)
            for row in reader:
                p = Product(row["Item Number"], row["Item Name"], row["Unit"], row["Currency"], row["Price"])
                products.append(p)
    except FileNotFoundError:
        print("price_list.csv not found.")
    return products

def get_product_by_name(name):
    for p in product_list:
        if p.item_name == name:
            return p
    return None

def generate_order_filename():
    today = datetime.today().strftime('%y%m%d')
    os.makedirs("orders", exist_ok=True)
    count = 1
    while True:
        filename = f"orders/{today}_{str(count).zfill(6)}.txt"
        if not os.path.exists(filename):
            return filename
        count += 1

# --- GUI Setup ---
initialize_ticket_price_list()
product_list = load_products_from_csv()

root = tk.Tk()
root.title("Cebu Pacific Airlines Tickets Menu")
root.geometry("850x800")
root.configure(bg="#0078D7")  # Blue background

# Header
lbl_title = tk.Label(root, text="Cebu Pacific Airlines Tickets Menu", font=("Arial", 18, "bold"), fg="#0078D7", bg="yellow")
lbl_title.pack(pady=10)

# Order Info
frame_info = tk.Frame(root, bg="#0078D7")
frame_info.pack(pady=5)

lbl_date = tk.Label(frame_info, text=f"Order Date: {datetime.today().strftime('%Y-%m-%d')}", font=("Arial", 10, "bold"), bg="#0078D7", fg="white")
lbl_date.grid(row=0, column=0, padx=10)

lbl_number = tk.Label(frame_info, text=f"Order Number: {generate_order_filename().split('/')[-1].replace('.txt', '')}", font=("Arial", 10, "bold"), bg="#0078D7", fg="white")
lbl_number.grid(row=0, column=1, padx=10)

entry_frame = tk.Frame(root, bg="#0078D7")
entry_frame.pack(pady=10)

# Entry Fields
entry_labels = ["Passenger Name:", "Address:", "Contact No:"]
entry_widgets = []
for i, label_text in enumerate(entry_labels):
    tk.Label(entry_frame, text=label_text, bg="#0078D7", fg="white").grid(row=i, column=0, sticky="e", pady=2)
    entry = tk.Entry(entry_frame, width=40)
    entry.grid(row=i, column=1, pady=2)
    entry_widgets.append(entry)

entry_name, entry_address, entry_contact = entry_widgets

# Destination Dropdown
tk.Label(entry_frame, text="Destination:", bg="#0078D7", fg="white").grid(row=3, column=0, sticky="e")
combo_item = ttk.Combobox(entry_frame, values=[p.item_name for p in product_list])
combo_item.grid(row=3, column=1, sticky="w")

# Quantity Entry
tk.Label(entry_frame, text="Quantity:", bg="#0078D7", fg="white").grid(row=4, column=0, sticky="e")
entry_qty = tk.Entry(entry_frame, width=10)
entry_qty.grid(row=4, column=1, sticky="w")

# Ticket Menu Table
frame_menu = tk.Frame(root, bg="yellow")  # Menu is yellow
frame_menu.pack(pady=10)

tk.Label(frame_menu, text="\nAvailable Tickets", font=("Arial", 12, "bold"), bg="yellow").pack()

menu_table = tk.Frame(frame_menu, bg="yellow")
menu_table.pack()

headers = ["Item No", "Item Name", "Unit", "Currency", "Price"]
for col, header in enumerate(headers):
    tk.Label(menu_table, text=header, font=("Arial", 10, "bold"), bg="yellow", relief="solid", width=15).grid(row=0, column=col)

for i, product in enumerate(product_list, start=1):
    values = [product.item_number, product.item_name, product.unit, product.currency, f"₱{product.price:,.2f}"]
    for col, val in enumerate(values):
        tk.Label(menu_table, text=val, font=("Arial", 10), bg="yellow", relief="solid", width=15).grid(row=i, column=col)

# Order Line Table
order_lines = OrderLine()
order_list_frame = tk.Frame(root, bg="#0078D7")
order_list_frame.pack(pady=10)

columns = ("Item", "Qty", "Price", "Total")
order_table = ttk.Treeview(order_list_frame, columns=columns, show='headings', height=5)
for col in columns:
    order_table.heading(col, text=col)
    order_table.column(col, width=100, anchor='center')
order_table.pack()

# Total Label
total_var = tk.StringVar(value="₱0.00 PHP")
total_label = tk.Label(root, textvariable=total_var, font=("Arial", 12, "bold"), fg="white", bg="#0078D7")
total_label.pack()

# Add to Order

def update_total():
    total_var.set(f"₱{order_lines.total_amount():,.2f} PHP")

def add_to_order():
    destination = combo_item.get()
    qty = entry_qty.get()
    if not destination or not qty.isdigit() or int(qty) <= 0:
        messagebox.showwarning("Invalid Input", "Please select a destination and enter a valid quantity.")
        return
    product = get_product_by_name(destination)
    if product:
        item = OrderItem(product, int(qty))
        order_lines.add_item(item)
        order_table.insert('', 'end', values=(product.item_name, qty, f"₱{product.price:,.2f}", f"₱{item.line_total:,.2f}"))
        entry_qty.delete(0, tk.END)
        combo_item.set("")
        update_total()

btn_add = tk.Button(root, text="Add to Order", bg="yellow", font=("Arial", 10, "bold"), command=add_to_order)
btn_add.pack(pady=5)

# Remove Selected

def remove_selected():
    selected = order_table.selection()
    if selected:
        for item_id in selected:
            index = order_table.index(item_id)
            del order_lines.items[index]
            order_table.delete(item_id)
        update_total()

btn_remove = tk.Button(root, text="Remove Selected Item", bg="yellow", font=("Arial", 10, "bold"), command=remove_selected)
btn_remove.pack(pady=2)

# Clear Order

def clear_order():
    order_lines.clear_items()
    for item in order_table.get_children():
        order_table.delete(item)
    update_total()

btn_clear = tk.Button(root, text="Clear Order", bg="yellow", font=("Arial", 10, "bold"), command=clear_order)
btn_clear.pack(pady=2)

# Buy Ticket Button

def buy_ticket():
    name = entry_name.get().strip()
    address = entry_address.get().strip()
    contact = entry_contact.get().strip()

    if not name or not address or not contact:
        messagebox.showwarning("Missing Info", "Please fill out all customer fields.")
        return
    if not contact.isdigit() or len(contact) != 11:
        messagebox.showwarning("Invalid Contact", "Contact number must be 11 digits.")
        entry_contact.delete(0, tk.END)
        return
    if not order_lines.items:
        messagebox.showwarning("Empty Order", "Please add at least one ticket to the order.")
        return

    header = OrderHeader(name, address, contact)
    filename = generate_order_filename()

    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"Order Number: {filename.split('/')[-1].replace('.txt', '')}\n")
        f.write(f"Order Date: {header.date}\n")
        f.write(f"Customer Name: {header.name}\n")
        f.write(f"Address: {header.address}\n")
        f.write(f"Contact: {header.contact}\n\n")
        f.write("Item(s) Ordered:\n")
        for item in order_lines.items:
            f.write(f"- {item.product.item_name} ({item.quantity}x @ ₱{item.product.price:,.2f}) = ₱{item.line_total:,.2f}\n")
        f.write(f"\nTotal: ₱{order_lines.total_amount():,.2f} PHP\n")

    messagebox.showinfo("Purchase Complete", f"Ticket purchased successfully!\n\nTotal: ₱{order_lines.total_amount():,.2f} PHP")
    entry_name.delete(0, tk.END)
    entry_address.delete(0, tk.END)
    entry_contact.delete(0, tk.END)
    clear_order()

btn_buy = tk.Button(root, text="Buy Ticket", bg="#0078D7", fg="white", font=("Arial", 12, "bold"), command=buy_ticket)
btn_buy.pack(pady=20)

# Exit Button
btn_exit = tk.Button(root, text="Exit", bg="red", fg="white", font=("Arial", 10, "bold"), command=root.destroy)
btn_exit.pack(pady=10)

root.mainloop()

