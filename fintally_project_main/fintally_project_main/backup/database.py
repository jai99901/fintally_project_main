"""
Database operations for FinTally
"""
import sqlite3
from datetime import datetime
from config import DATABASE_PATH, DEFAULT_CATEGORIES

def get_connection():
    """Get database connection"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row  # Return rows as dictionaries
    return conn

def init_database():
    """Initialize database with required tables"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            email TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            monthly_salary REAL DEFAULT 0,
            theme TEXT DEFAULT 'light'
        )
    ''')
    
    # Expenses table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            expense_date DATE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
    ''')
    
    # Categories table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            color TEXT NOT NULL,
            is_custom INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
            UNIQUE(user_id, name)
        )
    ''')
    
    # Income history table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS income_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            month_year TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
            UNIQUE(user_id, month_year)
        )
    ''')
    
    # Create indexes for performance
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_expenses_user_date ON expenses(user_id, expense_date)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_expenses_category ON expenses(user_id, category)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_income_user_month ON income_history(user_id, month_year)')
    
    conn.commit()
    conn.close()
    
    print("Database initialized successfully")

# User operations
def create_user(username, password_hash, email=None):
    """Create a new user"""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO users (username, password_hash, email)
            VALUES (?, ?, ?)
        ''', (username, password_hash, email))
        
        user_id = cursor.lastrowid
        
        # Add default categories for the user
        for category, color in DEFAULT_CATEGORIES.items():
            cursor.execute('''
                INSERT INTO categories (user_id, name, color, is_custom)
                VALUES (?, ?, ?, ?)
            ''', (user_id, category, color, 0))
        
        conn.commit()
        return user_id
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()

def get_user_by_username(username):
    """Get user by username"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
    user = cursor.fetchone()
    
    conn.close()
    return dict(user) if user else None

def update_user_theme(user_id, theme):
    """Update user theme preference"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE users SET theme = ? WHERE id = ?
    ''', (theme, user_id))
    
    conn.commit()
    conn.close()

def update_user_salary(user_id, salary):
    """Update user's monthly salary"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE users SET monthly_salary = ? WHERE id = ?
    ''', (salary, user_id))
    
    conn.commit()
    conn.close()

# Expense operations
def add_expense(user_id, amount, category, description, expense_date):
    """Add a new expense"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO expenses (user_id, amount, category, description, expense_date)
        VALUES (?, ?, ?, ?, ?)
    ''', (user_id, amount, category, description, expense_date))
    
    expense_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return expense_id

def get_expenses(user_id, limit=None, month=None, year=None):
    """Get expenses for a user with optional filters"""
    conn = get_connection()
    cursor = conn.cursor()
    
    query = '''
        SELECT id, amount, category, description, 
               expense_date as date, created_at
        FROM expenses 
        WHERE user_id = ?
    '''
    params = [user_id]
    
    if month and year:
        query += ' AND strftime("%Y-%m", expense_date) = ?'
        params.append(f"{year:04d}-{month:02d}")
    
    query += ' ORDER BY expense_date DESC, created_at DESC'
    
    if limit:
        query += ' LIMIT ?'
        params.append(limit)
    
    cursor.execute(query, params)
    expenses = cursor.fetchall()
    conn.close()
    
    return [dict(expense) for expense in expenses]

def get_expenses_summary(user_id, month=None, year=None):
    """Get expense summary by category"""
    conn = get_connection()
    cursor = conn.cursor()
    
    query = '''
        SELECT category, SUM(amount) as total, COUNT(*) as count
        FROM expenses 
        WHERE user_id = ?
    '''
    params = [user_id]
    
    if month and year:
        query += ' AND strftime("%Y-%m", expense_date) = ?'
        params.append(f"{year:04d}-{month:02d}")
    
    query += ' GROUP BY category ORDER BY total DESC'
    
    cursor.execute(query, params)
    summary = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in summary]

def delete_expense(expense_id, user_id):
    """Delete an expense"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        DELETE FROM expenses WHERE id = ? AND user_id = ?
    ''', (expense_id, user_id))
    
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    
    return deleted

# Category operations
def get_categories(user_id):
    """Get all categories for a user"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT name, color, is_custom 
        FROM categories 
        WHERE user_id = ?
        ORDER BY is_custom, name
    ''', (user_id,))
    
    categories = cursor.fetchall()
    conn.close()
    
    return {row['name']: row['color'] for row in categories}

def add_category(user_id, name, color):
    """Add a custom category"""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO categories (user_id, name, color, is_custom)
            VALUES (?, ?, ?, 1)
        ''', (user_id, name, color))
        
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def delete_category(user_id, name):
    """Delete a custom category"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        DELETE FROM categories 
        WHERE user_id = ? AND name = ? AND is_custom = 1
    ''', (user_id, name))
    
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    
    return deleted

# Income operations
def set_monthly_income(user_id, amount, month_year):
    """Set monthly income for a specific month"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT OR REPLACE INTO income_history (user_id, amount, month_year)
        VALUES (?, ?, ?)
    ''', (user_id, amount, month_year))
    
    conn.commit()
    conn.close()

def get_monthly_income(user_id, month_year):
    """Get monthly income for a specific month"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT amount FROM income_history 
        WHERE user_id = ? AND month_year = ?
    ''', (user_id, month_year))
    
    result = cursor.fetchone()
    conn.close()
    
    return result['amount'] if result else 0.0

def get_income_history(user_id, limit=12):
    """Get income history for a user"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT month_year, amount 
        FROM income_history 
        WHERE user_id = ?
        ORDER BY month_year DESC
        LIMIT ?
    ''', (user_id, limit))
    
    history = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in history]

# Analytics operations
def get_monthly_summary(user_id, year):
    """Get monthly summary for a year"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT 
            strftime("%Y-%m", expense_date) as month,
            SUM(amount) as total_expenses,
            COUNT(*) as transaction_count
        FROM expenses 
        WHERE user_id = ? AND strftime("%Y", expense_date) = ?
        GROUP BY strftime("%Y-%m", expense_date)
        ORDER BY month
    ''', (user_id, str(year)))
    
    summary = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in summary]

def get_yearly_summary(user_id):
    """Get yearly summary"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT 
            strftime("%Y", expense_date) as year,
            SUM(amount) as total_expenses,
            COUNT(*) as transaction_count
        FROM expenses 
        WHERE user_id = ?
        GROUP BY strftime("%Y", expense_date)
        ORDER BY year DESC
    ''', (user_id,))
    
    summary = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in summary]