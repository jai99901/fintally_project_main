# auth.py - Authentication Module for FinTally
import hashlib
import secrets
from datetime import datetime
from database import db, create_user, get_user_by_username, update_user_last_login
from config import Config

class Authentication:
    def __init__(self):
        self.current_user = None
        self.session_token = None
    
    def hash_password(self, password):
        """Hash a password for storing"""
        # Create a SHA-256 hash of the password
        return hashlib.sha256(password.encode()).hexdigest()
    
    def verify_password(self, stored_password, provided_password):
        """Verify a stored password against one provided by user"""
        return stored_password == self.hash_password(provided_password)
    
    def generate_session_token(self):
        """Generate a random session token"""
        return secrets.token_hex(32)
    
    def register(self, username, password, email=None, full_name=None):
        """Register a new user"""
        # Validate inputs
        if not username or not password:
            return False, "Username and password are required"
        
        if len(username) < 3:
            return False, "Username must be at least 3 characters"
        
        if len(password) < 6:
            return False, "Password must be at least 6 characters"
        
        # Check if username already exists
        if get_user_by_username(username):
            return False, "Username already exists"
        
        # Hash the password
        password_hash = self.hash_password(password)
        
        # Create user in database
        success, message, user_id = create_user(username, password_hash, email, full_name)
        
        if success:
            # Create default categories for new user
            from database import create_default_categories
            user = get_user_by_username(username)
            if user:
                create_default_categories(user['id'])
            
            return True, "Registration successful! You can now login."
        else:
            return False, message
    
    def login(self, username, password):
        """Authenticate a user"""
        if not username or not password:
            return False, "Username and password are required"
        
        # Get user from database
        user = get_user_by_username(username)
        
        if not user:
            return False, "Invalid username or password"
        
        # Verify password
        if not self.verify_password(user['password_hash'], password):
            return False, "Invalid username or password"
        
        # Generate session token
        self.session_token = self.generate_session_token()
        
        # Update last login time
        update_user_last_login(user['id'])
        
        # Set current user (remove password hash for security)
        self.current_user = {
            'id': user['id'],
            'username': user['username'],
            'email': user['email'],
            'full_name': user['full_name'],
            'created_at': user['created_at'],
            'last_login': user['last_login']
        }
        
        return True, "Login successful"
    
    def logout(self):
        """Logout current user"""
        self.current_user = None
        self.session_token = None
        return True
    
    def get_current_user(self):
        """Get current authenticated user"""
        return self.current_user
    
    def is_authenticated(self):
        """Check if user is authenticated"""
        return self.current_user is not None
    
    def change_password(self, user_id, current_password, new_password):
        """Change user password"""
        if not current_password or not new_password:
            return False, "Both current and new password are required"
        
        if len(new_password) < 6:
            return False, "New password must be at least 6 characters"
        
        # Get user from database
        try:
            cursor = db.connection.cursor(dictionary=True)
            cursor.execute("SELECT password_hash FROM users WHERE id = %s", (user_id,))
            user = cursor.fetchone()
            cursor.close()
            
            if not user:
                return False, "User not found"
            
            # Verify current password
            if not self.verify_password(user['password_hash'], current_password):
                return False, "Current password is incorrect"
            
            # Hash new password
            new_password_hash = self.hash_password(new_password)
            
            # Update password in database
            cursor = db.connection.cursor()
            cursor.execute("""
                UPDATE users 
                SET password_hash = %s 
                WHERE id = %s
            """, (new_password_hash, user_id))
            db.connection.commit()
            cursor.close()
            
            return True, "Password changed successfully"
            
        except Exception as e:
            print(f"Error changing password: {e}")
            return False, "Failed to change password"
    
    def update_profile(self, user_id, email=None, full_name=None):
        """Update user profile"""
        try:
            cursor = db.connection.cursor()
            
            updates = []
            params = []
            
            if email is not None:
                # Validate email format
                if '@' not in email:
                    return False, "Invalid email address"
                updates.append("email = %s")
                params.append(email)
            
            if full_name is not None:
                updates.append("full_name = %s")
                params.append(full_name)
            
            if not updates:
                return False, "No changes provided"
            
            # Add user_id to params
            params.append(user_id)
            
            # Build and execute update query
            query = f"UPDATE users SET {', '.join(updates)} WHERE id = %s"
            cursor.execute(query, tuple(params))
            db.connection.commit()
            cursor.close()
            
            # Update current user info
            if self.current_user and self.current_user['id'] == user_id:
                if email is not None:
                    self.current_user['email'] = email
                if full_name is not None:
                    self.current_user['full_name'] = full_name
            
            return True, "Profile updated successfully"
            
        except Exception as e:
            print(f"Error updating profile: {e}")
            return False, "Failed to update profile"
    
    def validate_session(self, session_token):
        """Validate session token (stub for future implementation)"""
        # In a real application, you would:
        # 1. Store session tokens in database with expiration
        # 2. Validate against stored tokens
        # 3. Check expiration
        # For now, just check if we have a current user
        return self.current_user is not None and self.session_token == session_token
    
    def reset_password_request(self, email):
        """Request password reset (mock implementation)"""
        # In a real application, you would:
        # 1. Generate a reset token
        # 2. Store it in database with expiration
        # 3. Send email with reset link
        # 4. Return success message
        
        # Check if email exists
        try:
            cursor = db.connection.cursor(dictionary=True)
            cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            user = cursor.fetchone()
            cursor.close()
            
            if user:
                # Generate reset token (in real app, store this in database)
                reset_token = secrets.token_hex(32)
                
                # In real app: Send email with reset link
                # For now, just return success message
                return True, f"Password reset link sent to {email} (demo)"
            else:
                return False, "Email not found in our system"
                
        except Exception as e:
            print(f"Error in password reset request: {e}")
            return False, "Failed to process reset request"
    
    def reset_password(self, reset_token, new_password):
        """Reset password with token (mock implementation)"""
        # In a real application, you would:
        # 1. Validate reset token from database
        # 2. Check expiration
        # 3. Update password
        # 4. Delete/invalidate used token
        
        if len(new_password) < 6:
            return False, "Password must be at least 6 characters"
        
        # Mock implementation - always fail
        return False, "Invalid or expired reset token"
    
    def delete_account(self, user_id, password):
        """Delete user account"""
        try:
            # First verify password
            cursor = db.connection.cursor(dictionary=True)
            cursor.execute("SELECT password_hash FROM users WHERE id = %s", (user_id,))
            user = cursor.fetchone()
            cursor.close()
            
            if not user:
                return False, "User not found"
            
            if not self.verify_password(user['password_hash'], password):
                return False, "Incorrect password"
            
            # Delete user (cascade will delete all related data)
            cursor = db.connection.cursor()
            cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
            db.connection.commit()
            cursor.close()
            
            # Logout if it's the current user
            if self.current_user and self.current_user['id'] == user_id:
                self.logout()
            
            return True, "Account deleted successfully"
            
        except Exception as e:
            print(f"Error deleting account: {e}")
            return False, "Failed to delete account"

# Create global auth instance
auth = Authentication()