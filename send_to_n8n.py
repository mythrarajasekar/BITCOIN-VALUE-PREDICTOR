import os
from dotenv import load_dotenv
from ai_investment_agent import AIInvestmentAgent

load_dotenv()

def send_bitcoin_prediction(user_email, predicted_value, prediction_date, 
                           current_savings, bitcoin_holdings, account_balance):
    """
    Process Bitcoin prediction with AI agent and send emails
    """
    try:
        agent = AIInvestmentAgent()
        result = agent.process_prediction(
            user_email=user_email,
            predicted_value=predicted_value,
            prediction_date=prediction_date,
            current_savings=current_savings,
            bitcoin_holdings=bitcoin_holdings,
            account_balance=account_balance
        )
        
        if result['user_email_sent'] and result['admin_email_sent']:
            return {
                'success': True,
                'message': 'AI investment emails sent successfully'
            }
        else:
            return {
                'success': False,
                'message': 'Some emails failed to send'
            }
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'message': 'AI agent processing failed'
        }

if __name__ == "__main__":
    result = send_bitcoin_prediction(
        user_email="mythra.rajasekar@gmail.com",
        predicted_value="98000",
        prediction_date="2024-12-31",
        current_savings="5000",
        bitcoin_holdings="0.1",
        account_balance="5000"
    )
    print(result)