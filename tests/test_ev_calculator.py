import sys
import os

directorio_actual = os.path.dirname(__file__)
ruta_backend = os.path.abspath(os.path.join(directorio_actual, '..', 'backend'))
sys.path.append(ruta_backend)

from app.domain.ev_calculator import EVCalculator

def test_ev_call_rentable():
    # Escenario: Bote de 15 BB. Debemos pagar 5 BB. 
    # Tenemos un gran proyecto con 40% de equity (0.40).
    # EV = (0.40 * 20) - 5 = 8 - 5 = +3.0 BB
    ev = EVCalculator.calculate_call_ev(equity=0.40, pot_size=15.0, call_amount=5.0)
    assert ev == 3.0

def test_ev_call_perdedor():
    # Escenario: Bote de 15 BB. Debemos pagar 5 BB.
    # Solo tenemos un 15% de equity (0.15).
    # EV = (0.15 * 20) - 5 = 3 - 5 = -2.0 BB
    ev = EVCalculator.calculate_call_ev(equity=0.15, pot_size=15.0, call_amount=5.0)
    assert ev == -2.0

def test_ev_break_even():
    # Escenario: Bote de 15 BB. Debemos pagar 5 BB.
    # Tenemos exactamente el 25% de equity que nos daría break even.
    # EV = (0.25 * 20) - 5 = 5 - 5 = 0.0 BB
    ev = EVCalculator.calculate_call_ev(equity=0.25, pot_size=15.0, call_amount=5.0)
    assert ev == 0.0

def test_ev_check_gratis():
    # Escenario: El villano hace check.
    # Bote de 10 BB, tenemos 50% de equity.
    # EV = 0.50 * 10 = +5.0 BB
    ev = EVCalculator.calculate_call_ev(equity=0.50, pot_size=10.0, call_amount=0.0)
    assert ev == 5.0

if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])