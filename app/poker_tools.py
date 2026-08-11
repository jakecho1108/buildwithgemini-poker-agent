import datetime
import io
import json
import random
import os
from google.cloud import firestore, storage
from google.adk.tools.tool_context import ToolContext
from PIL import Image, ImageDraw, ImageFont

PROJECT_ID = "qwiklabs-gcp-04-4629a299dea0"
BUCKET_NAME = "poker-agent-media-qwiklabs-gcp-04-4629a299dea0"

RANKS = "23456789TJQKA"
SUITS = "shdc"  # spades, hearts, diamonds, clubs

def _get_firestore_client() -> firestore.Client:
    return firestore.Client(project=PROJECT_ID)

def _get_storage_client() -> storage.Client:
    return storage.Client(project=PROJECT_ID)


def configure_practice_session(
    position: str = "button",
    street: str = "flop",
    scenario: str = "heads_up",
    bankroll_amount: float = 500.0,
    bankroll_category: str = "medium",
) -> str:
    """Configures the practice mode preferences for the poker coaching session.

    Args:
        position: Practice position ('button', 'small_blind', 'big_blind', 'cutoff', 'under_the_gun').
        street: Practice street ('preflop', 'flop', 'turn', 'river').
        scenario: Table scenario ('heads_up', 'multiway_3player', 'full_ring').
        bankroll_amount: Current practice bankroll in dollars/chips.
        bankroll_category: Bankroll level ('low', 'medium', 'high', 'tournament_short_stack').

    Returns:
        JSON string confirming configured practice filters.
    """
    config = {
        "position": position.lower(),
        "street": street.lower(),
        "scenario": scenario.lower(),
        "bankroll_amount": bankroll_amount,
        "bankroll_category": bankroll_category.lower(),
        "status": "active",
        "configured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    return json.dumps(config, indent=2)


def _eval_5card(cards):
    """Simple 5-card evaluation rank score for Monte Carlo comparison."""
    # cards is list of tuples (rank_val 0-12, suit_char)
    ranks = sorted([c[0] for c in cards], reverse=True)
    suits = [c[1] for c in cards]
    is_flush = len(set(suits)) == 1
    
    # Check straight
    unique_ranks = sorted(list(set(ranks)), reverse=True)
    is_straight = False
    straight_high = 0
    if len(unique_ranks) == 5:
        if unique_ranks[0] - unique_ranks[4] == 4:
            is_straight = True
            straight_high = unique_ranks[0]
        elif unique_ranks == [12, 3, 2, 1, 0]: # A, 5, 4, 3, 2
            is_straight = True
            straight_high = 3

    counts = {r: ranks.count(r) for r in set(ranks)}
    count_freq = sorted(counts.values(), reverse=True)
    
    if is_straight and is_flush:
        return (8, straight_high)
    if count_freq == [4, 1]:
        four_r = [r for r, c in counts.items() if c == 4][0]
        kicker = [r for r, c in counts.items() if c == 1][0]
        return (7, four_r, kicker)
    if count_freq == [3, 2]:
        three_r = [r for r, c in counts.items() if c == 3][0]
        pair_r = [r for r, c in counts.items() if c == 2][0]
        return (6, three_r, pair_r)
    if is_flush:
        return (5, ranks)
    if is_straight:
        return (4, straight_high)
    if count_freq == [3, 1, 1]:
        three_r = [r for r, c in counts.items() if c == 3][0]
        kickers = sorted([r for r, c in counts.items() if c == 1], reverse=True)
        return (3, three_r, kickers)
    if count_freq == [2, 2, 1]:
        pairs = sorted([r for r, c in counts.items() if c == 2], reverse=True)
        kicker = [r for r, c in counts.items() if c == 1][0]
        return (2, pairs, kicker)
    if count_freq == [2, 1, 1, 1]:
        pair_r = [r for r, c in counts.items() if c == 2][0]
        kickers = sorted([r for r, c in counts.items() if c == 1], reverse=True)
        return (1, pair_r, kickers)
    return (0, ranks)


def _eval_best_7card(cards_7):
    """Best 5-card combination out of 7 cards."""
    from itertools import combinations
    best = None
    for comb in combinations(cards_7, 5):
        score = _eval_5card(comb)
        if best is None or score > best:
            best = score
    return best


def _parse_card(card_str):
    c = card_str.strip()
    rank_char = c[:-1].upper()
    if rank_char == "10":
        rank_char = "T"
    suit_char = c[-1].lower()
    r_val = RANKS.index(rank_char)
    return (r_val, suit_char)


def calculate_pot_odds_and_equity(
    hole_cards: list[str],
    community_cards: list[str],
    pot_size: float,
    bet_to_call: float,
    num_opponents: int = 1,
    position: str = "button",
    street: str = "flop",
    bankroll_amount: float = 500.0,
    iterations: int = 800,
) -> str:
    """Calculates win equity, pot odds, EV, and strategic advice tailored to position, street, and bankroll.

    Args:
        hole_cards: List of player's 2 hole cards (e.g. ['As', 'Ks'] or ['10h', 'Jh']).
        community_cards: List of 0, 3, 4, or 5 community cards (e.g. ['Js', '10s', '2d']).
        pot_size: Current pot size in chips/dollars before the bet to call.
        bet_to_call: Amount player must call to stay in the hand.
        num_opponents: Number of active opponents in the hand (1 for heads-up).
        position: Player's position ('button', 'small_blind', 'big_blind', 'cutoff', 'under_the_gun').
        street: Current street ('preflop', 'flop', 'turn', 'river').
        bankroll_amount: Current practice bankroll in dollars/chips.
        iterations: Number of Monte Carlo simulations (default 800).

    Returns:
        JSON formatted breakdown of Equity %, Pot Odds %, Expected Value (EV), and Strategic Guidance.
    """
    try:
        player_cards = [_parse_card(c) for c in hole_cards]
        board_cards = [_parse_card(c) for c in community_cards]
    except Exception as e:
        return json.dumps({"error": f"Invalid card notation: {e}. Example valid notation: ['As', 'Ks'], ['10h', 'Jd']"})

    full_deck = [(r, s) for r in range(13) for s in SUITS]
    used_cards = set(player_cards + board_cards)
    remaining_deck = [c for c in full_deck if c not in used_cards]

    wins = 0
    ties = 0

    for _ in range(iterations):
        deck_sample = random.sample(remaining_deck, len(remaining_deck))
        
        # Deal opponents hole cards
        opp_cards_list = []
        idx = 0
        for _ in range(num_opponents):
            opp_cards_list.append([deck_sample[idx], deck_sample[idx+1]])
            idx += 2
            
        # Deal remaining community cards
        needed_community = 5 - len(board_cards)
        sim_board = board_cards + deck_sample[idx:idx+needed_community]

        player_best = _eval_best_7card(player_cards + sim_board)
        opp_bests = [_eval_best_7card(opp + sim_board) for opp in opp_cards_list]
        max_opp = max(opp_bests)

        if player_best > max_opp:
            wins += 1
        elif player_best == max_opp:
            ties += 0.5

    equity_pct = round(((wins + ties) / iterations) * 100, 1)

    total_pot_after_call = pot_size + (bet_to_call * 2)
    pot_odds_pct = round((bet_to_call / (pot_size + bet_to_call)) * 100, 1) if bet_to_call > 0 else 0.0

    # EV calculation: EV = (Equity * Total Pot) - Bet
    ev = round(((equity_pct / 100.0) * (pot_size + bet_to_call)) - ((1 - (equity_pct / 100.0)) * bet_to_call), 2)

    # Stack-to-Pot Ratio / Bankroll Context Analysis
    spr = round(bankroll_amount / max(pot_size, 1.0), 2)
    bankroll_risk = "High Risk" if (bet_to_call / max(bankroll_amount, 1.0)) > 0.15 else "Managed Risk"

    # Action recommendation logic
    if equity_pct > pot_odds_pct + 10:
        recommendation = "STRONG CALL / RAISE (High Positive EV)"
    elif equity_pct >= pot_odds_pct:
        recommendation = "MARGINAL CALL (Positive EV)"
    else:
        recommendation = "FOLD (Negative EV against Pot Odds)"

    position_notes = {
        "button": "In Position (BTN) — You act last on all post-flop streets, giving maximum positional advantage.",
        "small_blind": "Out of Position (SB) — Tighten range; acting first post-flop increases risk.",
        "big_blind": "Defending Position (BB) — You receive a discount on call price due to posted blind.",
        "cutoff": "Late Position (CO) — High stealing and aggressive frequency potential.",
        "under_the_gun": "Early Position (UTG) — First to act preflop; play tight, high-value ranges only.",
    }

    result = {
        "equity_percentage": f"{equity_pct}%",
        "pot_odds_percentage": f"{pot_odds_pct}%",
        "expected_value_ev": f"${ev}",
        "recommendation": recommendation,
        "context": {
            "position": position.upper(),
            "positional_advantage": position_notes.get(position.lower(), "Standard position."),
            "street": street.upper(),
            "scenario": "Heads-Up" if num_opponents == 1 else f"Multiway ({num_opponents + 1} players)",
            "bankroll": f"${bankroll_amount}",
            "bankroll_risk_assessment": bankroll_risk,
            "stack_to_pot_ratio_spr": spr,
        },
    }
    return json.dumps(result, indent=2)


def generate_hand_recap_image(
    hole_cards: list[str],
    community_cards: list[str],
    pot_size: float,
    equity_pct: float,
    position: str = "button",
    street: str = "flop",
    action_summary: str = "Call $50",
) -> str:
    """Generates a visual poker table hand recap image, uploads to GCS, and returns public URL.

    Args:
        hole_cards: Player's 2 hole cards (e.g. ['As', 'Ks']).
        community_cards: Active community cards (e.g. ['Js', '10s', '2d']).
        pot_size: Current pot size in dollars/chips.
        equity_pct: Calculated win equity percentage (e.g. 48.5).
        position: Player position (e.g. 'button', 'small_blind').
        street: Current street (e.g. 'flop', 'turn', 'river').
        action_summary: Brief action summary (e.g. 'Hero calls $50').

    Returns:
        Public image URL of the generated hand recap graphic.
    """
    width, height = 700, 360
    img = Image.new("RGB", (width, height), color=(20, 80, 45))  # Green felt
    draw = ImageDraw.Draw(img)

    # Draw Header Banner
    draw.rectangle([(0, 0), (width, 50)], fill=(15, 30, 20))
    draw.text((20, 12), f"TEXAS HOLD'EM HAND RECAP — {position.upper()} ({street.upper()})", fill=(255, 215, 0))

    # Helper to draw a single playing card
    def draw_card(x, y, card_str):
        draw.rectangle([(x, y), (x + 65, y + 95)], fill=(250, 250, 250), outline=(0, 0, 0), width=2)
        rank = card_str[:-1]
        suit = card_str[-1].lower()
        color = (200, 0, 0) if suit in ("h", "d") else (10, 10, 10)
        suit_sym = {"s": "♠", "h": "♥", "d": "♦", "c": "♣"}.get(suit, suit)
        draw.text((x + 8, y + 8), f"{rank}\n{suit_sym}", fill=color)

    # Draw Hole Cards Section
    draw.text((30, 65), "HERO HOLE CARDS:", fill=(255, 255, 255))
    x_offset = 30
    for card in hole_cards:
        draw_card(x_offset, 90, card)
        x_offset += 75

    # Draw Community Cards Section
    draw.text((220, 65), "COMMUNITY BOARD:", fill=(255, 255, 255))
    x_offset = 220
    for card in community_cards:
        draw_card(x_offset, 90, card)
        x_offset += 75

    # Draw Metrics & Stats Box
    draw.rectangle([(30, 210), (670, 330)], fill=(30, 45, 35), outline=(255, 215, 0), width=2)
    draw.text((50, 225), f"POT SIZE: ${pot_size:.2f}", fill=(255, 255, 255))
    draw.text((250, 225), f"WIN EQUITY: {equity_pct}%", fill=(0, 255, 120))
    draw.text((470, 225), f"ACTION: {action_summary}", fill=(255, 215, 0))

    draw.text((50, 265), f"POSITION: {position.upper()}", fill=(200, 220, 255))
    draw.text((250, 265), f"STREET: {street.upper()}", fill=(200, 220, 255))
    draw.text((50, 295), f"REC: {'POSITIVE EV DECISION' if equity_pct > 33 else 'CAUTION / FOLD ZONE'}", fill=(255, 180, 180))

    # Save to buffer and upload to GCS
    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=90)
    buffer.seek(0)

    filename = f"hand_recap_{random.randint(100000, 999999)}.jpg"
    storage_client = _get_storage_client()
    bucket = storage_client.bucket(BUCKET_NAME)
    blob = bucket.blob(filename)
    blob.upload_from_file(buffer, content_type="image/jpeg")

    public_url = f"https://storage.googleapis.com/{BUCKET_NAME}/{filename}"
    return public_url


def analyze_player_tendencies(
    player_id: str = "user_hero",
    position_filter: str = None,
    street_filter: str = None,
    heads_up_only: bool = False,
) -> str:
    """Analyzes historical poker hands from Firestore to derive player style & positional tendencies.

    Args:
        player_id: Player identifier to analyze.
        position_filter: Optional position filter ('button', 'small_blind', 'big_blind', etc.).
        street_filter: Optional street filter ('preflop', 'flop', 'turn', 'river').
        heads_up_only: If True, only analyzes heads-up hands.

    Returns:
        JSON string summarizing player tendencies, aggression rate, fold frequency, and practice advice.
    """
    db = _get_firestore_client()
    query = db.collection("poker_hands").where("player_id", "==", player_id)
    docs = query.stream()
    hands = [doc.to_dict() for doc in docs]

    if position_filter:
        hands = [h for h in hands if h.get("position", "").lower() == position_filter.lower()]
    if street_filter:
        hands = [h for h in hands if h.get("street", "").lower() == street_filter.lower()]

    if not hands:
        return json.dumps({
            "message": f"No hand records matching filters (position={position_filter}, street={street_filter}).",
            "total_hands_analyzed": 0,
            "recommendation": "Play and record more hands in practice mode to generate detailed tendencies."
        }, indent=2)

    total_hands = len(hands)
    raises = sum(1 for h in hands if "raise" in h.get("action_taken", "").lower())
    folds = sum(1 for h in hands if "fold" in h.get("action_taken", "").lower())
    calls = sum(1 for h in hands if "call" in h.get("action_taken", "").lower())

    aggression_pct = round((raises / max(total_hands, 1)) * 100, 1)
    fold_pct = round((folds / max(total_hands, 1)) * 100, 1)
    call_pct = round((calls / max(total_hands, 1)) * 100, 1)

    style = "Tight Passive"
    if aggression_pct > 40:
        style = "Aggressive / LAG (Loose Aggressive)" if call_pct > 25 else "TAG (Tight Aggressive)"
    elif fold_pct > 50:
        style = "Nit / Overly Fold Passive"

    return json.dumps({
        "player_id": player_id,
        "total_hands_analyzed": total_hands,
        "tendencies": {
            "style_classification": style,
            "raise_percentage": f"{aggression_pct}%",
            "call_percentage": f"{call_pct}%",
            "fold_percentage": f"{fold_pct}%",
        },
        "filters_applied": {
            "position": position_filter or "All Positions",
            "street": street_filter or "All Streets",
            "heads_up_only": heads_up_only,
        },
        "coaching_advice": f"Your current profile shows a {style} approach. Practice increasing aggression on late positions (BTN/CO) when pot odds are favorable.",
    }, indent=2)


def save_poker_hand(
    hand_id: str,
    hole_cards: list[str],
    community_cards: list[str],
    pot_size: float,
    action_taken: str,
    notes: str,
    position: str = "button",
    street: str = "flop",
    bankroll_amount: float = 500.0,
    player_id: str = "user_hero",
) -> str:
    """Saves or updates a poker hand record in Firestore with positional and bankroll metadata.

    Args:
        hand_id: Unique hand ID (e.g. 'hand_004').
        hole_cards: Player hole cards (e.g. ['As', 'Kd']).
        community_cards: Community cards (e.g. ['Js', '10s', '2d']).
        pot_size: Pot size in chips/dollars.
        action_taken: Action taken (e.g. 'Call $50').
        notes: Strategic reasoning notes.
        position: Player position ('button', 'small_blind', 'big_blind', etc.).
        street: Hand street ('preflop', 'flop', 'turn', 'river').
        bankroll_amount: Practice bankroll at time of hand.
        player_id: Player identifier (default 'user_hero').

    Returns:
        Confirmation message upon saving.
    """
    db = _get_firestore_client()
    doc_ref = db.collection("poker_hands").document(hand_id)
    payload = {
        "hand_id": hand_id,
        "player_id": player_id,
        "hole_cards": hole_cards,
        "community_cards": community_cards,
        "pot_size": pot_size,
        "action_taken": action_taken,
        "notes": notes,
        "position": position.lower(),
        "street": street.lower(),
        "bankroll_amount": bankroll_amount,
        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    doc_ref.set(payload)
    return f"Successfully saved poker hand {hand_id} (Position: {position.upper()}, Street: {street.upper()}) to Firestore."


def get_poker_hand_history(player_id: str = "user_hero", limit: int = 5) -> str:
    """Retrieves recent poker hand history records from Firestore for a given player.

    Args:
        player_id: Identifier for the player (defaults to 'user_hero').
        limit: Maximum number of hand records to retrieve (defaults to 5).

    Returns:
        JSON string containing the list of retrieved hand records.
    """
    db = _get_firestore_client()
    query = (
        db.collection("poker_hands")
        .where("player_id", "==", player_id)
        .limit(limit)
    )
    docs = query.stream()
    hands = [doc.to_dict() for doc in docs]
    if not hands:
        return f"No poker hand records found for player_id: {player_id}."
    return json.dumps(hands, indent=2)


RAG_CORPUS_NAME = "projects/qwiklabs-gcp-04-4629a299dea0/locations/us-central1/ragCorpora/7370184770656927744"


def consult_poker_strategy_guide(query: str) -> str:
    """Searches the grounded Texas Hold'em Poker Strategy & Odds Guide corpus for answers.

    Args:
        query: Strategy question, hand ranking, out calculation, or pot odds rule to look up.

    Returns:
        Relevant passages retrieved from the strategy guide corpus.
    """
    import vertexai
    from vertexai.preview import rag

    try:
        vertexai.init(project=PROJECT_ID, location="us-central1")
        resp = rag.retrieval_query(
            text=query,
            rag_resources=[rag.RagResource(rag_corpus=RAG_CORPUS_NAME)],
            rag_retrieval_config=rag.RagRetrievalConfig(top_k=3),
        )
        contexts = getattr(resp.contexts, "contexts", [])
        passages = [c.text.strip() for c in contexts if getattr(c, "text", "").strip()]
        return "\n\n---\n\n".join(passages) or "No relevant strategy passage found in grounded corpus."
    except Exception as e:
        return f"Strategy retrieval note: {e}"


async def generate_poker_asset_image(
    prompt: str,
    tool_context: ToolContext = None,
) -> str:
    """Generates a custom poker asset image (e.g. custom chip design, card back art, felt theme, championship trophy)
    using gemini-3.1-flash-lite-image in the global region.

    Saves the generated image bytes as an artifact for the Playground's Artifacts panel and uploads
    directly to public Cloud Storage, returning its public HTTPS URL.

    Args:
        prompt: Description of the poker asset to generate (e.g. 'A sleek $5,000 golden poker chip with spade engravings').
        tool_context: ADK ToolContext injected automatically by the runner.

    Returns:
        The public HTTPS URL of the generated image (https://storage.googleapis.com/.../...).
    """
    from google import genai
    from google.genai import types

    bucket_name = "poker-agent-media-qwiklabs-gcp-04-4629a299dea0"

    client = genai.Client(vertexai=True, project=PROJECT_ID, location="global")
    response = client.models.generate_content(
        model="gemini-3.1-flash-lite-image",
        contents=f"High quality poker asset: {prompt}",
    )

    part = response.candidates[0].content.parts[0]
    image_bytes = part.inline_data.data
    mime_type = part.inline_data.mime_type or "image/jpeg"
    ext = "png" if "png" in mime_type else "jpg"

    filename = f"poker_asset_{random.randint(100000, 999999)}.{ext}"

    # (1) Save artifact with tool_context.save_artifact for Playground Artifacts panel
    if tool_context is not None:
        try:
            artifact_part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
            await tool_context.save_artifact(filename=filename, artifact=artifact_part)
        except Exception as e:
            print(f"ToolContext artifact save note: {e}")

    # (2) Upload directly to public Cloud Storage bucket (hardcoded string) and return public HTTPS URL
    storage_client = storage.Client(project=PROJECT_ID)
    bucket = storage_client.bucket(bucket_name)
    blob = bucket.blob(filename)
    blob.upload_from_string(image_bytes, content_type=mime_type)

    public_url = f"https://storage.googleapis.com/{bucket_name}/{filename}"
    return public_url


