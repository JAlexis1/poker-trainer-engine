class EVCalculator:

    @staticmethod
    def calculate_fold_ev() -> float:
        return 0.0

    @staticmethod
    def calculate_call_ev(equity: float, pot_size: float, call_amount: float) -> float:

        if call_amount <= 0:
            return round(equity * pot_size, 2)

        total_pot_after_call = pot_size + call_amount
        expected_return = equity * total_pot_after_call
        ev = expected_return - call_amount
        
        return round(ev, 2)

    @staticmethod
    def calculate_raise_ev(fold_equity: float, 
                           equity_when_called: float, 
                           current_pot: float, 
                           hero_raise_cost: float, 
                           villain_call_cost: float) -> float:
        ev_fold = fold_equity * current_pot
        
        # 2. Escenario donde el villano paga
        final_pot = current_pot + hero_raise_cost + villain_call_cost
        expected_return_if_called = (equity_when_called * final_pot) - hero_raise_cost
        ev_call = (1 - fold_equity) * expected_return_if_called
        
        return round(ev_fold + ev_call, 2)