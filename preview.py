from flask import Flask, render_template

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/login")
def login():
    return render_template("login.html")

@app.route("/register")
def register():
    return render_template("register.html")

@app.route("/market")
def market():
    return render_template("market.html")

@app.route("/farmer-dashboard")
def farmer_dashboard():
    return render_template("farmer_dashboard.html")

@app.route("/buyer-dashboard")
def buyer_dashboard():
    return render_template("buyer_dashboard.html")

@app.route("/product/<int:product_id>")
def product_details(product_id):
    return render_template("product_details.html")

@app.route("/wallet")
def wallet():
    return render_template("wallet.html")

@app.route("/assistant")
def assistant():
    return render_template("assistant.html")

@app.route("/equipment")
def equipment():
    return render_template("equipment.html")


if __name__ == "__main__":
    app.run(debug=True)