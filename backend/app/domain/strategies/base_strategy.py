"""Interfaz común y modelos de datos para las estrategias de evaluación según perfil del villano."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Literal

ActionType = Literal["fold", "call", "raise"]
InitiativeHolder = Literal["hero", "villain", "none"]


@dataclass
class EvaluationContext:
    hero_cards: list[str]
    board: list[str]
    street: Literal["flop", "turn", "river"]
    hero_position: str
    villain_position: str
    initiative: InitiativeHolder            # Quién posee la iniciativa ("hero", "villain", "none")
    pot_size: float                         # Bote total antes de la decisión de Hero (incluye apuesta rival si existe)
    to_call: float                          # Cantidad a igualar por Hero (0.0 si el villano pasó o no ha sido su turno)
    effective_stack: float                  # Stack efectivo en BB
    pot_odds: float                         # Calculado por PotOddsCalculator
    villain_preflop_range: list[list[str]]  # Combos en texto ["Ah", "Kd"] desde RangeRepository
    hand_analysis: dict[str, Any] = field(default_factory=dict)

@dataclass
class StrategyEvaluationResult:
    """Resultado estructurado de la evaluación para el orquestador y el módulo de feedback."""
    recommended_action: ActionType
    acceptable_actions: list[ActionType]    # Acciones con EV cercano al óptimo dentro del margen permitido
    action_evs: dict[ActionType, float]     # {"fold": 0.0, "call": 5.66, "raise": 4.90}
    equity: float                           # Equity de Hero frente al rango filtrado del villano
    fold_equity: float                      # Fold equity estimado ante un Raise de Hero
    filtered_range_count: int               # Número de combinaciones activas del villano tras el filtrado
    strategy_name: str                      # Nombre de la estrategia aplicada


class BaseStrategy(ABC):

    # Margen en BB para considerar una segunda acción como estratégicamente aceptable
    ACCEPTABLE_EV_MARGIN: float = 0.50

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
    def estimate_fold_equity(
        self,
        context: EvaluationContext,
        filtered_range: list[list[str]],
        villain_call_cost: float,
    ) -> float:
        """Estima la probabilidad de fold del villano ante un Raise de Hero."""
        pass

    @abstractmethod
    def evaluate(self, context: EvaluationContext) -> StrategyEvaluationResult:
        """Ejecuta la evaluación completa y retorna los EVs y la acción recomendada."""
        pass