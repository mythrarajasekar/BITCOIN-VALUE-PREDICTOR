#!/usr/bin/env python3

from send_to_n8n import send_bitcoin_prediction

# Test the n8n integration
if __name__ == "__main__":
    print("Testing n8n webhook integration...")
    
    result = send_bitcoin_prediction(
        user_email="test@example.com",
        predicted_value="95000",
        prediction_date="2024-12-31",
        current_savings="10000",
        bitcoin_holdings="0.5",
        account_balance="5000"
    )
    
    print("Result:", result)
    
    if result['success']:
        print("✅ N8N webhook test successful!")
    else:
        print("❌ N8N webhook test failed:", result.get('error'))