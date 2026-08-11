import datetime
from google.cloud import firestore

PROJECT_ID = "qwiklabs-gcp-04-4629a299dea0"

def seed_firestore():
    print(f"Connecting to Firestore with hardcoded project ID: {PROJECT_ID}")
    db = firestore.Client(project=PROJECT_ID)
    collection_ref = db.collection("poker_hands")

    sample_hands = [
        {
            "hand_id": "hand_001",
            "player_id": "user_hero",
            "hole_cards": ["As", "Ks"],
            "community_cards": ["Js", "10s", "2d"],
            "pot_size": 150,
            "action_taken": "Call $50",
            "notes": "Nut flush draw with overcards on flop.",
            "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        },
        {
            "hand_id": "hand_002",
            "player_id": "user_hero",
            "hole_cards": ["Qh", "Qd"],
            "community_cards": ["Qc", "7h", "3s", "Kd"],
            "pot_size": 320,
            "action_taken": "Raise $120",
            "notes": "Set of Queens on turn. Value bet against draw-heavy board.",
            "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        },
        {
            "hand_id": "hand_003",
            "player_id": "user_hero",
            "hole_cards": ["8c", "9c"],
            "community_cards": ["Ah", "10d", "2s"],
            "pot_size": 80,
            "action_taken": "Fold",
            "notes": "Missed flop completely, folded to continuation bet.",
            "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        },
    ]

    for hand in sample_hands:
        doc_ref = collection_ref.document(hand["hand_id"])
        doc_ref.set(hand)
        print(f"Seeded document: {hand['hand_id']}")

    print("Firestore seeding complete!")

if __name__ == "__main__":
    seed_firestore()
