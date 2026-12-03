class PotOddsCalculator:

    @staticmethod
    def calculate_required_equity(pot_size: float, call_amount: float) -> float:
        if call_amount <= 0:
            return 0.0
        total_pot = pot_size + call_amount
        required_equity = call_amount / total_pot
        return round(required_equity, 4)

    @staticmethod
    def calculate_odds_ratio(pot_size: float, call_amount: float) -> str:
        if call_amount <= 0:
            return "0:1"               
        ratio = pot_size / call_amount
        return f"{round(ratio, 1)}:1"