
import random
from datetime import datetime

class StrategyManager:
    def __init__(self):
        random.seed(int(datetime.now().timestamp()))
        self.last_two_games = [
            "#n905 4 (10♥️4♠️) - ✅9 (6♠️3♥️) #T13 #R🔵 #П2 #C2_2",
            "#n905 1 (4♠️10♣️7♥️) - ✅2 (9♥️6♦️7♠️) #T3 #П2 #M #C3_3"
        ]
        self.last_color = "♥️"  # La couleur de la deuxième carte du banquier
        self.color_stats = {}

    def get_second_banker_card(self, game):
        # Extrait la deuxième carte du banquier d'un jeu donné
        if "✅" in game:
            parts = game.split("✅")
            return parts[1].split(" ")[1].strip("()")
        return None

    def predict_color(self, last_predicted_color):
        # Dans cette nouvelle stratégie, on renvoie directement la couleur de la deuxième carte du banquier
        return self.last_color

    def generate_prediction(self, history):
        if not history:
            return None

        current_game_number = max(history.keys())
        
        # Génère la prédiction
        color = self.predict_color(self.last_color)
        
        # Update des stats
        self.color_stats[color] = self.color_stats.get(color, 0) + 1
        
        predicted_game_number = current_game_number + 1
        
        print(f"[Stratégie] Prédiction : {color} (jeu {predicted_game_number})")
        return {
            "symbol": color,
            "number": None,  # Nous n'utilisons pas la prédiction de numéro dans cette stratégie
            "game_number": predicted_game_number,
            "status": None,
            "result_game": None,
            "message_id": None
        }

    def notify_result(self, success):
        pass  # Cette stratégie ne prend pas en compte un compteur d'échecs

    def has_small_card(self, last_two_games):
        for game in last_two_games:
            if "2♥️" in game:
                return True
        return False

    def predict_color(self, last_predicted_color):
        colors = ["♥️", "♣️", "♦️", "♠️"]
        filtered = [color for color in colors if color != last_predicted_color]
        new_color = random.choice(filtered)

        # Switch ♠️ and ♦️
        if new_color == "♠️":
            return "♦️"
        if new_color == "♦️":
            return "♠️"
        return new_color

    def generate_prediction(self, history):
        if not history:
            return None

        current_game_number = max(history.keys())
        
        # Generate prediction
        color = self.predict_color(self.last_color)
        self.last_color = color
        
        # Update stats
        self.color_stats[color] = self.color_stats.get(color, 0) + 1
        
        predicted_game_number = current_game_number + 1
        
        print(f"[Stratégie] Prédiction : {color} (jeu {predicted_game_number})")
        return {
            "symbol": color,
            "number": None,  # We don't use number prediction in this strategy
            "game_number": predicted_game_number,
            "status": None,
            "result_game": None,
            "message_id": None
        }

    def notify_result(self, success):
        pass  # This strategy doesn't use failed_attempts counter
