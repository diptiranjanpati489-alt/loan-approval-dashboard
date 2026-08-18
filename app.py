from flask import Flask, render_template, request, session, redirect, url_for, Response
from werkzeug.security import generate_password_hash, check_password_hash
import pickle
import shap
import numpy as np
import sqlite3
import csv

app = Flask(__name__)
app.secret_key = "loan_project_secret"

# Load trained model
model = pickle.load(open("model/loan_approval_model.pkl", "rb"))

# ======================================================
# 🔹 DATABASE INITIALIZATION
# ======================================================

def init_db():
    conn = sqlite3.connect("database/loan.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        dependents REAL,
        education REAL,
        self_employed REAL,
        income REAL,
        loan_amount REAL,
        loan_term REAL,
        cibil REAL,
        prediction INTEGER,
        probability REAL,
        username TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        role TEXT,
        active INTEGER DEFAULT 1
    )
    """)

    conn.commit()
    conn.close()

init_db()

# ======================================================
# 🔹 AUTH ROUTES
# ======================================================

@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        hashed_password = generate_password_hash(password)

        conn = sqlite3.connect("database/loan.db")
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                (username, hashed_password, "user")
            )
            conn.commit()
        except:
            conn.close()
            return render_template("signup.html", error="Email already registered")

        conn.close()
        return redirect("/login")

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():

    if "username" in session:
        return redirect("/")

    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()

        conn = sqlite3.connect("database/loan.db")
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM users WHERE username=?", (username,))
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user[2], password) and user[4] == 1:
            session["username"] = user[1]
            session["role"] = user[3]

            if user[3] == "admin":
                return redirect("/admin")
            else:
                return redirect("/")
        else:
            return render_template("login.html", error="Invalid username or password")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ======================================================
# 🔹 ROUTES
# ======================================================

@app.route("/")
def home():
    if "username" not in session:
        return redirect("/login")
    return render_template("index.html", username=session["username"], role=session["role"])


@app.route("/apply")
def apply():
    if "username" not in session:
        return redirect("/login")
    return render_template("apply_loan.html", username=session["username"], role=session["role"])


@app.route("/predict", methods=["POST"])
def predict():

    if "username" not in session:
        return redirect("/login")

    no_of_dependents = float(request.form["dependents"])
    education = float(request.form["education"])
    self_employed = float(request.form["self_employed"])
    income_annum = float(request.form["income"])
    loan_amount = float(request.form["loan_amount"])
    loan_term = float(request.form["loan_term"])
    cibil_score = float(request.form["cibil"])

    residential_assets_value = income_annum * 2
    commercial_assets_value = income_annum * 1
    luxury_assets_value = income_annum * 0.5
    bank_asset_value = income_annum * 0.5

    total_assets = (
        residential_assets_value +
        commercial_assets_value +
        luxury_assets_value +
        bank_asset_value
    )

    loan_income_ratio = loan_amount / income_annum if income_annum != 0 else 0

    features = np.array([[  
        no_of_dependents, education, self_employed, income_annum,
        loan_amount, loan_term, cibil_score,
        residential_assets_value, commercial_assets_value,
        luxury_assets_value, bank_asset_value,
        loan_income_ratio, total_assets
    ]])

    # 🔥 Feature names for SHAP
    feature_names = [
        "Dependents", "Education", "Self Employed", "Income",
        "Loan Amount", "Loan Term", "CIBIL Score",
        "Residential Assets", "Commercial Assets",
        "Luxury Assets", "Bank Balance",
        "Loan/Income Ratio", "Total Assets"
    ]

    prediction = model.predict(features)[0]
    probability = model.predict_proba(features)[0][1]
    
    # ================= FEATURE IMPORTANCE (SIMULATED) =================

    feature_contribution = {
        "CIBIL Score": cibil_score / 900,
        "Income": income_annum / 1000000,
        "Loan Amount": loan_amount / 2000000,
        "Loan Ratio": loan_income_ratio
    }

    # Normalize values
    total = sum(feature_contribution.values())
    if total != 0:
       feature_contribution = {k: v/total for k, v in feature_contribution.items()}

    conn = sqlite3.connect("database/loan.db")
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO applications (
        dependents, education, self_employed, income,
        loan_amount, loan_term, cibil, prediction, probability, username
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        no_of_dependents, education, self_employed, income_annum,
        loan_amount, loan_term, cibil_score,
        int(prediction), float(probability * 100),
        session["username"]
    ))

    conn.commit()
    conn.close()

    if probability >= 0.75:
        risk = "Low Risk"
    elif probability >= 0.50:
        risk = "Medium Risk"
    else:
        risk = "High Risk"

    # 🔹 Rule-based explanation
    reasons = []
    improvements = []

    if prediction == 1:
        reasons.append("Loan approved based on strong financial profile")
    else:
        reasons.append("Loan rejected due to financial risk")

    if cibil_score < 700:
        reasons.append("Low CIBIL score impacted decision")

    if income_annum < 500000:
        reasons.append("Income is below preferred threshold")

    if loan_income_ratio > 3:
        reasons.append("Loan amount is high compared to income")

    return render_template(
    "result.html",
    prediction=prediction,
    probability=round(probability * 100, 2),
    risk=risk,
    income=income_annum,
    loan=loan_amount,
    cibil=cibil_score,
    reasons=reasons,
    improvements=improvements,
    feature_contribution=feature_contribution,  # ✅ ADD THIS
    username=session["username"],
    role=session["role"]
) 

# ======================================================
# 🔹 EMI
# ======================================================
@app.route("/emi", methods=["GET", "POST"])
def emi():

    if "username" not in session:
        return redirect("/login")

    if request.method == "POST":

        loan_amount = float(request.form["loan_amount"])
        interest_rate = float(request.form["interest_rate"])
        tenure = float(request.form["tenure"])

        monthly_rate = interest_rate / 12 / 100

        emi = (loan_amount * monthly_rate * (1 + monthly_rate) ** tenure) / \
              ((1 + monthly_rate) ** tenure - 1)

        total_payment = emi * tenure
        total_interest = total_payment - loan_amount

        return render_template(
            "emi.html",
            emi=round(emi, 2),
            total_payment=round(total_payment, 2),
            total_interest=round(total_interest, 2),
            username=session["username"],
            role=session["role"]
        )

    return render_template("emi.html", username=session["username"], role=session["role"])

# ======================================================
# 🔹 ADMIN (UPDATED 🚀)
# ======================================================

@app.route("/admin")
def admin():

    if "role" not in session or session["role"] != "admin":
        return redirect("/login")

    conn = sqlite3.connect("database/loan.db")
    cursor = conn.cursor()

    # 🔍 Filters
    min_income = request.args.get("min_income")
    min_cibil = request.args.get("min_cibil")

    query = "SELECT * FROM applications WHERE 1=1"
    params = []

    if min_income:
        query += " AND income >= ?"
        params.append(min_income)

    if min_cibil:
        query += " AND cibil >= ?"
        params.append(min_cibil)

    cursor.execute(query, params)
    data = cursor.fetchall()

    # Stats
    cursor.execute("SELECT COUNT(*) FROM applications")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM applications WHERE prediction = 1")
    approved = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM applications WHERE prediction = 0")
    rejected = cursor.fetchone()[0]

    # 📊 Income data for chart
    cursor.execute("SELECT income FROM applications")
    incomes = [row[0] for row in cursor.fetchall()]
    
    # 👤 Get all users
    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()

    conn.close()

    approval_rate = (approved / total * 100) if total > 0 else 0

    return render_template(
        "admin.html",
        data=data,
        total=total,
        approved=approved,
        rejected=rejected,
        approval_rate=round(approval_rate, 2),
        incomes=incomes,
        users=users, 
        username=session["username"],
        role=session["role"]
    )

# ======================================================
# 📥 EXPORT CSV
# ======================================================

@app.route("/export")
def export():

    if session.get("role") != "admin":
        return redirect("/login")

    conn = sqlite3.connect("database/loan.db")
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM applications")
    rows = cursor.fetchall()
    conn.close()

    def generate():
        yield "id,dependents,education,self_employed,income,loan_amount,loan_term,cibil,prediction,probability\n"
        for row in rows:
            yield ",".join(map(str, row)) + "\n"

    return Response(generate(),
                    mimetype="text/csv",
                    headers={"Content-Disposition": "attachment;filename=applications.csv"})

# ======================================================
@app.route("/dashboard")
def dashboard():

    if "username" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database/loan.db")
    cursor = conn.cursor()

    # 👇 Only current user's data
    cursor.execute(
        "SELECT * FROM applications WHERE username=?",
        (session["username"],)
    )
    data = cursor.fetchall()

    conn.close()

    approved = sum(1 for row in data if row[8] == 1)
    rejected = sum(1 for row in data if row[8] == 0)
    incomes = [row[4] for row in data]

    return render_template(
        "dashboard.html",
        data=data,
        approved=approved,
        rejected=rejected,
        incomes=incomes,
        username=session["username"],
        role=session["role"]
    )
    
# ✅ OUTSIDE (NEW FUNCTION)
@app.route("/delete/<int:id>")
def delete(id):

    if "username" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database/loan.db")
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM applications WHERE id=? AND username=?",
        (id, session["username"])
    )

    conn.commit()
    conn.close()

    return redirect("/dashboard")

# DELETE USER
@app.route("/delete_user/<int:id>")
def delete_user(id):

    if session.get("role") != "admin":
        return redirect("/login")

    conn = sqlite3.connect("database/loan.db")
    cursor = conn.cursor()

    cursor.execute("DELETE FROM users WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/admin")


# DEACTIVATE USER
@app.route("/deactivate_user/<int:id>")
def deactivate_user(id):

    if session.get("role") != "admin":
        return redirect("/login")

    conn = sqlite3.connect("database/loan.db")
    cursor = conn.cursor()

    cursor.execute("UPDATE users SET active=0 WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/admin")


if __name__ == "__main__":
    app.run(debug=True)