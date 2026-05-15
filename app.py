from flask import Flask, render_template, request, redirect, session, url_for
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'secretkey'

app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'MYSQL_PASSWORD'
app.config['MYSQL_DB'] = 'restaurant_pos'

mysql = MySQL(app)

@app.route('/')
def home():
    return redirect('/login')


# LOGIN ROUTE
from werkzeug.security import check_password_hash

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        first_name = request.form['first_name']
        password = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM staff WHERE first_name=%s", (first_name,))
        user = cur.fetchone()
        cur.close()

        if user and user[4] and check_password_hash(user[4], password):
            session['user_id'] = user[0]
            session['role'] = user[3]

            if user[3] == 'Manager':
                return redirect('/dashboard')
            elif user[3] == 'Waiter':
                return redirect('/pos')
            elif user[3] == 'Kitchen':
                return redirect('/kds')

        return render_template('login.html', error="Invalid credentials")

    return render_template('login.html')

#DASHBOARD
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')

    return render_template('dashboard.html', role=session['role'])


#LOG-OUT ROUTE
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


# ADD MENU ROUTE
@app.route('/add_menu', methods=['GET', 'POST'])
def add_menu():
    cur = mysql.connection.cursor()

    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        category = request.form['category']
        price = request.form['price']
        available = request.form['available']

        cur.execute("""
            INSERT INTO menu_items 
            (name, description, category, base_price, is_available)
            VALUES (%s, %s, %s, %s, %s)
        """, (name, description, category, price, available))

        mysql.connection.commit()

    # Filter logic
    selected_category = request.args.get('category')

    if selected_category:
        cur.execute("""
            SELECT * FROM menu_items
            WHERE category=%s
        """, (selected_category,))
    else:
        cur.execute("SELECT * FROM menu_items")

    items = cur.fetchall()
    cur.close()

    return render_template(
        'add_menu.html',
        items=items,
        selected_category=selected_category
    )



#Add Availability Toggle Route
@app.route('/toggle_menu/<int:item_id>')
def toggle_menu(item_id):
    cur = mysql.connection.cursor()

    cur.execute("""
        UPDATE menu_items
        SET is_available = NOT is_available
        WHERE menu_item_id = %s
    """, (item_id,))

    mysql.connection.commit()
    cur.close()

    return redirect('/add_menu')

#Add Edit Route
@app.route('/edit_menu/<int:item_id>', methods=['GET', 'POST'])
def edit_menu(item_id):
    cur = mysql.connection.cursor()

    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        category = request.form['category']
        price = request.form['price']
        available = request.form['available']

        cur.execute("""
            UPDATE menu_items
            SET name=%s,
                description=%s,
                category=%s,
                base_price=%s,
                is_available=%s
            WHERE menu_item_id=%s
        """, (name, description, category, price, available, item_id))

        mysql.connection.commit()
        cur.close()
        return redirect('/add_menu')

    cur.execute("SELECT * FROM menu_items WHERE menu_item_id=%s", (item_id,))
    item = cur.fetchone()
    cur.close()

    return render_template('edit_menu.html', item=item)


#MENU V2 upadted
@app.route('/menu', methods=['GET', 'POST'])
def view_menu():
    cur = mysql.connection.cursor()

    if 'cart' not in session:
        session['cart'] = []

    if request.method == 'POST':
        item_id = int(request.form['menu_item_id'])
        quantity = int(request.form['quantity'])
        notes = request.form['notes']

        cur.execute("""
            SELECT menu_item_id, name, base_price
            FROM menu_items
            WHERE menu_item_id=%s
        """, (item_id,))

        item = cur.fetchone()

        session['cart'].append({
            'id': item[0],
            'name': item[1],
            'price': float(item[2]),
            'quantity': quantity,
            'notes': notes
        })

        session.modified = True

    selected_category = request.args.get('category')

    if selected_category:
        cur.execute("""
            SELECT * FROM menu_items
            WHERE category=%s AND is_available=1
        """, (selected_category,))
    else:
        cur.execute("""
            SELECT * FROM menu_items
            WHERE is_available=1
        """)

    items = cur.fetchall()
    cur.close()

    total = sum(
        item['price'] * item['quantity']
        for item in session['cart']
    )

    return render_template(
        'menu.html',
        items=items,
        cart=session['cart'],
        total=total
    )


# REMOVE ITEM FROM CUSTOMER CART
@app.route('/remove_from_cart/<int:index>')
def remove_from_cart(index):

    if 'cart' in session:

        if 0 <= index < len(session['cart']):
            session['cart'].pop(index)
            session.modified = True

    return redirect('/menu')


# Add Order Submission Route (QR + POS compatible)
@app.route('/submit_customer_order', methods=['POST'])
def submit_customer_order():
    if 'cart' not in session or not session['cart']:
        return "Cart is empty"

    table_number = request.form['table_number']

    cur = mysql.connection.cursor()
    from datetime import datetime

    # Calculate total
    total_amount = sum(
        item['price'] * item['quantity']
        for item in session['cart']
    )

    # 🔥 Determine staff_id (QR vs POS)
    staff_id = session.get('user_id')  # None if customer (QR)
    # ✅ ADD THIS LINE HERE
    order_source = 'POS' if staff_id else 'QR'

    # Insert order
    cur.execute("""
    INSERT INTO orders
    (staff_id, table_number, order_status, order_datetime, total_amount, order_source)
    VALUES (%s, %s, %s, %s, %s, %s)
                """, (staff_id, table_number, 'Pending', datetime.now(), total_amount, order_source))

    order_id = cur.lastrowid

    # Insert order items
    for item in session['cart']:
        cur.execute("""
            INSERT INTO order_items
            (order_id, menu_item_id, quantity, price_at_sale, notes)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            order_id,
            item['id'],
            item['quantity'],
            item['price'],
            item['notes']
        ))

    mysql.connection.commit()
    cur.close()

    session['cart'] = []

    # return f"Order Submitted Successfully! Order ID: {order_id} : Go back to Menue or click here to check your order"
    return redirect(url_for('order_success', order_id=order_id))


@app.route('/order_success/<int:order_id>')
def order_success(order_id):
    return render_template('order_success.html', order_id=order_id)



#POS (Create Order + Add Item) for the customers
@app.route('/pos', methods=['GET', 'POST'])
def pos():
    cur = mysql.connection.cursor()

    if 'pos_cart' not in session:
        session['pos_cart'] = []

    if request.method == 'POST':
        item_id = int(request.form['menu_item_id'])
        quantity = int(request.form['quantity'])
        notes = request.form['notes']

        cur.execute("""
            SELECT menu_item_id, name, base_price
            FROM menu_items
            WHERE menu_item_id=%s
        """, (item_id,))

        item = cur.fetchone()

        session['pos_cart'].append({
            'id': item[0],
            'name': item[1],
            'price': float(item[2]),
            'quantity': quantity,
            'notes': notes
        })

        session.modified = True

    selected_category = request.args.get('category')

    if selected_category:
        cur.execute("""
            SELECT * FROM menu_items
            WHERE category=%s AND is_available=1
        """, (selected_category,))
    else:
        cur.execute("""
            SELECT * FROM menu_items
            WHERE is_available=1
        """)

    items = cur.fetchall()
    cur.close()

    total = sum(
        item['price'] * item['quantity']
        for item in session['pos_cart']
    )

    return render_template(
        'pos.html',
        items=items,
        cart=session['pos_cart'],
        total=total
    )


# REMOVE ITEM FROM POS CART
@app.route('/remove_from_pos_cart/<int:index>')
def remove_from_pos_cart(index):

    if 'pos_cart' in session:

        if 0 <= index < len(session['pos_cart']):
            session['pos_cart'].pop(index)
            session.modified = True

    return redirect('/pos')

#Add POS Final Submission Route
@app.route('/submit_pos_order', methods=['POST'])
def submit_pos_order():
    if 'pos_cart' not in session or not session['pos_cart']:
        return "Cart is empty"

    table_number = request.form['table_number']

    cur = mysql.connection.cursor()

    from datetime import datetime

    total_amount = sum(
        item['price'] * item['quantity']
        for item in session['pos_cart']
    )

    cur.execute("""
        INSERT INTO orders
        (staff_id, table_number, order_status, order_datetime, total_amount)
        VALUES (%s, %s, %s, %s, %s)
    """, (
        session['user_id'],
        table_number,
        'Pending',
        datetime.now(),
        total_amount
    ))

    order_id = cur.lastrowid

    for item in session['pos_cart']:
        cur.execute("""
            INSERT INTO order_items
            (order_id, menu_item_id, quantity, price_at_sale, notes)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            order_id,
            item['id'],
            item['quantity'],
            item['price'],
            item['notes']
        ))

    mysql.connection.commit()
    cur.close()

    session['pos_cart'] = []

    # return f"POS Order Submitted! Order ID: {order_id}"
    return redirect(url_for('pos_success', order_id=order_id))


# POS Success route
@app.route('/pos_success/<int:order_id>')
def pos_success(order_id):
    return render_template('pos_success.html', order_id=order_id)



# KDS (Display Orders)
@app.route('/kds')
def kds():
    cur = mysql.connection.cursor()

    # Get all active orders
    cur.execute("""
        SELECT order_id, table_number, order_status
        FROM orders
        WHERE order_status != 'Paid'
        ORDER BY order_datetime DESC
    """)
    orders_data = cur.fetchall()

    orders = []

    for order in orders_data:
        order_id = order[0]

        # ✅ Get items ONLY for this order
        cur.execute("""
            SELECT 
                oi.quantity,
                m.name,
                oi.notes
            FROM order_items oi
            JOIN menu_items m ON oi.menu_item_id = m.menu_item_id
            WHERE oi.order_id = %s
        """, (order_id,))

        items = cur.fetchall()

        orders.append({
            'order_id': order[0],
            'table_number': order[1],
            'status': order[2],
            'items': items
        })

    cur.close()
    return render_template('kds.html', orders=orders)




# Route to Update Order Status
@app.route('/update_status', methods=['POST'])
def update_status():
    order_id = request.form['order_id']
    status = request.form['status']

    cur = mysql.connection.cursor()
    cur.execute("UPDATE orders SET order_status=%s WHERE order_id=%s",
                (status, order_id))

    mysql.connection.commit()
    cur.close()

    return redirect('/kds')



#PAYMENT V2 upgraded
from datetime import datetime
@app.route('/payment', methods=['GET', 'POST'])
def payment():
    cur = mysql.connection.cursor()

    order_total = None
    total_paid = 0
    remaining = None
    split_amount = None
    message = None

    if request.method == 'POST':
        order_id = request.form['order_id']
        action = request.form['action']

        # Fetch order total
        cur.execute("""
            SELECT total_amount
            FROM orders
            WHERE order_id=%s
        """, (order_id,))

        result = cur.fetchone()

        if not result:
            cur.close()
            return "Order not found"

        order_total = float(result[0])

        # Fetch already paid
        cur.execute("""
            SELECT SUM(amount)
            FROM payments
            WHERE order_id=%s
        """, (order_id,))

        total_paid = cur.fetchone()[0] or 0
        total_paid = float(total_paid)
        remaining = order_total - total_paid
        message = None  # add this at top of function

        if action == 'calculate_split':
            split_count = int(request.form['split_count'])
            split_amount = remaining / split_count

        elif action == 'pay':
            amount = float(request.form['amount'])
            method = request.form['method']
            if amount > remaining:
                message = f"Error: Payment exceeds remaining balance ({remaining} ETB)"
            else:
                cur.execute("""
                INSERT INTO payments
                (order_id, method, amount, payment_datetime)
                VALUES (%s, %s, %s, NOW())
                            """, (order_id, method, amount))

            mysql.connection.commit()

            cur.execute("""
                SELECT SUM(amount)
                FROM payments
                WHERE order_id=%s
            """, (order_id,))

            total_paid = cur.fetchone()[0] or 0
            total_paid = float(total_paid)
            
            remaining = order_total - total_paid

            if remaining <= 0:
                cur.execute("""
                    UPDATE orders
                    SET order_status='Paid'
                    WHERE order_id=%s
                """, (order_id,))
                mysql.connection.commit()

                message = "Payment completed successfully!"

    cur.close()

    return render_template(
        'payment.html',
        order_total=order_total,
        total_paid=total_paid,
        remaining=remaining,
        split_amount=split_amount,
        message=message   # 👈 ADD THIS
    )
    
'''Check status Route'''
@app.route('/check_status', methods=['GET', 'POST'])
def check_status():
    status = None
    order_id = None

    if request.method == 'POST':
        order_id = request.form['order_id']

        cur = mysql.connection.cursor()
        cur.execute("""
            SELECT order_status
            FROM orders
            WHERE order_id=%s
        """, (order_id,))

        result = cur.fetchone()
        cur.close()

        if result:
            status = result[0]
        else:
            status = "Order not found"

    return render_template('check_status.html',
                           status=status,
                           order_id=order_id)


# Report Route
@app.route('/report')
def report():
    cur = mysql.connection.cursor()

    # Total revenue
    cur.execute("SELECT SUM(amount) FROM payments")
    total_revenue = cur.fetchone()[0] or 0

    # Total transactions
    cur.execute("SELECT COUNT(DISTINCT order_id) FROM payments")
    total_transactions = cur.fetchone()[0]

    # Cash total
    cur.execute("SELECT SUM(amount) FROM payments WHERE method='Cash'")
    cash_total = cur.fetchone()[0] or 0

    # Card total
    cur.execute("SELECT SUM(amount) FROM payments WHERE method='Card'")
    card_total = cur.fetchone()[0] or 0

    cur.close()

    return render_template('report.html',
                           total_revenue=total_revenue,
                           total_transactions=total_transactions,
                           cash_total=cash_total,
                           card_total=card_total)



'''Staff_Management'''
@app.route('/staff_management', methods=['GET', 'POST'])
def staff_management():
    cur = mysql.connection.cursor()

    if request.method == 'POST':
        first_name = request.form['first_name']
        password = request.form['password']
        role = request.form['role']

        # 🔐 Hash the password
        hashed_password = generate_password_hash(password)

        cur.execute("""
            INSERT INTO staff (first_name, password_hash, role)
            VALUES (%s, %s, %s)
        """, (first_name, hashed_password, role))

        mysql.connection.commit()

    # Fetch all staff
    cur.execute("SELECT * FROM staff")
    staff_list = cur.fetchall()

    cur.close()

    return render_template('staff_management.html',
                           staff=staff_list)

if __name__ == '__main__':

    # host='0.0.0.0' makes it visible on the network
    
    app.run(host='0.0.0.0', port=5000)
