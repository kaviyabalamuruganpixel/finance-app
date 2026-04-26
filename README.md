# Finance App

A Flask-based finance portal for managing customers and loan applications with separate admin and customer workflows.

## Features

- Admin login and dashboard showing customer and loan status summaries
- View all customers, pending customers, and completed customers
- View detailed customer profiles and loan history
- New customer registration and existing customer login
- Loan application with EMI calculation and status tracking
- Loan payment handling and balance updates

## Setup

1. Install Python dependencies:
   ```bash
   pip install flask mysql-connector-python
   ```

2. Configure MySQL database in `db_config.py`.
   - Default connection uses:
     - host: `localhost`
     - user: `root`
     - password: `kaviya123`
     - database: `finance_db`

3. Create the required tables if not already available.
   Example schema:
   ```sql
   CREATE DATABASE IF NOT EXISTS finance_db;
   USE finance_db;

   CREATE TABLE IF NOT EXISTS customers (
     id INT AUTO_INCREMENT PRIMARY KEY,
     first_name VARCHAR(100),
     last_name VARCHAR(100),
     phone VARCHAR(20),
     email VARCHAR(100),
     password VARCHAR(100),
     aadhaar VARCHAR(20),
     address TEXT,
     city VARCHAR(100),
     district VARCHAR(100),
     state VARCHAR(100)
   );

   CREATE TABLE IF NOT EXISTS loans (
     id INT AUTO_INCREMENT PRIMARY KEY,
     customer_id INT,
     amount DECIMAL(10,2),
     months INT,
     interest DECIMAL(5,2),
     emi DECIMAL(10,2),
     total_amount DECIMAL(10,2),
     total_interest DECIMAL(10,2),
     paid DECIMAL(10,2),
     status VARCHAR(20),
     FOREIGN KEY (customer_id) REFERENCES customers(id)
   );
   ```

4. Run the application:
   ```bash
   python app.py
   ```

5. Open the browser at `http://127.0.0.1:5000/`.

## Default Admin

- Password: `admin123`

## Notes

- Session management is used for admin and customer access.
- Loan EMI, total payment, and interest are calculated in `app.py`.
- Update `db_config.py` for your own database credentials if needed.
