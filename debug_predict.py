#!/usr/bin/env python3

import os
from dotenv import load_dotenv
from send_to_n8n import send_bitcoin_prediction

load_dotenv()

def test_predict_flow():
    """Test the prediction flow with debug output"""
    
    print("=== Testing N8N Integration ===")
    print(f"N8N_WEBHOOK_URL: {os.getenv('N8N_WEBHOOK_URL')}")
    
    # Simulate user data
    user_email = "mythra.rajasekar@gmail.com"  # Use real email for testing
    predicted_price = 95000.50
    target_date = "2024-12-31"
    usd_balance = 1000.0
    user_btc = 0.1
    
    print(f"\nSending data to n8n:")
    print(f"  User Email: {user_email}")
    print(f"  Predicted Price: ${predicted_price}")
    print(f"  Target Date: {target_date}")
    print(f"  USD Balance: ${usd_balance}")
    print(f"  BTC Holdings: {user_btc}")
    
    try:
        result = send_bitcoin_prediction(
            user_email=user_email,
            predicted_value=predicted_price,
            prediction_date=target_date,
            current_savings=usd_balance,
            bitcoin_holdings=user_btc,
            account_balance=usd_balance
        )
        
        print(f"\nN8N Response: {result}")
        
        if result['success']:
            print("SUCCESS: N8N webhook triggered successfully!")
            print("The AI agent should now process this data and send emails.")
        else:
            print(f"FAILED: {result.get('error')}")
            
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    test_predict_flow()