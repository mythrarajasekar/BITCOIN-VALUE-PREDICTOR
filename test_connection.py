#!/usr/bin/env python3
"""Test MongoDB Atlas connection"""

from pymongo import MongoClient
from dotenv import load_dotenv
import os

load_dotenv()

def test_mongodb_connection():
    try:
        # Get connection string from environment
        mongodb_uri = os.getenv('MONGODB_URI')
        print(f"Connecting to: {mongodb_uri}")
        
        # Create client
        client = MongoClient(mongodb_uri)
        
        # Test connection
        client.admin.command('ping')
        print("[OK] MongoDB Atlas connection successful!")
        
        # Test database access
        db = client['bitcoin_predictor']
        collections = db.list_collection_names()
        print(f"[OK] Database access successful. Collections: {collections}")
        
        # Test users collection
        users_collection = db['users']
        user_count = users_collection.count_documents({})
        print(f"[OK] Users collection accessible. Current user count: {user_count}")
        
        return True
        
    except Exception as e:
        print(f"[ERROR] MongoDB connection failed: {e}")
        return False

if __name__ == '__main__':
    test_mongodb_connection()