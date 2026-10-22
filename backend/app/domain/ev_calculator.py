class EVCalculator:
    @staticmethod
    def calculate_call_ev(equity: float, pot_size: float, call_amount: float) -> float:

        if call_amount <= 0:
            return round(equity * pot_size, 2)

        total_pot_after_call = pot_size + call_amount
        expected_return = equity * total_pot_after_call
        ev = expected_return - call_amount
        
        return round(ev, 2)