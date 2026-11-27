from collections import Counter

from treys import Evaluator, Card

class HandEvaluator:
    NOMBRES_PLURAL = {12: 'Ases', 11: 'Reyes', 10: 'Damas', 9: 'Jotas', 8: 'Dieces', 7: 'Nueves', 6: 'Ochos', 5: 'Sietes', 4: 'Seises', 3: 'Cincos', 2: 'Cuatros', 1: 'Treses', 0: 'Doses'}
    NOMBRES_SINGULAR = {12: 'As', 11: 'Rey', 10: 'Dama', 9: 'Jota', 8: 'Diez', 7: 'Nueve', 6: 'Ocho', 5: 'Siete', 4: 'Seis', 3: 'Cinco', 2: 'Cuatro', 1: 'Tres', 0: 'Dos', -1: 'As'}
    broadways = {12, 11, 10, 9, 8}  # As, K, Q, J, T

    def __init__(self):
        self.evaluator = Evaluator()

    def evaluate_hand(self, hero_cards: list[int], board: list[int]) -> dict:
        hero_ranks = sorted([Card.get_rank_int(c) for c in hero_cards], reverse=True)
        board_ranks = sorted([Card.get_rank_int(c) for c in board], reverse=True)
        all_ranks = hero_ranks + board_ranks
        
        score = self.evaluator.evaluate(board, hero_cards)
        rank_class = self.evaluator.get_rank_class(score)
        board_texture = self.get_board_texture(board)
        base_made_hand = self.evaluator.class_to_string(rank_class)

        specific_hand, relative_strength = self._get_specific_strength(base_made_hand, hero_ranks, board_ranks, all_ranks, hero_cards, board)

        draws = self._get_draws(hero_cards, board, all_ranks, base_made_hand, board_texture)

        return {
            "treys_score": score,
            "base_hand": base_made_hand,
            "specific_hand": specific_hand,
            "relative_strength": relative_strength,
            "board_texture": board_texture,
            "draws": draws
        }

    def _has_pocket_pair(self, hero_ranks: list[int]) -> bool:
        return hero_ranks[0] == hero_ranks[1]

    def _get_specific_strength(self, base_hand: str, hero_ranks: list[int], board_ranks: list[int], all_ranks: list[int], hero_cards: list[int], board: list[int]) -> tuple[str, str]:
        rank_counts = {r: all_ranks.count(r) for r in set(all_ranks)}
        specific_hand = base_hand
        relative_strength = ""

        if not board_ranks:
            return specific_hand, relative_strength

        highest_board_card = max(board_ranks)
        lowest_board_card = min(board_ranks)

        if base_hand == "High Card":
            max_hero = max(hero_ranks)
            min_hero = min(hero_ranks)
            if max_hero in (10, 9):
                specific_hand = f"{self.NOMBRES_SINGULAR[max_hero]} Alta"
            else:
                specific_hand = f"{self.NOMBRES_SINGULAR[max_hero]} Alto"

            both_broadways = all(r in self.broadways for r in hero_ranks)
            top_broadway = max_hero in self.broadways

            if min_hero > highest_board_card:
                if max_hero == 12 and both_broadways:
                    relative_strength = "As Alto con Overcard Broadway"
                elif both_broadways:
                    relative_strength = "Dos Overcards Broadway"
                else:
                    relative_strength = "Dos Overcards Medias"
            elif max_hero > highest_board_card:
                if max_hero == 12:
                    relative_strength = "Overcard As"
                elif top_broadway:
                    relative_strength = "Una Overcard Broadway"
                else:
                    relative_strength = "Una Overcard Media"
            else:
                relative_strength = "Carta Alta Débil"
            
        elif base_hand == "Pair":
            pair_rank = [r for r, count in rank_counts.items() if count == 2][0]
            specific_hand = f"Par de {self.NOMBRES_PLURAL[pair_rank]}"
            
            # 1. POCKET PAIR: Pareja en la mano de Hero
            if pair_rank in hero_ranks and self._has_pocket_pair(hero_ranks):
                if pair_rank > highest_board_card:
                    relative_strength = "Overpair"
                elif pair_rank < lowest_board_card:
                    relative_strength = "Underpair"
                else:
                    cards_above = [r for r in set(board_ranks) if r > pair_rank]
                    if len(cards_above) == 1:
                        relative_strength = "Pocket Pair alta (2da pareja)"
                    else:
                        relative_strength = "Pocket Pair media"

            # Hero empareja una carta del board
            elif pair_rank in hero_ranks:
                kicker = [r for r in hero_ranks if r != pair_rank][0]
                # Mejor kicker disponible que no sea el par ni esté en el board
                available_kickers = [r for r in range(12, -1, -1) if r != pair_rank and r not in board_ranks]
                has_top_kicker = bool(available_kickers) and kicker == available_kickers[0]
                
                if pair_rank == highest_board_card:
                    if has_top_kicker:
                        relative_strength = "Top Pair Top Kicker"
                    elif kicker in self.broadways:
                        relative_strength = "Top Pair Kicker Alto"
                    else:
                        relative_strength = "Top Pair Kicker Débil"
                        
                elif pair_rank == lowest_board_card:
                    relative_strength = "Bottom Pair"
                else:
                    if has_top_kicker or kicker in self.broadways:
                        relative_strength = "Middle Pair Kicker Alto"
                    else:
                        relative_strength = "Middle Pair Kicker Débil"

            # Hero no conectó, juega sus dos cartas como kickers
            else:
                remaining_board = sorted([r for r in board_ranks if r != pair_rank], reverse=True)
                max_board_kicker = remaining_board[0] if remaining_board else -1
                best_hero_kicker = max(hero_ranks)
                
                # Cartas disponibles que superan el par y la carta más alta (no par) del board
                available_overcards = [r for r in range(12, -1, -1) if r != pair_rank and r > max_board_kicker]
                
                if best_hero_kicker <= max_board_kicker:
                    relative_strength = "Par en mesa (kickers dominados)"
                elif available_overcards and best_hero_kicker == available_overcards[0]:
                    relative_strength = "Par en mesa con Top Kicker"
                elif best_hero_kicker in self.broadways:
                    relative_strength = "Par en mesa con kicker Broadway"
                else:
                    relative_strength = "Par en mesa con kicker medio"

        elif base_hand == "Two Pair":
            pairs = sorted([r for r, count in rank_counts.items() if count >= 2], reverse=True)[:2]
            specific_hand = f"Doble Par de {self.NOMBRES_PLURAL[pairs[0]]} y {self.NOMBRES_PLURAL[pairs[1]]}"
            
            used_hero_cards = sum(1 for carta in hero_ranks if carta in pairs)
            
            # Hero usa sus 2 cartas para formar el doble par
            if used_hero_cards == 2:
                # Hero tiene pareja de mano (Pocket Pair) + un par en el board
                if self._has_pocket_pair(hero_ranks):
                    pocket_rank = hero_ranks[0]
                    board_pair_rank = [p for p in pairs if p != pocket_rank][0]
                    unpaired_board = [r for r in board_ranks if r != board_pair_rank]
                    
                    if not unpaired_board or pocket_rank > max(unpaired_board):
                        relative_strength = "Doble par, Overpair con par en mesa"
                    elif pocket_rank > board_pair_rank:
                        relative_strength = "Doble par, Pocket Pair alta con par en mesa"
                    else:
                        relative_strength = "Doble par, Pocket Pair baja con par en mesa"
                        
                # Hero conecta sus 2 cartas distintas con 2 cartas del board
                else:
                    unique_board_ranks = sorted(set(board_ranks), reverse=True)
                    if pairs == unique_board_ranks[:2]:
                        relative_strength = "Top Doble Par"
                    elif len(unique_board_ranks) >= 3 and pairs == unique_board_ranks[-2:]:
                        relative_strength = "Bottom Doble Par"
                    else:
                        relative_strength = "Doble par medio"
                        
            # Hay un par en la mesa y Hero conecta el otro par con 1 carta
            elif used_hero_cards == 1:
                hero_pair = [r for r in hero_ranks if r in pairs][0]
                board_pair = [p for p in pairs if p != hero_pair][0]
                unpaired_board = [r for r in board_ranks if r != board_pair]
                
                if unpaired_board and hero_pair == max(unpaired_board):
                    relative_strength = "Top Pair + Par en mesa"
                elif hero_pair > board_pair:
                    relative_strength = "Par medio superior + Par en mesa"
                else:
                    relative_strength = "Par bajo + Par en mesa"
                    
            # Los dos pares ya están en el board (Hero juega el kicker)
            else:
                fifth_board_card = [r for r in board_ranks if r not in pairs]
                max_board_kicker = fifth_board_card[0] if fifth_board_card else -1
                best_hero_kicker = max(hero_ranks)
                
                # Cartas disponibles que no forman parte de los dos pares
                available_kickers = [r for r in range(12, -1, -1) if r not in pairs]
                
                if best_hero_kicker <= max_board_kicker:
                    relative_strength = "Dos pares en mesa (jugando el board)"
                elif available_kickers and best_hero_kicker == available_kickers[0]:
                    relative_strength = "Dos pares en mesa con Top Kicker"
                elif best_hero_kicker in self.broadways:
                    relative_strength = "Dos pares en mesa con Kicker Alto"
                else:
                    relative_strength = "Dos pares en mesa con Kicker Débil"

        elif base_hand == "Three of a Kind":
            three_rank = [r for r, count in rank_counts.items() if count == 3][0]
            specific_hand = f"Trío de {self.NOMBRES_PLURAL[three_rank]}"
            
            # SET: Hero tiene pareja de mano y conecta 1 en el board
            if three_rank in hero_ranks and self._has_pocket_pair(hero_ranks):
                if three_rank == max(board_ranks):
                    relative_strength = "Top Set"
                elif three_rank == min(board_ranks):
                    relative_strength = "Bottom Set"
                else:
                    relative_strength = "Middle Set"
                    
            # TRIPS: Hay pareja en el board y Hero tiene la tercera carta
            elif three_rank in hero_ranks:
                kicker = [r for r in hero_ranks if r != three_rank][0]
                available_kickers = [r for r in range(12, -1, -1) if r != three_rank and r not in board_ranks]
                
                if available_kickers and kicker == available_kickers[0]:
                    relative_strength = "Trips con Top Kicker"
                elif kicker in self.broadways:
                    relative_strength = "Trips con Kicker Alto"
                else:
                    relative_strength = "Trips con Kicker Bajo"
                    
            else: # Trío en mesa
                remaining_board = [r for r in board_ranks if r != three_rank]
                max_board_kicker = max(remaining_board) if remaining_board else -1
                best_hero_kicker = max(hero_ranks)
                
                # Cartas disponibles que superan tanto al board como al trío (para saber si tenemos el mejor kicker posible)
                available_overcards = [r for r in range(12, -1, -1) if r != three_rank and r > max_board_kicker]
                
                if best_hero_kicker < max_board_kicker:
                    relative_strength = "Trío en mesa (jugando el board)"
                elif available_overcards and best_hero_kicker == available_overcards[0]:
                    relative_strength = "Trío en mesa con Top Kicker"
                elif best_hero_kicker in self.broadways:
                    relative_strength = "Trío en mesa con Kicker Alto"
                else:
                    relative_strength = "Trío en mesa con Kicker Débil"

        elif base_hand == "Straight":
            ranks_set = set(all_ranks)
            if 12 in ranks_set:
                ranks_set.add(-1)
                
            straight_window = []
            for top in range(12, 2, -1):
                window = {top, top - 1, top - 2, top - 3, top - 4}
                if window.issubset(ranks_set):
                    straight_window = list(window)
                    break
                    
            top_straight_rank = max(straight_window)
            min_straight_rank = min(straight_window)
            specific_hand = f"Escalera desde {self.NOMBRES_SINGULAR[min_straight_rank]} a {self.NOMBRES_SINGULAR[top_straight_rank]}"
            
            board_set = set(board_ranks)
            if 12 in board_set:
                board_set.add(-1)
                
            hero_straight_cards = [
                r for r in hero_ranks 
                if (r in straight_window and r not in board_set) or (r == 12 and -1 in straight_window and -1 not in board_set)
            ]
             
            possible_straight_tops = []
            for top in range(12, 2, -1):
                window = {top, top - 1, top - 2, top - 3, top - 4}    
                if len(window.intersection(board_set)) >= 3:
                    possible_straight_tops.append(top)

            nuts_top = possible_straight_tops[0]
            lowest_top = possible_straight_tops[-1]

            if not hero_straight_cards:
                if top_straight_rank == nuts_top:
                    relative_strength = "Escalera en mesa (Nuts)"
                else:
                    relative_strength = "Escalera en mesa"
            else:
                if len(possible_straight_tops) == 1 or top_straight_rank == nuts_top:
                    relative_strength = "La mejor escalera"
                elif top_straight_rank == lowest_top:
                    relative_strength = "Escalera Baja"
                else:
                    relative_strength = "Escalera Media"

        elif base_hand == "Flush":
            all_cards = hero_cards + board
            suits = [Card.get_suit_int(c) for c in all_cards]
            flush_suit = [s for s in set(suits) if suits.count(s) >= 5][0]
            
            all_flush_ranks = sorted([Card.get_rank_int(c) for c in all_cards if Card.get_suit_int(c) == flush_suit], reverse=True)
            hero_flush_ranks = sorted([Card.get_rank_int(c) for c in hero_cards if Card.get_suit_int(c) == flush_suit], reverse=True)
            board_flush_ranks = sorted([Card.get_rank_int(c) for c in board if Card.get_suit_int(c) == flush_suit], reverse=True)

            top_5_flush = all_flush_ranks[:5]
            top_flush_card = top_5_flush[0]
            if top_flush_card in (10, 9):  # Q o J
                specific_hand = f"Color a la {self.NOMBRES_SINGULAR[top_flush_card]}"
            else:
                specific_hand = f"Color al {self.NOMBRES_SINGULAR[top_flush_card]}"
            
            hero_plays_flush = bool(hero_flush_ranks) and (
                len(board_flush_ranks) < 5 or hero_flush_ranks[0] > board_flush_ranks[4]
            )
            
            if not hero_plays_flush:
                relative_strength = "Color en mesa"
            else:
                available_flush_ranks = [r for r in range(12, -1, -1) if r not in board_flush_ranks]
                
                max_hero_flush = hero_flush_ranks[0]
                effective_rank_pos = available_flush_ranks.index(max_hero_flush)
                
                if effective_rank_pos == 0:
                        relative_strength = "Color a las Nuts"
                        
                elif effective_rank_pos == 1:
                    relative_strength = "Second Nuts (2do mejor color)"
                    
                elif max_hero_flush in self.broadways or effective_rank_pos <= 3:
                    relative_strength = "Color Alto"
                    
                elif max_hero_flush >= 6:
                    relative_strength = "Color Medio"
                    
                else:
                    relative_strength = "Color Bajo"

        elif base_hand == "Full House":
            trios = sorted([r for r, count in rank_counts.items() if count >= 3], reverse=True)
            trio_rank = trios[0]
            
            available_pairs = sorted([r for r, count in rank_counts.items() if count >= 2 and r != trio_rank], reverse=True)
            pair_rank = available_pairs[0]
            
            specific_hand = f"Full House de {self.NOMBRES_PLURAL[trio_rank]} y {self.NOMBRES_PLURAL[pair_rank]}"
            
            board_counts = Counter(board_ranks)
            board_trio = [r for r, c in board_counts.items() if c >= 3]
            board_pairs = sorted([r for r, c in board_counts.items() if c == 2], reverse=True)
            
            # 1. El trío ya está en la mesa (ej. Board 8-8-8-K-2) -> Todo depende del par
            if board_trio and board_trio[0] == trio_rank:
              if pair_rank not in hero_ranks:
                if trio_rank == 12 and pair_rank == 11:  # Board A-A-A-K-K
                  relative_strength = "Full House en mesa (Nuts)"
                else:
                  relative_strength = "Full House en mesa"
              else:
                unpaired_board = [r for r in board_ranks if r != trio_rank]
                max_unpaired_board = max(unpaired_board, default=-1)
                best_possible_pair = max(
                    [r for r in range(12, -1, -1) if r != trio_rank]
                )

                if pair_rank == best_possible_pair:
                  relative_strength = "Full House con trío en mesa (Top Pair)" # muy fuerte, pero no son las nuts necesariamente
                elif pair_rank >= max_unpaired_board and pair_rank in self.broadways:
                  relative_strength = (
                      "Full House con trío en mesa (Par Superior)"
                  )
                else:
                  relative_strength = (
                      "Full House con trío en mesa (Par Débil)"
                  )
                        
            # 2. Hero forma el trío con su mano (Set o Trips convertidos)
            else:
                # Es Under Full si existe una pareja en el board mayor que nuestro trío
                if board_pairs and board_pairs[0] > trio_rank:
                    relative_strength = "Under Full House"
                else:
                    relative_strength = "Full House Fuerte"

        elif base_hand == "Four of a Kind":
            poker_rank = [r for r, count in rank_counts.items() if count == 4][0]
            specific_hand = f"Póker de {self.NOMBRES_PLURAL[poker_rank]}"
            
            # 1. Hero tiene al menos 1 carta del póker
            if poker_rank in hero_ranks:
                relative_strength = "Póker conectado" # no las nuts absolutas necesariamente, pero no se va a foldear
                
            # 2. Las 4 cartas del póker están en la mesa -> Todo se decide por el kicker (5ª carta)
            else:
                remaining_board = [r for r in board_ranks if r != poker_rank]
                max_board_kicker = remaining_board[0] if remaining_board else -1
                best_hero_kicker = max(hero_ranks)
                
                # Mejor kicker posible disponible que no sea la carta del póker
                best_possible_kicker = max([r for r in range(12, -1, -1) if r != poker_rank])
                
                if best_hero_kicker <= max_board_kicker:
                    if max_board_kicker == best_possible_kicker:
                        relative_strength = "Póker y Top kicker en mesa (Nuts en mesa)"
                    elif max_board_kicker in self.broadways:
                        relative_strength = "Póker en mesa con broadway (jugando el board)"
                    else:
                        relative_strength = "Póker en mesa (jugando el board)"
                elif best_hero_kicker == best_possible_kicker:
                    relative_strength = "Póker en mesa con Top Kicker (Nuts)"
                elif best_hero_kicker in self.broadways:
                    relative_strength = "Póker en mesa con Kicker Alto"
                else:
                    relative_strength = "Póker en mesa con Kicker Débil"

        elif base_hand == "Straight Flush":
            all_cards = hero_cards + board
            suits = [Card.get_suit_int(c) for c in all_cards]
            flush_suit = [s for s in set(suits) if suits.count(s) >= 5][0]
            
            sf_ranks = {Card.get_rank_int(c) for c in all_cards if Card.get_suit_int(c) == flush_suit}
            if 12 in sf_ranks:
                sf_ranks.add(-1)
                
            top_sf_rank = 12
            sf_window = set()
            for top in range(12, 2, -1):
                window = {top, top - 1, top - 2, top - 3, top - 4}
                if window.issubset(sf_ranks):
                    top_sf_rank = top
                    sf_window = window
                    break

            min_sf_rank = min(sf_window)
            if top_sf_rank == 12:
                specific_hand = "Escalera Real (Nuts Absolutas)"
            else:
                specific_hand = f"Escalera de Color desde {self.NOMBRES_SINGULAR[min_sf_rank]} a {self.NOMBRES_SINGULAR[top_sf_rank]}"

            board_sf_ranks = {Card.get_rank_int(c) for c in board if Card.get_suit_int(c) == flush_suit}
            if 12 in board_sf_ranks:
                board_sf_ranks.add(-1)
            
            # La escalera de color ya está en la mesa
            if sf_window.issubset(board_sf_ranks):
                if top_sf_rank == 12:
                    relative_strength = "Escalera Real en mesa (Nuts)"
                else:
                    relative_strength = "Escalera de Color en mesa"
                    
            # Hero aporta al menos 1 carta a la escalera de color
            else:
                # Verificar si es la escalera de color más alta posible en ese board
                possible_sf_tops = [
                    top for top in range(12, 2, -1)
                    if len({top, top - 1, top - 2, top - 3, top - 4}.intersection(board_sf_ranks)) >= 3
                ]
                
                if (possible_sf_tops and top_sf_rank == possible_sf_tops[0]):
                    relative_strength = "Escalera de Color (Nuts)"
                else:
                    relative_strength = "Escalera de Color Conectada"
                    
        return specific_hand, relative_strength

    def get_board_texture(self, board: list[int]) -> dict:
        if not board:
            return {}

        ranks = sorted([Card.get_rank_int(c) for c in board], reverse=True)
        suits = [Card.get_suit_int(c) for c in board]

        rank_counts = Counter(ranks)
        suit_counts = Counter(suits)

        # 1. PALOS (Color)
        max_suit = max(suit_counts.values())
        if max_suit == 1:
            suit_texture = "Rainbow"
        elif max_suit == 2:
            suit_texture = "Two-tone"
        elif max_suit == 3:
            suit_texture = "Monotone"
        elif max_suit == 4:
            suit_texture = "4-Flush"
        else:
            suit_texture = "5-Flush"

        # 2. EMPAREJAMIENTO
        counts_values = sorted(rank_counts.values(), reverse=True)
        if counts_values[0] >= 4:
            pair_texture = "Quads en mesa"
        elif (
            counts_values[0] == 3
            and len(counts_values) > 1
            and counts_values[1] == 2
        ):
            pair_texture = "Full House en mesa"
        elif counts_values[0] == 3:
            pair_texture = "Trips en mesa"
        elif (
            counts_values[0] == 2
            and len(counts_values) > 1
            and counts_values[1] == 2
        ):
            pair_texture = "Two Pair en mesa"
        elif counts_values[0] == 2:
            pair_texture = "Paired"
        else:
            pair_texture = "Unpaired"

        # 3. CONECTIVIDAD
        board_set = set(ranks)
        if 12 in board_set:
            board_set.add(-1)

        max_window_hits = max(
            len({top, top - 1, top - 2, top - 3, top - 4}.intersection(board_set))
            for top in range(12, 2, -1)
        )

        if max_window_hits == 5:
            straight_texture = "Escalera en mesa"
        elif max_window_hits == 4:
            straight_texture = "Escalera a 1 carta"
        elif max_window_hits == 3:
            straight_texture = "Escalera posible"
        elif max_window_hits == 2:
            straight_texture = "Semi-conectado"
        else:
            straight_texture = "Desconectado"

        # 4. ALTURA DEL BOARD
        broadway_count = sum(1 for r in ranks if r in self.broadways)
        if broadway_count >= 2 or ranks[0] >= 11:
            height_texture = "Alto"
        elif ranks[0] <= 6:
            height_texture = "Bajo"
        else:
            height_texture = "Medio"

        # 5. Coordinado (escaleras y/o colores hechos) / Conectado (proyectos) / Seco (sin proyectos)
        is_paired = counts_values[0] >= 2
        flush_possible = max_suit >= 3
        straight_possible = max_window_hits >= 3

        has_flush_draw_texture = max_suit == 2
        has_straight_draw_texture = max_window_hits == 2

        if flush_possible or straight_possible:
            overall = "Coordinado"
        elif has_flush_draw_texture or has_straight_draw_texture:
            overall = "Conectado"
        else:
            overall = "Seco"

        return {
            "overall": overall,
            "suits": suit_texture,
            "pairing": pair_texture,
            "connectivity": straight_texture,
            "height": height_texture,
            "is_paired": is_paired,
            "flush_possible": flush_possible,
            "four_flush": max_suit >= 4,
            "straight_possible": straight_possible,
            "four_straight": max_window_hits >= 4,
        }

    def _get_draws(
        self,
        hero_cards: list[int],
        board: list[int],
        all_ranks: list[int],
        base_hand: str,
        board_texture: dict,
    ) -> list[str]:

        if len(board) >= 5 or base_hand in (
            "Straight Flush",
            "Four of a Kind",
            "Full House",
        ):
            return []

        draws = []
        all_cards = hero_cards + board
        is_paired = board_texture["is_paired"]

        all_suits = [Card.get_suit_int(c) for c in all_cards]

        hero_flush_draw = None
        board_flush_draw = None

        # Proyectos de color y escalera de color
        for suit in set(all_suits):
            suit_count = all_suits.count(suit)
            if suit_count >= 4:
                sf_ranks = {
                    Card.get_rank_int(c)
                    for c in all_cards
                    if Card.get_suit_int(c) == suit
                }
                board_sf_ranks = {
                    Card.get_rank_int(c)
                    for c in board
                    if Card.get_suit_int(c) == suit
                }
                if 12 in sf_ranks:
                    sf_ranks.add(-1)
                if 12 in board_sf_ranks:
                    board_sf_ranks.add(-1)

                hero_royal, hero_sf = False, False
                board_royal, board_sf = False, False

                for top in range(12, 2, -1):
                    window = {top, top - 1, top - 2, top - 3, top - 4}
                    if len(window - sf_ranks) == 1:
                        is_board_only = len(window.intersection(board_sf_ranks)) == 4
                        if top == 12:
                            if is_board_only:
                                board_royal = True
                            else:
                                hero_royal = True
                        else:
                            if is_board_only:
                                board_sf = True
                            else:
                                hero_sf = True

                if hero_royal:
                    hero_flush_draw = "Royal Flush Draw"
                elif hero_sf:
                    hero_flush_draw = "Straight Flush Draw"
                elif board_royal:
                    board_flush_draw = "Royal Flush Draw en mesa"
                elif board_sf:
                    board_flush_draw = "Straight Flush Draw en mesa"
                elif suit_count == 4 and base_hand != "Flush":
                    if board_texture["four_flush"]:
                        board_flush_draw = "Flush Draw en mesa"
                    else:
                        hero_suit_ranks = [
                            Card.get_rank_int(c)
                            for c in hero_cards
                            if Card.get_suit_int(c) == suit
                        ]
                        board_suit_ranks = [
                            Card.get_rank_int(c)
                            for c in board
                            if Card.get_suit_int(c) == suit
                        ]
                        best_available = max(
                            [r for r in range(12, -1, -1) if r not in board_suit_ranks]
                        )

                        if max(hero_suit_ranks) == best_available:
                            if not is_paired:
                                hero_flush_draw = "Nut Flush Draw"
                            else:
                                hero_flush_draw = "Mejor Flush Draw"
                        else:
                            if max(hero_suit_ranks) in self.broadways:
                                hero_flush_draw = "Flush Draw Alto"
                            else:
                                hero_flush_draw = "Flush Draw"
                break

        hero_straight_draw = None
        board_straight_draw = None
        # Proyectos de escalera
        if base_hand not in ("Straight", "Flush"):
            ranks_set = set(all_ranks)
            board_set = {Card.get_rank_int(c) for c in board}
            if 12 in ranks_set:
                ranks_set.add(-1)
            if 12 in board_set:
                board_set.add(-1)

            hero_outs = set()
            board_only_outs = set()

            for top in range(12, 2, -1):
                window = {top, top - 1, top - 2, top - 3, top - 4}
                missing = window - ranks_set

                if len(missing) == 1:
                    missing_card = next(iter(missing))
                    out_rank = 12 if missing_card == -1 else missing_card

                    if len(window.intersection(board_set)) == 4:
                        board_only_outs.add(out_rank)
                    else:
                        hero_outs.add(out_rank)

            if hero_outs:
                if len(hero_outs) >= 2:
                    sorted_outs = sorted(hero_outs)
                    if (sorted_outs[-1] - sorted_outs[0]) <= 4:
                        hero_straight_draw = "Double Gutshot"
                    else:
                        hero_straight_draw = "OESD"
                else:
                    hero_straight_draw = "Gutshot"
            elif board_only_outs:
                if len(board_only_outs) >= 2:
                    board_straight_draw = "Open-Ended Straight Draw en mesa"
                else:
                    board_straight_draw = "Gutshot Straight Draw en mesa"

        # determinar combinación de proyectos
        if hero_flush_draw and hero_straight_draw:
            draws.append(f"Combo Draw ({hero_flush_draw} + {hero_straight_draw})")
        else:
            if hero_flush_draw:
                draws.append(hero_flush_draw)
            elif board_flush_draw:
                draws.append(board_flush_draw)

            if hero_straight_draw:
                nombres_escalera = {
                    "OESD": "Open-Ended Straight Draw (OESD)",
                    "Double Gutshot": "Double Gutshot Straight Draw",
                    "Gutshot": "Gutshot Straight Draw",
                }
                draws.append(nombres_escalera[hero_straight_draw])
            elif board_straight_draw:
                draws.append(board_straight_draw)

        return draws
