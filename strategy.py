"""
Basic Strategy 表（含 Late Surrender）。表格內容由使用者提供的策略圖直接轉錄。

儲存格代碼：
  H   要牌
  S   停牌
  P   分牌
  D   加倍；不可加倍時退回要牌
  DS  加倍；不可加倍時退回停牌
  RH  投降；不可投降時退回要牌
  RS  投降；不可投降時退回停牌
"""
from cards import RANK_VALUES

DEALER_COLS = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'A']

# 硬牌總點數 4~17（18+ 一律停牌，不需查表）
HARD = {
    4:  ['H'] * 9 + ['RH'],
    5:  ['H'] * 9 + ['RH'],
    6:  ['H'] * 9 + ['RH'],
    7:  ['H'] * 9 + ['RH'],
    8:  ['H'] * 10,
    9:  list('HDDDDHHHHH'),
    10: list('DDDDDDDD') + ['H', 'H'],
    11: list('DDDDDDDD') + ['H', 'H'],
    12: ['H', 'H', 'S', 'S', 'S', 'H', 'H', 'H', 'H', 'RH'],
    13: ['S', 'S', 'S', 'S', 'S', 'H', 'H', 'H', 'H', 'RH'],
    14: ['S', 'S', 'S', 'S', 'S', 'H', 'H', 'H', 'RH', 'RH'],
    15: ['S', 'S', 'S', 'S', 'S', 'H', 'H', 'H', 'RH', 'RH'],
    16: ['S', 'S', 'S', 'S', 'S', 'H', 'H', 'RH', 'RH', 'RH'],
    17: ['S', 'S', 'S', 'S', 'S', 'S', 'S', 'S', 'S', 'RS'],
}

# 軟牌總點數 13~19（A,2 ~ A,8；A,9=20 一律停牌，不需查表）
SOFT = {
    13: list('HHHDDHHHHH'),  # A,2
    14: list('HHHDDHHHHH'),  # A,3
    15: list('HHDDDHHHHH'),  # A,4
    16: list('HHDDDHHHHH'),  # A,5
    17: list('HDDDDHHHHH'),  # A,6
    18: ['DS', 'DS', 'DS', 'DS', 'DS', 'S', 'S', 'H', 'H', 'H'],  # A,7
    19: ['S', 'S', 'S', 'S', 'DS', 'S', 'S', 'S', 'S', 'S'],  # A,8
}

# 對子：完整儲存格代碼（含非分牌情況下的正解，不再回退到硬/軟牌表）
PAIRS = {
    '2':  ['P', 'P', 'P', 'P', 'P', 'P', 'H', 'H', 'H', 'RH'],
    '3':  ['P', 'P', 'P', 'P', 'P', 'P', 'H', 'H', 'H', 'RH'],
    '4':  ['H', 'H', 'H', 'P', 'P', 'H', 'H', 'H', 'H', 'H'],
    '5':  ['D', 'D', 'D', 'D', 'D', 'D', 'D', 'D', 'H', 'H'],
    '6':  ['P', 'P', 'P', 'P', 'P', 'H', 'H', 'H', 'H', 'RH'],
    '7':  ['P', 'P', 'P', 'P', 'P', 'P', 'H', 'H', 'RH', 'RH'],
    '8':  ['P', 'P', 'P', 'P', 'P', 'P', 'P', 'P', 'RH', 'RH'],
    '9':  ['P', 'P', 'P', 'P', 'P', 'S', 'P', 'P', 'S', 'S'],
    '10': ['S'] * 10,
    'A':  ['P', 'P', 'P', 'P', 'P', 'P', 'P', 'P', 'P', 'H'],
}


def _normalize(rank):
    return '10' if RANK_VALUES[rank] == 10 else rank


def _resolve(code, can_double, can_surrender):
    if code == 'RH':
        return 'R' if can_surrender else 'H'
    if code == 'RS':
        return 'R' if can_surrender else 'S'
    if code == 'D':
        return 'D' if can_double else 'H'
    if code == 'DS':
        return 'D' if can_double else 'S'
    return code  # 'H' / 'S' / 'P'


def get_action(hand, dealer_upcard, can_double, can_split, can_surrender):
    """回傳 'H'/'S'/'D'/'P'/'R'。can_double/can_split/can_surrender 由呼叫端依目前局面限制傳入。"""
    dealer_key = _normalize(dealer_upcard)
    col = DEALER_COLS.index(dealer_key)

    if hand.is_pair():
        rank_key = _normalize(hand.cards[0])
        code = PAIRS[rank_key][col]
        if code == 'P':
            if can_split:
                return 'P'
            # 'P' 沒有對應的退回代碼，無法分牌時改用硬/軟牌總點數判斷
        else:
            return _resolve(code, can_double, can_surrender)

    total = hand.value()
    soft = hand.is_soft()

    if soft:
        if total < 13:
            code = 'H'  # 只會是無法分牌的 A,A（軟12）
        elif total > 19:
            code = 'S'  # A,9 一律停牌
        else:
            code = SOFT[total][col]
    else:
        if total > 17:
            code = 'S'  # 18+ 一律停牌
        else:
            code = HARD[total][col]

    return _resolve(code, can_double, can_surrender)
