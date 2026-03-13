# Importations
import asyncio
import random
import os
import sys
import signal
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackContext
from strategies import StrategyManager
from utils import get_latest_results, update_history

# Configuration initiale
TOKEN = "8108980315:AAEvSnp9DguUUO31rbZztoCcM_I2LC3a6HY"
# chat_ids = ['-7992757444']
# chat_ids = ['-7992757444'] BOT TEST
chat_ids = ['-1003828164284']
# admin_ids = [6009295755, 5927971184]
admin_ids = [1190237801, 5622847726]

# Gestion multilingue
languages = {"fr": "Français", "tr": "Türkçe"}
translations = {
    "fr": {
        "prediction": "<b>Prédiction</b> 🚩: {symbol}(Joueur)\nJeu 🏠: #N{game_number}\nRattrapage🛡: 2",
        "bot_started": "Le bot a démarré.",
        "bot_already_started": "❄1�7 Le bot est déjà démarré.",
        "bot_stopped": "Le bot a été arrêté.",
        "bot_already_stopped": "❄1�7 Le bot est déjà arrêté.",
    },
    "tr": {
        "prediction": "<b>Tahmin</b> 🚩: {symbol}(Oyuncu)\nOda 🏠: #N{game_number}\nMartingale 🛡: 2",
        "bot_started": "Bot başladı.",
        "bot_already_started": "❄1�7 Bot zaten çalışıyor.",
        "bot_stopped": "Bot durduruldu.",
        "bot_already_stopped": "❄1�7 Bot zaten durdurulmuş.",
    }
}
current_language = "fr"  # Langue par défaut

# Variables globales
bot_running = False
prediction_history = []  # Historique des messages de prédiction
history = {}  # Historique des résultats des jeux
games_to_skip = 0  # Nombre de jeux à sauter après une validation ✄1�71️⃣ ou ✄1�72️⃣
skipped_games = []  # Liste des numéros des jeux à sauter
# Variable globale pour suivre la tâche asynchrone
prediction_task = None

# Initialisation du gestionnaire de stratégies
strategy_manager = StrategyManager()

# Fonction pour vérifier qu'une seule instance du bot est active
def ensure_single_instance():
    lockfile = "bot.lock"  # Chemin du fichier de verrouillage
    if os.path.exists(lockfile):
        print("Une autre instance du bot est déjà en cours d'exécution.")
        sys.exit(1)  # Quitter si une autre instance est détectée
    with open(lockfile, "w") as f:
        f.write(str(os.getpid()))  # Écrire le PID (Process ID) de l'instance actuelle

# Supprimer le fichier de verrouillage lorsque le bot s'arrête
def remove_lockfile():
    lockfile = "bot.lock"
    if os.path.exists(lockfile):
        os.remove(lockfile)
        print("[Main] Fichier de verrouillage supprimé.")

# Gestionnaire de signal pour capturer Ctrl+C
def handle_exit(signum, frame):
    global bot_running, prediction_task
    print("\n[Main] Arrêt du bot détecté (Ctrl+C). Nettoyage en cours...")
    remove_lockfile()  # Supprimer le fichier de verrouillage
    bot_running = False  # Arrêter la boucle de check_predictions

    if prediction_task:
        print("[Main] Annulation de la tâche asynchrone...")
        prediction_task.cancel()  # Annuler la tâche asynchrone

    print("[Main] Bot arrêté.")
    sys.exit(0)

# Attacher le gestionnaire de signal à Ctrl+C
signal.signal(signal.SIGINT, handle_exit)

# Fonction pour vérifier et mettre à jour les prédictions
async def check_predictions(context: CallbackContext):
    global bot_running, history, games_to_skip, skipped_games
    try:
        while bot_running:
            await asyncio.sleep(30)  # Vérifier toutes les 30 secondes (augmentation du délai)
            print("[Vérification] Début du cycle de vérification...")
            # Récupérer les résultats récents depuis l'API
            results = get_latest_results()
            if not results:
                print("[Vérification] Aucun résultat disponible depuis l'API.")
                continue
            # Mettre à jour l'historique
            history = update_history(results, history)
            # Si des jeux doivent être sautés, vérifier si les jeux sont terminés
            if skipped_games:
                # Vérifier si tous les jeux à sauter sont terminés
                all_skipped_games_finished = all(
                    game_number in history and history[game_number]["is_finished"] for game_number in skipped_games
                )
                if not all_skipped_games_finished:
                    print(f"[Saut] Jeux restants à sauter : {skipped_games}")
                    continue  # Attendre que les jeux soient terminés
                # Réinitialiser la liste des jeux à sauter une fois qu'ils sont terminés
                skipped_games = []
                print("[Saut] Tous les jeux à sauter sont terminés. Reprendre la stratégie.")
            # Générer une nouvelle prédiction si aucune n'est en attente
            if not prediction_history and not skipped_games:
                prediction = strategy_manager.generate_prediction(history)
                if prediction:
                    prediction_text = translations[current_language]["prediction"].format(
                        symbol=prediction["symbol"],
                        game_number=prediction["game_number"]
                    )
                    message = f"{prediction_text}"
                    for chat_id in chat_ids:
                        try:
                            print(f"[Décompte] Envoi d'une nouvelle prédiction : {message}")
                            sent_message = await context.bot.send_message(chat_id=chat_id, text=message, parse_mode="HTML")
                            prediction_history.append({"message_id": sent_message.message_id, "data": prediction})
                            await asyncio.sleep(0.5)  # Ajouter un délai entre chaque envoi
                        except Exception as e:
                            if "Flood control exceeded" in str(e):
                                print("[Décompte] Flood control exceeded. Attente avant de réessayer...")
                                await asyncio.sleep(10)  # Attendre 10 secondes avant de réessayer
                            else:
                                print(f"[Décompte] Erreur lors de l'affichage de la prédiction : {e}")
            # Vérifier les prédictions en attente
            for prediction in prediction_history[:]:  # Utiliser une copie pour éviter les modifications pendant l'itération
                if prediction["data"]["status"] is not None:
                    print(f"[Vérification] Prédiction déjà résolue : {prediction['data']}")
                    continue
                predicted_number = prediction["data"]["number"]  # Numéro brut pour la comparaison
                initial_game_number = prediction["data"]["game_number"]  # Jeu initial
                print(f"[Vérification] Vérification de la prédiction : {prediction['data']}")
                # Liste des jeux pertinents (initial + deux rattrapages)
                relevant_games = [g for g in results if initial_game_number <= g["game_number"] <= initial_game_number + 2]
                if not relevant_games:
                    print("[Vérification] Aucun jeu pertinent trouvé.")
                    continue
                print(f"[Vérification] Jeux pertinents trouvés : {[g['game_number'] for g in relevant_games]}")
                # Vérifier chaque jeu pertinent
                for result in relevant_games:
                    player_cards = result["player_cards"]
                    print(f"[Vérification] Jeu #{result['game_number']} - Cartes du joueur : {player_cards}")
                    if any(card["S"] == predicted_number for card in player_cards):
                        print(f"[Vérification] Prédiction validée au jeu #{result['game_number']}.")
                        prediction["data"]["status"] = "✄1�7"
                        prediction["data"]["result_game"] = result["game_number"]
                        break
                # Si la prédiction n'a pas été validée, vérifier si elle peut encore être jouée
                if prediction["data"]["status"] is None:
                    all_games_finished = all(g["is_finished"] for g in relevant_games)
                    if all_games_finished:
                        print(f"[Vérification] Aucun jeu pertinent n'a validé la prédiction.")
                        prediction["data"]["status"] = "❄1�7"
            # Mettre à jour les messages de prédiction
            for prediction in prediction_history[:]:
                if prediction["data"]["status"] is not None:
                    status_symbol = prediction["data"]["status"]
                    result_game = prediction["data"]["result_game"]
                    index = ""
                    if status_symbol == "✄1�7":
                        if result_game == prediction["data"]["game_number"]:
                            index = "0️⃣"
                            games_to_skip = random.choice([3, 4])  # Sauter 3 ou 4 jeux
                        elif result_game == prediction["data"]["game_number"] + 1:
                            index = "1️⃣"
                            games_to_skip = random.choice([3, 4])  # Sauter 3 ou 4 jeux
                        elif result_game == prediction["data"]["game_number"] + 2:
                            index = "2️⃣"
                            games_to_skip = random.choice([3, 4])  # Sauter 3 ou 4 jeux
                        # Définir les jeux à sauter
                        if index in ["0️⃣", "1️⃣", "2️⃣"]:
                            skipped_games = [result_game + i for i in range(1, games_to_skip + 1)]
                            print(f"[Saut] Jeux à sauter : {skipped_games}")
                    message = translations[current_language]["prediction"].format(
                        symbol=prediction["data"]["symbol"],
                        game_number=prediction["data"]["game_number"]
                    ) + f"{status_symbol}{index}"
                    for chat_id in chat_ids:
                        try:
                            await context.bot.edit_message_text(
                                chat_id=chat_id,
                                message_id=prediction["message_id"],
                                text=message,
                                parse_mode="HTML"
                            )
                        except Exception as e:
                            if "Flood control exceeded" in str(e):
                                print("[Mise à jour] Flood control exceeded. Attente avant de réessayer...")
                                await asyncio.sleep(10)  # Attendre 10 secondes avant de réessayer
                            else:
                                print(f"[Mise à jour] Erreur lors de la mise à jour du message : {e}")
                    prediction_history.remove(prediction)
    except asyncio.CancelledError:
        print("[Vérification] Tâche check_predictions annulée.")
        raise  # Propager l'exception pour terminer la tâche

# Commande /startbot
async def start_bot(update: Update, context: CallbackContext):
    global bot_running, prediction_task
    user_id = update.effective_user.id
    if user_id not in admin_ids:
        await update.message.reply_text("Vous n'avez pas les permissions nécessaires.")
        return
    if bot_running:
        await update.message.reply_text(translations[current_language]["bot_already_started"])
        return
    bot_running = True
    print("[Bot] Démarrage du bot.")
    await update.message.reply_text(translations[current_language]["bot_started"])
    prediction_task = asyncio.create_task(check_predictions(context))  # Stocker la tâche dans une variable globale

# Commande /stopbot
async def stop_bot(update: Update, context: CallbackContext):
    global bot_running
    user_id = update.effective_user.id
    if user_id not in admin_ids:
        await update.message.reply_text("Vous n'avez pas les permissions nécessaires.")
        return
    if not bot_running:
        await update.message.reply_text(translations[current_language]["bot_already_stopped"])
        return
    bot_running = False
    remove_lockfile()  # Supprimer le fichier de verrouillage
    print("[Bot] Arrêt du bot.")
    await update.message.reply_text(translations[current_language]["bot_stopped"])

# Main
def main():
    ensure_single_instance()  # Vérifier qu'une seule instance est active
    print("[Main] Initialisation du bot...")
    application = ApplicationBuilder().token(TOKEN).build()
    application.add_handler(CommandHandler("startbot", start_bot))
    application.add_handler(CommandHandler("stopbot", stop_bot))
    application.run_polling()
    remove_lockfile()  # Supprimer le fichier de verrouillage à la fin

if __name__ == "__main__":
    main()