"""Interfaz común y modelos de datos para las estrategias de evaluación según perfil del villano."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Literal

ActionType = Literal["fold", "call", "raise"]


@dataclass
class EvaluationContext:
    hero_cards: list[str]
    board: list[str]
    street: Literal["flop", "turn", "river"]
    hero_position: str
    villain_position: str
    has_initiative: bool                   # True si Hero fue el último agresor en la calle anterior
    pot_size: float                        # Bote acumulado antes de la acción actual (incluye apuesta del villano si apostó)
    to_call: float                         # Cantidad que Hero debe pagar para continuar (0.0 si villano hizo check o no ha sido su turno ytiene posición)
    effective_stack: float
    pot_odds: float                        # Calculado previamente por PotOddsCalculator
    villain_preflop_range: list[list[str]] # Combos en texto ["Ah", "Kd"]
    hand_analysis: dict[str, Any] = field(default_factory=dict)  # Salida de Evaluator (fuerza, outs, textura)


@dataclass
class StrategyEvaluationResult:
    """Resultado estructurado de la evaluación para el orquestador y el módulo de feedback."""
    recommended_action: ActionType
    acceptable_actions: list[ActionType]   # Acciones con EV positivo/cercano
    action_evs: dict[ActionType, float]    # {"fold": 0.0, "call": 5.66, "raise": 4.90}
    equity: float                          # Equity estimada contra el rango filtrado del villano
    fold_equity: float                     # Fold equity estimado usado en el cálculo de Raise
    filtered_range_count: int              # Cantidad de combos del villano tras aplicar el filtro del perfil
    strategy_name: str                     # Ej: "StandardStrategy"


class BaseStrategy(ABC):

    def __init__(
        self,
        monte_carlo: Any,
        ev_calculator: Any,
        hand_evaluator: Any,
    ):
        self.monte_carlo = monte_carlo
        self.ev_calculator = ev_calculator
        self.hand_evaluator = hand_evaluator

    @abstractmethod
    def filter_villain_range(self, context: EvaluationContext) -> list[list[str]]:
        """Filtra el rango preflop del villano según las cartas conocidas, acciones y perfil."""
        pass

    @abstractmethod
    def estimate_fold_equity(self, context: EvaluationContext, filtered_range: list[list[str]]) -> float:
        """Estima la probabilidad de que el villano haga fold ante un Raise de Hero."""
        pass

    @abstractmethod
    def evaluate(self, context: EvaluationContext) -> StrategyEvaluationResult:
        """Ejecuta la evaluación completa y retorna los EVs y la acción recomendada."""
        pass