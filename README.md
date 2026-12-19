# WalletTracker

Look up the latest 100 normal Ethereum transactions or Polygon ERC-20 transfers for a public wallet address. Results are ordered newest first.

## Local setup

Create a Python virtual environment, activate it, and install the dependencies with `python -m pip install -r requirements.txt`. Set `ETHERSCAN_API_KEY` in the environment that starts Flask. Both networks use an Etherscan V2 key with access to the selected chain. [Etherscan migration guide](https://docs.etherscan.io/v2-migration)

Run `python app.py` and open [WalletTracker on localhost](http://127.0.0.1:5000). Enter a public address, select the network, and choose **Track**.

## Verification

Run `python -m unittest discover -s tests` for offline route and provider tests.
To check the live explorer, set `ETHERSCAN_API_KEY` and `WALLETTRACKER_LIVE=1`
in the environment for that run only. The optional test requests public burn
address activity for both networks, verifies descending timestamps and checks
the result limit. Both chains must be available to the supplied account.
