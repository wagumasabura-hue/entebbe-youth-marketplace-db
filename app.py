 import os
import time
from flask import Flask, render_template, request, redirect
from werkzeug.utils import secure_filename
import mysql.connector

app = Flask(__name__)
UPLOAD_FOLDER = os.path.join("static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

ADMIN_WHATSAPP = "256776225952"
ADMIN_MOMO_DISPLAY = "0776225952"

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="market_app_user",
        password="EntebbeApp2026!",
        database="youth_market_db"
    )

def format_whatsapp(phone):
    clean = phone.strip().replace(" ", "").replace("+", "")
    if clean.startswith("0"):
        return "256" + clean[1:]
    return clean

def get_pricing_tier(price_ugx):
    if price_ugx < 10000:
        return {"listing_fee": 0, "boost_fee": 1000, "tier_name": "Free (Under 10k)"}
    elif price_ugx <= 30000:
        return {"listing_fee": 1000, "boost_fee": 2000, "tier_name": "Tier 2 (10k - 30k)"}
    elif price_ugx <= 150000:
        return {"listing_fee": 2000, "boost_fee": 3000, "tier_name": "Tier 3 (31k - 150k)"}
    else:
        return {"listing_fee": 5000, "boost_fee": 5000, "tier_name": "Tier 4 (150k+)"}

@app.route("/", methods=["GET"])
def home():
    selected_cat = request.args.get("category", "")
    search_q = request.args.get("q", "").strip()
    pending_msg = request.args.get("pending", "")
    success_msg = request.args.get("success", "")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM categories ORDER BY listing_type, category_name")
    categories = cursor.fetchall()

    query = """
        SELECT 
            l.listing_id, l.title, l.description, l.item_condition,
            l.price_ugx, l.location_area, l.is_boosted, l.image_filename,
            c.category_name, c.listing_type,
            u.full_name AS seller_name, u.phone_number, u.is_verified
        FROM listings l
        JOIN users u ON l.seller_id = u.user_id
        JOIN categories c ON l.category_id = c.category_id
        WHERE l.status = 'ACTIVE'
    """
    params = []

    if selected_cat:
        query += " AND l.category_id = %s"
        params.append(selected_cat)

    if search_q:
        query += " AND (l.title LIKE %s OR l.location_area LIKE %s)"
        params.extend([f"%{search_q}%", f"%{search_q}%"])

    query += " ORDER BY l.is_boosted DESC, l.created_at DESC"
    cursor.execute(query, params)
    listings = cursor.fetchall()

    for item in listings:
        item["wa_phone"] = format_whatsapp(item["phone_number"])
        item["fees"] = get_pricing_tier(item["price_ugx"])

    cursor.close()
    conn.close()

    return render_template(
        "index.html",
        listings=listings,
        categories=categories,
        selected_cat=selected_cat,
        search_q=search_q,
        pending_msg=pending_msg,
        success_msg=success_msg,
        admin_wa=ADMIN_WHATSAPP,
        momo_display=ADMIN_MOMO_DISPLAY
    )

@app.route("/post", methods=["POST"])
def post_listing():
    full_name = request.form["full_name"].strip()
    phone_number = request.form["phone_number"].strip()
    location_area = request.form["location_area"].strip()
    category_id = request.form["category_id"]
    item_condition = request.form["item_condition"]
    title = request.form["title"].strip()
    price_ugx = int(request.form["price_ugx"])
    description = request.form["description"].strip()

    fees = get_pricing_tier(price_ugx)

    image_filename = None
    photo = request.files.get("photo")
    if photo and photo.filename:
        safe_name = f"{int(time.time())}_{secure_filename(photo.filename)}"
        photo.save(os.path.join(app.config["UPLOAD_FOLDER"], safe_name))
        image_filename = safe_name

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT user_id, is_verified FROM users WHERE phone_number = %s", (phone_number,))
    user = cursor.fetchone()

    is_verified_merchant = False
    if user:
        seller_id = user["user_id"]
        is_verified_merchant = bool(user["is_verified"])
    else:
        cursor.execute(
            "INSERT INTO users (full_name, phone_number, location) VALUES (%s, %s, %s)",
            (full_name, phone_number, location_area)
        )
        seller_id = cursor.lastrowid

    if fees["listing_fee"] == 0 or is_verified_merchant:
        initial_status = "ACTIVE"
    else:
        initial_status = "HIDDEN"

    cursor.execute(
        """
        INSERT INTO listings (seller_id, category_id, title, description, item_condition, price_ugx, location_area, image_filename, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (seller_id, category_id, title, description, item_condition, price_ugx, location_area, image_filename, initial_status)
    )
    new_id = cursor.lastrowid

    conn.commit()
    cursor.close()
    conn.close()

    if is_verified_merchant and fees["listing_fee"] > 0:
        return redirect("/?success=Verified%20Merchant%20detected!%20Your%20listing%20went%20LIVE%20automatically.")
    if initial_status == "HIDDEN":
        return redirect(f"/?pending=Listing%20%23{new_id}%20({title})%20saved!%20Pay%20UGX%20{fees['listing_fee']}%20to%20MTN%20MoMo%200776225952%20to%20activate.")
    return redirect("/?success=Listing%20published%20LIVE%20for%20FREE!")

@app.route("/admin")
def admin_panel():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT l.*, u.full_name AS seller_name, u.phone_number, u.is_verified
        FROM listings l
        JOIN users u ON l.seller_id = u.user_id
        ORDER BY l.created_at DESC
    """)
    all_listings = cursor.fetchall()
    for item in all_listings:
        item["fees"] = get_pricing_tier(item["price_ugx"])
    cursor.close()
    conn.close()
    return render_template("admin.html", listings=all_listings)

@app.route("/admin/approve/<int:listing_id>")
def approve_listing(listing_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE listings SET status = 'ACTIVE' WHERE listing_id = %s", (listing_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return redirect("/admin")

@app.route("/admin/boost/<int:listing_id>")
def boost_listing(listing_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE listings SET status = 'ACTIVE', is_boosted = TRUE WHERE listing_id = %s", (listing_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return redirect("/admin")

@app.route("/admin/verify/<int:seller_id>")
def verify_merchant(seller_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET is_verified = TRUE WHERE user_id = %s", (seller_id,))
    cursor.execute("UPDATE listings SET status = 'ACTIVE' WHERE seller_id = %s AND status = 'HIDDEN'", (seller_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return redirect("/admin")

if __name__ == "__main__":
    app.run(debug=True)

