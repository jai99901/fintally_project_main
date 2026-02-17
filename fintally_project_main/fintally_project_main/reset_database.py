#!/usr/bin/env python3
"""
Database Reset Utility - Use this script to reset or repair the database schema
"""

import mysql.connector
from config import Config

def reset_database():
    """Drop and recreate the fintally database with all tables"""
    try:
        # Connect without database
        print("🔄 Connecting to MySQL server...")
        conn = mysql.connector.connect(
            host=Config.DB_HOST,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            port=Config.DB_PORT
        )
        cursor = conn.cursor()
        
        # Drop existing database
        print(f"🗑️  Dropping database '{Config.DB_NAME}' if it exists...")
        cursor.execute(f"DROP DATABASE IF EXISTS {Config.DB_NAME}")
        
        # Create new database
        print(f"📦 Creating database '{Config.DB_NAME}'...")
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {Config.DB_NAME} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cursor.execute(f"USE {Config.DB_NAME}")
        
        # Create users table
        print("📋 Creating tables...")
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
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print("✅ Database successfully reset and all tables created!")
        print(f"📊 Database: {Config.DB_NAME}")
        print(f"🖥️  Host: {Config.DB_HOST}:{Config.DB_PORT}")
        print("\n💡 Tip: Run 'python main.py' to start the application")
        
    except mysql.connector.Error as e:
        print(f"❌ MySQL Error: {e}")
        print(f"\n⚠️  Make sure:")
        print(f"  - MySQL is running on {Config.DB_HOST}:{Config.DB_PORT}")
        print(f"  - Username: {Config.DB_USER}")
        print(f"  - Check your credentials in config.py")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("=" * 50)
    print("  FinTally Database Reset Utility")
    print("=" * 50)
    print("\n⚠️  WARNING: This will DELETE all data in the database!")
    
    response = input("\nAre you sure? Type 'YES' to continue: ").strip().upper()
    
    if response == "YES":
        reset_database()
    else:
        print("❌ Operation cancelled")
