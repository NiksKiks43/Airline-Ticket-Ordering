# Airline Ticket Ordering System

A desktop ticket-ordering app built in Python with Tkinter as a team project for T1012L Computer Programming Concepts 2. A user picks domestic flight destinations, enters passenger details, and the app totals the order and saves a numbered receipt.

> School project for learning purposes. Not affiliated with any airline.

## Features

- Destination price list (Boracay, Batanes, Palawan, Siargao) loaded from `price_list.csv`
- Passenger details form: name, address, contact number
- Add, remove and clear tickets in an order, with a running total in PHP
- Input validation: contact number must be exactly 11 digits, quantity must be a positive whole number, and empty fields show a warning
- Saves each order as a text receipt with an auto-generated number in `YYMMDD_000001` format
- Object-oriented design with `Product`, `OrderItem`, `OrderHeader` and `OrderLine` classes

## Tech used

- Python 3
- Tkinter / ttk (GUI)
- `csv`, `os` and `datetime` from the standard library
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

<img width="1001" height="828" alt="Airline Ticket Ordering app window" src="https://github.com/user-attachments/assets/c503b897-08ee-4bb6-83b9-d15cee531f54" />
