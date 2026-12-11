"""Implementación de la estrategia base estándar integrada con HandEvaluator, multi-calle y MDF."""

from treys import Card
from app.domain.strategies.base_strategy import (
    ActionType,
    BaseStrategy,
    EvaluationContext,
    StrategyEvaluationResult,
    VillainStreetAction,
)


class StandardStrategy(BaseStrategy):
    """
    Estrategia de evaluación estándar.
    - Filtra progresivamente el rango del villano calle por calle (Flop -> Turn -> River).
    - Clasifica la fuerza relativa de cada mano y proyecto usando HandEvaluator y board_texture.
    - Acota el árbol ante subidas del villano (solo Fold o Call).
    - Calcula Fold Equity teórico mediante MDF y evalúa EV de las acciones disponibles.
    """

    RAISE_MULTIPLIER: float = 3.0
    BET_POT_FRACTION: float = 0.50
    SIMULATION_ITERATIONS: int = 10000

    STRONG_DRAWS_KEYWORDS = (
        "Combo Draw",
        "Royal Flush Draw",
        "Straight Flush Draw",
        "Nut Flush Draw",
        "Mejor Flush Draw",
        "Flush Draw Alto",
        "Flush Draw",
        "Open-Ended Straight Draw",
        "Double Gutshot",
    )

    def filter_villain_range(self, context: EvaluationContext) -> list[list[str]]:
        dead_cards = set(context.hero_cards + context.board)
        current_range = [
            combo for combo in context.villain_preflop_range
            if combo[0] not in dead_cards and combo[1] not in dead_cards
        ]

        if not current_range:
            return []

        # 1. Filtrado progresivo en calles anteriores (Flop -> Turn -> River)
        for past in context.previous_streets:
            current_range = self._filter_single_street(
                combos=current_range,
                board=past.board_cards,
                street=past.street,
                villain_action=past.villain_action,
                initiative=past.initiative,
                hero_in_position=context.hero_in_position,
            )

        # 2. Filtrado en la calle actual
        if context.to_call > 0:
            current_action: VillainStreetAction = "raise" if context.facing_raise else "bet"
        else:
            current_action = "check"

        final_range = self._filter_single_street(
            combos=current_range,
            board=context.board,
            street=context.street,
            villain_action=current_action,
            initiative=context.initiative,
            hero_in_position=context.hero_in_position,
        )

        return final_range if final_range else current_range

    def _filter_single_street(
        self,
        combos: list[list[str]],
        board: list[str],
        street: str,
        villain_action: VillainStreetAction,
        initiative: str,
        hero_in_position: bool,
    ) -> list[list[str]]:
        """Evalúa, ordena por prioridad relativa al board y filtra según acción exacta del villano."""
        board_treys = [Card.new(c) for c in board]

        evaluated_combos: list[tuple[int, list[str]]] = []
        for combo in combos:
            combo_treys = [Card.new(combo[0]), Card.new(combo[1])]
            eval_info = self.hand_evaluator.evaluate_hand(combo_treys, board_treys)
            priority = self._compute_strategic_priority(eval_info, street)
            evaluated_combos.append((priority, combo))

        evaluated_combos.sort(key=lambda item: item[0])

        # A. El villano hizo Raise / Check-Raise ("raise"): rango fuerte/polarizado (Niveles 1 y 2)
        if villain_action == "raise":
            raised_range = [combo for priority, combo in evaluated_combos if priority <= 2]
            return raised_range if raised_range else [combo for _, combo in evaluated_combos]

        # B. El villano realizó una apuesta directa ("bet")
        if villain_action == "bet":
            if initiative == "villain" and street == "flop":
                return [combo for _, combo in evaluated_combos]

            filtered = [combo for priority, combo in evaluated_combos if priority <= 4]
            return filtered if filtered else [combo for _, combo in evaluated_combos]

        # C. El villano hizo check y luego pagó una apuesta de Hero ("call": check-call / probe-call)
        if villain_action == "call":
            called_range = [combo for priority, combo in evaluated_combos if priority <= 5]
            return called_range if called_range else [combo for _, combo in evaluated_combos]

        # D. El villano solo hizo "check"
        if hero_in_position and initiative == "villain" and street == "flop":
            weak_check = [combo for priority, combo in evaluated_combos if priority >= 4]
            return weak_check if weak_check else [combo for _, combo in evaluated_combos]

        # Si chequea sin iniciativa (ej. BB checkea al agresor):
        # mantiene el 100% de su rango válido (incluyendo monstruos para check-call / check-raise).
        return [combo for _, combo in evaluated_combos]

    def estimate_fold_equity(
        self,
        context: EvaluationContext,
        villain_call_cost: float,
    ) -> float:
        """Calcula el Fold Equity teórico frente a un Raise/Bet usando MDF."""
        if villain_call_cost <= 0:
            return 0.0

        pot_offered_to_villain = context.pot_size + villain_call_cost
        villain_mdf = pot_offered_to_villain / (pot_offered_to_villain + villain_call_cost)
        villain_mdf = max(0.10, min(0.95, villain_mdf))

        return round(1.0 - villain_mdf, 4)

    def evaluate(self, context: EvaluationContext) -> StrategyEvaluationResult:
        """Ejecuta el filtrado multi-calle, la simulación Monte Carlo y el cálculo de EVs."""
        filtered_range = self.filter_villain_range(context)

        hero_treys = [Card.new(c) for c in context.hero_cards]
        board_treys = [Card.new(c) for c in context.board]
        range_treys = [[Card.new(c[0]), Card.new(c[1])] for c in filtered_range]

        equity = self.monte_carlo.calculate_equity(
            hero_cards=hero_treys,
            villain_range=range_treys,
            board=board_treys,
            iterations=self.SIMULATION_ITERATIONS,
        )

        ev_fold = self.ev_calculator.calculate_fold_ev()
        ev_call = self.ev_calculator.calculate_call_ev(
            equity=equity,
            pot_size=context.pot_size,
            call_amount=context.to_call,
        )

        action_evs: dict[ActionType, float] = {
            "fold": ev_fold,
            "call": ev_call,
        }

        # Si Hero enfrenta una subida del villano (check-raise o raise en posición),
        # el árbol se acota únicamente a Fold o Call (no se evalúa re-raise).
        if context.facing_raise:
            fold_equity = 0.0
        else:
            hero_raise_cost, villain_call_cost = self._calculate_raise_sizing(context)
            fold_equity = self.estimate_fold_equity(context, villain_call_cost)

            continue_ratio = max(0.15, 1.0 - fold_equity)
            narrowed_cutoff = max(1, int(len(range_treys) * continue_ratio))
            continue_range_treys = range_treys[:narrowed_cutoff]

            equity_when_called = self.monte_carlo.calculate_equity(
                hero_cards=hero_treys,
                villain_range=continue_range_treys,
                board=board_treys,
                iterations=self.SIMULATION_ITERATIONS,
            )

            ev_raise = self.ev_calculator.calculate_raise_ev(
                fold_equity=fold_equity,
                equity_when_called=equity_when_called,
                current_pot=context.pot_size,
                hero_raise_cost=hero_raise_cost,
                villain_call_cost=villain_call_cost,
            )
            action_evs["raise"] = ev_raise

        recommended_action: ActionType = max(action_evs, key=action_evs.get)
        best_ev = action_evs[recommended_action]

        acceptable_actions: list[ActionType] = [
            action for action, ev in action_evs.items()
            if (best_ev - ev) <= self.ACCEPTABLE_EV_MARGIN and (ev > 0 or action == "fold")
        ]

        return StrategyEvaluationResult(
            recommended_action=recommended_action,
            acceptable_actions=acceptable_actions,
            action_evs=action_evs,
            equity=equity,
            fold_equity=fold_equity,
            filtered_range_count=len(filtered_range),
            strategy_name=self.__class__.__name__,
        )

    def _compute_strategic_priority(self, eval_info: dict, street: str) -> int:
        """
        Jerarquiza cada combinación en 6 niveles (1 = máxima fuerza relativa al board, 6 = aire)
        ponderando tanto la mano hecha/proyectos como la textura del board (board_texture).
        """
        base_hand = eval_info["base_hand"]
        rel_strength = eval_info["relative_strength"]
        draws = eval_info["draws"]
        texture = eval_info.get("board_texture", {})

        flush_possible = texture.get("flush_possible", False)
        straight_possible = texture.get("straight_possible", False)
        is_paired = texture.get("is_paired", False)

        # Nivel 1: Monstruos absolutos (Full+, o Color/Escalera en board sin doblar, o Sets/Dobles en boards sin color/escalera)
        if base_hand in ("Straight Flush", "Four of a Kind", "Full House"):
            return 1

        if base_hand in ("Flush", "Straight"):
            return 2 if is_paired else 1

        if base_hand in ("Three of a Kind", "Two Pair"):
            if flush_possible or straight_possible:
                return 2
            return 1

        # Nivel 2: Overpair, Top Pair fuerte, Combo Draw, Nut Flush Draw, o Dobles/Trío en boards coordinados
        has_strong_draw = street != "river" and any(
            any(k in d for k in self.STRONG_DRAWS_KEYWORDS) for d in draws
        )
        is_strong_top_pair = any(k in rel_strength for k in ("Overpair", "Top Pair Top Kicker", "Top Pair Kicker Alto"))

        if is_strong_top_pair or (street != "river" and any("Combo Draw" in d or "Nut Flush Draw" in d for d in draws)):
            return 2

        # Nivel 3: Resto de Top Pairs o proyectos de color / escalera abierta (OESD)
        if "Top Pair" in rel_strength or has_strong_draw:
            return 3

        # Nivel 4: Parejas medias/bajas o Gutshot
        if base_hand == "Pair" or (street != "river" and len(draws) > 0):
            return 4

        # Nivel 5: Overcards sin pareja ni proyecto
        if "Overcard" in rel_strength:
            return 5

        # Nivel 6: Carta alta débil / aire
        return 6

    def _calculate_raise_sizing(self, context: EvaluationContext) -> tuple[float, float]:
        """Sizing fijo simplificado: 3x ante apuesta enfrentada o 50% del bote si to_call == 0."""
        if context.to_call > 0:
            raise_total = round(context.to_call * self.RAISE_MULTIPLIER, 2)
            villain_call_cost = round(max(0.0, raise_total - context.to_call), 2)
            return raise_total, villain_call_cost

        bet_size = round(context.pot_size * self.BET_POT_FRACTION, 2)
        return bet_size, bet_size