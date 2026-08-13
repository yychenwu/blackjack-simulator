"""
投注系統：只改變每手下注金額（資金波動 / 破產風險），不會改變單手的勝率與期望值。
所有系統共用 next_bet()，子類只需覆寫 record_result() 決定下一手怎麼變動注碼。
"""


class BettingSystem:
    name = '基礎類別'

    def __init__(self, base_bet):
        self.base_bet = base_bet
        self.reset()

    def reset(self):
        self.current_bet = self.base_bet

    def next_bet(self, bankroll):
        if bankroll <= 0:
            return 0
        return min(self.current_bet, bankroll)

    def record_result(self, net_result):
        """net_result：本手淨輸贏（正贏/負輸/0 走水），用來決定下一手注碼。"""
        raise NotImplementedError


class FlatBetting(BettingSystem):
    name = '平注 Flat'

    def record_result(self, net_result):
        self.current_bet = self.base_bet


class Martingale(BettingSystem):
    name = 'Martingale 輸倍注'

    def __init__(self, base_bet, max_bet=None):
        self.max_bet = max_bet
        super().__init__(base_bet)

    def record_result(self, net_result):
        if net_result < 0:
            doubled = self.current_bet * 2
            self.current_bet = min(doubled, self.max_bet) if self.max_bet else doubled
        else:
            self.current_bet = self.base_bet


class Paroli(BettingSystem):
    """贏倍注：連贏 3 手後重置回基本注，輸了立即重置。"""
    name = 'Paroli 贏倍注'

    def reset(self):
        super().reset()
        self.win_streak = 0

    def record_result(self, net_result):
        if net_result > 0:
            self.win_streak += 1
            if self.win_streak >= 3:
                self.current_bet = self.base_bet
                self.win_streak = 0
            else:
                self.current_bet = self.current_bet * 2
        else:
            self.current_bet = self.base_bet
            self.win_streak = 0


class DAlembert(BettingSystem):
    """緩升降注：輸了加一個單位，贏了減一個單位（不低於基本注）。"""
    name = "D'Alembert 緩升降注"

    def __init__(self, base_bet, unit=None):
        self.unit = unit if unit else base_bet * 0.5
        super().__init__(base_bet)

    def record_result(self, net_result):
        if net_result < 0:
            self.current_bet += self.unit
        elif net_result > 0:
            self.current_bet = max(self.base_bet, self.current_bet - self.unit)


SYSTEMS = {
    'flat': FlatBetting,
    'martingale': Martingale,
    'paroli': Paroli,
    'dalembert': DAlembert,
}
