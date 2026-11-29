# Airline Ticket Ordering System

A desktop ticket-ordering app built in Python with Tkinter as a team project for T1012L Computer Programming Concepts 2. A user picks domestic flight destinations, enters passenger details, and the app totals the order and saves a numbered receipt.

> School project for learning purposes. Not affiliated with any airline.

## Features

- Destination price list (Boracay, Batanes, Palawan, Siargao) loaded from `price_list.csv`
- Seat classes with price multipliers: Economy (x1), Premium Economy (x1.5), Business (x2.5)
- Travel date with validation (today up to one year ahead)
- Student, Senior Citizen and PWD 20% discount
- Live price preview, subtotal, discount and total in PHP
- Add, remove and clear tickets; matching tickets merge into one line
- Receipt preview before confirming a purchase
- Order history window to view saved receipts
- Saves each order as a text receipt numbered `YYMMDD_000001`
- Input validation for name, address, contact number (11 digits, starts with 09), quantity and date
- Keyboard shortcuts: Enter to add, Delete to remove, Ctrl+B to buy, Ctrl+H for history, Esc to exit
- Object-oriented design with `Product`, `OrderItem`, `OrderHeader`, `OrderLine` and `TicketApp` classes

## Tech used

- Python 3
- Tkinter / ttk (GUI)
- `csv`, `os`, `re` and `datetime` from the standard library
- Visual Studio (Python project)

## How to run

1. Install Python 3 (Tkinter comes with it on Windows).
2. Clone or download this repository.
3. Run:
   ```
   python Cebu_Pacific_Airlines_Tickets.py
   ```
4. Receipts are saved in the `orders/` folder, which the app creates automatically.

## Screenshots

<img width="1001" height="828" alt="Airline Ticket Ordering app window" src="https://github.com/user-attachments/assets/c503b897-08ee-4bb6-83b9-d15cee531f54" />

## Presentation

[View the project slides (PDF)](Presentation.pdf)

## Author

- Angela Nicole O. Martinez
  
