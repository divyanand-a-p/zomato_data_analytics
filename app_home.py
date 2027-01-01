from flask import Flask, request, jsonify, render_template
import mysql.connector
import random
import uuid
from datetime import datetime

app = Flask(__name__)


# Database connection
def create_connection():
    return mysql.connector.connect(
        host='localhost',
        user='root',
        password='root',
        database='zomato'
    )


# Home page
@app.route('/')
def home():
    return render_template('home.html')


# Place an order
@app.route('/place_order', methods=['POST'])
def place_order():

    connection = None
    cursor = None

    try:
        biriyani_quantity = int(
            request.form.get('biriyani_quantity', 0)
        )
        paneer_quantity = int(
            request.form.get('paneer_quantity', 0)
        )
        butter_chicken_quantity = int(
            request.form.get('butter_chicken_quantity', 0)
        )

        address = request.form.get('address', '').strip()

        # Validate quantities
        if min(
            biriyani_quantity,
            paneer_quantity,
            butter_chicken_quantity
        ) < 0:
            return jsonify({
                "error": "Quantity cannot be negative."
            }), 400

        # Prepare cart
        cart = []

        if biriyani_quantity > 0:
            cart.append(('Biriyani', biriyani_quantity))

        if paneer_quantity > 0:
            cart.append(('Paneer', paneer_quantity))

        if butter_chicken_quantity > 0:
            cart.append(('Butter Chicken', butter_chicken_quantity))

        # Validate cart and address
        if not cart or not address:
            return jsonify({
                "error": "Cart is empty or address is missing."
            }), 400

        connection = create_connection()
        cursor = connection.cursor()

        order_summary = []
        total_quantity = 0

        user_id = 1

        for item_name, quantity in cart:

            cursor.execute(
                "SELECT item_id FROM items WHERE item_name = %s",
                (item_name,)
            )

            result = cursor.fetchone()

            if not result:
                connection.rollback()

                return jsonify({
                    "error": f"Item {item_name} not found."
                }), 400

            item_id = result[0]

            sql = """
                INSERT INTO orders
                (user_id, item_id, quantity, delivery_address)
                VALUES (%s, %s, %s, %s)
            """

            cursor.execute(
                sql,
                (user_id, item_id, quantity, address)
            )

            order_summary.append({
                "item": item_name,
                "quantity": quantity
            })

            total_quantity += quantity

        connection.commit()

        # Generate order reference
        order_reference = "ZOM-" + uuid.uuid4().hex[:8].upper()

        # Simulated delivery estimation
        delivery_time = random.randint(25, 45)

        # Random confirmation message
        messages = [
            "Good food is on its way!",
            "Your cravings are about to be satisfied!",
            "Deliciousness is coming to your doorstep!",
            "Your next favourite meal is being prepared!"
        ]

        return jsonify({
            "message": "Order placed successfully!",
            "order_reference": order_reference,
            "order_status": "Confirmed",
            "customer_id": user_id,
            "order_time": datetime.now().strftime(
                "%d-%m-%Y %I:%M %p"
            ),
            "items": order_summary,
            "total_quantity": total_quantity,
            "delivery_address": address,
            "estimated_delivery": f"{delivery_time} minutes",
            "notification": random.choice(messages)
        }), 200

    except ValueError:
        return jsonify({
            "error": "Please enter valid quantities."
        }), 400

    except Exception as e:

        if connection:
            connection.rollback()

        app.logger.exception("Order placement failed")

        return jsonify({
            "error": "Unable to place order."
        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# ORDER HISTORY API
# ==========================================

@app.route('/order_history', methods=['GET'])
def order_history():

    connection = None
    cursor = None

    try:
        connection = create_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                o.user_id,
                i.item_name,
                o.quantity,
                o.delivery_address
            FROM orders o
            INNER JOIN items i
                ON o.item_id = i.item_id
            WHERE o.user_id = %s
        """, (1,))

        orders = cursor.fetchall()

        return jsonify({
            "total_records": len(orders),
            "orders": orders
        })

    except Exception:
        return jsonify({
            "error": "Unable to retrieve order history."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# MOST POPULAR FOOD ITEMS API
# ==========================================

@app.route('/popular_items', methods=['GET'])
def popular_items():

    connection = None
    cursor = None

    try:
        connection = create_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                i.item_name,
                SUM(o.quantity) AS total_ordered
            FROM orders o
            INNER JOIN items i
                ON o.item_id = i.item_id
            GROUP BY i.item_id, i.item_name
            ORDER BY total_ordered DESC
        """)

        items = cursor.fetchall()

        return jsonify({
            "message": "Trending food items",
            "popular_items": items
        })

    except Exception:
        return jsonify({
            "error": "Unable to retrieve popular items."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# DATABASE ANALYTICS API
# ==========================================

@app.route('/statistics', methods=['GET'])
def statistics():

    connection = None
    cursor = None

    try:
        connection = create_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                COUNT(*) AS total_order_records,
                COALESCE(SUM(quantity), 0) AS total_food_items_sold,
                COUNT(DISTINCT user_id) AS total_customers,
                COUNT(DISTINCT item_id) AS unique_items_ordered,
                ROUND(AVG(quantity), 2) AS average_quantity
            FROM orders
        """)

        stats = cursor.fetchone()

        return jsonify({
            "platform": "Zomato Food Ordering System",
            "statistics": stats
        })

    except Exception:
        return jsonify({
            "error": "Unable to retrieve statistics."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# MENU API
# ==========================================

@app.route('/menu', methods=['GET'])
def menu():

    connection = None
    cursor = None

    try:
        connection = create_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("SELECT * FROM items")

        items = cursor.fetchall()

        return jsonify({
            "total_menu_items": len(items),
            "menu": items
        })

    except Exception:
        return jsonify({
            "error": "Unable to retrieve menu."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# Run Flask application
if __name__ == '__main__':
    app.run(debug=True)