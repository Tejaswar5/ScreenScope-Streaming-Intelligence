from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import date

# ---------------- CONFIGURATION ---------------- #

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///portfolio.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ---------------- DATABASE MODELS ---------------- #

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)

    assets = db.relationship("Asset", backref="user", lazy=True)


class Asset(db.Model):
    __tablename__ = "assets"

    id = db.Column(db.Integer, primary_key=True)
    asset_name = db.Column(db.String(100), nullable=False)
    asset_type = db.Column(db.String(50), nullable=False)  # STOCK, MF, CRYPTO
    quantity = db.Column(db.Float, nullable=False)
    buy_price = db.Column(db.Float, nullable=False)
    current_price = db.Column(db.Float, nullable=False)

    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    transactions = db.relationship("Transaction", backref="asset", lazy=True)


class Transaction(db.Model):
    __tablename__ = "transactions"

    id = db.Column(db.Integer, primary_key=True)
    transaction_type = db.Column(db.String(10), nullable=False)  # BUY / SELL
    price = db.Column(db.Float, nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    date = db.Column(db.Date, default=date.today)

    asset_id = db.Column(db.Integer, db.ForeignKey('assets.id'), nullable=False)

# ---------------- BUSINESS LOGIC ---------------- #

def calculate_portfolio_value(assets):
    return round(sum(a.quantity * a.current_price for a in assets), 2)

def calculate_profit_loss(assets):
    return round(
        sum((a.current_price - a.buy_price) * a.quantity for a in assets), 2
    )

def asset_wise_summary(assets):
    summary = []
    for a in assets:
        summary.append({
            "asset": a.asset_name,
            "type": a.asset_type,
            "quantity": a.quantity,
            "investment": round(a.quantity * a.buy_price, 2),
            "current_value": round(a.quantity * a.current_price, 2),
            "profit_loss": round(
                (a.current_price - a.buy_price) * a.quantity, 2
            )
        })
    return summary

# ---------------- API ENDPOINTS ---------------- #

@app.route("/portfolio/<int:user_id>/assets")
def get_assets(user_id):
    assets = Asset.query.filter_by(user_id=user_id).all()
    return jsonify(asset_wise_summary(assets))


@app.route("/portfolio/<int:user_id>/value")
def get_portfolio_value(user_id):
    assets = Asset.query.filter_by(user_id=user_id).all()
    return jsonify({
        "portfolio_value": calculate_portfolio_value(assets)
    })


@app.route("/portfolio/<int:user_id>/profit-loss")
def get_profit_loss(user_id):
    assets = Asset.query.filter_by(user_id=user_id).all()
    return jsonify({
        "profit_loss": calculate_profit_loss(assets)
    })


@app.route("/portfolio/<int:user_id>/full-report")
def full_report(user_id):
    assets = Asset.query.filter_by(user_id=user_id).all()
    return jsonify({
        "total_value": calculate_portfolio_value(assets),
        "profit_loss": calculate_profit_loss(assets),
        "assets": asset_wise_summary(assets)
    })

# ---------------- DATABASE INIT + SAMPLE DATA ---------------- #

with app.app_context():
    db.create_all()

    if not User.query.first():
        user = User(name="Demo User", email="demo@gmail.com")
        db.session.add(user)
        db.session.commit()

        assets = [
            Asset(
                asset_name="TCS",
                asset_type="STOCK",
                quantity=10,
                buy_price=3200,
                current_price=3500,
                user_id=user.id
            ),
            Asset(
                asset_name="INFY",
                asset_type="STOCK",
                quantity=15,
                buy_price=1400,
                current_price=1550,
                user_id=user.id
            ),
            Asset(
                asset_name="Bitcoin",
                asset_type="CRYPTO",
                quantity=0.2,
                buy_price=3000000,
                current_price=3500000,
                user_id=user.id
            )
        ]

        db.session.add_all(assets)
        db.session.commit()

# ---------------- APPLICATION RUN ---------------- #

if __name__ == "__main__":
    app.run(debug=True)
