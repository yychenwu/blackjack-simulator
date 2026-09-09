import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from betting_systems import DAlembert, FlatBetting, Martingale, Paroli
from cards import deal_practice_hand
from game_engine import ACTION_ZH, OUTCOME_ZH, GameEngine
from simulator import run_monte_carlo
from strategy import get_action

st.set_page_config(page_title="21點策略模擬器", layout="wide", page_icon="🃏")
st.title("🃏 21點策略模擬器")
st.caption("規則：6 副牌、莊家 Soft17 停牌、Blackjack 賠 3:2、允許 Double After Split、最多分牌至 4 手、允許 Late Surrender")

ACTION_LABELS = {'H': '要牌 Hit', 'S': '停牌 Stand', 'D': '加倍 Double', 'P': '分牌 Split', 'R': '投降 Surrender'}

_SUITS = ['♠', '♥', '♦', '♣']
_RED_SUITS = {'♥', '♦'}


def _card_html(rank: str, seed: int, pos: int) -> str:
    suit = _SUITS[(seed * 3 + pos * 7) % 4]
    color = '#cc0000' if suit in _RED_SUITS else '#111111'
    return (
        f'<span style="display:inline-block;background:white;border:1px solid #aaa;'
        f'border-radius:5px;padding:2px 8px;margin:1px;font-size:1.25em;'
        f'font-weight:bold;color:{color}">{rank}{suit}</span>'
    )


def _hand_html(cards: list, seed: int, pos_offset: int = 0, hide_second: bool = False) -> str:
    parts = []
    for i, rank in enumerate(cards):
        if i == 1 and hide_second:
            parts.append(
                '<span style="display:inline-block;background:#2d7a3f;border:1px solid #aaa;'
                'border-radius:5px;padding:2px 8px;margin:1px;font-size:1.25em;color:white">?</span>'
            )
        else:
            parts.append(_card_html(rank, seed, pos_offset + i))
    return ' '.join(parts)


def _pnl_str(pnl: int) -> str:
    if pnl > 0:
        return f'<span style="color:green;font-weight:bold">+${pnl:,}</span>'
    if pnl < 0:
        return f'<span style="color:red;font-weight:bold">-${abs(pnl):,}</span>'
    return '<span style="color:gray">$0</span>'


tab1, tab2, tab3 = st.tabs(["🎯 策略練習", "📊 投注系統比較", "🃏 實戰模式"])

# ════════════════════════════════════════════════════════
# TAB 1：策略練習
# ════════════════════════════════════════════════════════
with tab1:
    st.subheader("Basic Strategy 練習")
    st.caption("僅測試起手決策（拿到 2 張牌時的判斷），補牌後的後續動作不在本練習範圍內。")

    if 'practice_hand' not in st.session_state:
        player, dealer_upcard = deal_practice_hand()
        st.session_state.practice_hand = player
        st.session_state.practice_dealer = dealer_upcard
        st.session_state.practice_score = {'correct': 0, 'total': 0}
        st.session_state.practice_history = []
        st.session_state.practice_feedback = None

    player = st.session_state.practice_hand
    dealer_upcard = st.session_state.practice_dealer

    col_info, col_score = st.columns([3, 1])
    with col_info:
        soft_tag = '（Soft）' if player.is_soft() else ''
        st.markdown(f"**你的手牌：** {player.display()}　→ 點數 {player.value()}{soft_tag}")
        st.markdown(f"**莊家明牌：** {dealer_upcard}")
    with col_score:
        score = st.session_state.practice_score
        acc = (score['correct'] / score['total'] * 100) if score['total'] else 0
        st.metric("正確率", f"{acc:.0f}%")
        st.caption(f"{score['correct']} / {score['total']} 題")

    can_split = player.is_pair()
    can_double = True
    can_surrender = True

    btn_cols = st.columns(5)
    chosen = None
    if btn_cols[0].button("要牌 Hit", use_container_width=True):
        chosen = 'H'
    if btn_cols[1].button("停牌 Stand", use_container_width=True):
        chosen = 'S'
    if btn_cols[2].button("加倍 Double", use_container_width=True, disabled=not can_double):
        chosen = 'D'
    if btn_cols[3].button("分牌 Split", use_container_width=True, disabled=not can_split):
        chosen = 'P'
    if btn_cols[4].button("投降 Surrender", use_container_width=True, disabled=not can_surrender):
        chosen = 'R'

    if chosen:
        correct = get_action(
            player, dealer_upcard, can_double=can_double, can_split=can_split, can_surrender=can_surrender
        )
        is_right = chosen == correct
        score['total'] += 1
        score['correct'] += int(is_right)
        st.session_state.practice_history.insert(0, {
            '手牌': player.display(),
            '莊家明牌': dealer_upcard,
            '你的選擇': ACTION_LABELS[chosen],
            '正解': ACTION_LABELS[correct],
            '結果': '✅' if is_right else '❌',
        })
        st.session_state.practice_history = st.session_state.practice_history[:10]
        st.session_state.practice_feedback = (is_right, correct)

        new_player, new_dealer = deal_practice_hand()
        st.session_state.practice_hand = new_player
        st.session_state.practice_dealer = new_dealer
        st.rerun()

    if st.session_state.practice_feedback:
        is_right, correct = st.session_state.practice_feedback
        if is_right:
            st.success("✅ 上一手答對了！")
        else:
            st.error(f"❌ 上一手答錯了，正解是：{ACTION_LABELS[correct]}")

    if st.session_state.practice_history:
        st.divider()
        st.markdown("**最近紀錄**")
        st.dataframe(pd.DataFrame(st.session_state.practice_history), use_container_width=True, hide_index=True)

    if st.button("🔄 重置統計"):
        st.session_state.practice_score = {'correct': 0, 'total': 0}
        st.session_state.practice_history = []
        st.session_state.practice_feedback = None
        st.rerun()

# ════════════════════════════════════════════════════════
# TAB 2：投注系統比較
# ════════════════════════════════════════════════════════
with tab2:
    st.subheader("投注系統 Monte Carlo 比較")
    st.info(
        "⚠️ 投注系統只改變每手的下注金額與資金波動，並不會改變單手的勝率或期望值。"
        "在這組標準規則下 House Edge 約 0.5%，長期而言任何投注系統都無法翻轉負期望值，"
        "差別只在於資金曲線的波動幅度與破產機率。"
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        initial_bankroll = st.number_input("初始本金", min_value=100, value=10000, step=100)
        base_bet = st.number_input("基本注", min_value=1, value=100, step=10)
    with col2:
        num_hands = st.number_input("每場模擬手數", min_value=10, value=200, step=10)
        num_sessions = st.number_input("模擬場數", min_value=10, value=300, step=10)
    with col3:
        num_decks = st.slider("牌組副數", 1, 8, 6)
        st.caption(f"預估計算量：約 {num_hands * num_sessions:,} 手牌")

    available_systems = {
        'Flat 平注（基準）': lambda: FlatBetting(base_bet),
        'Martingale 輸倍注': lambda: Martingale(base_bet),
        'Paroli 贏倍注': lambda: Paroli(base_bet),
        "D'Alembert 緩升降注": lambda: DAlembert(base_bet),
    }
    selected = st.multiselect(
        "選擇要比較的投注系統", list(available_systems.keys()), default=list(available_systems.keys())
    )

    if st.button("▶️ 開始模擬", type="primary"):
        if not selected:
            st.warning("請至少選擇一個投注系統")
        else:
            with st.spinner("模擬中..."):
                results = {
                    name: run_monte_carlo(available_systems[name], num_sessions, num_hands, initial_bankroll, num_decks)
                    for name in selected
                }
            st.session_state.bj_results = results
            st.session_state.bj_initial_bankroll = initial_bankroll

    if 'bj_results' in st.session_state:
        results = st.session_state.bj_results
        bankroll_baseline = st.session_state.bj_initial_bankroll

        fig = go.Figure()
        for name, res in results.items():
            sessions = res['sessions']
            max_len = max(len(s['trajectory']) for s in sessions)
            avg_traj = [
                sum(s['trajectory'][i] for s in sessions if i < len(s['trajectory']))
                / sum(1 for s in sessions if i < len(s['trajectory']))
                for i in range(max_len)
            ]
            fig.add_trace(go.Scatter(y=avg_traj, mode='lines', name=name))
        fig.add_hline(y=bankroll_baseline, line_dash="dash", line_color="gray", annotation_text="初始本金")
        fig.update_layout(
            title="平均資金曲線（所有模擬場次平均）",
            xaxis_title="第 N 手", yaxis_title="資金", height=450,
        )
        st.plotly_chart(fig, use_container_width=True)

        rows = [
            {
                '投注系統': name,
                '平均最終資金': round(res['mean_final'], 1),
                '中位數最終資金': round(res['median_final'], 1),
                '標準差': round(res['std_final'], 1),
                '破產率': f"{res['bust_rate'] * 100:.1f}%",
                '平均最大回撤': round(res['mean_max_drawdown'], 1),
                '平均總下注額': round(res['mean_total_wagered'], 1),
            }
            for name, res in results.items()
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        st.caption("破產率＝該投注系統在模擬場次中，資金曾經 ≤ 0 的比例。")

# ════════════════════════════════════════════════════════
# TAB 3：實戰模式
# ════════════════════════════════════════════════════════
with tab3:
    st.subheader("實戰模式")
    if st.session_state.get('live_ge') is not None and st.session_state.live_ge.macau_rule:
        st.caption("6 副牌 / S17 / BJ 3:2 / DAS / 最多 4 手 / 🀄 澳門規則（莊家明牌 A 不可投降）"
                   "　—　補牌過程即時監控策略正確性")
    else:
        st.caption("6 副牌 / S17 / BJ 3:2 / DAS / 最多 4 手 / Late Surrender　—　補牌過程即時監控策略正確性")

    if 'live_ge' not in st.session_state:
        st.session_state.live_ge = None
        st.session_state.live_last_entry = None
        st.session_state.live_show_hint = True

    ge: GameEngine | None = st.session_state.live_ge

    # ── Setup（尚未初始化）────────────────────────────────────────────────
    if ge is None:
        st.markdown("#### ⚙️ 遊戲設定")
        ruleset = st.radio(
            "規則版本",
            ["標準規則", "🀄 澳門規則"],
            horizontal=True,
            key="live_setup_ruleset",
        )
        if ruleset == "🀄 澳門規則":
            st.caption("莊家明牌為 **A** 時不可投降（其餘規則同標準版）")
        sc1, sc2 = st.columns(2)
        with sc1:
            init_bankroll = st.number_input("初始本金 ($)", min_value=100, value=10000, step=500,
                                            key="live_setup_bankroll")
        with sc2:
            min_bet_val = st.number_input("最低注 ($)", min_value=1, value=100, step=25,
                                          key="live_setup_minbet")
        if st.button("🃏 開始遊戲", type="primary", use_container_width=True, key="live_start"):
            st.session_state.live_ge = GameEngine(
                int(init_bankroll), int(min_bet_val),
                macau_rule=(ruleset == "🀄 澳門規則"),
            )
            st.session_state.live_last_entry = None
            st.rerun()

    else:
        # ── Game Over ─────────────────────────────────────────────────────
        if ge.bankroll < ge.min_bet:
            st.error(f"💸 本金不足！（${ge.bankroll:,} < 最低注 ${ge.min_bet:,}）")
            go1, go2 = st.columns(2)
            delta = ge.bankroll - ge.initial_bankroll
            go1.metric("最終本金", f"${ge.bankroll:,}", f"{delta:+,}")
            c, t = ge.session_accuracy()
            go2.metric("策略正確率", f"{c/t*100:.0f}%" if t else "—", f"{c}/{t} 決策")
            st.caption(f"共完成 {ge.rounds_played} 局")
            if st.button("🔄 重新開始", type="primary", key="live_gameover_reset"):
                st.session_state.live_ge = None
                st.session_state.live_last_entry = None
                st.rerun()

        else:
            # ── 主版面：左側遊戲 / 右側統計 ─────────────────────────────
            col_game, col_stats = st.columns([2, 1])

            # ── 右側：Session 統計 + 本局決策記錄 ────────────────────────
            with col_stats:
                st.markdown("#### 📊 Session 統計")
                delta = ge.bankroll - ge.initial_bankroll
                st.metric("本金", f"${ge.bankroll:,}", f"{delta:+,}")
                c, t = ge.session_accuracy()
                acc_str = f"{c/t*100:.0f}%" if t else "—"
                st.metric("策略正確率", acc_str, f"{c}/{t} 決策")
                st.caption(f"已玩 {ge.rounds_played} 局")

                if ge.round_decisions:
                    st.markdown("---")
                    st.markdown("**本局決策記錄**")
                    for d in ge.round_decisions:
                        icon = "✅" if d['is_correct'] else "❌"
                        soft = " Soft" if d['hand_soft'] else ""
                        hand_str = f"{d['hand_cards']}={d['hand_value']}{soft}"
                        act = ACTION_ZH[d['player_action']]
                        if d['is_correct']:
                            st.markdown(f"{icon} {hand_str} vs **{d['dealer_up']}** → {act}")
                        else:
                            correct = ACTION_ZH[d['correct_action']]
                            st.markdown(f"{icon} {hand_str} vs **{d['dealer_up']}** → {act}，應 **{correct}**")

            # ── 左側：遊戲主區 ────────────────────────────────────────────
            with col_game:

                # ── 下注階段 ──────────────────────────────────────────────
                if ge.phase == 'betting':
                    st.markdown(f"#### 💰 本金：${ge.bankroll:,}")
                    bet_val = st.number_input(
                        "下注金額 ($)",
                        min_value=ge.min_bet,
                        max_value=ge.bankroll,
                        value=min(ge.min_bet * 5, ge.bankroll),
                        step=ge.min_bet,
                        key="live_bet_input",
                    )
                    if st.button("▶️ 發牌 Deal", type="primary",
                                 use_container_width=True, key="live_deal"):
                        ge.deal_round(int(bet_val))
                        st.session_state.live_last_entry = None
                        st.rerun()

                # ── 玩家回合 ──────────────────────────────────────────────
                elif ge.phase == 'player_turn':
                    seed = ge.suit_seed

                    # 莊家手牌（第二張隱藏）
                    st.markdown("**莊家**")
                    d_html = _hand_html(ge.dealer_hand.cards, seed, pos_offset=20, hide_second=True)
                    st.markdown(d_html + f"　明牌：**{ge.dealer_upcard()}**", unsafe_allow_html=True)
                    st.markdown("---")

                    # 玩家手牌（可能有分牌）
                    for i, hand in enumerate(ge.player_hands):
                        is_cur = (i == ge.current_hand_idx)
                        arrow = "▶&nbsp;" if is_cur else "&nbsp;&nbsp;&nbsp;"
                        soft = " (Soft)" if hand.is_soft() else ""
                        label = f"**手牌 {i+1}**" if len(ge.player_hands) > 1 else "**你的手牌**"
                        h_html = _hand_html(hand.cards, seed, pos_offset=i * 10)
                        done_tag = ""
                        if hand.is_done and not is_cur:
                            done_tag = " 💥" if hand.is_bust() else " ✓"
                        st.markdown(
                            f"{arrow}{label}：{h_html}&nbsp;&nbsp;= **{hand.value()}**{soft}{done_tag}",
                            unsafe_allow_html=True,
                        )
                    st.markdown("---")

                    # 策略建議（可遮蔽）
                    correct = ge.correct_action()
                    hint_col, toggle_col = st.columns([3, 1])
                    with toggle_col:
                        st.session_state.live_show_hint = st.toggle(
                            "顯示建議", value=st.session_state.live_show_hint, key="live_hint_toggle"
                        )
                    with hint_col:
                        if st.session_state.live_show_hint:
                            st.info(f"📊 策略建議：**{ACTION_ZH[correct]}**")
                        else:
                            st.info("📊 策略建議：已遮蔽　（結算後揭曉）")

                    # 上一步回饋（遮蔽時不顯示）
                    last = st.session_state.live_last_entry
                    if last and st.session_state.live_show_hint:
                        if last['is_correct']:
                            st.success("✅ 上一步正確！")
                        else:
                            wrong = ACTION_ZH[last['player_action']]
                            right = ACTION_ZH[last['correct_action']]
                            st.warning(f"❌ 上一步 {wrong}，應 {right}")

                    # 動作按鈕
                    b1, b2, b3, b4, b5 = st.columns(5)
                    chosen = None
                    if b1.button("要牌\nHit", use_container_width=True, key="live_hit"):
                        chosen = 'H'
                    if b2.button("停牌\nStand", use_container_width=True, key="live_stand"):
                        chosen = 'S'
                    if b3.button("加倍\nDouble", use_container_width=True,
                                 disabled=not ge.can_double(), key="live_double"):
                        chosen = 'D'
                    if b4.button("分牌\nSplit", use_container_width=True,
                                 disabled=not ge.can_split(), key="live_split"):
                        chosen = 'P'
                    if b5.button("投降\nSurrender", use_container_width=True,
                                 disabled=not ge.can_surrender(), key="live_surrender"):
                        chosen = 'R'

                    if chosen:
                        entry = ge.player_action(chosen)
                        st.session_state.live_last_entry = entry
                        st.rerun()

                # ── 結算畫面 ──────────────────────────────────────────────
                elif ge.phase == 'settled':
                    seed = ge.suit_seed

                    # 莊家最終手牌
                    st.markdown("**莊家**")
                    dv = ge.dealer_hand.value()
                    d_tag = " 💥 爆牌" if ge.dealer_hand.is_bust() else (
                        " 🎉 Blackjack" if ge.dealer_hand.is_blackjack() else "")
                    d_html = _hand_html(ge.dealer_hand.cards, seed, pos_offset=20)
                    st.markdown(d_html + f"　= **{dv}**{d_tag}", unsafe_allow_html=True)
                    st.markdown("---")

                    # 玩家各手結果
                    for i, (hand, res) in enumerate(zip(ge.player_hands, ge.round_results)):
                        soft = " (Soft)" if hand.is_soft() else ""
                        label = f"**手牌 {i+1}**" if len(ge.player_hands) > 1 else "**你的手牌**"
                        h_html = _hand_html(hand.cards, seed, pos_offset=i * 10)
                        outcome_tag = OUTCOME_ZH.get(res['outcome'], res['outcome'])
                        pnl_tag = _pnl_str(res['pnl'])
                        st.markdown(
                            f"{label}：{h_html}&nbsp;&nbsp;= **{hand.value()}**{soft}"
                            f"　{outcome_tag}　{pnl_tag}",
                            unsafe_allow_html=True,
                        )
                    st.markdown("---")

                    # 本局 P&L 總結
                    st.markdown(
                        f"本局 P&L：{_pnl_str(ge.round_pnl)}",
                        unsafe_allow_html=True,
                    )

                    # 本局完整策略記錄
                    if ge.round_decisions:
                        st.markdown("**本局策略完整記錄**")
                        for d in ge.round_decisions:
                            icon = "✅" if d['is_correct'] else "❌"
                            soft = " Soft" if d['hand_soft'] else ""
                            act = ACTION_ZH[d['player_action']]
                            if d['is_correct']:
                                st.markdown(
                                    f"{icon} {d['hand_cards']}={d['hand_value']}{soft} vs {d['dealer_up']}"
                                    f" → {act}"
                                )
                            else:
                                correct = ACTION_ZH[d['correct_action']]
                                st.markdown(
                                    f"{icon} {d['hand_cards']}={d['hand_value']}{soft} vs {d['dealer_up']}"
                                    f" → {act}　⟶ 應 **{correct}**"
                                )

                    st.markdown("---")
                    nc1, nc2 = st.columns([3, 1])
                    with nc1:
                        if st.button("▶️ 下一局", type="primary",
                                     use_container_width=True, key="live_next"):
                            ge.phase = 'betting'
                            st.session_state.live_last_entry = None
                            st.rerun()
                    with nc2:
                        if st.button("🔄 重置", use_container_width=True, key="live_reset"):
                            st.session_state.live_ge = None
                            st.session_state.live_last_entry = None
                            st.rerun()
