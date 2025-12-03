#!/usr/bin/env python3
"""
Bitcoin Predictor Application Runner
Simple script to start the Flask application with proper configuration
"""

import os
import sys
from app import app, socketio

if __name__ == '__main__':
    # Set environment variables if not already set
    if not os.getenv('SECRET_KEY'):
        os.environ['SECRET_KEY'] = 'dev-secret-key-change-in-production'
    
    if not os.getenv('MONGODB_URI'):
        os.environ['MONGODB_URI'] = 'mongodb://localhost:27017/bitcoin_predictor'
    
    # Check if MongoDB is accessible
    try:
        from pymongo import MongoClient
        client = MongoClient(os.getenv('MONGODB_URI'))
        client.server_info()  # Test connection
        print("✓ MongoDB connection successful")
    except Exception as e:
        # For development convenience, warn but continue running the app.
        # The application (`app.py`) already handles a missing DB client and
        # will disable registration/login accordingly. Exiting here makes
        # iterative development harder when Atlas TLS/network issues occur.
        print(f"✗ MongoDB connection failed: {e}")
        print("Warning: starting without database connectivity. Registration/login will be disabled.")
        client = None
    
    # Start the application using Socket.IO runner to avoid Windows reloader/socket issues
    print("Starting Bitcoin Predictor Application...")
    print("Access the application at: http://localhost:5000")

    socketio.run(
        app,
        host='0.0.0.0',
        port=5000,
        debug=True,
        use_reloader=False,
        allow_unsafe_werkzeug=True
    )