import os
import requests
from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///bank.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
API_URL = os.getenv("INTEREST_API_URL", "http://localhost:8001")

class Deposit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_name = db.Column(db.String(100), nullable=False)
    principal = db.Column(db.Float, nullable=False)
    rate = db.Column(db.Float, nullable=False)
    months = db.Column(db.Integer, nullable=False)
    interest = db.Column(db.Float, default=0.0)
    total = db.Column(db.Float, default=0.0)

with app.app_context():
    db.create_all()

@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "bank-monolith"})

@app.get("/deposits")
def list_deposits():
    q = request.args.get("q", "").lower()
    rows = Deposit.query.all()
    if q:
        rows = [r for r in rows if q in r.client_name.lower()]
    return jsonify([
        {"id": r.id, "client_name": r.client_name, "principal": r.principal,
         "rate": r.rate, "months": r.months, "interest": r.interest, "total": r.total}
        for r in rows
    ])

@app.post("/deposits")
def add_deposit():
    d = request.get_json()
    principal = float(d["principal"])
    rate = float(d["rate"])
    months = int(d["months"])

    try:
        res = requests.post(f"{API_URL}/api/v1/calculate-interest", json={
            "principal": principal, "rate": rate, "months": months
        }, timeout=3)
        calc = res.json()
    except Exception:
        intr = round(principal * (rate / 100) * (months / 12), 2)
        calc = {"interest": intr, "total": round(principal + intr, 2)}

    item = Deposit(
        client_name=d["client_name"], principal=principal,
        rate=rate, months=months, interest=calc["interest"], total=calc["total"]
    )
    db.session.add(item)
    db.session.commit()
    return jsonify({"id": item.id, "interest": item.interest, "total": item.total}), 201

@app.delete("/deposits/<int:item_id>")
def remove_deposit(item_id):
    item = Deposit.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    return jsonify({"deleted": item_id})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
