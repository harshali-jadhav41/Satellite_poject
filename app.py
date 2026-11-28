from flask import Flask, render_template, request, redirect, session
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
from tensorflow.keras.models import load_model
from PIL import Image
import numpy as np
import os

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY")

# ------------------ DATABASE CONFIG ------------------
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'satellite_db'

mysql = MySQL(app)

# ------------------ LOAD MODEL ------------------
model = load_model("model.h5")

# ✅ MUST MATCH TRAINING ORDER
classes = [
    "AnnualCrop", "Forest", "HerbaceousVegetation",
    "Highway", "Industrial", "Pasture",
    "PermanentCrop", "Residential", "River", "SeaLake"
]

# ------------------ HOME ------------------
@app.route("/")
def home():
    return redirect("/login")

# ------------------ REGISTER ------------------
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        try:
            name = request.form.get("name")
            email = request.form.get("email")
            password = request.form.get("password")

            if not name or not email or not password:
                return "All fields required"

            hashed_password = generate_password_hash(password)

            cur = mysql.connection.cursor()

            cur.execute("SELECT * FROM users WHERE email=%s", (email,))
            if cur.fetchone():
                return "User already exists"

            cur.execute(
                "INSERT INTO users(name,email,password,role) VALUES(%s,%s,%s,%s)",
                (name, email, hashed_password, "user")
            )

            mysql.connection.commit()
            cur.close()

            return redirect("/login")

        except Exception as e:
            print("ERROR:", e)
            return "Registration Failed"

    return render_template("register.html")

# ------------------ LOGIN ------------------
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cur.fetchone()
        cur.close()

        if user and check_password_hash(user[3], password):
            session["user_id"] = user[0]
            session["role"] = user[4]
            session["name"] = user[1]
            return redirect("/dashboard")
        else:
            return "Invalid Credentials"

    return render_template("login.html")

# ------------------ DASHBOARD ------------------
@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]
    cur = mysql.connection.cursor()

    # TOTAL PREDICTIONS
    cur.execute("SELECT COUNT(*) FROM predictions WHERE user_id=%s", (user_id,))
    total_predictions = cur.fetchone()[0]

    # LAST RESULT
    cur.execute("""
        SELECT prediction, confidence 
        FROM predictions 
        WHERE user_id=%s 
        ORDER BY id DESC LIMIT 1
    """, (user_id,))
    
    last = cur.fetchone()
    if last:
        last_result = last[0]
        last_confidence = last[1]
    else:
        last_result = "N/A"
        last_confidence = 0

    # ACCURACY (avg confidence)
    cur.execute("SELECT AVG(confidence) FROM predictions WHERE user_id=%s", (user_id,))
    avg = cur.fetchone()[0]
    accuracy = round(avg, 2) if avg else 0

    # CHART DATA
    cur.execute("""
        SELECT prediction, COUNT(*) 
        FROM predictions 
        WHERE user_id=%s 
        GROUP BY prediction
    """, (user_id,))
    
    chart_data = cur.fetchall()
    chart_labels = [row[0] for row in chart_data]
    chart_values = [row[1] for row in chart_data]

    # CONFIDENCE HISTORY
    cur.execute("""
        SELECT confidence 
        FROM predictions 
        WHERE user_id=%s 
        ORDER BY id DESC LIMIT 5
    """, (user_id,))
    
    conf_data = cur.fetchall()
    confidence_data = [row[0] for row in conf_data][::-1]

    cur.close()

    return render_template(
        "dashboard.html",
        name=session["name"],
        total_predictions=total_predictions,
        accuracy=accuracy,
        last_result=last_result,
        last_confidence=last_confidence,
        chart_labels=chart_labels,
        chart_values=chart_values,
        confidence_data=confidence_data
    )

# ------------------ PREDICT ------------------
@app.route("/predict", methods=["POST"])
def predict():

    if "user_id" not in session:
        return redirect("/login")

    os.makedirs("static/uploads", exist_ok=True)

    file = request.files.get("image")

    if not file or file.filename == "":
        return "No File Selected"

    filepath = os.path.join("static/uploads", file.filename)
    file.save(filepath)

    # ✅ FIXED IMAGE PROCESSING (MUST MATCH TRAINING = 64x64)
    img = Image.open(filepath).convert("RGB").resize((64,64))
    img = np.array(img) / 255.0
    img = np.expand_dims(img, axis=0)

    # PREDICT
    prediction = model.predict(img, verbose=0)

    index = np.argmax(prediction)
    confidence = float(np.max(prediction)) * 100
    confidence = round(confidence, 2)

    result = classes[index]

    print("Prediction:", result, confidence)

    # 🔥 IMPORTANT: SEND PROBABILITIES FOR PIE CHART
    probabilities = (prediction[0] * 100).tolist()

    # SAVE TO DATABASE
    cur = mysql.connection.cursor()
    cur.execute(
        "INSERT INTO predictions(user_id,filename,prediction,confidence) VALUES(%s,%s,%s,%s)",
        (session["user_id"], file.filename, result, confidence)
    )
    mysql.connection.commit()
    cur.close()

    return render_template(
        "result.html",
        result=result,
        confidence=confidence,
        image=file.filename,
        class_names=classes,
        probabilities=probabilities
    )

# ------------------ HISTORY ------------------
@app.route("/history")
def history():

    if "user_id" not in session:
        return redirect("/login")

    cur = mysql.connection.cursor()
    cur.execute(
        "SELECT filename,prediction,confidence,created_at FROM predictions WHERE user_id=%s",
        (session["user_id"],)
    )
    data = cur.fetchall()
    cur.close()

    return render_template("history.html", data=data)

# ------------------ ADMIN ------------------
@app.route("/admin")
def admin():

    if session.get("role") != "admin":
        return "Access Denied"

    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT users.name,
               predictions.filename,
               predictions.prediction,
               predictions.confidence,
               predictions.created_at
        FROM predictions
        JOIN users ON predictions.user_id = users.id
    """)
    data = cur.fetchall()
    cur.close()

    return render_template("admin.html", data=data)

# ------------------ STATIC PAGES ------------------
@app.route("/accuracy")
def accuracy():
    return render_template("accuracy.html")

@app.route("/confusion")
def confusion():
    return render_template("confusion.html")

# ------------------ LOGOUT ------------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# ------------------ RUN ------------------
if __name__ == "__main__":
    app.run(debug=True)