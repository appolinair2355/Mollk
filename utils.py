import requests

def get_latest_results():
    try:
        print("[API] Récupération des résultats depuis l'API...")
        API_URL = "https://1xbet-new.com/LiveFeed/GetChampZip?champ=2050671"
        response = requests.get(API_URL, timeout=30)
        data = response.json()
        if "Value" in data and "G" in data["Value"]:
            games = data["Value"]["G"]
            results = []
            for game in games:
                game_number = int(game["DI"])  # Numéro du jeu
                player_cards_raw = game["SC"]["S"][0]["Value"]  # Cartes du joueur (format brut)
                banker_cards_raw = game["SC"]["S"][1]["Value"]  # Cartes du banquier (format brut)
                player_cards = eval(player_cards_raw)  # Convertir en liste Python
                banker_cards = eval(banker_cards_raw)  # Convertir en liste Python
                is_game_finished = game["SC"].get("CPS", "") == "Игра завершена"  # Vérifier si le jeu est terminé
                results.append({
                    "game_number": game_number,
                    "player_cards": player_cards,
                    "banker_cards": banker_cards,
                    "is_finished": is_game_finished
                })
                print(f"[API] Jeu #{game_number} - Cartes du joueur : {player_cards}, Cartes du banquier : {banker_cards}, Terminé : {is_game_finished}")
            return results
    except Exception as e:
        print(f"[API] Erreur lors de la récupération des résultats : {e}")
    return []

def update_history(results, history):
    print("[Historique] Mise à jour de l'historique des résultats...")
    for result in results:
        if result["is_finished"]:
            game_number = result["game_number"]
            if game_number not in history:  # Éviter les doublons
                history[game_number] = {
                    "player_cards": result["player_cards"],
                    "banker_cards": result["banker_cards"],
                    "is_finished": result["is_finished"]
                }
                print(f"[Historique] Jeu #{game_number} ajouté à l'historique.")
    return history