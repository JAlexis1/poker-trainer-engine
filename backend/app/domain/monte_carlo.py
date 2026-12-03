import random
from treys import Evaluator, Card

class MonteCarloSimulator:
    def __init__(self):
        self.evaluator = Evaluator()
        self.full_deck = [Card.new(r+s) for r in "AKQJT98765432" for s in "shdc"]

    def calculate_equity(self, hero_cards: list[int], villain_range: list[list[int]], board: list[int] = None, iterations: int = 10000) -> float:
        if board is None:
            board = []
            
        wins = 0.0
        ties = 0.0
        
        known_cards = set(hero_cards + board)
        
        for _ in range(iterations):
            villain_hand = random.choice(villain_range)
            
            current_knowns = known_cards.union(villain_hand)
            available_deck = [card for card in self.full_deck if card not in current_knowns]
            
            cards_needed = 5 - len(board)
            simulated_board = board + random.sample(available_deck, cards_needed)

            hero_score = self.evaluator.evaluate(simulated_board, hero_cards)
            villain_score = self.evaluator.evaluate(simulated_board, villain_hand)

            if hero_score < villain_score:
                wins += 1.0
            elif hero_score == villain_score:
                ties += 1.0

        equity = (wins + (ties / 2.0)) / iterations
        return round(equity, 4)