from flask import Flask, request, redirect, session
import sqlite3
import secrets
import os

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)

TOTAL = 10
ADMIN_PASSWORD = "admin123"  # ← CHANGE THIS!

def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS teams (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE
        );
        CREATE TABLE IF NOT EXISTS state (
            team_id INTEGER PRIMARY KEY,
            current_checkpoint INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS nfc_tags (
            checkpoint INTEGER PRIMARY KEY,
            tag_id TEXT
        );
        CREATE TABLE IF NOT EXISTS checkpoint_images (
            checkpoint INTEGER PRIMARY KEY,
            image_path TEXT
        );
    """)
    conn.commit()
    conn.close()

init_db()

# ---------------- HOME ----------------
@app.route("/")
def home():
    return """<html><head><title>安康 NFC Hunt</title><style>body{margin:0;font-family:Arial;background:linear-gradient(135deg,#0f172a,#1e293b);color:white;display:flex;justify-content:center;align-items:center;height:100vh}.card{background:rgba(255,255,255,0.05);padding:40px;border-radius:16px;width:380px;text-align:center;box-shadow:0 20px 40px rgba(0,0,0,0.5);backdrop-filter:blur(10px);}a.button{display:inline-block;padding:14px 20px;background:#22c55e;color:white;text-decoration:none;border-radius:10px;}a.button:hover{background:#16a34a;}</style></head><body><div class="card"><h1>安康 NFC Hunt</h1><a class="button" href="/start">Start Game</a></div></body></html>"""

# ---------------- START ----------------
@app.route("/start", methods=["GET", "POST"])
def start():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            return """<html><head><title>Error</title><style>body{margin:0;font-family:Arial;background:linear-gradient(135deg,#0f172a,#1e293b);color:white;display:flex;justify-content:center;align-items:center;height:100vh}.card{background:rgba(255,255,255,0.05);padding:40px;border-radius:16px;width:380px;text-align:center;box-shadow:0 20px 40px rgba(0,0,0,0.5);backdrop-filter:blur(10px);}</style></head><body><div class="card"><h1>❌ Name required</h1><a href="/start" style="color:#22c55e;">← Try again</a></div></body></html>""", 400

        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT OR IGNORE INTO teams (name) VALUES (?)", (name,))
        cur.execute("SELECT id FROM teams WHERE name = ?", (name,))
        team_id = cur.fetchone()["id"]

        cur.execute("INSERT OR IGNORE INTO state (team_id, current_checkpoint) VALUES (?, 0)", (team_id,))
        conn.commit()
        conn.close()

        session["team_id"] = team_id
        return redirect("/checkpoint/1")

    return """<html><head><title>NFC Hunt - Start</title><style>body{margin:0;font-family:Arial;background:linear-gradient(135deg,#0f172a,#1e293b);color:white;display:flex;justify-content:center;align-items:center;height:100vh}.card{background:rgba(255,255,255,0.05);padding:40px;border-radius:16px;width:380px;text-align:center;box-shadow:0 20px 40px rgba(0,0,0,0.5);backdrop-filter:blur(10px);}input{width:100%;padding:14px;margin:15px 0;border:none;border-radius:10px;font-size:16px;background:rgba(255,255,255,0.1);color:white;}button{width:100%;padding:14px;background:#22c55e;color:white;border:none;border-radius:10px;font-size:16px;cursor:pointer;}button:hover{background:#16a34a;}</style></head><body><div class="card"><h1>🚀 Start the Hunt</h1><p style="opacity:0.8;">Enter your name to begin</p><form method="post"><input name="name" placeholder="Name" required autofocus><button type="submit">Start Game</button></form></div></body></html>"""

# ---------------- ADMIN LOGIN ----------------
@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        if request.form.get("password") != ADMIN_PASSWORD:
            return """<html><head><title>Error</title><style>body{margin:0;font-family:Arial;background:linear-gradient(135deg,#0f172a,#1e293b);color:white;display:flex;justify-content:center;align-items:center;height:100vh}.card{background:rgba(255,255,255,0.05);padding:40px;border-radius:16px;width:380px;text-align:center;box-shadow:0 20px 40px rgba(0,0,0,0.5);backdrop-filter:blur(10px);}</style></head><body><div class="card"><h1>❌ Wrong Password</h1><a href="/admin" style="color:#22c55e;">← Try again</a></div></body></html>"""
        session["admin"] = True
        return redirect("/admin/manage")

    return """
    <html><head><title>Admin Login</title><style>body{margin:0;font-family:Arial;background:linear-gradient(135deg,#0f172a,#1e293b);color:white;display:flex;justify-content:center;align-items:center;height:100vh}.card{background:rgba(255,255,255,0.05);padding:40px;border-radius:16px;width:380px;text-align:center;box-shadow:0 20px 40px rgba(0,0,0,0.5);backdrop-filter:blur(10px);}input{width:100%;padding:14px;margin:15px 0;border:none;border-radius:10px;background:rgba(255,255,255,0.1);color:white;}button{width:100%;padding:14px;background:#22c55e;color:white;border:none;border-radius:10px;cursor:pointer;}button:hover{background:#16a34a;}</style></head><body><div class="card"><h1>🔧 Admin Panel</h1><p style="opacity:0.8;">Login to manage checkpoints</p><form method="post"><input type="password" name="password" placeholder="Admin Password" required><button type="submit">Login</button></form></div></body></html>
    """

# ---------------- ADMIN MANAGE ----------------
@app.route("/admin/manage", methods=["GET", "POST"])
def admin_manage():
    if not session.get("admin"):
        return redirect("/admin")

    os.makedirs("static/images", exist_ok=True)

    conn = get_db()
    cur = conn.cursor()
    message = ""

    if request.method == "POST":
        action = request.form.get("action")
        try:
            if action == "delete_player":
                player_id = int(request.form.get("player_id"))
                cur.execute("DELETE FROM teams WHERE id = ?", (player_id,))
                cur.execute("DELETE FROM state WHERE team_id = ?", (player_id,))
                message = "✅ Player removed successfully"

            elif action == "reset_all":
                if request.form.get("confirm") == "YES":
                    cur.execute("DELETE FROM teams")
                    cur.execute("DELETE FROM state")
                    message = "✅ All players and progress reset!"
                else:
                    message = "❌ Type YES to confirm"

            else:  # Update checkpoint
                checkpoint = int(request.form.get("checkpoint"))
                tag_id = request.form.get("tag_id", "").strip().upper()

                if 1 <= checkpoint <= TOTAL:
                    if tag_id:
                        cur.execute("INSERT OR REPLACE INTO nfc_tags (checkpoint, tag_id) VALUES (?, ?)", (checkpoint, tag_id))
                    if 'image' in request.files:
                        file = request.files['image']
                        if file.filename:
                            ext = file.filename.rsplit('.', 1)[-1].lower()
                            if ext in ['jpg', 'jpeg', 'png', 'gif']:
                                filename = f"checkpoint_{checkpoint}.{ext}"
                                file.save(f"static/images/{filename}")
                                cur.execute("INSERT OR REPLACE INTO checkpoint_images (checkpoint, image_path) VALUES (?, ?)", (checkpoint, f"images/{filename}"))
                                message = f"✅ Checkpoint {checkpoint} updated!"
                            else:
                                message = "❌ Only JPG, PNG, GIF allowed"
                    else:
                        message = f"✅ Checkpoint {checkpoint} updated!"

            conn.commit()
        except Exception as e:
            message = f"❌ Error: {str(e)}"

    # Load players
    cur.execute("""
        SELECT teams.id, teams.name, state.current_checkpoint 
        FROM teams LEFT JOIN state ON teams.id = state.team_id 
        ORDER BY state.current_checkpoint DESC, teams.name
    """)
    players = cur.fetchall()

    cur.execute("SELECT checkpoint, tag_id FROM nfc_tags ORDER BY checkpoint")
    tags = {row["checkpoint"]: row["tag_id"] for row in cur.fetchall()}

    cur.execute("SELECT checkpoint, image_path FROM checkpoint_images ORDER BY checkpoint")
    images = {row["checkpoint"]: row["image_path"] for row in cur.fetchall()}

    conn.close()

    checkpoint_rows = ""
    for i in range(1, TOTAL + 1):
        tag = tags.get(i, "Not set")
        img_path = images.get(i)
        img_html = f'<img src="/static/{img_path}" style="max-height:80px;border-radius:8px;" />' if img_path else "<em>No image</em>"
        checkpoint_rows += f"<tr><td><strong>{i}</strong></td><td>{tag}</td><td>{img_html}</td></tr>"

    leaderboard_rows = "".join(
        f"<tr><td>{p['name']}</td><td style='text-align:center;font-weight:bold;'>{p['current_checkpoint']}/{TOTAL}</td></tr>"
        for p in players
    )

    return f"""
    <html>
    <head><title>Admin Manager</title>
    <style>
        body {{margin:0;font-family:Arial;background:linear-gradient(135deg,#0f172a,#1e293b);color:white;padding:20px;}}
        .container {{max-width:1100px;margin:auto;}}
        .card {{background:rgba(255,255,255,0.05);padding:30px;border-radius:16px;box-shadow:0 20px 40px rgba(0,0,0,0.5);backdrop-filter:blur(10px);margin-bottom:20px;}}
        table {{width:100%;border-collapse:collapse;}}
        th,td {{padding:12px;text-align:left;border-bottom:1px solid rgba(255,255,255,0.15);}}
        th {{background:rgba(255,255,255,0.1);}}
        input,button,select {{padding:12px;margin:5px;border-radius:8px;}}
        input,select {{background:rgba(255,255,255,0.1);color:white;border:none;width:100%;}}
        button {{background:#22c55e;color:white;border:none;cursor:pointer;}}
        button:hover {{background:#16a34a;}}
        .danger {{background:#ef4444 !important;}}
        .danger:hover {{background:#dc2626 !important;}}
    </style>
    </head>
    <body>
        <div class="container">
            <div class="card">
                <h1>🔧 Admin Panel</h1>
                <p><a href="/" style="color:#22c55e;">Home</a> | <a href="/admin" style="color:#ef4444;">Logout</a></p>
            </div>

            <div class="card">
                <h2>Update Checkpoint</h2>
                {f'<p style="color:#22c55e;">{message}</p>' if message else ''}
                <form method="post" enctype="multipart/form-data">
                    <input type="number" name="checkpoint" min="1" max="{TOTAL}" placeholder="Checkpoint Number" required>
                    <input type="text" name="tag_id" placeholder="NFC Tag ID (e.g. 04:AB:CD:EF:12:34)" style="width:280px">
                    <br><br>
                    <input type="file" name="image" accept="image/*">
                    <button type="submit">Save Checkpoint</button>
                </form>
            </div>

            <div class="card">
                <h2>Remove Player</h2>
                <form method="post">
                    <input type="hidden" name="action" value="delete_player">
                    <select name="player_id" required>
                        <option value="">Select player to remove...</option>
                        {"".join(f'<option value="{p["id"]}">{p["name"]} — {p["current_checkpoint"]}/{TOTAL}</option>' for p in players)}
                    </select>
                    <button type="submit" class="danger">Remove Player</button>
                </form>
            </div>

            <div class="card">
                <h2>Reset Entire Game</h2>
                <form method="post">
                    <input type="hidden" name="action" value="reset_all">
                    <input type="text" name="confirm" placeholder="Type YES to confirm" required>
                    <button type="submit" class="danger">Reset All Players & Progress</button>
                </form>
            </div>

            <div class="card">
                <h2>🏆 Current Leaderboard</h2>
                <table>
                    <tr><th style="text-align:left;">Player Name</th><th>Progress</th></tr>
                    {leaderboard_rows or '<tr><td colspan="2" style="text-align:center;opacity:0.7;">No players yet</td></tr>'}
                </table>
            </div>

            <div class="card">
                <h2>Current Checkpoints</h2>
                <table>
                    <tr><th>Checkpoint</th><th>Tag ID</th><th>Image</th></tr>
                    {checkpoint_rows}
                </table>
            </div>
        </div>
    </body>
    </html>
    """

# ---------------- CHECKPOINT (Fixed) ----------------
@app.route("/checkpoint/<int:number>")
def checkpoint(number):
    team_id = session.get("team_id")
    if not team_id:
        return redirect("/start")

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT current_checkpoint FROM state WHERE team_id = ?", (team_id,))
    row = cur.fetchone()
    current = row["current_checkpoint"] if row else 0
    conn.close()

    # Prevent skipping
    if number > current + 1:
        return f"""
        <html><body style="font-family:Arial;text-align:center;padding:50px;background:#0f172a;color:white;">
            <h1>⛔ Checkpoint Locked</h1>
            <p>You are at checkpoint <strong>{current}</strong>.</p>
            <a href="/checkpoint/{current + 1}" style="color:#22c55e;">Go to Current Checkpoint</a>
        </body></html>
        """

    display = number  # Show the requested number if allowed

    # Get image
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT image_path FROM checkpoint_images WHERE checkpoint = ?", (display,))
    img_row = cur.fetchone()
    image_html = f'<img src="/static/{img_row["image_path"]}" style="max-width:100%;border-radius:12px;margin:20px 0;" />' if img_row and img_row["image_path"] else ""
    conn.close()

    riddles = {
        1: "Find the place where books are silent 📚",
        2: "Find where cars sleep 🚗",
        3: "Find where food is made 🍔",
        4: "Find where people learn 🎓",
        5: "Find where water flows 💧",
    }

    return f"""
    <html>
    <head><title>Checkpoint {display}</title></head>
    <body style="font-family:Arial;text-align:center;padding:40px;background:#0f172a;color:white;">
        <div style="max-width:700px;margin:0 auto;">
            <h1>Checkpoint {display}</h1>
            <p style="font-size:18px;">{riddles.get(display, "Find the next NFC tag!")}</p>
            {image_html}
            
            <div style="margin:40px 0;padding:30px;background:rgba(255,255,255,0.1);border-radius:16px;">
                <h2>📡 Scan NFC Tag</h2>
                <button onclick="scanNFC()" style="padding:16px 32px;font-size:18px;background:#22c55e;color:white;border:none;border-radius:10px;cursor:pointer;width:100%;margin-bottom:15px;">Automatic Scan (Android)</button>
                <p style="margin:15px 0; opacity:0.8;">— OR —</p>
                <input type="text" id="manualTag" placeholder="Enter Tag ID manually (e.g. 04:AB:CD:EF:12:34)" style="width:100%;padding:12px;margin-bottom:10px;background:rgba(255,255,255,0.1);color:white;border:none;border-radius:8px;">
                <button onclick="submitManual()" style="padding:12px 24px;background:#eab308;color:black;border:none;border-radius:8px;cursor:pointer;width:100%;">Submit Tag ID</button>
            </div>

            <p><small>Progress: {current}/{TOTAL}</small></p>

            <div style="margin-top:40px;">
                <a href="/leaderboard" style="color:#22c55e;font-size:17px;margin:0 15px;">🏆 Leaderboard</a>
                <a href="/" style="color:#64748b;font-size:17px;margin:0 15px;">← Home</a>
            </div>
        </div>

        <script>
        async function scanNFC() {{
            if (!("NDEFReader" in window)) {{
                alert("Automatic scan not supported on this device.\\nUse manual entry below.");
                return;
            }}
            try {{
                const reader = new NDEFReader();
                await reader.scan();
                reader.onreading = async (event) => {{
                    const tagId = event.serialNumber;
                    const resp = await fetch('/verify-nfc', {{
                        method: 'POST',
                        headers: {{'Content-Type': 'application/json'}},
                        body: JSON.stringify({{ tag_id: tagId, checkpoint: {display} }})
                    }});
                    const data = await resp.json();
                    if (data.success) {{
                        window.location.href = `/checkpoint/${{data.next}}`;
                    }} else {{
                        alert(data.message || "Wrong tag!");
                    }}
                }};
                alert("Hold your phone near the NFC tag now...");
            }} catch (err) {{
                alert("Scan failed. Try manual entry.");
            }}
        }}

        function submitManual() {{
            const tagId = document.getElementById("manualTag").value.trim();
            if (!tagId) {{
                alert("Please enter the tag ID");
                return;
            }}
            fetch('/verify-nfc', {{
                method: 'POST',
                headers: {{'Content-Type': 'application/json'}},
                body: JSON.stringify({{ tag_id: tagId, checkpoint: {display} }})
            }})
            .then(r => r.json())
            .then(data => {{
                if (data.success) {{
                    window.location.href = `/checkpoint/${{data.next}}`;
                }} else {{
                    alert(data.message || "Wrong tag! Try again.");
                }}
            }});
        }}
        </script>
    </body>
    </html>
    """

# ---------------- VERIFY NFC ----------------
@app.route("/verify-nfc", methods=["POST"])
def verify_nfc():
    team_id = session.get("team_id")
    if not team_id:
        return {"success": False, "message": "Not logged in"}, 401

    data = request.get_json(silent=True) or {}
    tag_id = data.get("tag_id")
    checkpoint = data.get("checkpoint")

    if not tag_id or not isinstance(checkpoint, int):
        return {"success": False, "message": "Invalid request"}, 400

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT tag_id FROM nfc_tags WHERE checkpoint = ?", (checkpoint,))
    row = cur.fetchone()
    correct_tag = row["tag_id"] if row else None
    conn.close()

    if not correct_tag or correct_tag != tag_id:
        return {"success": False, "message": "Incorrect NFC tag!"}

    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE state SET current_checkpoint = ? WHERE team_id = ?", (checkpoint + 1, team_id))
    conn.commit()
    conn.close()

    return {"success": True, "next": checkpoint + 1}

# ---------------- LEADERBOARD ----------------
@app.route("/leaderboard")
def leaderboard():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT teams.name, state.current_checkpoint 
        FROM teams 
        LEFT JOIN state ON teams.id = state.team_id 
        ORDER BY state.current_checkpoint DESC, teams.name
    """)
    rows = cur.fetchall()
    conn.close()

    table_rows = "".join(
        f"<tr><td>{row['name']}</td><td style='text-align:center; font-size:18px;'><strong>{row['current_checkpoint']}</strong> / {TOTAL}</td></tr>"
        for row in rows
    )

    return f"""
    <html>
    <head><title>Leaderboard - NFC Hunt</title>
    <style>
        body {{ margin:0; font-family:Arial, sans-serif; background:linear-gradient(135deg,#0f172a,#1e293b); color:white; padding:20px; }}
        .container {{ max-width:700px; margin:0 auto; }}
        .card {{ background:rgba(255,255,255,0.05); padding:40px; border-radius:16px; box-shadow:0 20px 40px rgba(0,0,0,0.5); backdrop-filter:blur(10px); }}
        h1 {{ text-align:center; margin-bottom:10px; }}
        table {{ width:100%; border-collapse:collapse; margin-top:20px; }}
        th, td {{ padding:16px; text-align:left; border-bottom:1px solid rgba(255,255,255,0.1); }}
        th {{ background:rgba(255,255,255,0.1); text-align:center; }}
        td:first-child {{ font-weight:500; }}
        tr:hover {{ background:rgba(255,255,255,0.05); }}
        .nav {{ text-align:center; margin:25px 0; }}
        a {{ color:#22c55e; text-decoration:none; margin:0 12px; }}
    </style>
    </head>
    <body>
        <div class="container">
            <div class="card">
                <h1>🏆 Leaderboard</h1>
                <div class="nav">
                    <a href="/">← Home</a> | 
                    <a href="/admin">Admin Panel</a>
                </div>
                <table>
                    <tr><th style="text-align:left;">Player Name</th><th>Progress</th></tr>
                    {table_rows}
                </table>
                {f'<p style="text-align:center;opacity:0.7;margin-top:30px;">No players yet.</p>' if not rows else ''}
            </div>
        </div>
    </body>
    </html>
    """

if __name__ == "__main__":
    print("🚀 NFC Hunt running at http://127.0.0.1:5000")
    print("👑 Admin: http://127.0.0.1:5000/admin")
    app.run(debug=True)