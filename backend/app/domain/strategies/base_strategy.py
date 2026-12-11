"""Interfaz común y modelos de datos para las estrategias de evaluación según perfil del villano."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Literal

ActionType = Literal["fold", "call", "raise"]
VillainStreetAction = Literal["bet", "check", "call", "raise"]
InitiativeHolder = Literal["hero", "villain", "none"]
Position6Max = Literal["SB", "BB", "UTG", "MP", "CO", "BTN"]

POSTFLOP_POSITION_ORDER: dict[str, int] = {
    "SB": 0,
    "BB": 1,
    "UTG": 2,
    "MP": 3,
    "CO": 4,
    "BTN": 5,
}


@dataclass
class StreetHistory:
    """Registro de una calle previa para filtrar progresivamente el rango del villano."""
    street: Literal["flop", "turn"]
    board_cards: list[str]                  # 3 cartas en flop, 4 cartas en turn
    villain_action: VillainStreetAction     # Acción que realizó el villano en esa calle
    initiative: InitiativeHolder            # Quién tenía la iniciativa al iniciar esa calle


@dataclass
class EvaluationContext:
    """Datos completos del escenario necesarios para evaluar una decisión postflop (estándar 100 BB)."""
    hero_cards: list[str]
    board: list[str]                        # Cartas comunitarias actuales (3, 4 o 5 cartas)
    street: Literal["flop", "turn", "river"]
    hero_position: Position6Max
    villain_position: Position6Max
    initiative: InitiativeHolder            # Iniciativa en la calle actual
    pot_size: float
    to_call: float
    pot_odds: float
    facing_raise: bool = False
    villain_preflop_range: list[list[str]]
    previous_streets: list[StreetHistory] = field(default_factory=list)
    hand_analysis: dict[str, Any] = field(default_factory=dict)

    @property
    def hero_in_position(self) -> bool:
        """Determina si Hero actúa después del villano en postflop (mesa 6-max)."""
        hero_order = POSTFLOP_POSITION_ORDER.get(self.hero_position.upper(), 0)
        villain_order = POSTFLOP_POSITION_ORDER.get(self.villain_position.upper(), 0)
        return hero_order > villain_order


@dataclass
class StrategyEvaluationResult:
    """Resultado estructurado de la evaluación para el orquestador y el módulo de feedback."""
    recommended_action: ActionType
    acceptable_actions: list[ActionType]
    action_evs: dict[ActionType, float]
    equity: float
    fold_equity: float
    filtered_range_count: int
    strategy_name: str


class BaseStrategy(ABC):
    """Clase base abstracta para las estrategias de modelado de villanos (Patrón Strategy)."""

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
        """Filtra progresivamente el rango del villano desde el flop hasta la calle actual."""
        pass

    @abstractmethod
    def estimate_fold_equity(
        self,
        context: EvaluationContext,
        villain_call_cost: float,
    ) -> float:
        """Estima la probabilidad de fold del villano ante un Raise/Bet de Hero."""
        pass

    @abstractmethod
    def evaluate(self, context: EvaluationContext) -> StrategyEvaluationResult:
        """Ejecuta la evaluación completa y retorna los EVs y la acción recomendada."""
        pass