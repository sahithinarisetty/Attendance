"""
Authentication module for Attendance System
Handles JWT token generation and admin login
"""
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token
from pymongo import MongoClient
from datetime import timedelta
import os

# MongoDB connection
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017/")
DB_NAME = "attendance_system"
client = MongoClient(MONGO_URL)
db = client[DB_NAME]

class AuthManager:
    """Handles authentication operations"""
    
    @staticmethod
    def create_admin_user(username, password):
        """Create or update admin user with hashed password"""
        admin_collection = db["admin"]
        password_hash = generate_password_hash(password)
        admin_collection.update_one(
            {"username": username},
            {"$set": {"username": username, "password_hash": password_hash}},
            upsert=True
        )
        return True
    
    @staticmethod
    def verify_credentials(username, password):
        """Verify admin credentials"""
        admin_collection = db["admin"]
        admin = admin_collection.find_one({"username": username})
        
        if not admin:
            return False, "Invalid credentials"
        
        if check_password_hash(admin["password_hash"], password):
            return True, "Login successful"
        else:
            return False, "Invalid credentials"
    
    @staticmethod
    def generate_token(username):
        """Generate JWT token for admin"""
        access_token = create_access_token(
            identity=username,
            expires_delta=timedelta(hours=24)
        )
        return access_token

# Initialize default admin if not exists
def init_admin():
    """Initialize default admin user"""
    admin_collection = db["admin"]
    existing_admin = admin_collection.find_one({"username": "admin"})
    
    if not existing_admin:
        AuthManager.create_admin_user("admin", "admin123")
        print("✅ Default admin created: admin/admin123")
