import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

class AIInvestmentAgent:
    def __init__(self):
        self.smtp_server = os.getenv('SMTP_SERVER')
        self.smtp_port = int(os.getenv('SMTP_PORT', 587))
        self.smtp_user = os.getenv('SMTP_USER')
        self.smtp_pass = os.getenv('SMTP_PASS')
        self.smtp_from = os.getenv('SMTP_FROM')
    
    def analyze_investment(self, predicted_price, current_price, user_balance, btc_holdings):
        price_change = ((predicted_price - current_price) / current_price) * 100
        
        if price_change > 10:
            recommendation = "STRONG BUY"
            suggested_amount = min(user_balance * 0.7, user_balance)
        elif price_change > 5:
            recommendation = "BUY"
            suggested_amount = min(user_balance * 0.5, user_balance)
        elif price_change > 0:
            recommendation = "WEAK BUY"
            suggested_amount = min(user_balance * 0.3, user_balance)
        else:
            recommendation = "HOLD"
            suggested_amount = 0
        
        btc_to_buy = suggested_amount / predicted_price if suggested_amount > 0 else 0
        potential_profit = (predicted_price - current_price) * btc_to_buy
        
        return {
            'recommendation': recommendation,
            'price_change_percent': round(price_change, 2),
            'suggested_amount': round(suggested_amount, 2),
            'btc_to_buy': round(btc_to_buy, 6),
            'potential_profit': round(potential_profit, 2)
        }
    
    def send_user_email(self, user_email, predicted_price, analysis):
        subject = f"🚀 Bitcoin Investment Recommendation - {analysis['recommendation']}"
        
        html_body = f"""
        <html><body style="font-family: Arial, sans-serif;">
            <h2 style="color: #f7931a;">🚀 AI Bitcoin Investment Analysis</h2>
            
            <div style="background: #f8f9fa; padding: 15px; border-radius: 8px; margin: 20px 0;">
                <h3>📊 Market Analysis</h3>
                <p><strong>Predicted Price:</strong> ${predicted_price:,.2f}</p>
                <p><strong>Expected Change:</strong> {analysis['price_change_percent']:+.2f}%</p>
            </div>
            
            <div style="background: #e3f2fd; padding: 15px; border-radius: 8px; margin: 20px 0;">
                <h3>🎯 AI Recommendation: {analysis['recommendation']}</h3>
                <p><strong>Suggested Investment:</strong> ${analysis['suggested_amount']:,.2f}</p>
                <p><strong>Bitcoin to Buy:</strong> {analysis['btc_to_buy']:.6f} BTC</p>
                <p><strong>Potential Profit:</strong> ${analysis['potential_profit']:+,.2f}</p>
            </div>
            
            <p><em>⚠️ This is AI-generated advice for educational purposes only. Cryptocurrency investments are risky.</em></p>
        </body></html>
        """
        
        return self.send_email(user_email, subject, html_body)
    
    def send_admin_email(self, user_email, predicted_price, analysis):
        subject = f"📊 Bitcoin Prediction Alert - {user_email}"
        
        html_body = f"""
        <html><body style="font-family: Arial, sans-serif;">
            <h2>🔔 Admin Alert: New Bitcoin Prediction</h2>
            <p><strong>User:</strong> {user_email}</p>
            <p><strong>Predicted Price:</strong> ${predicted_price:,.2f}</p>
            <p><strong>AI Recommendation:</strong> {analysis['recommendation']}</p>
            <p><strong>Suggested Investment:</strong> ${analysis['suggested_amount']:,.2f}</p>
            <p><strong>Time:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </body></html>
        """
        
        return self.send_email('mythra.rajasekar@gmail.com', subject, html_body)
    
    def send_email(self, to_email, subject, html_body):
        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.smtp_from
            msg['To'] = to_email
            
            html_part = MIMEText(html_body, 'html')
            msg.attach(html_part)
            
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.smtp_user, self.smtp_pass)
            server.send_message(msg)
            server.quit()
            
            return True
        except Exception as e:
            print(f"Email failed: {e}")
            return False
    
    def process_prediction(self, user_email, predicted_value, prediction_date, 
                          current_savings, bitcoin_holdings, account_balance):
        predicted_price = float(predicted_value)
        current_price = 95000  # Would get from live API
        user_balance = float(current_savings)
        btc_holdings = float(bitcoin_holdings)
        
        analysis = self.analyze_investment(predicted_price, current_price, user_balance, btc_holdings)
        
        user_sent = self.send_user_email(user_email, predicted_price, analysis)
        admin_sent = self.send_admin_email(user_email, predicted_price, analysis)
        
        return {
            'user_email_sent': user_sent,
            'admin_email_sent': admin_sent,
            'analysis': analysis
        }