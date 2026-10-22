import sys
import os

directorio_actual = os.path.dirname(__file__)
ruta_backend = os.path.abspath(os.path.join(directorio_actual, '..', 'backend'))
sys.path.append(ruta_backend)

from app.domain.pot_odds import PotOddsCalculator

def test_required_equity_normal():
    # Escenario: Bote actual de 15 BB, debemos pagar 5 BB.
    # Equity requerida: 5 / 20 = 0.25 (25%)
    equity = PotOddsCalculator.calculate_required_equity(pot_size=15.0, call_amount=5.0)
    assert equity == 0.25

def test_required_equity_free_card():
    # Escenario: El villano hace check.
    # Equity requerida debe ser 0.
    equity = PotOddsCalculator.calculate_required_equity(pot_size=10.0, call_amount=0.0)
    assert equity == 0.0

def test_odds_ratio_normal():
    # Escenario: Bote de 15, call de 5. Ratio esperado 3 a 1.
    ratio = PotOddsCalculator.calculate_odds_ratio(pot_size=15.0, call_amount=5.0)
    assert ratio == "3.0:1"

def test_odds_ratio_redondeo():
    # Escenario: Bote de 10, call de 3. 
    # 10 / 3 = 3.333... Debe redondearse a un decimal.
    ratio = PotOddsCalculator.calculate_odds_ratio(pot_size=10.0, call_amount=3.0)
    assert ratio == "3.3:1"

def test_odds_ratio_free_card():
    # Escenario: El villano hace check
    ratio = PotOddsCalculator.calculate_odds_ratio(pot_size=10.0, call_amount=0.0)
    assert ratio == "0:1"

if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])