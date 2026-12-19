import os
import unittest
from unittest.mock import patch

from werkzeug.exceptions import BadGateway, BadRequest

from app import get_wallet_transactions


class ExplorerTests(unittest.TestCase):
    address = "0x" + "1" * 40

    @patch.dict(os.environ, {"ETHERSCAN_API_KEY": "offline"})
    @patch("app.requests.get")
    def test_chain_routing(self, get):
        get.return_value.json.return_value = {"status": "1", "result": [{"value": "3"}]}
        for name, chain, action in (("ethereum", "1", "txlist"), ("polygon", "137", "tokentx")):
            with self.subTest(network=name):
                self.assertEqual(get_wallet_transactions(self.address, name), [{"value": "3", "network": name}])
                params = get.call_args.kwargs["params"]
                self.assertEqual((params["chainid"], params["action"], params["sort"]), (chain, action, "desc"))

    @patch.dict(os.environ, {"ETHERSCAN_API_KEY": "offline"})
    @patch("app.requests.get")
    def test_empty_account_and_provider_error(self, get):
        get.return_value.json.return_value = {"status": "0", "message": "No transactions found", "result": []}
        self.assertEqual(get_wallet_transactions(self.address, "ethereum"), [])
        get.return_value.json.return_value = {"status": "0", "message": "NOTOK", "result": "Rate limit"}
        with self.assertRaises(BadGateway):
            get_wallet_transactions(self.address, "ethereum")

    @patch("app.requests.get")
    def test_invalid_input_stops_before_request(self, get):
        for address, network in (("invalid", "polygon"), (self.address, "unknown")):
            with self.assertRaises(BadRequest):
                get_wallet_transactions(address, network)
        get.assert_not_called()


class WebRouteTests(unittest.TestCase):
    def setUp(self):
        from app import app
        self.client = app.test_client()
        self.form = {"walletAddress": ExplorerTests.address, "network": "ethereum"}

    @patch.dict(os.environ, {"ETHERSCAN_API_KEY": ""})
    @patch("app.requests.get")
    def test_missing_key_before_network(self, get):
        response = self.client.post("/", data=self.form)
        self.assertEqual(response.status_code, 503)
        self.assertIn(b"ETHERSCAN_API_KEY", response.data)
        get.assert_not_called()

    @patch.dict(os.environ, {"ETHERSCAN_API_KEY": "private-test-value"})
    @patch("app.requests.get")
    def test_transport_error_never_displays_request_url(self, get):
        import requests
        get.side_effect = requests.ConnectionError("error for ?apikey=private-test-value")
        response = self.client.post("/", data=self.form)
        self.assertEqual(response.status_code, 502)
        self.assertNotIn(b"private-test-value", response.data)

    @patch.dict(os.environ, {"ETHERSCAN_API_KEY": "offline"})
    @patch("app.requests.get")
    def test_both_routes_render_exact_amounts_and_escape_token_names(self, get):
        get.return_value.json.return_value = {"status": "1", "result": [
            {"value": "1000000000000000001", "tokenDecimal": "6", "tokenSymbol": "<test>"}
        ]}
        eth = self.client.post("/", data=self.form)
        polygon = self.client.post("/", data={**self.form, "network": "polygon"})
        self.assertIn(b"1.000000000000000001 ETH", eth.data)
        self.assertIn(b"1000000000000.000001 &lt;test&gt;", polygon.data)
        self.assertNotIn(b"<test>", polygon.data)


@unittest.skipUnless(os.getenv("WALLETTRACKER_LIVE") == "1", "explicit live check only")
class PublicExplorerTests(unittest.TestCase):
    def test_public_burn_address(self):
        # A public example only. Keep keys, addresses and response payloads out of logs.
        for network in ("ethereum", "polygon"):
            with self.subTest(network=network):
                rows = get_wallet_transactions("0x" + "0" * 36 + "dEaD", network)
                self.assertTrue(0 < len(rows) <= 100)
                self.assertTrue(all(row["network"] == network and row.get("hash") for row in rows))
                times = [int(row["timeStamp"]) for row in rows]
                self.assertTrue(times == sorted(times, reverse=True))
