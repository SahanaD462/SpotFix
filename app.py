from flask import Flask, render_template, request, redirect, flash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "spotfix-secret-key"


def get_db():
    connection = sqlite3.connect("spotfix.db")
    connection.row_factory = sqlite3.Row
    return connection


def create_database():

    connection = get_db()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS issues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            category TEXT,
            location TEXT,
            description TEXT,
            priority TEXT,
                    status TEXT,
        reported_at TEXT,
        updated_at TEXT
        )
    """)

    connection.commit()

    # Add reported_at to an existing database
    try:
        connection.execute(
            "ALTER TABLE issues ADD COLUMN reported_at TEXT"
        )
        connection.commit()
    except sqlite3.OperationalError:
        pass

    # Add assigned_to to an existing database
    try:
        connection.execute(
            "ALTER TABLE issues ADD COLUMN assigned_to TEXT"
        )
        connection.commit()
    except sqlite3.OperationalError:
        pass
    # Add admin_comment to an existing database
    try:
        connection.execute(
        "ALTER TABLE issues ADD COLUMN admin_comment TEXT"
    )
        connection.commit()
    except sqlite3.OperationalError:
        pass
    # Add updated_at to an existing database
    try:
        connection.execute(
        "ALTER TABLE issues ADD COLUMN updated_at TEXT"
    )
        connection.commit()
    except sqlite3.OperationalError:
         pass

    connection.close()

@app.route("/")
def home():

    connection = get_db()

    total = connection.execute(
        "SELECT COUNT(*) FROM issues"
    ).fetchone()[0]

    pending = connection.execute(
        "SELECT COUNT(*) FROM issues WHERE status = 'Pending'"
    ).fetchone()[0]

    resolved = connection.execute(
        "SELECT COUNT(*) FROM issues WHERE status = 'Resolved'"
    ).fetchone()[0]

    connection.close()

    return render_template(
        "index.html",
        total=total,
        pending=pending,
        resolved=resolved
    )


@app.route("/report")
def report():
    return render_template("report.html")
@app.route("/issues")
def issues():

    connection = get_db()

    all_issues = connection.execute(
        "SELECT * FROM issues ORDER BY id DESC"
    ).fetchall()

    connection.close()

    return render_template(
        "issues.html",
        issues=all_issues
    )
@app.route("/admin")
def admin():

    connection = get_db()

    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()
    priority = request.args.get("priority", "").strip()
    status = request.args.get("status", "").strip()
    assigned_to = request.args.get("assigned_to", "").strip()

    query = "SELECT * FROM issues WHERE 1=1"
    parameters = []

    if search:
        query += """
            AND (
                title LIKE ?
                OR location LIKE ?
                OR description LIKE ?
            )
        """
        search_value = f"%{search}%"
        parameters.extend([
            search_value,
            search_value,
            search_value
        ])

    if category:
        query += " AND category = ?"
        parameters.append(category)

    if priority:
        query += " AND priority = ?"
        parameters.append(priority)

    if status:
        query += " AND status = ?"
        parameters.append(status)
    if assigned_to:
        query += " AND assigned_to = ?"
        parameters.append(assigned_to)

    query += " ORDER BY id DESC"

    all_issues = connection.execute(
        query, parameters
    ).fetchall()

    total = connection.execute(
        "SELECT COUNT(*) FROM issues"
    ).fetchone()[0]

    pending = connection.execute(
        "SELECT COUNT(*) FROM issues WHERE status = 'Pending'"
    ).fetchone()[0]

    in_progress = connection.execute(
        "SELECT COUNT(*) FROM issues WHERE status = 'In Progress'"
    ).fetchone()[0]

    resolved = connection.execute(
        "SELECT COUNT(*) FROM issues WHERE status = 'Resolved'"
    ).fetchone()[0]

    high_priority = connection.execute(
        "SELECT COUNT(*) FROM issues WHERE priority = 'HIGH'"
    ).fetchone()[0]

    categories = connection.execute(
        "SELECT DISTINCT category FROM issues ORDER BY category"
    ).fetchall()

    connection.close()

    return render_template(
        "admin.html",
        issues=all_issues,
        total=total,
        pending=pending,
        in_progress=in_progress,
        resolved=resolved,
        high_priority=high_priority,
        categories=categories,
        search=search,
        selected_category=category,
        selected_priority=priority,
        selected_status=status
    )
@app.route("/admin/issue/<int:issue_id>")
def admin_issue(issue_id):

    connection = get_db()

    issue = connection.execute(
        "SELECT * FROM issues WHERE id = ?",
        (issue_id,)
    ).fetchone()

    connection.close()

    if issue is None:
        return "Issue not found", 404

    return render_template(
        "issue_details.html",
        issue=issue
    )
@app.route("/issue/<int:issue_id>")
def issue_details(issue_id):

    connection = get_db()

    issue = connection.execute(
        "SELECT * FROM issues WHERE id = ?",
        (issue_id,)
    ).fetchone()

    connection.close()

    if issue is None:
        return "Issue not found", 404

    return render_template(
        "issue_details_student.html",
        issue=issue
    )
@app.route("/issue/delete/<int:issue_id>", methods=["POST"])
def delete_issue(issue_id):

    connection = get_db()

    connection.execute(
        "DELETE FROM issues WHERE id = ?",
        (issue_id,)
    )

    connection.commit()
    connection.close()

    flash("Issue deleted successfully!", "success")

    return redirect("/issues")
@app.route("/admin/update/<int:issue_id>", methods=["POST"])
def update_issue(issue_id):

    new_status = request.form["status"]
    assigned_to = request.form.get("assigned_to", "").strip()
    admin_comment = request.form.get("admin_comment", "").strip()

    connection = get_db()

    connection.execute(
    """
    UPDATE issues
    SET status = ?,
        assigned_to = ?,
        admin_comment = ?,
        updated_at = ?
    WHERE id = ?
    """,
    (
        new_status,
        assigned_to,
        admin_comment,
        datetime.now().strftime("%d %b %Y, %I:%M %p"),
        issue_id
    )
)

    connection.commit()
    connection.close()

    flash("Issue updated successfully!", "success")

    return redirect("/admin")
@app.route("/submit", methods=["POST"])
def submit():

    title = request.form["title"]
    category = request.form["category"]
    location = request.form["location"]
    description = request.form["description"]

    text = (title + " " + description).lower()

    if category.strip().lower() == "safety":
        priority = "HIGH"

    elif any(word in text for word in [
        "fire",
        "spark",
        "electric shock",
        "exposed wire",
        "electrical hazard",
        "gas leak",
        "smoke",
        "flood",
        "danger",
        "dangerous",
        "emergency",
        "short circuit",
        "live wire"
    ]):
        priority = "HIGH"

    elif any(word in text for word in [
        "broken",
        "leak",
        "not working",
        "damaged",
        "failure",
        "stopped working",
        "doesn't work",
        "does not work",
        "malfunction",
        "cracked",
        "blocked",
        "overflow",
        "no water",
        "no electricity",
        "projector",
        "computer",
        "fan",
        "light"
    ]):
        priority = "MEDIUM"

    else:
        priority = "LOW"

    connection = get_db()

    connection.execute(
        """
        INSERT INTO issues
        (title, category, location, description, priority, status, reported_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            title,
            category,
            location,
            description,
            priority,
            "Pending",
            datetime.now().strftime("%d %b %Y, %I:%M %p")
        )
    )

    connection.commit()
    connection.close()

    flash("Issue submitted successfully!", "success")

    return redirect("/")


if __name__ == "__main__":
    create_database()
    app.run(debug=True)