"""
Authentication and user session management
"""
import bcrypt
import hashlib
from database import get_user_by_username, create_user

class AuthManager:
    """Manage user authentication and sessions"""
    
    _instance = None
    _current_user = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(AuthManager, cls).__new__(cls)
        return cls._instance
    
    @staticmethod
    def hash_password(password):
        """Hash a password for storing"""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    @staticmethod
    def check_password(password, hashed):
        """Check a hashed password"""
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    
    @staticmethod
    def validate_password(password):
        """Validate password strength"""
        if len(password) < 6:
            return False, "Password must be at least 6 characters long"
        return True, "Password is valid"
    
    def register(self, username, password, email=None):
        """Register a new user"""
        # Validate username
        if not username or len(username) < 3:
            return False, "Username must be at least 3 characters long"
        
        # Validate password
        is_valid, message = self.validate_password(password)
        if not is_valid:
            return False, message
        
        # Check if user exists
        existing_user = get_user_by_username(username)
        if existing_user:
            return False, "Username already exists"
        
        # Hash password
        password_hash = self.hash_password(password)
        
        # Create user
        user_id = create_user(username, password_hash, email)
        if user_id:
            return True, "Registration successful"
        else:
            return False, "Registration failed"
    
    def login(self, username, password):
        """Login a user"""
        user = get_user_by_username(username)
        if not user:
            return False, "Invalid username or password"
        
        if self.check_password(password, user['password_hash']):
            self._current_user = user
            return True, "Login successful"
        else:
            return False, "Invalid username or password"
    
    def logout(self):
        """Logout current user"""
        self._current_user = None
    
    def is_authenticated(self):
        """Check if user is authenticated"""
        return self._current_user is not None
    
    def get_current_user(self):
        """Get current user"""
        return self._current_user
    
    def get_user_id(self):
        """Get current user ID"""
        return self._current_user['id'] if self._current_user else None
    
    def get_username(self):
        """Get current username"""
        return self._current_user['username'] if self._current_user else None
    
    def get_user_theme(self):
        """Get user's theme preference"""
        return self._current_user['theme'] if self._current_user else 'light'
    
    def get_user_salary(self):
        """Get user's monthly salary"""
        return self._current_user['monthly_salary'] if self._current_user else 0.0

# Global auth instance
auth = AuthManager()