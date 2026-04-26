from flask import Flask, render_template, request, redirect, session
from db_config import get_db
from decimal import Decimal

app = Flask(__name__)
app.secret_key = "secret123"

ADMIN_PASSWORD = "admin123"

# ---------------- HOME ----------------
@app.route('/')
def home():
    return render_template('index.html')


# ---------------- ADMIN LOGIN ----------------
@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if request.method == 'POST':
        if request.form['password'] == ADMIN_PASSWORD:
            session['admin'] = True
            return redirect('/admin_dashboard')
    return render_template('admin_login.html')


# ---------------- ADMIN DASHBOARD ----------------
@app.route('/admin_dashboard')
def admin_dashboard():
    if 'admin' not in session:
        return redirect('/admin')

    db = get_db()
    cursor = db.cursor()

    cursor.execute("SELECT COUNT(*) FROM customers")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(DISTINCT customer_id) FROM loans WHERE status='Pending'")
    pending = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(DISTINCT customer_id) FROM loans WHERE status='Completed'")
    completed = cursor.fetchone()[0]

    return render_template('admin_dashboard.html',
                           total=total,
                           pending=pending,
                           completed=completed)


# ---------------- COMPLETED CUSTOMERS ----------------
@app.route('/completed_customers')
def completed_customers():
    if 'admin' not in session:
        return redirect('/admin')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
    SELECT DISTINCT 
        c.id,
        CONCAT(c.first_name, ' ', c.last_name) AS name,
        c.phone,
        c.email,
        c.address,
        c.city,
        c.district,
        c.state
    FROM customers c
    INNER JOIN loans l ON c.id = l.customer_id
    WHERE l.status = 'Completed'
    """)

    customers = cursor.fetchall()

    return render_template('customers.html',
                           customers=customers,
                           title="Completed Customers")


# ---------------- PENDING CUSTOMERS ----------------
@app.route('/pending_customers')
def pending_customers():
    if 'admin' not in session:
        return redirect('/admin')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
    SELECT DISTINCT 
        c.id,
        CONCAT(c.first_name, ' ', c.last_name) AS name,
        c.phone,
        c.email,
        c.address,
        c.city,
        c.district,
        c.state
    FROM customers c
    INNER JOIN loans l ON c.id = l.customer_id
    WHERE l.status = 'Pending'
    """)

    customers = cursor.fetchall()

    return render_template('customers.html',
                           customers=customers,
                           title="Pending Customers")


# ---------------- ALL CUSTOMERS ----------------
@app.route('/all_customers')
def all_customers():
    if 'admin' not in session:
        return redirect('/admin')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
    SELECT 
        id,
        CONCAT(first_name, ' ', last_name) AS name,
        phone,
        email,
        address,
        city,
        district,
        state
    FROM customers
    """)

    customers = cursor.fetchall()

    return render_template('customers.html',
                           customers=customers,
                           title="All Customers")


# ---------------- CUSTOMER DETAILS ----------------
@app.route('/customer_details/<int:id>')
def customer_details(id):
    if 'admin' not in session:
        return redirect('/admin')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
    SELECT *, CONCAT(first_name, ' ', last_name) AS name 
    FROM customers WHERE id=%s
    """, (id,))
    customer = cursor.fetchone()

    cursor.execute("SELECT * FROM loans WHERE customer_id=%s", (id,))
    loans = cursor.fetchall()

    return render_template('customer_details.html',
                           customer=customer,
                           loans=loans)


# ---------------- CUSTOMER CHOICE ----------------
@app.route('/customer')
def customer():
    return render_template('customer_choice.html')


# ---------------- NEW CUSTOMER ----------------
@app.route('/new_customer', methods=['GET', 'POST'])
def new_customer():
    if request.method == 'POST':
        data = request.form

        # ✅ Validation
        if len(data['phone']) != 10 or not data['phone'].isdigit():
            return "Phone must be 10 digits"

        if len(data['aadhaar']) != 12 or not data['aadhaar'].isdigit():
            return "Aadhaar must be 12 digits"

        if data['password'] != data['confirm_password']:
            return "Passwords do not match"

        db = get_db()
        cursor = db.cursor()

        cursor.execute("""
        INSERT INTO customers(
            first_name, last_name, phone, email, password,
            aadhaar, address, city, district, state
        )
        VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            data['first_name'],
            data['last_name'],
            data['phone'],
            data['email'],
            data['password'],
            data['aadhaar'],
            data['home_address'],
            data['city'],
            data['district'],
            data['state']
        ))

        db.commit()
        return redirect('/existing_customer')

    return render_template('new_customer.html')


# ---------------- EXISTING CUSTOMER ----------------
@app.route('/existing_customer', methods=['GET', 'POST'])
def existing_customer():
    if request.method == 'POST':
        phone = request.form['phone']
        password = request.form['password']

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM customers WHERE phone=%s AND password=%s",
            (phone, password)
        )
        user = cursor.fetchone()

        if user:
            session['customer_id'] = user['id']
            return redirect('/loan_status')

    return render_template('existing_customer.html')


# ---------------- LOAN APPLY ----------------
@app.route('/loan_apply', methods=['GET', 'POST'])
def loan_apply():
    if 'customer_id' not in session:
        return redirect('/existing_customer')

    if request.method == 'POST':
        amount = float(request.form['amount'])
        duration = request.form['duration']

        # Convert duration to months + interest
        if duration == "1 month":
            months = 1
            interest = 12
        elif duration == "6 months":
            months = 6
            interest = 14
        elif duration == "12 months":
            months = 12
            interest = 16
        else:
            months = 24
            interest = 18

        # EMI calculation
        R = interest / (12 * 100)
        emi = (amount * R * (1 + R)**months) / ((1 + R)**months - 1)
        emi = round(emi, 2)

        total_amount = round(emi * months, 2)
        total_interest = round(total_amount - amount, 2)

        db = get_db()
        cursor = db.cursor()

        cursor.execute("""
        INSERT INTO loans(
            customer_id, amount, months, interest,
            emi, total_amount, total_interest, paid, status
        )
        VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            session['customer_id'],
            amount,
            months,
            interest,
            emi,
            total_amount,
            total_interest,
            0,
            'Pending'
        ))

        db.commit()

        return "<script>alert('Loan Approved!');window.location='/loan_status';</script>"

    return render_template('loan_apply.html')

# ---------------- LOAN STATUS ----------------
@app.route('/loan_status')
def loan_status():
    if 'customer_id' not in session:
        return redirect('/existing_customer')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM loans WHERE customer_id=%s",
                   (session['customer_id'],))
    loan = cursor.fetchone()

    if not loan:
        return render_template('loan_status.html', loan=None)

    balance = loan['total_amount'] - loan['paid']

    duration = loan['duration']
    months = 1 if duration == "1 month" else 6 if duration == "6 months" else 12 if duration == "12 months" else 24

    emi = round(loan['total_amount'] / months, 2)

    return render_template('loan_status.html',
                           loan=loan,
                           balance=balance,
                           emi=emi)


# ---------------- PAYMENT ----------------
@app.route('/pay', methods=['POST'])
def pay():
    amount = Decimal(request.form['amount'])

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM loans WHERE customer_id=%s",
                   (session['customer_id'],))
    loan = cursor.fetchone()

    new_paid = loan['paid'] + amount
    status = "Completed" if new_paid >= loan['total_amount'] else "Pending"

    cursor.execute("""
    UPDATE loans SET paid=%s, status=%s WHERE id=%s
    """, (new_paid, status, loan['id']))

    db.commit()

    return redirect('/loan_status')


# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)