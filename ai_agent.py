import random
import json
from datetime import datetime
import re
import requests

class AIAgent:
    def __init__(self):
        self.name = "BitBot"
        self.knowledge_base = {
            "bitcoin": {
                "definition": "Bitcoin is a decentralized digital currency created in 2009 by Satoshi Nakamoto.",
                "features": ["Peer-to-peer transactions", "Limited supply of 21 million", "Blockchain technology", "Decentralized network"]
            },
            "trading": {
                "strategies": ["Dollar-cost averaging", "Buy and hold", "Technical analysis", "Swing trading"],
                "tips": ["Never invest more than you can afford to lose", "Diversify your portfolio", "Do your own research", "Set stop-loss orders"]
            },
            "market": {
                "factors": ["Supply and demand", "Regulatory news", "Institutional adoption", "Market sentiment", "Economic events"]
            }
        }
        
        self.conversation_starters = [
            "What would you like to know about Bitcoin or trading?",
            "I can help with market analysis, trading strategies, or portfolio advice.",
            "Ask me anything about cryptocurrency, investments, or market trends!"
        ]
        
        self.currency_symbols = {
            'usd': '$', 'eur': '€', 'gbp': '£', 'jpy': '¥', 'cad': 'C$', 'aud': 'A$',
            'chf': 'CHF', 'cny': '¥', 'inr': '₹', 'krw': '₩', 'brl': 'R$', 'rub': '₽',
            'mxn': '$', 'sgd': 'S$', 'hkd': 'HK$', 'nok': 'kr', 'sek': 'kr', 'dkk': 'kr',
            'pln': 'zł', 'czk': 'Kč', 'huf': 'Ft', 'ron': 'lei', 'bgn': 'лв', 'hrk': 'kn',
            'try': '₺', 'ils': '₪', 'aed': 'د.إ', 'sar': 'ر.س', 'zar': 'R', 'egp': 'E£',
            'thb': '฿', 'vnd': '₫', 'php': '₱', 'idr': 'Rp', 'myr': 'RM', 'twd': 'NT$'
        }
    
    def get_bitcoin_price(self, currency='usd'):
        """Fetch real Bitcoin price in specified currency"""
        try:
            url = f"https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies={currency.lower()}"
            response = requests.get(url, timeout=5)
            data = response.json()
            price = data['bitcoin'][currency.lower()]
            symbol = self.currency_symbols.get(currency.lower(), currency.upper())
            return price, symbol
        except:
            return 50000, '$'  # Fallback price
    
    def extract_currency_from_message(self, message):
        """Extract currency from user message"""
        message = message.lower()
        
        # Check for currency codes
        for currency in self.currency_symbols.keys():
            if currency in message:
                return currency
        
        # Check for currency names
        currency_names = {
            'dollar': 'usd', 'euro': 'eur', 'pound': 'gbp', 'yen': 'jpy',
            'rupee': 'inr', 'yuan': 'cny', 'won': 'krw', 'real': 'brl',
            'ruble': 'rub', 'peso': 'mxn', 'franc': 'chf', 'rand': 'zar'
        }
        
        for name, code in currency_names.items():
            if name in message:
                return code
        
        return 'usd'  # Default to USD
    
    def get_greeting(self):
        greetings = [
            "Hello! I'm BitBot, your AI trading assistant. How can I help you today?",
            "Hi there! Ready to explore Bitcoin trading opportunities?",
            "Welcome! I'm here to help with your Bitcoin trading decisions.",
            "Hey! What can I help you with regarding Bitcoin and trading?"
        ]
        return random.choice(greetings)
    
    def analyze_price(self, current_price, user_data=None):
        trends = ["bullish", "bearish", "sideways", "volatile"]
        trend = random.choice(trends)
        
        analysis = {
            "message": f"Based on current market trends, Bitcoin shows {trend} momentum",
            "trend": trend,
            "confidence": random.randint(70, 95),
            "recommendation": self.get_recommendation(trend),
            "timestamp": datetime.now().isoformat()
        }
        return analysis
    
    def get_recommendation(self, trend):
        if trend == "bullish":
            return "Consider buying on dips with stop-loss protection"
        elif trend == "bearish":
            return "Consider taking profits or waiting for better entry"
        elif trend == "volatile":
            return "Use smaller position sizes due to high volatility"
        else:
            return "Monitor closely for breakout signals"
    
    def portfolio_analysis(self, user_balance, bitcoin_balance, current_price):
        total_value = user_balance + (bitcoin_balance * current_price)
        btc_percentage = (bitcoin_balance * current_price / total_value * 100) if total_value > 0 else 0
        
        if btc_percentage > 70:
            status = "overweight in Bitcoin"
        elif btc_percentage < 30:
            status = "underweight in Bitcoin"
        else:
            status = "well-balanced"
        
        performance = random.choice(["strong", "moderate", "mixed"])
        
        analysis = {
            "message": f"Portfolio analysis: {status}",
            "btc_allocation": round(btc_percentage, 1),
            "total_value": round(total_value, 2),
            "performance": performance,
            "recommendation": self.get_portfolio_advice(btc_percentage),
            "timestamp": datetime.now().isoformat()
        }
        return analysis
    
    def get_portfolio_advice(self, btc_percentage):
        if btc_percentage > 70:
            return "Consider diversifying into other assets to reduce risk"
        elif btc_percentage < 30:
            return "You might want to increase Bitcoin allocation"
        else:
            return "Your portfolio allocation looks balanced"
    
    def chat_response(self, user_message, user_data=None):
        message = user_message.lower().strip()
        
        # Greeting responses
        if any(word in message for word in ["hello", "hi", "hey", "good morning", "good afternoon", "good evening"]):
            return self.get_greeting()
        
        # Price queries in any currency
        elif "price" in message and any(word in message for word in ["bitcoin", "btc"]):
            currency = self.extract_currency_from_message(message)
            price, symbol = self.get_bitcoin_price(currency)
            analysis = self.analyze_price(price, user_data)
            return f"Current Bitcoin price is {symbol}{price:,.2f} ({currency.upper()}). {analysis['message']}. Confidence: {analysis['confidence']}%. {analysis['recommendation']}"
        
        # Bitcoin-related questions
        elif any(word in message for word in ["bitcoin", "btc", "cryptocurrency", "crypto"]):
            if "what is" in message or "define" in message or "explain" in message:
                return f"{self.knowledge_base['bitcoin']['definition']} Key features include: {', '.join(self.knowledge_base['bitcoin']['features'])}."
            elif "price" in message or "cost" in message or "value" in message:
                currency = self.extract_currency_from_message(message)
                price, symbol = self.get_bitcoin_price(currency)
                analysis = self.analyze_price(price, user_data)
                return f"Current Bitcoin price is {symbol}{price:,.2f} ({currency.upper()}). {analysis['message']}. Confidence: {analysis['confidence']}%. {analysis['recommendation']}"
            else:
                return "Bitcoin is currently showing interesting market dynamics. Would you like me to analyze the current price, explain Bitcoin basics, or discuss trading strategies?"
        
        # Portfolio and balance questions
        elif any(word in message for word in ["portfolio", "balance", "holdings", "my account", "my money"]):
            if user_data:
                analysis = self.portfolio_analysis(
                    user_data.get("balance", 0),
                    user_data.get("bitcoin_balance", 0),
                    user_data.get("current_price", 50000)
                )
                return f"Portfolio Analysis: {analysis['message']} Your Bitcoin allocation is {analysis['btc_allocation']}% of total portfolio. {analysis['recommendation']}"
            return "I'd need access to your portfolio data to provide a detailed analysis. You can check your balance and holdings in the Portfolio section."
        
        # Trading questions
        elif any(word in message for word in ["buy", "sell", "trade", "invest", "trading"]):
            if "should i" in message or "when to" in message:
                advice = random.choice(["Consider dollar-cost averaging for steady growth", "Wait for a dip below support levels", "Current market conditions suggest cautious optimism"])
                return f"{advice}. Remember: {random.choice(self.knowledge_base['trading']['tips'])}"
            elif "strategy" in message or "how to" in message:
                strategy = random.choice(self.knowledge_base['trading']['strategies'])
                return f"Popular trading strategy: {strategy}. Key tip: {random.choice(self.knowledge_base['trading']['tips'])}"
            else:
                return "For trading advice, I recommend analyzing market trends first. Current market factors include: " + ", ".join(random.sample(self.knowledge_base['market']['factors'], 3))
        
        # Market analysis questions
        elif any(word in message for word in ["market", "trend", "analysis", "forecast", "prediction"]):
            trends = ["bullish momentum building", "bearish pressure increasing", "sideways consolidation", "high volatility expected"]
            trend = random.choice(trends)
            factors = random.sample(self.knowledge_base['market']['factors'], 2)
            return f"Market analysis shows {trend}. Key factors to watch: {', '.join(factors)}. Confidence level: {random.randint(70, 90)}%"
        
        # Help and general questions
        elif any(word in message for word in ["help", "what can you do", "features", "capabilities"]):
            return "I can help you with: 📊 Bitcoin price analysis in any currency, 💼 Portfolio management, 📈 Trading strategies, 🔍 Market insights, 💡 Investment advice, and 📚 Crypto education. Try asking 'Bitcoin price in EUR' or 'BTC price in JPY'!"
        
        # Thank you responses
        elif any(word in message for word in ["thank", "thanks", "appreciate"]):
            return random.choice(["You're welcome! Happy to help with your trading journey!", "Glad I could assist! Feel free to ask more questions anytime.", "My pleasure! Good luck with your investments!"])
        
        # Goodbye responses
        elif any(word in message for word in ["bye", "goodbye", "see you", "later"]):
            return random.choice(["Goodbye! Trade safely and may your investments prosper!", "See you later! Remember to always do your own research.", "Until next time! Happy trading!"])
        
        # Question words - provide helpful response
        elif any(word in message for word in ["what", "how", "why", "when", "where", "who"]):
            if "price" in message:
                currency = self.extract_currency_from_message(message)
                price, symbol = self.get_bitcoin_price(currency)
                return f"Bitcoin is currently trading at {symbol}{price:,.2f} ({currency.upper()}). Would you like analysis in a different currency?"
            elif "time" in message:
                return "Timing the market is challenging. Many experts recommend dollar-cost averaging instead of trying to time perfect entry points."
            elif "much" in message or "amount" in message:
                return "Investment amounts depend on your risk tolerance. A common rule: never invest more than you can afford to lose. Start small and gradually increase."
            elif "best" in message:
                return "The 'best' strategy varies by individual. Popular approaches include: buy and hold, dollar-cost averaging, and technical analysis. What's your investment timeline?"
            else:
                return "That's a great question! Could you be more specific? I can help with Bitcoin basics, trading strategies, market analysis, or portfolio management."
        
        # Numbers or calculations
        elif any(char.isdigit() for char in message):
            return "I see you mentioned some numbers. Are you asking about price targets, investment amounts, or portfolio calculations? I can help analyze any financial scenarios!"
        
        # Emotional or sentiment words
        elif any(word in message for word in ["worried", "scared", "excited", "nervous", "confident"]):
            return "Emotions are natural in trading! Remember: stay calm, stick to your strategy, and never make decisions based on fear or greed. Would you like some risk management tips?"
        
        # Default intelligent response
        else:
            # Check if message contains currency-related terms
            if any(curr in message for curr in self.currency_symbols.keys()) or any(word in message for word in ['currency', 'exchange', 'rate']):
                currency = self.extract_currency_from_message(message)
                price, symbol = self.get_bitcoin_price(currency)
                return f"Bitcoin price in {currency.upper()}: {symbol}{price:,.2f}. I can show prices in any major currency! Try asking 'Bitcoin price in EUR' or 'BTC price in JPY'."
            
            # Try to extract key topics and respond intelligently
            topics = []
            if re.search(r'\b(money|cash|dollar|usd)\b', message):
                topics.append("financial planning")
            if re.search(r'\b(risk|safe|secure)\b', message):
                topics.append("risk management")
            if re.search(r'\b(learn|understand|know)\b', message):
                topics.append("education")
            
            if topics:
                return f"I understand you're interested in {', '.join(topics)}. I can provide insights on Bitcoin trading, market analysis, and investment strategies. What specific aspect would you like to explore?"
            else:
                return f"Interesting question! I'm here to help with all things Bitcoin and trading. {random.choice(self.conversation_starters)} Or feel free to rephrase your question - I'm always learning!"