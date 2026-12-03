import sys
import os
import pytest

directorio_actual = os.path.dirname(__file__)
ruta_backend = os.path.abspath(os.path.join(directorio_actual, '..', 'backend'))
sys.path.append(ruta_backend)

from treys import Card
from app.domain.monte_carlo import MonteCarloSimulator

def test_monte_carlo_aa_vs_kk_preflop():
    simulator = MonteCarloSimulator()
    
    hero_cards = [Card.new("As"), Card.new("Ah")]
    villain_range = [[Card.new("Ks"), Card.new("Kh")]]
    
    equity = simulator.calculate_equity(hero_cards, villain_range, board=[], iterations=10000)
    
    # Se compara con 0.819 (81.9%) permitiendo un margen de error absoluto del 2% (0.02)
    assert equity == pytest.approx(0.8264, abs=0.02), f"Fallo en AA vs KK: {equity}"

def test_monte_carlo_flush_draw_flop():
    simulator = MonteCarloSimulator()
    
    hero_cards = [Card.new("As"), Card.new("Qs")]
    villain_range = [[Card.new("3h"), Card.new("3d")]]
    board = [Card.new("Kh"), Card.new("3s"), Card.new("6s")]
    
    equity = simulator.calculate_equity(hero_cards, villain_range, board, iterations=10000)
    
    assert equity == pytest.approx(0.25556, abs=0.02), f"Fallo en Flush Draw vs Set: {equity}"

if __name__ == "__main__":
    pytest.main([__file__, "-v"])