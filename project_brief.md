# My agent: Texas Hold'em Poker Agent
One-liner: A conversational poker coach and opponent agent that helps poker players analyze hand execution, compute pot odds & win equity, and track play style across hands.

Tool coverage:
- Memory: Remembers player tendencies (aggressive/passive, fold-to-3bet frequency), bankroll/chip stack history, and hand summaries across sessions.
- Tools: Card dealing (`start_new_hand`, `deal_community_cards`), hand ranking (`evaluate_hand`), equity & pot odds calculator (`calculate_equity`), and action logger (`record_action`).
- Catalog/UI: Board state summaries, hand history logs, and player chip stack tables.
- Image gen: Visual board/table state overview or hand recap graphics.
- Sandbox: Expected Value (EV) math and Monte Carlo poker equity calculations.

Core rails (everyone): memory, tools, eval, deploy, frontend
My stretch menu (pick later): A2UI table card rendering, Monte Carlo equity calculations, opponent profiling memory
First eval question: "I hold A♠ K♠ on a board of J♠ 10♠ 2♦. The pot is $100 and my opponent bets $50. What is my equity, what are my pot odds, and what action should I take?"
