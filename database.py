"""SQLite ma’lumotlar bazasi bilan ishlash moduli."""

import csv
from datetime import datetime
import io
import sqlite3
from typing import Any

from config import CRITERIA, DB_PATH, DEFAULT_JURY_IDS, DIRECTION_MAP, GROUP_1_ID, GROUP_1_LINK, GROUP_1_TITLE, STATUS_LABELS


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                tg_id INTEGER PRIMARY KEY,
                username TEXT,
                tg_name TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS jury_members (
                tg_id INTEGER PRIMARY KEY,
                full_name TEXT,
                added_by INTEGER,
                added_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tg_id INTEGER NOT NULL,
                full_name TEXT NOT NULL,
                school TEXT NOT NULL,
                grade INTEGER NOT NULL,
                age_group TEXT NOT NULL,
                phone TEXT NOT NULL,
                direction_key TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'registered',
                reject_reason TEXT,
                work_type TEXT,
                work_file_id TEXT,
                work_text TEXT,
                work_caption TEXT,
                created_at TEXT NOT NULL,
                submitted_at TEXT,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (tg_id) REFERENCES users(tg_id)
            );

            CREATE TABLE IF NOT EXISTS evaluations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                app_id INTEGER NOT NULL,
                jury_id INTEGER NOT NULL,
                creativity INTEGER NOT NULL,
                relevance INTEGER NOT NULL,
                skill INTEGER NOT NULL,
                innovation INTEGER NOT NULL,
                presentation INTEGER NOT NULL,
                impression INTEGER NOT NULL,
                total_score INTEGER NOT NULL,
                comment TEXT,
                evaluated_at TEXT NOT NULL,
                UNIQUE(app_id, jury_id),
                FOREIGN KEY (app_id) REFERENCES applications(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tg_id INTEGER NOT NULL,
                sender_name TEXT,
                message_text TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS bot_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS required_groups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                invite_link TEXT NOT NULL,
                chat_id INTEGER,
                created_at TEXT NOT NULL
            );
            """
        )
        now = _now()
        for jid in DEFAULT_JURY_IDS:
            conn.execute(
                "INSERT OR IGNORE INTO jury_members (tg_id, full_name, added_by, added_at) VALUES (?, ?, ?, ?)",
                (jid, "Hakam (sozlamadan)", 0, now),
            )
        count_groups = conn.execute("SELECT COUNT(*) FROM required_groups").fetchone()[0]
        if count_groups == 0 and GROUP_1_LINK:
            conn.execute(
                "INSERT INTO required_groups (title, invite_link, chat_id, created_at) VALUES (?, ?, ?, ?)",
                (GROUP_1_TITLE, GROUP_1_LINK, GROUP_1_ID, now),
            )


def upsert_user(tg_id: int, username: str | None, tg_name: str | None) -> bool:
    """Foydalanuvchini saqlaydi. Yangi foydalanuvchi bo‘lsa True qaytaradi."""
    with get_conn() as conn:
        exists = conn.execute("SELECT 1 FROM users WHERE tg_id = ?", (tg_id,)).fetchone() is not None
        conn.execute(
            """
            INSERT INTO users (tg_id, username, tg_name, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(tg_id) DO UPDATE SET
                username = excluded.username,
                tg_name = excluded.tg_name
            """,
            (tg_id, username or "", tg_name or "", _now()),
        )
        return not exists


def get_all_user_ids() -> list[int]:
    with get_conn() as conn:
        rows = conn.execute("SELECT tg_id FROM users").fetchall()
        return [int(r["tg_id"]) for r in rows]


def list_recent_users(limit: int = 30) -> list[sqlite3.Row]:
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM users ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()


# --- Majburiy guruhlar ---

def list_required_groups() -> list[sqlite3.Row]:
    with get_conn() as conn:
        return conn.execute("SELECT * FROM required_groups ORDER BY id ASC").fetchall()


def add_required_group(title: str, invite_link: str, chat_id: int | None = None) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO required_groups (title, invite_link, chat_id, created_at) VALUES (?, ?, ?, ?)",
            (title, invite_link, chat_id, _now()),
        )
        return int(cur.lastrowid)


def bind_required_group_chat_id(group_row_id: int, chat_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE required_groups SET chat_id = ? WHERE id = ?",
            (chat_id, group_row_id),
        )
        return cur.rowcount > 0


def bind_first_unlinked_group(chat_id: int) -> sqlite3.Row | None:
    with get_conn() as conn:
        existing = conn.execute("SELECT * FROM required_groups WHERE chat_id = ?", (chat_id,)).fetchone()
        if existing:
            return existing
        unlinked = conn.execute(
            "SELECT * FROM required_groups WHERE chat_id IS NULL ORDER BY id ASC LIMIT 1"
        ).fetchone()
        if not unlinked:
            return None
        conn.execute(
            "UPDATE required_groups SET chat_id = ? WHERE id = ?",
            (chat_id, unlinked["id"]),
        )
        return conn.execute("SELECT * FROM required_groups WHERE id = ?", (unlinked["id"],)).fetchone()


def remove_required_group(group_row_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM required_groups WHERE id = ?", (group_row_id,))
        return cur.rowcount > 0


# --- Hakamlar ---

def is_jury(tg_id: int) -> bool:
    with get_conn() as conn:
        row = conn.execute("SELECT 1 FROM jury_members WHERE tg_id = ?", (tg_id,)).fetchone()
        return row is not None


def add_jury(tg_id: int, full_name: str, added_by: int) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO jury_members (tg_id, full_name, added_by, added_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(tg_id) DO UPDATE SET full_name = excluded.full_name
            """,
            (tg_id, full_name, added_by, _now()),
        )


def remove_jury(tg_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM jury_members WHERE tg_id = ?", (tg_id,))
        return cur.rowcount > 0


def list_jury() -> list[sqlite3.Row]:
    with get_conn() as conn:
        return conn.execute("SELECT * FROM jury_members ORDER BY added_at").fetchall()


# --- Arizalar va ijodiy ishlar ---

def create_application(
    tg_id: int,
    full_name: str,
    school: str,
    grade: int,
    phone: str,
    direction_key: str,
) -> int:
    age_group = "1–4-sinflar" if 1 <= grade <= 4 else "5–11-sinflar"
    now = _now()
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO applications (
                tg_id, full_name, school, grade, age_group,
                phone, direction_key, status, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 'registered', ?, ?)
            """,
            (tg_id, full_name, school, grade, age_group, phone, direction_key, now, now),
        )
        return int(cur.lastrowid)


def get_user_applications(tg_id: int) -> list[sqlite3.Row]:
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM applications WHERE tg_id = ? ORDER BY id DESC",
            (tg_id,),
        ).fetchall()


def get_user_app_by_direction(tg_id: int, direction_key: str) -> sqlite3.Row | None:
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM applications WHERE tg_id = ? AND direction_key = ? ORDER BY id DESC LIMIT 1",
            (tg_id, direction_key),
        ).fetchone()


def get_application(app_id: int) -> sqlite3.Row | None:
    with get_conn() as conn:
        return conn.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone()


def attach_work(
    app_id: int,
    work_type: str,
    work_file_id: str | None,
    work_text: str | None,
    work_caption: str | None,
) -> None:
    now = _now()
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE applications
            SET work_type = ?,
                work_file_id = ?,
                work_text = ?,
                work_caption = ?,
                status = 'submitted',
                reject_reason = NULL,
                submitted_at = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (work_type, work_file_id, work_text, work_caption, now, now, app_id),
        )


def set_application_status(app_id: int, status: str, reject_reason: str | None = None) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE applications
            SET status = ?, reject_reason = ?, updated_at = ?
            WHERE id = ?
            """,
            (status, reject_reason, _now(), app_id),
        )


def list_applications_by_status(statuses: tuple[str, ...], limit: int = 30) -> list[sqlite3.Row]:
    placeholders = ",".join("?" for _ in statuses)
    with get_conn() as conn:
        return conn.execute(
            f"SELECT * FROM applications WHERE status IN ({placeholders}) ORDER BY id ASC LIMIT ?",
            (*statuses, limit),
        ).fetchall()


def list_pending_for_jury(jury_id: int, limit: int = 20) -> list[sqlite3.Row]:
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT a.*
            FROM applications a
            WHERE a.status IN ('approved', 'finalist')
              AND NOT EXISTS (
                  SELECT 1 FROM evaluations e
                  WHERE e.app_id = a.id AND e.jury_id = ?
              )
            ORDER BY a.id ASC
            LIMIT ?
            """,
            (jury_id, limit),
        ).fetchall()


def save_evaluation(
    app_id: int,
    jury_id: int,
    scores: dict[str, int],
    comment: str | None = None,
) -> int:
    total = sum(scores[c.key] for c in CRITERIA)
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO evaluations (
                app_id, jury_id, creativity, relevance, skill,
                innovation, presentation, impression, total_score, comment, evaluated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(app_id, jury_id) DO UPDATE SET
                creativity = excluded.creativity,
                relevance = excluded.relevance,
                skill = excluded.skill,
                innovation = excluded.innovation,
                presentation = excluded.presentation,
                impression = excluded.impression,
                total_score = excluded.total_score,
                comment = excluded.comment,
                evaluated_at = excluded.evaluated_at
            """,
            (
                app_id,
                jury_id,
                scores["creativity"],
                scores["relevance"],
                scores["skill"],
                scores["innovation"],
                scores["presentation"],
                scores["impression"],
                total,
                comment or "",
                _now(),
            ),
        )
    return total


def get_app_score_summary(app_id: int) -> dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM evaluations WHERE app_id = ? ORDER BY evaluated_at",
            (app_id,),
        ).fetchall()
    if not rows:
        return {"count": 0, "avg_total": None, "rows": []}
    avg_total = round(sum(r["total_score"] for r in rows) / len(rows), 1)
    return {"count": len(rows), "avg_total": avg_total, "rows": rows}


def get_leaderboard(limit: int = 30) -> list[sqlite3.Row]:
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT a.*,
                   COUNT(e.id) AS eval_count,
                   ROUND(AVG(e.total_score), 1) AS avg_score
            FROM applications a
            LEFT JOIN evaluations e ON e.app_id = a.id
            WHERE a.status IN ('approved', 'finalist', 'winner_1', 'winner_2', 'winner_3', 'special')
            GROUP BY a.id
            ORDER BY COALESCE(AVG(e.total_score), -1) DESC, a.id ASC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()


def get_public_winners_and_finalists() -> list[sqlite3.Row]:
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT a.*,
                   ROUND(AVG(e.total_score), 1) AS avg_score
            FROM applications a
            LEFT JOIN evaluations e ON e.app_id = a.id
            WHERE a.status IN ('finalist', 'winner_1', 'winner_2', 'winner_3', 'special')
            GROUP BY a.id
            ORDER BY
                CASE a.status
                    WHEN 'winner_1' THEN 1
                    WHEN 'winner_2' THEN 2
                    WHEN 'winner_3' THEN 3
                    WHEN 'special' THEN 4
                    ELSE 5
                END,
                COALESCE(AVG(e.total_score), 0) DESC,
                a.id ASC
            """
        ).fetchall()


def get_finalist_user_ids() -> list[int]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT DISTINCT tg_id
            FROM applications
            WHERE status IN ('finalist', 'winner_1', 'winner_2', 'winner_3', 'special')
            """
        ).fetchall()
        return [int(r["tg_id"]) for r in rows]


def save_feedback(tg_id: int, sender_name: str, message_text: str) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO feedback (tg_id, sender_name, message_text, created_at) VALUES (?, ?, ?, ?)",
            (tg_id, sender_name, message_text, _now()),
        )
        return int(cur.lastrowid)


def list_recent_feedback(limit: int = 20) -> list[sqlite3.Row]:
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM feedback ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()


def get_statistics() -> dict[str, Any]:
    with get_conn() as conn:
        total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        total_apps = conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
        by_status = conn.execute(
            "SELECT status, COUNT(*) AS cnt FROM applications GROUP BY status"
        ).fetchall()
        by_direction = conn.execute(
            "SELECT direction_key, COUNT(*) AS cnt FROM applications GROUP BY direction_key ORDER BY cnt DESC"
        ).fetchall()
        by_age = conn.execute(
            "SELECT age_group, COUNT(*) AS cnt FROM applications GROUP BY age_group"
        ).fetchall()
        by_school = conn.execute(
            "SELECT school, COUNT(*) AS cnt FROM applications GROUP BY school ORDER BY cnt DESC LIMIT 15"
        ).fetchall()
    return {
        "total_users": total_users,
        "total_apps": total_apps,
        "by_status": by_status,
        "by_direction": by_direction,
        "by_age": by_age,
        "by_school": by_school,
    }


def get_top_activity(limit: int = 10) -> dict[str, Any]:
    with get_conn() as conn:
        top_submitters = conn.execute(
            """
            SELECT tg_id,
                   MAX(full_name) AS full_name,
                   MAX(school) AS school,
                   COUNT(*) AS total_apps,
                   SUM(CASE WHEN work_type IS NOT NULL THEN 1 ELSE 0 END) AS submitted_works
            FROM applications
            GROUP BY tg_id
            ORDER BY submitted_works DESC, total_apps DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

        top_schools = conn.execute(
            """
            SELECT school,
                   COUNT(*) AS total_apps,
                   SUM(CASE WHEN work_type IS NOT NULL THEN 1 ELSE 0 END) AS submitted_works
            FROM applications
            GROUP BY school
            ORDER BY submitted_works DESC, total_apps DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

        top_scored = conn.execute(
            """
            SELECT a.id, a.full_name, a.school, a.grade, a.direction_key, a.status,
                   COUNT(e.id) AS eval_count,
                   ROUND(AVG(e.total_score), 1) AS avg_score
            FROM applications a
            JOIN evaluations e ON e.app_id = a.id
            GROUP BY a.id
            ORDER BY AVG(e.total_score) DESC, eval_count DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return {
        "top_submitters": top_submitters,
        "top_schools": top_schools,
        "top_scored": top_scored,
    }


def export_csv_bytes() -> bytes:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT a.id, a.full_name, a.school, a.grade, a.age_group, a.phone,
                   a.direction_key, a.status, a.work_type, a.submitted_at,
                   COUNT(e.id) AS jury_count,
                   ROUND(AVG(e.total_score), 1) AS avg_score
            FROM applications a
            LEFT JOIN evaluations e ON e.app_id = a.id
            GROUP BY a.id
            ORDER BY a.id ASC
            """
        ).fetchall()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "ID",
            "F.I.Sh.",
            "Maktab",
            "Sinf",
            "Yosh toifasi",
            "Telefon",
            "Yo‘nalish",
            "Holat",
            "Ish turi",
            "Yuborilgan vaqti",
            "Hakamlar soni",
            "O‘rtacha ball (100 dan)",
        ]
    )
    for r in rows:
        d = DIRECTION_MAP.get(r["direction_key"])
        dir_title = d.title if d else r["direction_key"]
        status_label = STATUS_LABELS.get(r["status"], r["status"])
        writer.writerow(
            [
                f"YS-{r['id']:04d}",
                r["full_name"],
                r["school"],
                r["grade"],
                r["age_group"],
                r["phone"],
                dir_title,
                status_label,
                r["work_type"] or "-",
                r["submitted_at"] or "-",
                r["jury_count"],
                r["avg_score"] if r["avg_score"] is not None else "-",
            ]
        )
    return buf.getvalue().encode("utf-8-sig")
