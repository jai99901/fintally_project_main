# database.py - COMPLETE VERSION WITH ALL CORRECTIONS
import mysql.connector
from datetime import datetime, timedelta
import json
from config import Config

class Database:
    def __init__(self):
        self.connection = None
        self.connect()
    
    def connect(self):
        """Connect to MySQL database"""
        try:
            self.connection = mysql.connector.connect(
                host=Config.DB_HOST,
                user=Config.DB_USER,
                password=Config.DB_PASSWORD,
                database=Config.DB_NAME,
                port=Config.DB_PORT,
                autocommit=False
            )
            self.connection.autocommit = False
            print("✅ Database connection established")
            
            # Check if tables exist, create them if not
            if not self._tables_exist():
                print("⚠️ Tables missing, creating schema...")
                self._create_tables()
            
            return True
        except mysql.connector.Error as e:
            print(f"❌ Error connecting to database: {e}")
            return self.create_database()
    
    def _tables_exist(self):
        """Check if all required tables exist"""
        try:
            cursor = self.connection.cursor()
            required_tables = ['users', 'categories', 'transactions', 'savings_goals', 'bill_reminders']
            
            for table in required_tables:
                cursor.execute(f"SELECT 1 FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA = '{Config.DB_NAME}' AND TABLE_NAME = '{table}'")
                if not cursor.fetchone():
                    cursor.close()
                    return False
            
            cursor.close()
            return True
        except Exception as e:
            print(f"⚠️ Error checking tables: {e}")
            return False
    
    def _create_tables(self):
        """Create all database tables"""
        try:
            cursor = self.connection.cursor()
            
            # Create users table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    email VARCHAR(100),
                    full_name VARCHAR(100),
                    theme VARCHAR(20) DEFAULT 'dark',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_login TIMESTAMP NULL,
                    INDEX idx_username (username)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
            # Create categories table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS categories (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    name VARCHAR(50) NOT NULL,
                    type ENUM('income', 'expense') NOT NULL,
                    icon VARCHAR(10) DEFAULT '💰',
                    color VARCHAR(20),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    UNIQUE KEY unique_user_category (user_id, name, type),
                    INDEX idx_user_type (user_id, type)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
            # Create transactions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS transactions (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    category_id INT,
                    amount DECIMAL(10, 2) NOT NULL,
                    description TEXT,
                    type ENUM('income', 'expense') NOT NULL,
                    date DATE NOT NULL,
                    payment_method VARCHAR(50) DEFAULT 'cash',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL,
                    INDEX idx_user_date (user_id, date),
                    INDEX idx_user_type (user_id, type),
                    INDEX idx_date (date)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
            # Create savings_goals table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS savings_goals (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    name VARCHAR(100) NOT NULL,
                    target_amount DECIMAL(10, 2) NOT NULL,
                    current_amount DECIMAL(10, 2) DEFAULT 0,
                    target_date DATE NOT NULL,
                    icon VARCHAR(10) DEFAULT '💰',
                    color VARCHAR(20),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    INDEX idx_user_date (user_id, target_date)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)

            # Create bill_reminders table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS bill_reminders (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    title VARCHAR(100) NOT NULL,
                    amount DECIMAL(10, 2) NOT NULL,
                    due_date DATE NOT NULL,
                    category VARCHAR(50),
                    status VARCHAR(20) DEFAULT 'Pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    INDEX idx_user_due_date (user_id, due_date),
                    INDEX idx_user_status (user_id, status)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)

            # Create bill_reminders table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS bill_reminders (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    title VARCHAR(100) NOT NULL,
                    amount DECIMAL(10, 2) NOT NULL,
                    due_date DATE NOT NULL,
                    category VARCHAR(50),
                    status VARCHAR(20) DEFAULT 'Pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    INDEX idx_user_due_date (user_id, due_date),
                    INDEX idx_user_status (user_id, status)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
            self.connection.commit()
            cursor.close()
            print("✅ All tables created successfully")
            return True
        except Exception as e:
            print(f"❌ Error creating tables: {e}")
            return False
    
    def create_database(self):
        """Create database and tables if they don't exist"""
        try:
            # First connect without database
            temp_conn = mysql.connector.connect(
                host=Config.DB_HOST,
                user=Config.DB_USER,
                password=Config.DB_PASSWORD,
                port=Config.DB_PORT
            )
            cursor = temp_conn.cursor()
            
            # Create database
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {Config.DB_NAME} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            cursor.execute(f"USE {Config.DB_NAME}")
            
            # Create users table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    email VARCHAR(100),
                    full_name VARCHAR(100),
                    theme VARCHAR(20) DEFAULT 'dark',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_login TIMESTAMP NULL,
                    INDEX idx_username (username)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
            # Create categories table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS categories (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    name VARCHAR(50) NOT NULL,
                    type ENUM('income', 'expense') NOT NULL,
                    icon VARCHAR(10) DEFAULT '💰',
                    color VARCHAR(20),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    UNIQUE KEY unique_user_category (user_id, name, type),
                    INDEX idx_user_type (user_id, type)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
            # Create transactions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS transactions (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    category_id INT,
                    amount DECIMAL(10, 2) NOT NULL,
                    description TEXT,
                    type ENUM('income', 'expense') NOT NULL,
                    date DATE NOT NULL,
                    payment_method VARCHAR(50) DEFAULT 'cash',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL,
                    INDEX idx_user_date (user_id, date),
                    INDEX idx_user_type (user_id, type),
                    INDEX idx_date (date)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
            # Create budgets table (Removed as per request)
            # Skipping budgets table creation
            
            # Create savings_goals table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS savings_goals (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    name VARCHAR(100) NOT NULL,
                    target_amount DECIMAL(10, 2) NOT NULL,
                    current_amount DECIMAL(10, 2) DEFAULT 0,
                    target_date DATE NOT NULL,
                    icon VARCHAR(10) DEFAULT '💰',
                    color VARCHAR(20),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    INDEX idx_user_date (user_id, target_date)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
            temp_conn.commit()
            cursor.close()
            temp_conn.close()
            
            # Now connect to the new database
            success = self.connect()
            
            # Add theme column if it doesn't exist
            if success:
                try:
                    cursor = self.connection.cursor()
                    # Check if theme column exists
                    cursor.execute("""
                        SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS 
                        WHERE TABLE_NAME = 'users' AND COLUMN_NAME = 'theme'
                    """)
                    
                    if not cursor.fetchone():
                        # Column doesn't exist, add it
                        cursor.execute("""
                            ALTER TABLE users ADD COLUMN theme VARCHAR(20) DEFAULT 'dark'
                        """)
                        self.connection.commit()
                        print("✅ Theme column added to users table")
                    
                    cursor.close()
                except Exception as e:
                    print(f"⚠️ Could not add theme column: {e}")
            
            return success
            
        except mysql.connector.Error as e:
            print(f"❌ Error creating database: {e}")
            return False
    
    def close(self):
        """Close database connection"""
        if self.connection and self.connection.is_connected():
            self.connection.close()
            print("Database connection closed")
    
    def is_connected(self):
        """Check if database is connected"""
        try:
            if self.connection and self.connection.is_connected():
                self.connection.ping(reconnect=True, attempts=1, delay=0)
                return True
            return False
        except:
            return False

# Create global database instance
db = Database()

# ==================== ERROR HANDLER DECORATOR ====================
def db_error_handler(func):
    """Decorator to handle database errors"""
    def wrapper(*args, **kwargs):
        try:
            # Ensure connection is active
            if not db.connection or not db.connection.is_connected():
                db.connect()
            
            result = func(*args, **kwargs)
            return result
        except mysql.connector.Error as e:
            print(f"Database error in {func.__name__}: {e}")
            # Try to reconnect once
            try:
                db.connect()
                return func(*args, **kwargs)
            except:
                return None
        except Exception as e:
            print(f"Unexpected error in {func.__name__}: {e}")
            return None
    return wrapper

# ==================== NEW FUNCTIONS FOR SEPARATE INCOME/EXPENSE ====================
@db_error_handler
def get_expense_categories():
    """Return predefined expense categories (UI-only list)"""
    return Config.DEFAULT_EXPENSE_CATEGORIES

@db_error_handler
def get_income_sources():
    """Return predefined income sources (UI-only list)"""
    return Config.DEFAULT_INCOME_SOURCES

@db_error_handler
def create_or_get_category(user_id, category_name, category_type):
    """Create a category if it doesn't exist, or return existing one"""
    try:
        cursor = db.connection.cursor(dictionary=True)
        
        # First, check if category exists for this user
        cursor.execute("""
            SELECT id FROM categories 
            WHERE user_id = %s AND name = %s AND type = %s
        """, (user_id, category_name, category_type))
        
        category = cursor.fetchone()
        
        if category:
            category_id = category['id']
        else:
            # Get icon based on category name
            icon = "💰"
            if category_type == "expense":
                expense_cats = get_expense_categories()
                for cat in expense_cats:
                    if cat["name"] == category_name:
                        icon = cat.get("icon", "💰")
                        break
            else:
                income_cats = get_income_sources()
                for cat in income_cats:
                    if cat["name"] == category_name:
                        icon = cat.get("icon", "💰")
                        break
            
            # Create new category
            cursor.execute("""
                INSERT INTO categories (user_id, name, type, icon)
                VALUES (%s, %s, %s, %s)
            """, (user_id, category_name, category_type, icon))
            
            category_id = cursor.lastrowid
        
        db.connection.commit()
        cursor.close()
        return category_id
        
    except mysql.connector.Error as e:
        print(f"Error creating/getting category: {e}")
        db.connection.rollback()
        return None

@db_error_handler
def create_expense_transaction(user_id, category_name, amount, description, date, payment_method='cash'):
    """Create an expense transaction"""
    category_id = create_or_get_category(user_id, category_name, 'expense')
    if not category_id:
        return None
    
    return create_transaction(
        user_id=user_id,
        category_id=category_id,
        amount=amount,
        description=description,
        date=date,
        transaction_type='expense',
        payment_method=payment_method
    )

@db_error_handler
def create_income_transaction(user_id, source_name, amount, description, date, payment_method='cash'):
    """Create an income transaction"""
    category_id = create_or_get_category(user_id, source_name, 'income')
    if not category_id:
        return None
    
    return create_transaction(
        user_id=user_id,
        category_id=category_id,
        amount=amount,
        description=description,
        date=date,
        transaction_type='income',
        payment_method=payment_method
    )

# ==================== USER FUNCTIONS ====================
@db_error_handler
def create_user(username, password_hash, email=None, full_name=None):
    try:
        cursor = db.connection.cursor()
        cursor.execute("""
            INSERT INTO users (username, password_hash, email, full_name)
            VALUES (%s, %s, %s, %s)
        """, (username, password_hash, email, full_name))
        
        user_id = cursor.lastrowid
        db.connection.commit()
        
        # Create default categories for new user
        create_default_categories(user_id)
        
        cursor.close()
        return True, "User created successfully", user_id
    except mysql.connector.Error as e:
        db.connection.rollback()
        if e.errno == 1062:  # Duplicate entry
            return False, "Username already exists", None
        return False, f"Error creating user: {e}", None

@db_error_handler
def get_user_by_username(username):
    try:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cursor.fetchone()
        cursor.close()
        return user
    except mysql.connector.Error as e:
        print(f"Error getting user: {e}")
        return None

@db_error_handler
def user_exists(username):
    user = get_user_by_username(username)
    return user is not None

@db_error_handler
def update_user_profile(user_id, full_name=None, email=None):
    """Update user profile information"""
    try:
        cursor = db.connection.cursor()
        
        if full_name is not None:
            cursor.execute("UPDATE users SET full_name = %s WHERE id = %s", (full_name, user_id))
        
        if email is not None:
            cursor.execute("UPDATE users SET email = %s WHERE id = %s", (email, user_id))
        
        db.connection.commit()
        cursor.close()
        return True, "Profile updated successfully"
    except mysql.connector.Error as e:
        print(f"❌ Error updating user profile: {e}")
        return False, str(e)

@db_error_handler
def update_user_theme(user_id, theme):
    """Update user theme preference (dark/light)"""
    try:
        cursor = db.connection.cursor()
        cursor.execute("UPDATE users SET theme = %s WHERE id = %s", (theme, user_id))
        db.connection.commit()
        cursor.close()
        return True, "Theme updated successfully"
    except mysql.connector.Error as e:
        print(f"❌ Error updating theme: {e}")
        return False, str(e)

@db_error_handler
def get_user_theme(user_id):
    """Get user theme preference"""
    try:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("SELECT theme FROM users WHERE id = %s", (user_id,))
        result = cursor.fetchone()
        cursor.close()
        return result.get('theme', 'dark') if result else 'dark'
    except mysql.connector.Error as e:
        print(f"❌ Error getting theme: {e}")
        return 'dark'

@db_error_handler
def update_user_last_login(user_id):
    try:
        cursor = db.connection.cursor()
        cursor.execute("UPDATE users SET last_login = NOW() WHERE id = %s", (user_id,))
        db.connection.commit()
        cursor.close()
        return True
    except mysql.connector.Error as e:
        print(f"Error updating last login: {e}")
        return False

@db_error_handler
def create_default_categories(user_id):
    """Create default categories for a new user"""
    try:
        cursor = db.connection.cursor()
        
        # Insert default expense categories
        for cat in Config.DEFAULT_EXPENSE_CATEGORIES:
            cursor.execute("""
                INSERT INTO categories (user_id, name, type, icon)
                VALUES (%s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE icon = VALUES(icon)
            """, (user_id, cat['name'], 'expense', cat['icon']))
        
        # Insert default income sources
        for src in Config.DEFAULT_INCOME_SOURCES:
            cursor.execute("""
                INSERT INTO categories (user_id, name, type, icon)
                VALUES (%s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE icon = VALUES(icon)
            """, (user_id, src['name'], 'income', src['icon']))
        
        db.connection.commit()
        cursor.close()
        return True
    except mysql.connector.Error as e:
        print(f"Error creating default categories: {e}")
        db.connection.rollback()
        return False

# ==================== CATEGORY FUNCTIONS ====================
@db_error_handler
def get_categories(user_id, type_filter=None):
    try:
        cursor = db.connection.cursor(dictionary=True)
        if type_filter:
            cursor.execute("""
                SELECT * FROM categories 
                WHERE user_id = %s AND type = %s
                ORDER BY name
            """, (user_id, type_filter))
        else:
            cursor.execute("""
                SELECT * FROM categories 
                WHERE user_id = %s 
                ORDER BY type, name
            """, (user_id,))
        categories = cursor.fetchall()
        cursor.close()
        return categories
    except mysql.connector.Error as e:
        print(f"Error getting categories: {e}")
        return []

# ==================== TRANSACTION FUNCTIONS ====================
@db_error_handler
def create_transaction(user_id, category_id, amount, description, date, transaction_type, payment_method='cash'):
    try:
        cursor = db.connection.cursor()
        cursor.execute("""
            INSERT INTO transactions 
            (user_id, category_id, amount, description, date, type, payment_method)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (user_id, category_id, amount, description, date, transaction_type, payment_method))
        
        transaction_id = cursor.lastrowid
        db.connection.commit()
        cursor.close()
        return transaction_id
    except mysql.connector.Error as e:
        print(f"Error creating transaction: {e}")
        db.connection.rollback()
        return None

@db_error_handler
def get_transactions(user_id, limit=None, start_date=None, end_date=None, 
                     transaction_type=None, category_id=None, min_amount=None, max_amount=None):
    try:
        cursor = db.connection.cursor(dictionary=True)
        
        query = """
            SELECT t.*, c.name as category_name, c.icon as category_icon
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE t.user_id = %s
        """
        params = [user_id]
        
        if start_date:
            query += " AND t.date >= %s"
            params.append(start_date)
        
        if end_date:
            query += " AND t.date <= %s"
            params.append(end_date)
        
        if transaction_type:
            query += " AND t.type = %s"
            params.append(transaction_type)
        
        if category_id:
            query += " AND t.category_id = %s"
            params.append(category_id)
        
        if min_amount is not None:
            query += " AND t.amount >= %s"
            params.append(float(min_amount))
        
        if max_amount is not None:
            query += " AND t.amount <= %s"
            params.append(float(max_amount))
        
        query += " ORDER BY t.date DESC, t.created_at DESC"
        
        if limit:
            query += " LIMIT %s"
            params.append(limit)
        
        cursor.execute(query, tuple(params))
        transactions = cursor.fetchall()
        cursor.close()
        
        # Convert Decimal to float for JSON serialization
        for trans in transactions:
            trans['amount'] = float(trans['amount'])
            
        return transactions
    except mysql.connector.Error as e:
        print(f"Error getting transactions: {e}")
        return []

@db_error_handler
def get_transaction_by_id(transaction_id):
    try:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT t.*, c.name as category_name, c.icon as category_icon
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE t.id = %s
        """, (transaction_id,))
        transaction = cursor.fetchone()
        cursor.close()
        
        if transaction:
            transaction['amount'] = float(transaction['amount'])
        
        return transaction
    except mysql.connector.Error as e:
        print(f"Error fetching transaction: {e}")
        return None

@db_error_handler
def update_transaction(transaction_id, **kwargs):
    try:
        cursor = db.connection.cursor()
        
        if not kwargs:
            return False
        
        set_clause = ", ".join([f"{key} = %s" for key in kwargs.keys()])
        query = f"UPDATE transactions SET {set_clause} WHERE id = %s"
        
        params = list(kwargs.values())
        params.append(transaction_id)
        
        cursor.execute(query, tuple(params))
        db.connection.commit()
        cursor.close()
        return True
    except mysql.connector.Error as e:
        print(f"Error updating transaction: {e}")
        db.connection.rollback()
        return False

@db_error_handler
def delete_transaction(transaction_id):
    try:
        cursor = db.connection.cursor()
        cursor.execute("DELETE FROM transactions WHERE id = %s", (transaction_id,))
        db.connection.commit()
        cursor.close()
        return True
    except mysql.connector.Error as e:
        print(f"Error deleting transaction: {e}")
        db.connection.rollback()
        return False

@db_error_handler
def get_transaction_summary(user_id, start_date=None, end_date=None):
    try:
        cursor = db.connection.cursor(dictionary=True)
        
        query = """
            SELECT type, COUNT(*) as count, SUM(amount) as total
            FROM transactions
            WHERE user_id = %s
        """
        params = [user_id]
        
        if start_date:
            query += " AND date >= %s"
            params.append(start_date)
        
        if end_date:
            query += " AND date <= %s"
            params.append(end_date)
        
        query += " GROUP BY type"
        
        cursor.execute(query, tuple(params))
        summary = cursor.fetchall()
        cursor.close()
        
        # Convert Decimal to float
        for item in summary:
            item['total'] = float(item['total']) if item['total'] else 0.0
            
        return summary
    except mysql.connector.Error as e:
        print(f"Error getting transaction summary: {e}")
        return []

@db_error_handler
def get_monthly_summary(user_id, year):
    try:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT 
                MONTH(date) as month,
                SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END) as total_income,
                SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END) as total_expense,
                COUNT(*) as transaction_count
            FROM transactions
            WHERE user_id = %s AND YEAR(date) = %s
            GROUP BY MONTH(date)
            ORDER BY month
        """, (user_id, year))
        summary = cursor.fetchall()
        cursor.close()
        
        # Convert Decimal to float
        for item in summary:
            item['total_income'] = float(item['total_income']) if item['total_income'] else 0.0
            item['total_expense'] = float(item['total_expense']) if item['total_expense'] else 0.0
            
        return summary
    except mysql.connector.Error as e:
        print(f"Error getting monthly summary: {e}")
        return []

@db_error_handler
def get_expenses(user_id, start_date=None, end_date=None):
    return get_transactions(user_id, transaction_type='expense', start_date=start_date, end_date=end_date)

@db_error_handler
def get_incomes(user_id, start_date=None, end_date=None):
    return get_transactions(user_id, transaction_type='income', start_date=start_date, end_date=end_date)

@db_error_handler
def get_expense_by_category(user_id, start_date, end_date):
    try:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT 
                c.name AS category,
                SUM(t.amount) AS total,
                COUNT(t.id) AS count
            FROM transactions t
            JOIN categories c ON t.category_id = c.id
            WHERE 
                t.user_id = %s
                AND t.type = 'expense'
                AND t.date BETWEEN %s AND %s
            GROUP BY c.name
            ORDER BY total DESC
        """, (user_id, start_date, end_date))
        
        results = cursor.fetchall()
        cursor.close()
        
        # Convert Decimal to float
        for item in results:
            item['total'] = float(item['total']) if item['total'] else 0.0
            
        return results
    except mysql.connector.Error as e:
        print(f"Error getting expense by category: {e}")
        return []

# ==================== BUDGET FUNCTIONS (REMOVED AS REQUESTED) ====================
# All budget functions have been removed

# ==================== SAVINGS GOALS FUNCTIONS ====================
@db_error_handler
def create_savings_goal(user_id, name, target_amount, current_amount, target_date, icon='💰', color=None):
    try:
        cursor = db.connection.cursor()
        cursor.execute("""
            INSERT INTO savings_goals 
            (user_id, name, target_amount, current_amount, target_date, icon, color)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (user_id, name, float(target_amount), float(current_amount), target_date, icon, color))
        
        goal_id = cursor.lastrowid
        db.connection.commit()
        cursor.close()
        return goal_id
    except mysql.connector.Error as e:
        print(f"Error creating savings goal: {e}")
        db.connection.rollback()
        return None

@db_error_handler
def get_all_goals(user_id):
    try:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT * FROM savings_goals 
            WHERE user_id = %s 
            ORDER BY target_date ASC
        """, (user_id,))
        goals = cursor.fetchall()
        cursor.close()
        
        # Convert Decimal to float
        for goal in goals:
            goal['target_amount'] = float(goal['target_amount'])
            goal['current_amount'] = float(goal['current_amount'])
            
        return goals
    except mysql.connector.Error as e:
        print(f"Error fetching goals: {e}")
        return []

@db_error_handler
def update_goal_amount(goal_id, target_amount=None, current_amount=None):
    """Update goal amounts - can update both target and current amounts"""
    try:
        cursor = db.connection.cursor()
        
        updates = []
        params = []
        
        if target_amount is not None:
            updates.append("target_amount = %s")
            params.append(float(target_amount))
        
        if current_amount is not None:
            updates.append("current_amount = %s")
            params.append(float(current_amount))
        
        if not updates:
            return False
        
        query = f"UPDATE savings_goals SET {', '.join(updates)} WHERE id = %s"
        params.append(goal_id)
        
        cursor.execute(query, tuple(params))
        db.connection.commit()
        cursor.close()
        return True
    except mysql.connector.Error as e:
        print(f"Error updating goal: {e}")
        db.connection.rollback()
        return False

@db_error_handler
def add_to_goal(goal_id, amount):
    try:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("SELECT current_amount, target_amount FROM savings_goals WHERE id = %s", (goal_id,))
        result = cursor.fetchone()
        
        if result:
            new_amount = float(result['current_amount']) + float(amount)
            target_amount = float(result['target_amount'])
            
            # Don't exceed target amount
            if new_amount > target_amount:
                new_amount = target_amount
            
            return update_goal_amount(goal_id, current_amount=new_amount)
        return False
    except mysql.connector.Error as e:
        print(f"Error adding to goal: {e}")
        return False

@db_error_handler
def create_bill_reminder(user_id, title, amount, due_date, category, status='Pending'):
    """Create a new bill / due reminder."""
    try:
        cursor = db.connection.cursor()
        cursor.execute("""
            INSERT INTO bill_reminders (user_id, title, amount, due_date, category, status)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (user_id, title, float(amount), due_date, category, status))
        reminder_id = cursor.lastrowid
        db.connection.commit()
        cursor.close()
        return reminder_id
    except mysql.connector.Error as e:
        print(f"Error creating bill reminder: {e}")
        db.connection.rollback()
        return None

@db_error_handler
def get_upcoming_bill_reminders(user_id, days_ahead=7):
    """Get bill reminders due within the next `days_ahead` days (including today)."""
    try:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT * FROM bill_reminders
            WHERE user_id = %s
              AND due_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL %s DAY)
            ORDER BY due_date ASC, created_at ASC
        """, (user_id, days_ahead))
        rows = cursor.fetchall()
        cursor.close()
        for r in rows:
            r['amount'] = float(r['amount'])
        return rows
    except mysql.connector.Error as e:
        print(f"Error fetching upcoming bill reminders: {e}")
        return []

@db_error_handler
def get_all_bill_reminders(user_id):
    """Get all bill reminders for a user."""
    try:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT * FROM bill_reminders
            WHERE user_id = %s
            ORDER BY due_date ASC, created_at ASC
        """, (user_id,))
        rows = cursor.fetchall()
        cursor.close()
        for r in rows:
            r['amount'] = float(r['amount'])
        return rows
    except mysql.connector.Error as e:
        print(f"Error fetching bill reminders: {e}")
        return []

@db_error_handler
def update_bill_reminder_status(reminder_id, status):
    """Update status (Pending/Paid) of a bill reminder."""
    try:
        cursor = db.connection.cursor()
        cursor.execute("""
            UPDATE bill_reminders
            SET status = %s
            WHERE id = %s
        """, (status, reminder_id))
        db.connection.commit()
        cursor.close()
        return True
    except mysql.connector.Error as e:
        print(f"Error updating bill reminder status: {e}")
        db.connection.rollback()
        return False

@db_error_handler
def delete_bill_reminder(reminder_id):
    """Delete a bill reminder."""
    try:
        cursor = db.connection.cursor()
        cursor.execute("DELETE FROM bill_reminders WHERE id = %s", (reminder_id,))
        db.connection.commit()
        cursor.close()
        return True
    except mysql.connector.Error as e:
        print(f"Error deleting bill reminder: {e}")
        db.connection.rollback()
        return False

# ==================== ANALYTICS FUNCTIONS ====================
@db_error_handler
def get_category_breakdown(user_id, start_date=None, end_date=None, transaction_type='expense'):
    try:
        cursor = db.connection.cursor(dictionary=True)
        
        query = """
            SELECT 
                c.name as category_name,
                c.icon as category_icon,
                COUNT(t.id) as transaction_count,
                SUM(t.amount) as total_amount
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE t.user_id = %s AND t.type = %s
        """
        params = [user_id, transaction_type]
        
        if start_date:
            query += " AND t.date >= %s"
            params.append(start_date)
        
        if end_date:
            query += " AND t.date <= %s"
            params.append(end_date)
        
        query += " GROUP BY c.id, c.name, c.icon"
        query += " ORDER BY total_amount DESC"
        
        cursor.execute(query, tuple(params))
        breakdown = cursor.fetchall()
        cursor.close()
        
        # Convert Decimal to float
        for item in breakdown:
            item['total_amount'] = float(item['total_amount']) if item['total_amount'] else 0.0
            
        return breakdown
    except mysql.connector.Error as e:
        print(f"Error getting category breakdown: {e}")
        return []

@db_error_handler
def get_daily_totals(user_id, start_date=None, end_date=None):
    try:
        cursor = db.connection.cursor(dictionary=True)
        
        query = """
            SELECT 
                date,
                SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END) as daily_income,
                SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END) as daily_expense,
                COUNT(*) as transaction_count
            FROM transactions
            WHERE user_id = %s
        """
        params = [user_id]
        
        if start_date:
            query += " AND date >= %s"
            params.append(start_date)
        
        if end_date:
            query += " AND date <= %s"
            params.append(end_date)
        
        query += " GROUP BY date"
        query += " ORDER BY date DESC"
        
        cursor.execute(query, tuple(params))
        totals = cursor.fetchall()
        cursor.close()
        
        # Convert Decimal to float
        for item in totals:
            item['daily_income'] = float(item['daily_income']) if item['daily_income'] else 0.0
            item['daily_expense'] = float(item['daily_expense']) if item['daily_expense'] else 0.0
            
        return totals
    except mysql.connector.Error as e:
        print(f"Error getting daily totals: {e}")
        return []

# ==================== EXPORT FUNCTION ====================
@db_error_handler
def export_user_data(user_id):
    try:
        cursor = db.connection.cursor(dictionary=True)
        
        cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
        user_data = cursor.fetchone()
        
        cursor.execute("SELECT * FROM categories WHERE user_id = %s", (user_id,))
        categories = cursor.fetchall()
        
        cursor.execute("SELECT * FROM transactions WHERE user_id = %s", (user_id,))
        transactions = cursor.fetchall()
        
        # Budgets removed
        
        cursor.execute("SELECT * FROM savings_goals WHERE user_id = %s", (user_id,))
        goals = cursor.fetchall()
        
        cursor.close()
        
        # Convert Decimal to float for JSON serialization
        for trans in transactions:
            trans['amount'] = float(trans['amount'])
        
        for goal in goals:
            goal['target_amount'] = float(goal['target_amount'])
            goal['current_amount'] = float(goal['current_amount'])
        
        return {
            'user': user_data,
            'categories': categories,
            'transactions': transactions,
            'goals': goals,
            'export_date': datetime.now().isoformat(),
            'app_name': Config.APP_NAME,
            'app_version': Config.APP_VERSION
        }
    except mysql.connector.Error as e:
        print(f"Error exporting data: {e}")
        return None

# ==================== TEST CONNECTION ====================
def test_connection():
    """Test database connection"""
    try:
        if db.is_connected():
            print("✅ Database connection is active")
            return True
        else:
            print("❌ Database connection is not active")
            return db.connect()
    except Exception as e:
        print(f"❌ Connection test failed: {e}")
        return False

# Initialize database on import
print("Initializing database...")
if test_connection():
    print("Database ready")
else:
    print("Failed to initialize database")