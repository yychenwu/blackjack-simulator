import random

RANKS = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
RANK_VALUES = {r: (10 if r in ('10', 'J', 'Q', 'K') else (11 if r == 'A' else int(r))) for r in RANKS}


class Shoe:
    """多副牌牌靴，模擬真實 6 副牌切牌深度後重新洗牌。"""

    def __init__(self, num_decks=6, penetration=0.75):
        self.num_decks = num_decks
        self.penetration = penetration
        self._build_and_shuffle()

    def _build_and_shuffle(self):
        self.cards = RANKS * 4 * self.num_decks
        random.shuffle(self.cards)
        self.cut_point = int(len(self.cards) * (1 - self.penetration))

    def draw(self):
        if not self.cards:
            self._build_and_shuffle()
        return self.cards.pop()

    def needs_shuffle(self):
        return len(self.cards) <= self.cut_point

    def maybe_reshuffle(self):
        if self.needs_shuffle():
            self._build_and_shuffle()


class Hand:
    def __init__(self, cards=None, bet=0):
        self.cards = list(cards) if cards else []
        self.bet = bet
        self.doubled = False
        self.is_split_hand = False
        self.is_done = False
        self.surrendered = False

    def add(self, rank):
        self.cards.append(rank)

    def _compute(self):
        total = sum(RANK_VALUES[c] for c in self.cards)
        aces = sum(1 for c in self.cards if c == 'A')
        while total > 21 and aces > 0:
            total -= 10
            aces -= 1
        return total, aces > 0

    def value(self):
        return self._compute()[0]

    def is_soft(self):
        return self._compute()[1]

    def is_blackjack(self):
        return len(self.cards) == 2 and self.value() == 21 and not self.is_split_hand

    def is_bust(self):
        return self.value() > 21

    def is_pair(self):
        return len(self.cards) == 2 and RANK_VALUES[self.cards[0]] == RANK_VALUES[self.cards[1]]

    def display(self):
        return ' '.join(self.cards)


def deal_practice_hand():
    """為策略練習產生一手隨機玩家牌 + 一張莊家明牌（與真實牌靴機率一致）。"""
    player = Hand([random.choice(RANKS), random.choice(RANKS)])
    dealer_upcard = random.choice(RANKS)
    return player, dealer_upcard
