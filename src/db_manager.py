import sqlite3
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
DB_DIR = BASE_DIR / 'data'
DB_DIR.mkdir(parents=True, exist_ok=True)

LEARNERS_DB = DB_DIR / 'learners.db'
ENTRIES_DB = DB_DIR / 'daily_entries.db'


def init_databases():
    # learners table
    conn = sqlite3.connect(LEARNERS_DB)
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS learners (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            class_name TEXT NOT NULL,
            learner_name TEXT NOT NULL,
            learner_email TEXT NOT NULL,
            parent_name TEXT NOT NULL,
            parent_email TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

    # daily_entries table
    conn = sqlite3.connect(ENTRIES_DB)
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS daily_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            learner_id INTEGER NOT NULL,
            present INTEGER NOT NULL,
            homework_level TEXT,
            homework_description TEXT,
            comments TEXT,
            next_intervention_date TEXT,
            email_sent INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(learner_id) REFERENCES learners(id)
        )
    ''')
    
    try:
        cur.execute("ALTER TABLE daily_entries ADD COLUMN next_intervention_date TEXT")
    except sqlite3.OperationalError:
        pass
        
    conn.commit()
    conn.close()


def import_csv(csv_path=None):
    if csv_path is None:
        csv_path = DB_DIR / 'MasterData.csv'
    else:
        csv_path = Path(csv_path)

    if not csv_path.exists():
        print(f"❌ CSV not found: {csv_path.resolve()}")
        print(f"💡 Place MasterData.csv in: {DB_DIR.resolve()}")
        return

    try:
        try:
            df = pd.read_csv(csv_path, encoding='utf-8')
        except UnicodeDecodeError:
            df = pd.read_csv(csv_path, encoding='latin1')
            print("⚠️ Used latin1 encoding")
    except Exception as e:
        print(f"❌ Failed to read CSV: {e}")
        return

    col_map = {
        'Klas': 'class_name',
        'Leerder': 'learner_name',
        'LeerderEpos': 'learner_email',
        'Ouer': 'parent_name',
        'OuerEpos': 'parent_email'
    }

    df.columns = df.columns.str.strip()
    missing = [k for k in col_map if k not in df.columns]
    if missing:
        print(f"❌ Missing required columns: {missing}")
        print(f"   Found columns: {list(df.columns)}")
        return

    df = df.rename(columns=col_map)
    expected = ['class_name', 'learner_name', 'learner_email', 'parent_name', 'parent_email']
    df = df[expected]

    conn = sqlite3.connect(LEARNERS_DB)
    df.to_sql('learners', conn, if_exists='append', index=False)
    conn.close()
    print(f"✅ Imported {len(df)} records from {csv_path.name}")


def get_learners_by_class(cls):
    conn = sqlite3.connect(LEARNERS_DB)
    df = pd.read_sql_query('SELECT * FROM learners WHERE class_name = ?', conn, params=(cls,))
    conn.close()
    return df
    
def get_all_learners():
    conn = sqlite3.connect(LEARNERS_DB)
    df = pd.read_sql_query('SELECT * FROM learners', conn)
    conn.close()
    return df

def save_learners_dataframe(df):
    conn = sqlite3.connect(LEARNERS_DB)
    cur = conn.cursor()
    cur.execute("DELETE FROM learners")
    conn.commit()
    df.to_sql('learners', conn, if_exists='append', index=False)
    conn.close()


def get_learner_by_id(learner_id):
    conn = sqlite3.connect(LEARNERS_DB)
    conn.row_factory = sqlite3.Row
    cur = conn.execute('SELECT * FROM learners WHERE id = ?', (learner_id,))
    row = cur.fetchone()
    conn.close()
    return row


def save_daily_entry(date, learner_id, present, hw_level, hw_desc, comments, next_int_date):
    conn = sqlite3.connect(ENTRIES_DB)
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO daily_entries 
        (date, learner_id, present, homework_level, homework_description, comments, next_intervention_date)
        VALUES (?,?,?,?,?,?,?)
    ''', (date, int(learner_id), int(present), hw_level, hw_desc, comments, next_int_date))
    conn.commit()
    entry_id = cur.lastrowid
    conn.close()
    return entry_id


def get_entries_by_date(date):
    conn = sqlite3.connect(ENTRIES_DB)
    df = pd.read_sql_query('SELECT * FROM daily_entries WHERE date = ?', conn, params=(date,))
    conn.close()
    return df


def mark_email_sent(entry_id):
    conn = sqlite3.connect(ENTRIES_DB)
    cur = conn.cursor()
    cur.execute("UPDATE daily_entries SET email_sent=1 WHERE id=?", (entry_id,))
    conn.commit()
    conn.close()
    
def reset_email_sent_for_date(date):
    """Reset email_sent flag for all entries on a given date (allows resending)."""
    entries_db = DB_DIR / 'daily_entries.db'
    conn = sqlite3.connect(entries_db)
    cur = conn.cursor()
    cur.execute("UPDATE daily_entries SET email_sent = 0 WHERE date = ?", (date,))
    conn.commit()
    conn.close()

def get_learner_report(learner_id, start_date, end_date):
    """Retrieve all daily records for a specific learner within a specific date range."""
    conn = sqlite3.connect(ENTRIES_DB)
    query = 'SELECT * FROM daily_entries WHERE learner_id = ? AND date >= ? AND date <= ?'
    df = pd.read_sql_query(query, conn, params=(int(learner_id), start_date, end_date))
    conn.close()
    return df

def add_learner(name, class_group, learner_email, parent_email, parent_name):
    conn = sqlite3.connect(LEARNERS_DB)
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO learners (learner_name, class_name, learner_email, parent_email, parent_name)
        VALUES (?, ?, ?, ?, ?)
    ''', (name, class_group, learner_email, parent_email, parent_name))
    conn.commit()
    conn.close()

def update_learner(learner_id, name, class_group, learner_email, parent_email, parent_name):
    conn = sqlite3.connect(LEARNERS_DB)
    cur = conn.cursor()
    cur.execute('''
        UPDATE learners 
        SET learner_name=?, class_name=?, learner_email=?, parent_email=?, parent_name=?
        WHERE id=?
    ''', (name, class_group, learner_email, parent_email, parent_name, learner_id))
    conn.commit()
    conn.close()

def delete_learner(learner_id):
    conn = sqlite3.connect(LEARNERS_DB)
    cur = conn.cursor()
    cur.execute('DELETE FROM learners WHERE id=?', (learner_id,))
    conn.commit()
    conn.close()

def get_all_entries_with_names():
    """Retrieve all daily entries joined with learner names for display."""
    conn = sqlite3.connect(ENTRIES_DB)
    # Since learners are in a separate DB file, we attach it
    conn.execute(f"ATTACH DATABASE '{LEARNERS_DB}' AS ldb")
    query = '''
        SELECT 
            e.id, e.date, l.learner_name, l.class_name, 
            e.present, e.homework_level, e.homework_description, 
            e.comments, e.next_intervention_date, e.email_sent
        FROM daily_entries e
        JOIN ldb.learners l ON e.learner_id = l.id
        ORDER BY e.date DESC, l.learner_name ASC
    '''
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

def update_daily_entry(entry_id, date, present, hw_level, hw_desc, comments, next_int_date):
    """Update an existing daily entry."""
    conn = sqlite3.connect(ENTRIES_DB)
    cur = conn.cursor()
    cur.execute('''
        UPDATE daily_entries 
        SET date=?, present=?, homework_level=?, homework_description=?, comments=?, next_intervention_date=?
        WHERE id=?
    ''', (date, int(present), hw_level, hw_desc, comments, next_int_date, int(entry_id)))
    conn.commit()
    conn.close()

def delete_daily_entry(entry_id):
    """Delete a specific daily entry."""
    conn = sqlite3.connect(ENTRIES_DB)
    cur = conn.cursor()
    cur.execute('DELETE FROM daily_entries WHERE id=?', (int(entry_id),))
    conn.commit()
    conn.close()
