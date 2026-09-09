"""
21點實戰模式引擎。
規則：6 副牌 / S17 / BJ 3:2 / DAS / 最多分牌至 4 手 / Late Surrender
"""
import random

from cards import Hand, Shoe
from strategy import get_action

ACTION_ZH = {
    'H': '要牌 Hit', 'S': '停牌 Stand', 'D': '加倍 Double',
    'P': '分牌 Split', 'R': '投降 Surrender',
}
OUTCOME_ZH = {
    'win': '✅ 贏', 'lose': '❌ 輸', 'push': '🟡 平',
    'bust': '💥 爆牌', 'blackjack': '🎉 Blackjack',
    'dealer_blackjack': '❌ 莊家 BJ', 'surrender': '🏳️ 投降',
}


class GameEngine:
    def __init__(self, bankroll: int, min_bet: int, num_decks: int = 6, macau_rule: bool = False):
        self.initial_bankroll = bankroll
        self.bankroll = bankroll
        self.min_bet = min_bet
        self.macau_rule = macau_rule  # 澳門規則：莊家明牌 A 時不可投降
        self.shoe = Shoe(num_decks)

        self.player_hands: list = []
        self.dealer_hand: Hand | None = None
        self.current_hand_idx: int = 0
        # phases: 'betting' | 'player_turn' | 'settled'
        self.phase: str = 'betting'

        self.round_decisions: list = []   # decisions this round
        self.session_decisions: list = [] # all decisions this session
        self.round_results: list = []     # outcome per hand
        self.round_pnl: int = 0
        self.rounds_played: int = 0
        self.suit_seed: int = 0

    # ── read-only helpers ─────────────────────────────────────────────────────

    def current_hand(self) -> Hand:
        return self.player_hands[self.current_hand_idx]

    def dealer_upcard(self) -> str:
        return self.dealer_hand.cards[0]

    def can_double(self) -> bool:
        h = self.current_hand()
        return len(h.cards) == 2 and self.bankroll >= h.bet

    def can_split(self) -> bool:
        h = self.current_hand()
        return h.is_pair() and len(self.player_hands) < 4 and self.bankroll >= h.bet

    def can_surrender(self) -> bool:
        if self.macau_rule and self.dealer_upcard() == 'A':
            return False
        h = self.current_hand()
        return len(h.cards) == 2 and not h.is_split_hand

    def correct_action(self) -> str:
        return get_action(self.current_hand(), self.dealer_upcard(),
                          self.can_double(), self.can_split(), self.can_surrender())

    def session_accuracy(self) -> tuple:
        total = len(self.session_decisions)
        correct = sum(1 for d in self.session_decisions if d['is_correct'])
        return correct, total

    # ── round lifecycle ───────────────────────────────────────────────────────

    def deal_round(self, bet: int) -> str:
        """開始新一局。回傳 'ok' | 'blackjack' | 'dealer_blackjack' | 'push'"""
        self.shoe.maybe_reshuffle()
        self.round_decisions = []
        self.round_results = []
        self.round_pnl = 0
        self.suit_seed = random.randint(0, 999)

        self.bankroll -= bet
        hand = Hand([self.shoe.draw(), self.shoe.draw()], bet=bet)
        self.dealer_hand = Hand([self.shoe.draw(), self.shoe.draw()])
        self.player_hands = [hand]
        self.current_hand_idx = 0

        # BJ cases: no player decisions needed
        if hand.is_blackjack() or self.dealer_hand.is_blackjack():
            return self._settle_bj(hand.is_blackjack(), self.dealer_hand.is_blackjack())

        self.phase = 'player_turn'
        return 'ok'

    def _settle_bj(self, player_bj: bool, dealer_bj: bool) -> str:
        h = self.player_hands[0]
        if player_bj and dealer_bj:
            self.bankroll += h.bet
            outcome, pnl = 'push', 0
        elif player_bj:
            payout = int(h.bet * 2.5)
            self.bankroll += payout
            outcome, pnl = 'blackjack', payout - h.bet
        else:
            outcome, pnl = 'dealer_blackjack', -h.bet

        self.round_pnl = pnl
        self.round_results = [{'outcome': outcome, 'pnl': pnl,
                               'hand_cards': ' '.join(h.cards), 'hand_value': h.value()}]
        self.phase = 'settled'
        self.rounds_played += 1
        return outcome

    def _finish_dealer(self):
        """S17：點數 < 17 持續補牌（Soft 17 也停）。"""
        while self.dealer_hand.value() < 17:
            self.dealer_hand.add(self.shoe.draw())

    # ── player actions ────────────────────────────────────────────────────────

    def player_action(self, action: str) -> dict:
        """執行玩家動作，記錄策略對錯，回傳本次決策 dict。"""
        h = self.current_hand()
        correct = self.correct_action()
        entry = {
            'hand_idx': self.current_hand_idx,
            'hand_cards': ' '.join(h.cards),
            'hand_value': h.value(),
            'hand_soft': h.is_soft(),
            'dealer_up': self.dealer_upcard(),
            'player_action': action,
            'correct_action': correct,
            'is_correct': action == correct,
        }
        self.round_decisions.append(entry)
        self.session_decisions.append(entry)

        if action == 'H':
            h.add(self.shoe.draw())
            if h.is_bust() or h.value() == 21:
                h.is_done = True
                self._advance()
        elif action == 'S':
            h.is_done = True
            self._advance()
        elif action == 'D':
            self.bankroll -= h.bet
            h.bet *= 2
            h.doubled = True
            h.add(self.shoe.draw())
            h.is_done = True
            self._advance()
        elif action == 'P':
            self._do_split(h)
        elif action == 'R':
            h.surrendered = True
            h.is_done = True
            self.bankroll += h.bet // 2
            self._advance()

        return entry

    def _do_split(self, h: Hand):
        c1, c2, bet = h.cards[0], h.cards[1], h.bet
        hand1 = Hand([c1, self.shoe.draw()], bet=bet)
        hand1.is_split_hand = True
        hand2 = Hand([c2, self.shoe.draw()], bet=bet)
        hand2.is_split_hand = True
        self.bankroll -= bet
        idx = self.current_hand_idx
        self.player_hands = self.player_hands[:idx] + [hand1, hand2] + self.player_hands[idx + 1:]
        self.current_hand_idx = idx
        if c1 == 'A':  # Split aces: one card each, auto-complete
            hand1.is_done = True
            hand2.is_done = True
            self._advance()
        else:
            # 分牌後若某手已是 21，與 Hit 到 21 的行為一致：自動完成
            if hand2.value() == 21:
                hand2.is_done = True
            if hand1.value() == 21:
                hand1.is_done = True
                self._advance()

    def _advance(self):
        """移至下一手；若全部完成則莊家補牌並結算。"""
        for idx in range(self.current_hand_idx + 1, len(self.player_hands)):
            if not self.player_hands[idx].is_done:
                self.current_hand_idx = idx
                return
        self._finish_dealer()
        self._settle_all()

    def _settle_all(self):
        dv = self.dealer_hand.value()
        dealer_bj = self.dealer_hand.is_blackjack()
        total = 0

        for h in self.player_hands:
            pv = h.value()
            if h.surrendered:
                pnl, outcome = -(h.bet - h.bet // 2), 'surrender'
            elif h.is_bust():
                pnl, outcome = -h.bet, 'bust'
            elif dealer_bj:
                pnl, outcome = -h.bet, 'lose'
            elif self.dealer_hand.is_bust():
                self.bankroll += h.bet * 2
                pnl, outcome = h.bet, 'win'
            elif pv > dv:
                self.bankroll += h.bet * 2
                pnl, outcome = h.bet, 'win'
            elif pv == dv:
                self.bankroll += h.bet
                pnl, outcome = 0, 'push'
            else:
                pnl, outcome = -h.bet, 'lose'

            total += pnl
            self.round_results.append({
                'outcome': outcome, 'pnl': pnl,
                'hand_cards': ' '.join(h.cards), 'hand_value': pv,
            })

        self.round_pnl = total
        self.phase = 'settled'
        self.rounds_played += 1
