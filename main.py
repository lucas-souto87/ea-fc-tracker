import sqlite3
from flask import Flask, render_template, request, redirect

app = Flask(__name__)
DB_NAME = "eafc26.db"


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS matches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                goals_for INTEGER NOT NULL,
                goals_against INTEGER NOT NULL,
                formation TEXT NOT NULL,
                result TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


@app.route("/", methods=["GET", "POST"])
def index():
    init_db()
    with get_db() as conn:
        if request.method == "POST":
            gf = int(request.form["goals_for"])
            ga = int(request.form["goals_against"])
            formation = request.form["formation"]
            result = "V" if gf > ga else ("E" if gf == ga else "D")

            conn.execute(
                "INSERT INTO matches (goals_for, goals_against, formation, result) VALUES (?, ?, ?, ?)",
                (gf, ga, formation, result)
            )
            conn.commit()
            return redirect("/")

        rows = conn.execute("SELECT * FROM matches ORDER BY id DESC").fetchall()

        wins = 500 + sum(1 for r in rows if r["result"] == "V")
        draws = 61 + sum(1 for r in rows if r["result"] == "E")
        losses = 192 + sum(1 for r in rows if r["result"] == "D")
        total = wins + draws + losses
        win_rate = round((wins / total) * 100, 2)

        needed = 0
        while ((wins + needed) / (total + needed)) * 100 < 70.0:
            needed += 1

        # Estatísticas por formação (das partidas registradas no app)
        formation_stats = {}
        for r in rows:
            f = r["formation"]
            if f not in formation_stats:
                formation_stats[f] = {"games": 0, "wins": 0}
            formation_stats[f]["games"] += 1
            if r["result"] == "V":
                formation_stats[f]["wins"] += 1

        formations_summary = []
        for f, data in formation_stats.items():
            rate = round((data["wins"] / data["games"]) * 100, 1)
            formations_summary.append({"name": f, "games": data["games"], "wins": data["wins"], "rate": rate})
        formations_summary.sort(key=lambda x: x["rate"], reverse=True)

        return render_template(
            "index.html",
            wins=wins,
            draws=draws,
            losses=losses,
            total=total,
            win_rate=win_rate,
            needed=needed,
            matches=rows[:15],
            formations=formations_summary
        )


@app.route("/delete/<int:match_id>", methods=["POST"])
def delete_match(match_id):
    with get_db() as conn:
        conn.execute("DELETE FROM matches WHERE id = ?", (match_id,))
        conn.commit()
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)