import sqlite3

from pathlib import Path
from datetime import datetime, timezone

from reputation import (
    Evidence,
    reputation_with_progressive_frequency
)


# ==========================================
# 1. DATABASE CONFIGURATION
# ==========================================

DATABASE = Path(__file__).parent / "reputation.db"


# ==========================================
# 2. CREATE DATABASE TABLE
# ==========================================

def initialize_database():

    with sqlite3.connect(DATABASE) as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT UNIQUE NOT NULL,
                agent_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                behaviour TEXT NOT NULL,
                task_grade INTEGER,
                reputation REAL
            )
        """)


# ==========================================
# 3. RETRIEVE AGENT HISTORY
# ==========================================

def get_history(connection, agent_id):

    rows = connection.execute("""
        SELECT behaviour
        FROM sessions
        WHERE agent_id = ?
        ORDER BY id
    """, (agent_id,)).fetchall()

    return [
        Evidence[row[0]]
        for row in rows
    ]


# ==========================================
# 4. UPDATE AGENT REPUTATION
# ==========================================

def update_reputation(record):

    agent_id = record["agent_id"]
    session_id = record["session_id"]

    label = Evidence[record["label"]]

    with sqlite3.connect(DATABASE) as connection:

        connection.execute("BEGIN IMMEDIATE")

        # Prevent duplicate session updates
        existing = connection.execute("""
            SELECT reputation
            FROM sessions
            WHERE session_id = ?
        """, (session_id,)).fetchone()

        if existing is not None:
            return existing[0]

        # Retrieve previous verified history
        history = get_history(connection, agent_id)

        # Add current session
        history.append(label)

        # Apply our mathematical model
        result = reputation_with_progressive_frequency(
            history
        )

        timestamp = datetime.now(timezone.utc).isoformat()

        # Save the evaluation result
        connection.execute("""
            INSERT INTO sessions (
                session_id,
                agent_id,
                timestamp,
                behaviour,
                task_grade,
                reputation
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            session_id,
            agent_id,
            timestamp,
            label.name,
            record["grade"],
            result.score
        ))

    return result.score


# ==========================================
# 5. DISPLAY HISTORICAL REPUTATION
# ==========================================

def display_history(agent_id):

    with sqlite3.connect(DATABASE) as connection:

        rows = connection.execute("""
            SELECT behaviour, task_grade, reputation
            FROM sessions
            WHERE agent_id = ?
            ORDER BY id
        """, (agent_id,)).fetchall()

    print("\n===== AGENT REPUTATION HISTORY =====")

    print(f"Agent ID: {agent_id}")

    print(
        f"{'Session':<10}"
        f"{'Behaviour':<18}"
        f"{'Grade':<10}"
        f"{'Reputation':<12}"
    )

    for number, row in enumerate(rows, start=1):

        behaviour, grade, score = row

        score_text = (
            f"{score:.2f}"
            if score is not None
            else "Unrated"
        )

        print(
            f"{number:<10}"
            f"{behaviour:<18}"
            f"{str(grade):<10}"
            f"{score_text:<12}"
        )