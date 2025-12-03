from ai_investment_agent import AIInvestmentAgent

agent = AIInvestmentAgent()

print("Testing email send...")
result = agent.process_prediction(
    user_email="mythra.rajasekar@gmail.com",
    predicted_value="98000",
    prediction_date="2024-12-31", 
    current_savings="5000",
    bitcoin_holdings="0.1",
    account_balance="5000"
)

print("Result:", result)