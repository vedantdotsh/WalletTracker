from flask import Flask, abort, render_template, request
import os
import re
import requests

app = Flask(__name__)

NETWORKS = {"ethereum": ("1", "txlist"), "polygon": ("137", "tokentx")}


def get_wallet_transactions(address, network):
    if network not in NETWORKS:
        abort(400, description="Choose Ethereum or Polygon.")
    address = (address or "").strip()
    if not re.fullmatch(r"0x[0-9a-fA-F]{40}", address):
        abort(400, description="Enter a wallet address with 0x followed by 40 hexadecimal digits.")
    key = os.getenv("ETHERSCAN_API_KEY")
    if not key:
        abort(503, description="Set ETHERSCAN_API_KEY to enable wallet lookups.")

    chain, action = NETWORKS[network]
    try:
        response = requests.get(
            "https://api.etherscan.io/v2/api",
            params={"module": "account", "action": action, "address": address,
                    "chainid": chain, "apikey": key, "sort": "desc", "page": 1, "offset": 100},
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError):
        abort(502, description="The explorer could not return transaction data. Try again later.")
    if not isinstance(data, dict):
        abort(502, description="The explorer returned an unexpected response.")
    rows = data.get("result")
    if data.get("status") == "0" and rows == [] and data.get("message") == "No transactions found":
        return []
    if data.get("status") != "1" or not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        abort(502, description="The explorer rejected the lookup. Check the API key, chain access and rate limit.")
    return [dict(row, network=network) for row in rows]


@app.errorhandler(400)
@app.errorhandler(502)
@app.errorhandler(503)
def lookup_error(error):
    return app.response_class(error.description, status=error.code, mimetype="text/plain")


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        wallet_address = request.form.get("walletAddress")
        network = request.form.get("network")
        transactions = get_wallet_transactions(wallet_address, network)
        return render_template("transactions.html", transactions=transactions)

    return render_template("index.html", transactions=None)

# Route for Ethereum transactions
@app.route("/get_ethereum_transactions", methods=["POST"])
def get_ethereum_transactions():
    wallet_address = request.form.get("walletAddress")
    network = "ethereum"  # Explicitly set the network to Ethereum
    transactions = get_wallet_transactions(wallet_address, network)
    return render_template("transactions.html", transactions=transactions)

# Route for Polygon transactions
@app.route("/get_polygon_transactions", methods=["POST"])
def get_polygon_transactions():
    wallet_address = request.form.get("walletAddress")
    network = "polygon"  # Explicitly set the network to Polygon
    transactions = get_wallet_transactions(wallet_address, network)
    return render_template("transactions.html", transactions=transactions)

if __name__ == "__main__":
    app.run()
