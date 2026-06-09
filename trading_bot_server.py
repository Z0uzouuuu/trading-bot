# ═══════════════════════════════════════════════════════════
#  SERVEUR WEBHOOK - Trading Bot BTC/USDT
#  Reçoit les alertes TradingView → Exécute sur Binance Testnet
# ═══════════════════════════════════════════════════════════

from flask import Flask, request, jsonify
from binance.client import Client
from binance.enums import *
import logging
from datetime import datetime

# ───────────────────────────────────────
# 🔑 TES CLÉS API BINANCE TESTNET
#    Remplace par tes vraies clés !
# ───────────────────────────────────────
API_KEY    = os.environ.get("API_KEY")
API_SECRET = os.environ.get("API_SECRET")

# ───────────────────────────────────────
# ⚙️ CONFIGURATION
# ───────────────────────────────────────
SYMBOLE        = "BTCUSDT"   # Paire tradée
MONTANT_USDT   = 100         # Montant en USDT par trade (sur ton faux argent)
WEBHOOK_SECRET = "monsecret123"  # Mot de passe pour sécuriser ton webhook

# ───────────────────────────────────────
# 🔧 INITIALISATION
# ───────────────────────────────────────
app = Flask(__name__)

# Logs dans la console avec horodatage
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
log = logging.getLogger(__name__)

# Connexion au Testnet Binance
client = Client(API_KEY, API_SECRET, testnet=True)
log.info("✅ Connecté au Testnet Binance")


# ═══════════════════════════════════════════════════════════
# 📡 ROUTE WEBHOOK — TradingView envoie ses alertes ici
# ═══════════════════════════════════════════════════════════
@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json()

    # ── Sécurité : vérifie le mot de passe ──────────────────
    if not data or data.get("secret") != WEBHOOK_SECRET:
        log.warning("⛔ Accès refusé — mauvais secret")
        return jsonify({"erreur": "Non autorisé"}), 403

    # ── Lecture du signal ───────────────────────────────────
    signal = data.get("signal", "").upper()  # "BUY" ou "SELL"
    log.info(f"📩 Signal reçu : {signal}")

    # ── Exécution de l'ordre ────────────────────────────────
    if signal == "BUY":
        resultat = passer_ordre_achat()
    elif signal == "SELL":
        resultat = passer_ordre_vente()
    else:
        log.warning(f"⚠️ Signal inconnu : {signal}")
        return jsonify({"erreur": f"Signal inconnu : {signal}"}), 400

    return jsonify(resultat), 200


# ═══════════════════════════════════════════════════════════
# 🟢 ORDRE D'ACHAT
# ═══════════════════════════════════════════════════════════
def passer_ordre_achat():
    try:
        # Récupère le prix actuel du BTC
        prix = float(client.get_symbol_ticker(symbol=SYMBOLE)["price"])

        # Calcule la quantité de BTC à acheter
        quantite = round(MONTANT_USDT / prix, 5)

        log.info(f"🟢 ACHAT — {quantite} BTC à ~{prix} USDT")

        ordre = client.order_market_buy(
            symbol=SYMBOLE,
            quantity=quantite
        )

        log.info(f"✅ Ordre exécuté — ID : {ordre['orderId']}")
        return {
            "status":   "achat exécuté",
            "quantite": quantite,
            "prix":     prix,
            "orderId":  ordre["orderId"],
            "heure":    datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

    except Exception as e:
        log.error(f"❌ Erreur achat : {e}")
        return {"erreur": str(e)}


# ═══════════════════════════════════════════════════════════
# 🔴 ORDRE DE VENTE
# ═══════════════════════════════════════════════════════════
def passer_ordre_vente():
    try:
        # Récupère la quantité de BTC disponible dans le wallet
        balance = client.get_asset_balance(asset="BTC")
        quantite = round(float(balance["free"]), 5)

        if quantite <= 0:
            log.warning("⚠️ Pas de BTC à vendre")
            return {"status": "aucune position ouverte"}

        prix = float(client.get_symbol_ticker(symbol=SYMBOLE)["price"])
        log.info(f"🔴 VENTE — {quantite} BTC à ~{prix} USDT")

        ordre = client.order_market_sell(
            symbol=SYMBOLE,
            quantity=quantite
        )

        log.info(f"✅ Ordre exécuté — ID : {ordre['orderId']}")
        return {
            "status":   "vente exécutée",
            "quantite": quantite,
            "prix":     prix,
            "orderId":  ordre["orderId"],
            "heure":    datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

    except Exception as e:
        log.error(f"❌ Erreur vente : {e}")
        return {"erreur": str(e)}


# ═══════════════════════════════════════════════════════════
# 🏥 ROUTE DE VÉRIFICATION — pour tester que le serveur tourne
# ═══════════════════════════════════════════════════════════
@app.route("/health", methods=["GET"])
def health():
    try:
        prix = client.get_symbol_ticker(symbol=SYMBOLE)["price"]
        balance_btc  = client.get_asset_balance(asset="BTC")["free"]
        balance_usdt = client.get_asset_balance(asset="USDT")["free"]

        return jsonify({
            "status":       "✅ Serveur en ligne",
            "prix_btc":     f"{float(prix):,.2f} USDT",
            "balance_btc":  f"{float(balance_btc):.5f} BTC",
            "balance_usdt": f"{float(balance_usdt):,.2f} USDT",
            "heure":        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
    except Exception as e:
        return jsonify({"erreur": str(e)}), 500


# ═══════════════════════════════════════════════════════════
# 🚀 LANCEMENT DU SERVEUR
# ═══════════════════════════════════════════════════════════
if __name__ == "__main__":
    log.info("🚀 Démarrage du serveur webhook...")
    app.run(host="0.0.0.0", port=5000, debug=False)
