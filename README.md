# Inventory & Billing System

Python desktop app with Tkinter GUI and SQLite database.

## Run (Windows)
1. Extract ZIP to a folder.
2. Open Command Prompt in that folder.
3. Run `python inventory_billing.py`.

No third-party pip packages required. Python must include Tkinter.

## Features
- Add, edit, delete and search inventory products
- Low stock count and quantity validation
- Shopping cart, discount in INR, configurable tax percentage
- Save bills, deduct inventory automatically, save text invoices
- Sales history, daily and monthly totals, CSV export for Excel

Data is stored locally in `inventory.db`. Text invoices are in `invoices/`.
The tax field is user-configured and does not constitute GST compliance.
For GitHub, upload the script and README, not customer data or inventory.db.
