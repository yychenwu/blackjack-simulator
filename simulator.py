"""
單手牌局流程（莊家 S17、Blackjack 賠 3:2、允許 Double / 最多分牌至 4 手、DAS）
與 Monte Carlo 模擬（多場 session，每場連打 N 手，搭配指定投注系統）。
"""
from statistics import mean, median, pstdev

from cards import Shoe, Hand
from strategy import get_action

BLACKJACK_PAYOUT = 1.5
MAX_SPLITS = 3  # 最多分牌 3 次（共 4 手）


def _play_player_hand(hand, shoe, dealer_upcard, depth=0):
    can_double = True  # 剛發到 2 張牌（初始或剛分牌完）一定可以加倍
    can_split = hand.is_pair() and depth < MAX_SPLITS
    can_surrender = depth == 0  # 投降只能是原始（未分牌）那手的第一個動作

    while True:
        if hand.is_bust():
            hand.is_done = True
            return [hand]

        action = get_action(
            hand, dealer_upcard, can_double=can_double, can_split=can_split, can_surrender=can_surrender
        )

        if action == 'R':
            hand.surrendered = True
            hand.is_done = True
            return [hand]

        if action == 'P' and can_split:
            rank = hand.cards[0]
            hand1 = Hand([rank, shoe.draw()], bet=hand.bet)
            hand2 = Hand([rank, shoe.draw()], bet=hand.bet)
            hand1.is_split_hand = True
            hand2.is_split_hand = True
            return (
                _play_player_hand(hand1, shoe, dealer_upcard, depth + 1)
                + _play_player_hand(hand2, shoe, dealer_upcard, depth + 1)
            )

        if action == 'D' and can_double:
            hand.add(shoe.draw())
            hand.bet *= 2
            hand.doubled = True
            hand.is_done = True
            return [hand]

        if action == 'H':
            hand.add(shoe.draw())
            can_double = False
            can_split = False
            can_surrender = False
            continue

        hand.is_done = True
        return [hand]


def _play_dealer_hand(hand, shoe):
    while hand.value() < 17:  # S17：軟 17 即停牌
        hand.add(shoe.draw())
    return hand


def _settle(player_hand, dealer_hand):
    bet = player_hand.bet
    if player_hand.is_bust():
        return -bet
    if player_hand.is_blackjack():
        return bet * BLACKJACK_PAYOUT
    if dealer_hand.is_bust():
        return bet
    pv, dv = player_hand.value(), dealer_hand.value()
    if pv > dv:
        return bet
    if pv < dv:
        return -bet
    return 0


def play_one_round(shoe, bet):
    """回傳 (net_result, total_wagered)。"""
    shoe.maybe_reshuffle()
    player = Hand([shoe.draw(), shoe.draw()], bet=bet)
    dealer = Hand([shoe.draw(), shoe.draw()])

    dealer_blackjack = dealer.is_blackjack()
    player_blackjack = player.is_blackjack()

    if dealer_blackjack or player_blackjack:
        if dealer_blackjack and player_blackjack:
            return 0, bet
        if dealer_blackjack:
            return -bet, bet
        return bet * BLACKJACK_PAYOUT, bet

    dealer_upcard = dealer.cards[0]
    finished_hands = _play_player_hand(player, shoe, dealer_upcard)

    if len(finished_hands) == 1 and finished_hands[0].surrendered:
        return -bet / 2, bet

    total_wagered = sum(h.bet for h in finished_hands)
    if all(h.is_bust() for h in finished_hands):
        return -total_wagered, total_wagered

    dealer = _play_dealer_hand(dealer, shoe)
    net = sum(_settle(h, dealer) for h in finished_hands)
    return net, total_wagered


def run_session(betting_system, num_hands, initial_bankroll, num_decks=6):
    shoe = Shoe(num_decks=num_decks)
    betting_system.reset()
    bankroll = initial_bankroll
    trajectory = [bankroll]
    busted_at = None
    total_wagered = 0.0

    for i in range(num_hands):
        bet = betting_system.next_bet(bankroll)
        if bet <= 0:
            trajectory.append(bankroll)
            continue
        net, wagered = play_one_round(shoe, bet)
        bankroll += net
        total_wagered += wagered
        betting_system.record_result(net)
        trajectory.append(bankroll)
        if bankroll <= 0 and busted_at is None:
            busted_at = i + 1

    return {
        'trajectory': trajectory,
        'final_bankroll': bankroll,
        'busted': busted_at is not None,
        'busted_at': busted_at,
        'max_drawdown': initial_bankroll - min(trajectory),
        'total_wagered': total_wagered,
    }


def run_monte_carlo(betting_system_factory, num_sessions, num_hands, initial_bankroll, num_decks=6):
    """betting_system_factory：呼叫後回傳一個全新的投注系統實例（每場 session 各自獨立狀態）。"""
    sessions = [
        run_session(betting_system_factory(), num_hands, initial_bankroll, num_decks)
        for _ in range(num_sessions)
    ]
    finals = [s['final_bankroll'] for s in sessions]
    return {
        'sessions': sessions,
        'mean_final': mean(finals),
        'median_final': median(finals),
        'std_final': pstdev(finals) if len(finals) > 1 else 0.0,
        'bust_rate': sum(s['busted'] for s in sessions) / len(sessions),
        'mean_max_drawdown': mean(s['max_drawdown'] for s in sessions),
        'mean_total_wagered': mean(s['total_wagered'] for s in sessions),
    }
