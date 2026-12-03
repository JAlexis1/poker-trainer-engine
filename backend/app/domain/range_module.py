from treys import Card

class RangeParser:
    RANKS = "AKQJT98765432"
    SUITS = "shdc" # s=spades/picas, h=hearts/corazones, d=diamonds/diamantes, c=clubs/trebóles

    def __init__(self):
        pass

    def parse_range(self, range_string: str) -> list[list[str]]:
        combos = []
        tokens = range_string.split(",")
        
        for token in tokens:
            token = token.strip()
            if not token:
                continue

            if "-" in token:
                combos.extend(self._parse_dash_range(token))
            else:
                combos.extend(self._parse_single_hand(token))
                
        unique_combos = []
        for combo in combos:
            sorted_combo = sorted(combo)
            if sorted_combo not in unique_combos:
                unique_combos.append(sorted_combo)

        return unique_combos

    def parse_to_treys(self, range_string: str) -> list[list[int]]:
        text_combos = self.parse_range(range_string)
        treys_combos = []
        for card1, card2 in text_combos:
            treys_combos.append([Card.new(card1), Card.new(card2)])
        return treys_combos

    def _parse_single_hand(self, token: str) -> list[list[str]]:
        if len(token) == 2:
            return self._generate_pairs(token[0])
        elif token.endswith('s'):
            return self._generate_suited(token[0], token[1])
        elif token.endswith('o'):
            return self._generate_offsuit(token[0], token[1])
        return []

    def _parse_dash_range(self, token: str) -> list[list[str]]:
        part1, part2 = token.split("-")
        combos = []

        # Caso Pares: AA-22
        if len(part1) == 2 and len(part2) == 2:
            start_idx = self.RANKS.index(part1[0])
            end_idx = self.RANKS.index(part2[0])
            for i in range(start_idx, end_idx + 1):
                combos.extend(self._generate_pairs(self.RANKS[i]))

        # Caso Suited u Offsuited: "AKs-A2s" o "AKo-AJo"
        elif len(part1) == 3 and len(part2) == 3:
            base_card = part1[0]
            start_idx = self.RANKS.index(part1[1])
            end_idx = self.RANKS.index(part2[1])
            is_suited = part1.endswith('s')

            for i in range(start_idx, end_idx + 1):
                second_card = self.RANKS[i]
                if is_suited:
                    combos.extend(self._generate_suited(base_card, second_card))
                else:
                    combos.extend(self._generate_offsuit(base_card, second_card))

        return combos

    def _generate_pairs(self, rank: str) -> list[list[str]]:
        combos = []
        for i in range(len(self.SUITS)):
            for j in range(i + 1, len(self.SUITS)):
                combos.append([rank + self.SUITS[i], rank + self.SUITS[j]])
        return combos

    def _generate_suited(self, rank1: str, rank2: str) -> list[list[str]]:
        combos = []
        for suit in self.SUITS:
            combos.append([rank1 + suit, rank2 + suit])
        return combos

    def _generate_offsuit(self, rank1: str, rank2: str) -> list[list[str]]:
        combos = []
        for suit1 in self.SUITS:
            for suit2 in self.SUITS:
                if suit1 != suit2:
                    combos.append([rank1 + suit1, rank2 + suit2])
        return combos

def filter_dead_cards(self, combos: list[list[str]], dead_cards: list[str]) -> list[list[str]]:
        filtered_combos = []
        for combo in combos:
            if combo[0] not in dead_cards and combo[1] not in dead_cards:
                filtered_combos.append(combo)
                
        return filtered_combos