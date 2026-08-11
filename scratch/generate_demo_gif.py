import os
from PIL import Image, ImageDraw, ImageFont

# Canvas dimensions
WIDTH, HEIGHT = 800, 480

BG_DARK = (15, 23, 42)
CARD_BG = (30, 41, 59)
GOLD = (245, 158, 11)
GREEN = (16, 185, 129)
RED = (239, 68, 68)
BORDER = (51, 65, 85)
WHITE = (248, 250, 252)
MUTED = (148, 163, 184)
FELT_DARK = (2, 44, 34)
FELT_LIGHT = (6, 95, 70)

def draw_header(draw, font_bold, font_sm):
    draw.rectangle([0, 0, WIDTH, 40], fill=(9, 13, 22))
    draw.text((20, 10), "♠️ Texas Hold'em Habit Trainer", fill=GOLD, font=font_bold)
    draw.text((WIDTH - 180, 12), "BTN | FLOP | Situation #1", fill=WHITE, font=font_sm)

def draw_table(draw, pot_val, hero_cards, board_cards, opp_action="Opponent Action: Lead Bet $80", font_bold=None, font_sm=None):
    # Table felt
    draw.ellipse([100, 50, 700, 230], fill=FELT_DARK, outline=(120, 53, 15), width=8)
    
    # Banner
    draw.rectangle([250, 58, 550, 80], fill=(60, 20, 20), outline=RED)
    draw.text((270, 62), opp_action, fill=(252, 165, 165), font=font_sm)

    # Pot badge
    draw.rectangle([340, 90, 460, 112], fill=(0, 0, 0), outline=GOLD, width=2)
    draw.text((355, 94), f"💰 Pot: ${pot_val}", fill=GOLD, font=font_sm)

    # Board cards
    x_start = 320
    for c in board_cards:
        draw.rectangle([x_start, 120, x_start + 32, 165], fill=(255, 255, 255), outline=(203, 213, 225), width=2)
        txt_col = RED if ('s' in c or 'h' in c or 'd' in c) and ('h' in c or 'd' in c) else (0, 0, 0)
        draw.text((x_start + 4, 125), c, fill=txt_col, font=font_sm)
        x_start += 38

    # Hero cards (bottom seat)
    x_hero = 360
    for c in hero_cards:
        draw.rectangle([x_hero, 180, x_hero + 32, 225], fill=(255, 255, 255), outline=(203, 213, 225), width=2)
        txt_col = RED if 'h' in c or 'd' in c else (0, 0, 0)
        draw.text((x_hero + 4, 185), c, fill=txt_col, font=font_sm)
        x_hero += 38

    # Hero bankroll
    draw.rectangle([240, 190, 340, 215], fill=(15, 23, 42), outline=BORDER)
    draw.text((250, 195), "You: $1,400", fill=WHITE, font=font_sm)

def draw_controls(draw, active_btn="", font_bold=None):
    draw.rectangle([0, 240, WIDTH, 290], fill=(9, 13, 22))
    
    # Fold
    col = (180, 30, 30) if active_btn == "fold" else RED
    draw.rectangle([20, 250, 180, 280], fill=col)
    draw.text((50, 258), "❌ Fold", fill=WHITE, font=font_bold)

    # Call
    col = (10, 140, 90) if active_btn == "call" else GREEN
    draw.rectangle([200, 250, 380, 280], fill=col)
    draw.text((230, 258), "🤝 Call $80", fill=WHITE, font=font_bold)

    # Raise
    col = (200, 130, 10) if active_btn == "raise" else GOLD
    draw.rectangle([400, 250, 580, 280], fill=col)
    draw.text((430, 258), "🚀 Raise 3x", fill=(0, 0, 0), font=font_bold)

    # Next
    col = (139, 92, 246) if active_btn == "next" else (80, 50, 150)
    draw.rectangle([600, 250, 780, 280], fill=col)
    draw.text((620, 258), "🎲 Next", fill=WHITE, font=font_bold)

def draw_chat(draw, messages, font_sm):
    draw.rectangle([0, 290, WIDTH, HEIGHT], fill=BG_DARK)
    y = 300
    for sender, msg in messages:
        if sender == "user":
            draw.rectangle([300, y, 780, y + 32], fill=(59, 130, 246))
            draw.text((310, y + 8), msg, fill=WHITE, font=font_sm)
            y += 40
        else:
            draw.rectangle([20, y, 760, y + 50], fill=CARD_BG, outline=BORDER)
            draw.text((30, y + 8), msg[:90], fill=WHITE, font=font_sm)
            if len(msg) > 90:
                draw.text((30, y + 26), msg[90:], fill=MUTED, font=font_sm)
            y += 60

def make_frame(step_type):
    img = Image.new("RGB", (WIDTH, HEIGHT), BG_DARK)
    draw = ImageDraw.Draw(img)
    try:
        font_bold = ImageFont.load_default()
        font_sm = ImageFont.load_default()
    except Exception:
        font_bold = font_sm = None

    draw_header(draw, font_bold, font_sm)

    if step_type == 1:
        draw_table(draw, "200", ["As", "Ks"], ["Qs", "10s", "4d"], "Opponent Action: Lead Bet $80", font_bold, font_sm)
        draw_controls(draw, "", font_bold)
        draw_chat(draw, [("agent", "Scenario #1: You hold A♠ K♠ on BTN with Q♠ 10♠ 4♦ flop. What is your move?")], font_sm)
    elif step_type == 2:
        draw_table(draw, "200", ["As", "Ks"], ["Qs", "10s", "4d"], "Opponent Action: Lead Bet $80", font_bold, font_sm)
        draw_controls(draw, "raise", font_bold)
        draw_chat(draw, [
            ("agent", "Scenario #1: You hold A♠ K♠ on BTN with Q♠ 10♠ 4♦ flop."),
            ("user", "Action: Raise / Bet 3x")
        ], font_sm)
    elif step_type == 3:
        draw_table(draw, "200", ["As", "Ks"], ["Qs", "10s", "4d"], "Opponent Action: Lead Bet $80", font_bold, font_sm)
        draw_controls(draw, "next", font_bold)
        draw_chat(draw, [
            ("user", "Action: Raise / Bet 3x"),
            ("agent", "✅ CORRECT DECISION: Raising with A♠ K♠ in BTN position on Q♠ 10♠ 4♦ extracts maximum value, builds EV, and protects against opponent draws!")
        ], font_sm)
    elif step_type == 4:
        draw_table(draw, "320", ["7c", "2h"], ["Kd", "9s", "3c"], "Opponent Action: CHECK-RAISED You to $280!", font_bold, font_sm)
        draw_controls(draw, "", font_bold)
        draw_chat(draw, [
            ("agent", "Scenario #2: Opponent CHECK-RAISED to $280! Holding [7♣ 2♥] on [K♦ 9♠ 3♣].")
        ], font_sm)
    elif step_type == 5:
        draw_table(draw, "320", ["7c", "2h"], ["Kd", "9s", "3c"], "Opponent Action: CHECK-RAISED You to $280!", font_bold, font_sm)
        draw_controls(draw, "fold", font_bold)
        draw_chat(draw, [
            ("user", "Action: Fold"),
            ("agent", "✅ CORRECT DECISION: Excellent fold! Folding 7♣ 2♥ to opponent's heavy check-raise prevents paying off bets with low equity.")
        ], font_sm)

    return img

frames = [
    make_frame(1), make_frame(1),
    make_frame(2),
    make_frame(3), make_frame(3), make_frame(3),
    make_frame(4), make_frame(4),
    make_frame(5), make_frame(5), make_frame(5)
]

output_path = "/home/user/build-with-gemini/poker-agent/demo.gif"
frames[0].save(
    output_path,
    save_all=True,
    append_images=frames[1:],
    duration=1000,
    loop=0
)
print(f"Generated demo.gif at {output_path}")
