const form = document.getElementById("walletForm");
const statusMessage = document.getElementById("lookupStatus");
const transactionList = document.getElementById("transactionList");

let activeLookup;
let refreshTimer;

function formatTimes() {
    for (const element of transactionList.querySelectorAll(".transaction-time")) {
        const timestamp = element.dataset.timestamp;
        const date = new Date(Number(timestamp) * 1000);
        element.textContent = /^\d+$/.test(timestamp) && Number.isFinite(date.getTime())
            ? date.toLocaleString()
            : "Unavailable";
    }
}

form.addEventListener("submit", (event) => {
    event.preventDefault();
    clearTimeout(refreshTimer);
    activeLookup?.abort();
    const lookup = new AbortController();
    activeLookup = lookup;
    const fields = new URLSearchParams(new FormData(form));
    fields.set("walletAddress", fields.get("walletAddress").trim());

    transactionList.replaceChildren();
    statusMessage.textContent = "Loading transactions…";
    let lastHash;

    async function refresh() {
        let retry = true;
        try {
            const response = await fetch(form.action, {
                method: "POST",
                body: fields,
                signal: lookup.signal,
            });
            const body = await response.text();
            if (lookup.signal.aborted) return;

            if (!response.ok) {
                retry = response.status >= 500 && response.status !== 503;
                const message = response.headers.get("content-type")?.startsWith("text/plain") && body.trim();
                throw new Error(message || `Lookup failed (HTTP ${response.status}).`);
            }

            transactionList.innerHTML = body;
            formatTimes();
            const latest = transactionList.querySelector(".transaction");
            const hash = latest?.querySelector(".transaction-hash").textContent;
            if (hash && lastHash !== undefined && hash !== lastHash) {
                const sender = latest.querySelector(".sender-address").textContent;
                const receiver = latest.querySelector(".receiver-address").textContent;
                statusMessage.textContent = `New transaction detected. Sender: ${sender}. Receiver: ${receiver}.`;
            } else {
                statusMessage.textContent = "";
            }
            lastHash = hash || "";
        } catch (error) {
            if (lookup.signal.aborted) return;
            transactionList.replaceChildren();
            statusMessage.textContent = error instanceof TypeError
                ? "Could not reach the wallet tracker. Check your connection."
                : error.message;
        } finally {
            if (!lookup.signal.aborted && retry) {
                refreshTimer = setTimeout(refresh, 10000);
            }
        }
    }

    refresh();
});
