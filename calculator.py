import math

def combinations(n, k):
    """
    Calculate combinations (n choose k).
    """
    if k < 0 or k > n:
        return 0
    return math.comb(n, k)

def calculate_single_group_stats(deck_size, group_size, hand_size):
    """
    Calculate hypergeometric draw probabilities for a single group.
    Returns probabilities for at least 1, at least 2, and exactly 0 cards.
    """
    if deck_size <= 0 or hand_size <= 0:
        return {"at_least_1": 0.0, "at_least_2": 0.0, "exactly_0": 0.0}

    total_combinations = combinations(deck_size, hand_size)
    if total_combinations == 0:
        return {"at_least_1": 0.0, "at_least_2": 0.0, "exactly_0": 0.0}

    # Probability of drawing exactly i cards
    def prob_exact(i):
        ways = combinations(group_size, i) * combinations(deck_size - group_size, hand_size - i)
        return ways / total_combinations

    p0 = prob_exact(0)
    p1 = prob_exact(1)
    
    exactly_0 = p0
    at_least_1 = 1.0 - p0
    at_least_2 = 1.0 - p0 - p1

    return {
        "exactly_0": max(0.0, min(1.0, exactly_0)),
        "at_least_1": max(0.0, min(1.0, at_least_1)),
        "at_least_2": max(0.0, min(1.0, at_least_2))
    }

def get_deck_group_counts(deck_cards, group_dict):
    """
    Counts how many cards in the deck match the group criteria,
    respecting the configured maximum copies per card.
    """
    counted = {}
    total = 0
    for card in deck_cards:
        allowed = group_dict.get(card, 0)
        already_counted = counted.get(card, 0)
        if already_counted < allowed:
            total += 1
            counted[card] = already_counted + 1
    return total
