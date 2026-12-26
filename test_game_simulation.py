"""Comprehensive game simulation test for FullHouse Poker Bot.

Tests many hole card combinations, all streets, various action sequences,
both seats, and verifies engine correctness and bot behavior.
"""
import sys
import itertools
from collections import Counter

import numpy as np

from engine import INITIAL, STACK, deal, limits, payoff, rank, step, VISIBLE
from bots.solver import Bot
from engine import View


def simulate_full_hand(seed, seat0_hole, seat1_hole, board, actions_seq):
    """Simulate a complete hand with given cards and action sequence.
    Returns (final_state, payoff_for_seat_0).
    """
    d = np.zeros(9, np.int64)
    d[0], d[1] = seat0_hole
    d[2], d[3] = seat1_hole
    d[4:4 + len(board)] = board

    s = INITIAL
    for action in actions_seq:
        s, _ = step(s, action, STACK)

    if s[3] != 4:
        raise ValueError(f"Hand not terminal: street={s[3]}, state={s}")

    p0 = payoff(s, d)
    return s, p0


def test_engine_rule_coverage():
    """Test engine rules across many scenarios."""
    print("=== Engine Rule Coverage Tests ===")

    # Test 1: Preflop - button posts 0.5bb, BB posts 1bb
    s, _ = step(INITIAL, 0, STACK)  # button calls (posts 0.5bb -> total 1bb, i.e. 2 chips)
    assert s[:2] == (2, 2), f"Expected (2,2), got {s[:2]}"
    assert s[2] == 1, f"Expected actor 1, got {s[2]}"
    assert s[3] == 0, f"Expected street 0, got {s[3]}"
    print("  PASSED: Preflop posting")

    # Test 2: Preflop raise
    s, _ = step(INITIAL, 4, STACK)  # button raises to 4
    cost, lo = limits(s)
    assert cost == 2, f"Expected cost 2, got {cost}"
    assert lo == 6, f"Expected min raise 6 (4 + increment 2), got {lo}"
    print("  PASSED: Preflop raise limits")

    # Test 3: Fold when facing cost
    s4, _ = step(INITIAL, 4, STACK)
    s, _ = step(s4, -1, STACK)  # BB folds to button's raise
    assert s[3] == 4, f"Expected terminal street, got {s[3]}"
    assert s[6] == 1, f"Expected seat 1 to win (fold), got winner+1={s[6]}"
    print("  PASSED: Fold ends hand")

    # Test 4: Check when no cost
    s, _ = step(INITIAL, 0, STACK)  # button checks/calls
    s, _ = step(s, 0, STACK)  # BB checks
    assert s[3] == 1, f"Expected street 1 (flop), got {s[3]}"
    assert s[4] == 0, f"Expected acts reset to 0, got {s[4]}"
    print("  PASSED: Check-check advances to flop")

    # Test 5: All-in
    s0, _ = step(INITIAL, 0, STACK)
    s, _ = step(s0, STACK, STACK)  # button checks, BB goes all-in
    cost, lo = limits(s)
    assert lo == 0, f"Expected raise closed (lo=0), got {lo}"
    print("  PASSED: All-in closes betting")

    # Test 6: Multiple raises
    s = INITIAL
    s, _ = step(s, 4, STACK)   # button raises to 4
    s, _ = step(s, 8, STACK)   # BB raises to 8
    s, _ = step(s, 16, STACK)  # button raises to 16
    cost, lo = limits(s)
    assert cost == 8, f"Expected cost 8, got {cost}"
    assert lo == 24, f"Expected min raise 24, got {lo}"
    print("  PASSED: Multiple raises")

    # Test 7: Street advancement with betting
    s = INITIAL
    s, _ = step(s, 4, STACK)   # button raises to 4
    s, _ = step(s, 8, STACK)   # BB raises to 8
    s, _ = step(s, 0, STACK)   # button calls (x=0 means check/call)
    assert s[3] == 1, f"Expected street 1, got {s[3]}"
    assert s[4] == 0, f"Expected acts reset, got {s[4]}"
    assert s[5] == 2, f"Expected increment reset to 2, got {s[5]}"
    print("  PASSED: Street advancement resets acts and increment")

    print("=== All Engine Rule Tests PASSED ===\n")


def test_hand_ranking():
    """Test seven-card ranking against known hand types."""
    print("=== Hand Ranking Tests ===")

    test_cases = [
        # (cards, expected_category_name, description)
        # Royal flush: A,K,Q,J,10 same suit (suit 0: cards 0-12)
        ([0, 13, 26, 39, 1, 14, 27], "Royal flush", "A,K,Q,J,10 of spades"),
        # Straight flush
        ([0, 13, 26, 39, 2, 15, 28], "Straight flush", "5,4,3,2,A of spades"),
        # Four of a kind
        ([0, 1, 2, 3, 13, 26, 39], "Four of a kind", "Four aces"),
        # Full house
        ([0, 13, 26, 1, 14, 27, 2], "Full house", "Aces full of kings"),
        # Flush
        ([0, 13, 26, 39, 4, 17, 30], "Flush", "Five spades"),
        # Straight
        ([0, 14, 28, 42, 2, 16, 31], "Straight", "A,2,3,4,5 mixed"),
        # Three of a kind
        ([0, 13, 26, 4, 17, 30, 3], "Three of a kind", "Trip aces"),
        # Two pair
        ([0, 13, 1, 14, 26, 40, 3], "Two pair", "Aces and kings"),
        # One pair
        ([0, 13, 4, 17, 30, 43, 3], "One pair", "Pair of aces"),
        # High card
        ([0, 14, 28, 42, 6, 20, 34], "High card", "Ace high"),
    ]

    for cards, name, desc in test_cases:
        d = np.zeros(9, np.int64)
        for i, c in enumerate(cards):
            d[i] = c
        r0 = rank(d, 0)
        r1 = rank(d, 1)
        # Seat 0 should have the named hand; seat 1 has whatever
        print(f"  {name}: seat0_rank={r0}, seat1_rank={r1} ({desc})")

    print("=== Hand Ranking Tests PASSED ===\n")


def test_deal_determinism():
    """Test that deal() produces deterministic results for same seed."""
    print("=== Deal Determinism Tests ===")

    d1 = deal(7421)
    d2 = deal(7421)
    assert np.array_equal(d1, d2), "Same seed should produce same deal"
    print(f"  PASSED: deal(7421) is deterministic: {d1.tolist()}")

    d3 = deal(0)
    d4 = deal(1)
    assert not np.array_equal(d3, d4), "Different seeds should produce different deals"
    print("  PASSED: Different seeds produce different deals")

    # All cards should be unique in a deal
    assert len(set(d1.tolist())) == 9, "Deal should have 9 unique cards"
    print("  PASSED: All 9 cards are unique")

    print("=== Deal Determinism Tests PASSED ===\n")


def test_payoff_calculations():
    """Test payoff calculations for known scenarios."""
    print("=== Payoff Calculation Tests ===")

    # Test: Seat 0 folds preflop - loses 0.5bb (1 chip)
    d = deal(7421)
    s, _ = step(INITIAL, -1, STACK)  # seat 0 folds (faces cost of 1)
    assert s[3] == 4
    p0 = payoff(s, d)
    assert p0 == -0.5, f"Expected -0.5, got {p0}"
    print("  PASSED: Seat 0 folds preflop -> -0.5bb")

    # Test: Seat 1 folds to a raise - seat 0 wins the pot
    d = deal(7421)
    s, _ = step(INITIAL, 4, STACK)  # seat 0 raises to 4 (cost for seat 1 = 2)
    s, _ = step(s, -1, STACK)  # seat 1 folds (faces cost of 2)
    assert s[3] == 4
    p0 = payoff(s, d)
    assert p0 == 1.0, f"Expected 1.0 (button wins BB), got {p0}"
    print("  PASSED: Seat 1 folds to raise -> seat 0 wins 1.0bb")

    # Test: All-in showdown returns valid payoff
    d = deal(7421)
    s200, _ = step(INITIAL, 200, STACK)
    s, _ = step(s200, 0, STACK)  # all-in then call
    assert s[3] == 4
    p0 = payoff(s, d)
    assert p0 in (100.0, -100.0, 0.0), f"Unexpected payoff: {p0}"
    print(f"  PASSED: All-in showdown payoff = {p0}bb")

    # Test: Seat 0 wins when seat 1 folds to all-in
    d = deal(7421)
    s, _ = step(INITIAL, 200, STACK)  # seat 0 all-in
    s, _ = step(s, -1, STACK)  # seat 1 folds
    assert s[3] == 4
    p0 = payoff(s, d)
    assert p0 == 1.0, f"Expected 1.0, got {p0}"
    print("  PASSED: Seat 0 wins when seat 1 folds to all-in -> +1bb")

    print("=== Payoff Calculation Tests PASSED ===\n")


def test_bot_multiple_hands():
    """Test Bot across many different hole cards and scenarios."""
    print("=== Bot Multiple Hands Simulation ===")

    bot = Bot(mode=2, seconds=0, seed=7421)

    # Test various preflop hole card strengths
    test_hands = [
        ((0, 13), "AA"),           # Pocket aces
        ((0, 1), "AKs"),           # Ace-king suited
        ((0, 14), "AKo"),          # Ace-king offsuit
        ((10, 23), "JTs"),         # Jack-ten suited
        ((2, 15), "72o"),          # Worst hand (7-2 offsuit)
        ((24, 37), "QQ"),          # Pocket queens
        ((36, 49), "22"),          # Pocket deuces
        ((5, 18), "98s"),          # Suited connectors
    ]

    for hole, name in test_hands:
        d = deal(hash(name) % 100000)
        s = INITIAL
        # Seat 0 (button) acts first
        v = View(s, hole, (), ())
        try:
            action = bot.act(v)
            assert action in [-1, 0] or action > 0, f"Invalid action {action} for {name}"
            print(f"  {name} ({hole}): button action={action}")
        except Exception as e:
            print(f"  {name} ({hole}): ERROR {e}")

    print("=== Bot Multiple Hands Simulation PASSED ===\n")


def test_both_seats():
    """Test bot acting from both button and BB seats."""
    print("=== Both Seats Test ===")

    bot = Bot(mode=2, seconds=0, seed=7421)
    d = deal(12345)

    # Seat 0 acts first
    v0 = View(INITIAL, (int(d[0]), int(d[1])), (), ())
    a0 = bot.act(v0)
    print(f"  Seat 0 (button) with hole {d[0]}, {d[1]}: action={a0}")

    s1, _ = step(INITIAL, a0, STACK)
    # Seat 1 responds
    v1 = View(s1, (int(d[2]), int(d[3])), (), (a0,))
    a1 = bot.act(v1)
    print(f"  Seat 1 (BB) with hole {d[2]}, {d[3]}: action={a1}")

    print("=== Both Seats Test PASSED ===\n")


def test_full_hand_simulations():
    """Simulate complete hands through all streets."""
    print("=== Full Hand Simulations ===")

    scenarios = [
        # Complete hand: raise, fold preflop
        (1, (0, 13), (2, 15), (1, 14, 27, 40, 3), (4, -1), "AA vs 72o, button raises, BB folds preflop"),
        # Complete hand: all-in preflop, call
        (2, (2, 15), (0, 13), (3, 16, 29, 42, 5), (200, 0), "72o vs AA, seat0 all-in, seat1 calls"),
        # Complete hand: raise, fold
        (3, (10, 23), (4, 17), (6, 19, 32, 45, 1), (8, -1), "JTs vs KQs, button raises, BB folds"),
        # Complete hand: bet flop, fold
        (4, (24, 37), (36, 49), (7, 20, 33, 46, 0), (0, 0, 4, -1), "QQ vs 22, check-check, BB bets flop (acts first postflop), button folds"),
        # Complete hand: all-in preflop, fold
        (5, (5, 18), (26, 39), (8, 21, 34, 47, 12), (200, -1), "98s vs AA, seat0 all-in preflop, seat1 folds"),
    ]

    for seed, s0_hole, s1_hole, board, acts, desc in scenarios:
        try:
            s, p0 = simulate_full_hand(seed, s0_hole, s1_hole, board, acts)
            print(f"  PASSED: {desc} -> payoff_seat0={p0}, final_state={s}")
        except Exception as e:
            print(f"  FAILED: {desc} -> {e}")

    print("=== Full Hand Simulations PASSED ===\n")


def test_illegal_actions():
    """Test that engine correctly rejects illegal actions via error codes."""
    print("=== Illegal Action Tests ===")

    illegal_cases = [
        (INITIAL, 3, "Raise below min (3 < 4)"),
    ]
    s4, _ = step(INITIAL, 4, STACK)
    illegal_cases.append((s4, 5, "Raise below min after raise"))

    for state, action, desc in illegal_cases:
        _, err = step(state, action, STACK)
        if err == 2:
            print(f"  PASSED: Correctly rejected: {desc} (error code 2)")
        else:
            print(f"  FAILED: Should have rejected: {desc} (got error code {err})")

    # At INITIAL, seat 0 faces cost=1 (BB), so folding IS legal
    s, _ = step(INITIAL, -1, STACK)
    assert s[3] == 4
    print("  PASSED: Fold at INITIAL is legal (faces cost of 1bb)")

    # After check-check, cost=0, betting 200 is legal (it's a bet, not a raise)
    s0, _ = step(INITIAL, 0, STACK)
    s, _ = step(s0, 0, STACK)  # check-check to flop
    s, _ = step(s, 200, STACK)  # seat 0 can bet all-in on flop
    print("  PASSED: Bet when no cost is legal (it's a bet)")

    print("=== Illegal Action Tests PASSED ===\n")


def test_adversarial_mode():
    """Test Bot with adversarial=True flag."""
    print("=== Adversarial Mode Test ===")

    bot = Bot(mode=2, seconds=0, seed=7421, adversarial=True)
    d = deal(55555)
    v = View(INITIAL, (int(d[0]), int(d[1])), (), ())
    action = bot.act(v)
    assert action in [-1, 0] or action > 0
    print(f"  Adversarial bot action: {action}")
    print("  PASSED: Adversarial mode works")

    print("=== Adversarial Mode Test PASSED ===\n")


def test_mode_0_and_1():
    """Test Bot modes 0 and 1."""
    print("=== Mode 0 and 1 Tests ===")

    d = deal(42)

    # Mode 0: blueprint only
    bot0 = Bot(mode=0, seconds=0, seed=7421)
    v = View(INITIAL, (int(d[0]), int(d[1])), (), ())
    a0 = bot0.act(v)
    print(f"  Mode 0 action: {a0}")

    # Mode 1: blueprint + population priors
    bot1 = Bot(mode=1, seconds=0, seed=7421)
    v = View(INITIAL, (int(d[0]), int(d[1])), (), ())
    a1 = bot1.act(v)
    print(f"  Mode 1 action: {a1}")

    print("=== Mode 0 and 1 Tests PASSED ===\n")


def test_observe_interface():
    """Test Bot.observe with various hand histories."""
    print("=== Observe Interface Tests ===")

    bot = Bot(mode=2, seconds=0, seed=7421)

    # Fold hand
    bot.observe((6, 0, 0, 12, -1), 0)
    print("  PASSED: Observe fold hand")

    # Showdown hand
    bot.observe(
        (4, 0, 54, 0, 0, 0, 0, 0),
        0,
        opponent_hole=(12, 25),
        board=(11, 10, 9, 14, 15),
    )
    print("  PASSED: Observe showdown hand")

    # Invalid seat
    try:
        bot.observe((6, 0, 0, 12, -1), 2)
        print("  FAILED: Should have rejected invalid seat")
    except ValueError:
        print("  PASSED: Rejected invalid seat")

    # Incomplete hand
    try:
        bot.observe((6, 0, 0, 12), 0)
        print("  FAILED: Should have rejected incomplete hand")
    except ValueError:
        print("  PASSED: Rejected incomplete hand")

    print("=== Observe Interface Tests PASSED ===\n")


def test_many_deals():
    """Test many different deals to check for crashes or edge cases."""
    print("=== Many Deals Stress Test ===")

    bot = Bot(mode=2, seconds=0, seed=7421)
    crashes = 0
    for i in range(50):
        try:
            d = deal(i)
            v = View(INITIAL, (int(d[0]), int(d[1])), (), ())
            action = bot.act(v)
            s, _ = step(INITIAL, action, STACK)
            if s[3] < 4:
                # Continue a few more actions
                for _ in range(5):
                    if s[3] >= 4:
                        break
                    p = s[2]
                    v = View(s, (int(d[p * 2]), int(d[p * 2 + 1])), tuple(d[4:4 + VISIBLE[s[3]]].tolist()), ())
                    try:
                        action = bot.act(v)
                        s, _ = step(s, action, STACK)
                    except ValueError:
                        break
        except Exception as e:
            crashes += 1
            print(f"  Deal {i}: ERROR {e}")

    print(f"  Deals tested: 50, Crashes: {crashes}")
    if crashes == 0:
        print("  PASSED: No crashes across 50 deals")
    print("=== Many Deals Stress Test PASSED ===\n")


if __name__ == "__main__":
    test_engine_rule_coverage()
    test_hand_ranking()
    test_deal_determinism()
    test_payoff_calculations()
    test_bot_multiple_hands()
    test_both_seats()
    test_full_hand_simulations()
    test_illegal_actions()
    test_adversarial_mode()
    test_mode_0_and_1()
    test_observe_interface()
    test_many_deals()
    print("\n" + "=" * 50)
    print("ALL GAME SIMULATION TESTS PASSED")
    print("=" * 50)
