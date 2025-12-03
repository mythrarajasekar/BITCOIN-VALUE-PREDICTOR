from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import bcrypt
import json
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'bitcoin-predictor-secret-key-2024'

# File-based database
USERS_FILE = 'users_db.json'
TRANSACTIONS_FILE = 'transactions_db.json'

def load_users():
    """Load users from file"""
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, 'r') as f:
                data = json.load(f)
                # Convert password back to bytes
                for user in data.values():
                    if isinstance(user['password'], str):
                        user['password'] = user['password'].encode('latin1')
                    if 'created_at' in user and isinstance(user['created_at'], str):
                        user['created_at'] = datetime.fromisoformat(user['created_at'])
                return data
        except:
            return {}
    return {}

def save_users(users):
    """Save users to file"""
    try:
        # Convert password to string for JSON serialization
        data = {}
        for email, user in users.items():
            user_copy = user.copy()
            if isinstance(user_copy['password'], bytes):
                user_copy['password'] = user_copy['password'].decode('latin1')
            if 'created_at' in user_copy and isinstance(user_copy['created_at'], datetime):
                user_copy['created_at'] = user_copy['created_at'].isoformat()
            data[email] = user_copy
        
        with open(USERS_FILE, 'w') as f:
            json.dump(data, f, indent=2)
        return True
    except Exception as e:
        print(f"Error saving users: {e}")
        return False

def load_transactions():
    """Load transactions from file"""
    if os.path.exists(TRANSACTIONS_FILE):
        try:
            with open(TRANSACTIONS_FILE, 'r') as f:
                data = json.load(f)
                # Convert timestamp back to datetime
                for transaction in data:
                    if 'timestamp' in transaction and isinstance(transaction['timestamp'], str):
                        transaction['timestamp'] = datetime.fromisoformat(transaction['timestamp'])
                return data
        except:
            return []
    return []

def save_transactions(transactions):
    """Save transactions to file"""
    try:
        # Convert datetime to string for JSON serialization
        data = []
        for transaction in transactions:
            trans_copy = transaction.copy()
            if 'timestamp' in trans_copy and isinstance(trans_copy['timestamp'], datetime):
                trans_copy['timestamp'] = trans_copy['timestamp'].isoformat()
            data.append(trans_copy)
        
        with open(TRANSACTIONS_FILE, 'w') as f:
            json.dump(data, f, indent=2)
        return True
    except Exception as e:
        print(f"Error saving transactions: {e}")
        return False

# Load data on startup
users = load_users()
transactions = load_transactions()

print(f"Loaded {len(users)} users and {len(transactions)} transactions from database")

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        user = users.get(email)
        if user and bcrypt.checkpw(password.encode('utf-8'), user['password']):
            session['user_id'] = email
            session['username'] = user['username']
            flash('Login successful!')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        if email in users:
            flash('Email already exists')
        else:
            hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
            users[email] = {
                'username': username,
                'email': email,
                'password': hashed_password,
                'balance': 1000.0,
                'bitcoin_balance': 0.0,
                'created_at': datetime.now()
            }
            
            if save_users(users):
                flash('Registration successful! You start with $1000 demo balance.')
                return redirect(url_for('login'))
            else:
                flash('Registration failed. Please try again.')
    
    return render_template('register.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = users.get(session['user_id'])
    if not user:
        session.clear()
        flash('Session expired. Please login again.')
        return redirect(url_for('login'))
    
    current_price = 50000  # Demo price
    current_time = datetime.now().strftime('%B %d, %Y at %I:%M %p')
    bitcoin_balance = user.get('bitcoin_balance', 0)
    portfolio_value = bitcoin_balance * current_price
    
    return render_template('dashboard_simple.html', 
                         user=user, 
                         current_price=current_price, 
                         current_time=current_time,
                         bitcoin_balance=bitcoin_balance,
                         portfolio_value=portfolio_value)

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = users.get(session['user_id'])
    if not user:
        session.clear()
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        try:
            deposit_amount = float(request.form['deposit_amount'])
            if deposit_amount > 0:
                user['balance'] += deposit_amount
                save_users(users)  # Save to file
                flash(f'Successfully deposited ${deposit_amount}')
            else:
                flash('Please enter a positive amount')
        except ValueError:
            flash('Invalid amount')
        return redirect(url_for('profile'))
    
    return render_template('profile.html', user=user)

@app.route('/predict', methods=['GET', 'POST'])
def predict():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = users.get(session['user_id'])
    if not user:
        session.clear()
        return redirect(url_for('login'))
    
    analysis_date = datetime.now().strftime('%Y-%m-%d')
    
    if request.method == 'POST':
        target_date = request.form['target_date']
        
        # Simple AI prediction simulation
        import random
        base_price = 50000
        days_ahead = (datetime.strptime(target_date, '%Y-%m-%d') - datetime.now()).days
        
        # Simulate price prediction with some randomness
        price_change = random.uniform(-10, 15) + (days_ahead * 0.1)
        predicted_price = base_price * (1 + price_change / 100)
        confidence = max(30, 90 - abs(days_ahead * 2))
        
        if price_change > 5:
            suggestion = "Strong BUY - Significant price increase expected"
        elif price_change > 2:
            suggestion = "BUY - Moderate price increase expected"
        elif price_change > -2:
            suggestion = "HOLD - Price expected to remain stable"
        elif price_change > -5:
            suggestion = "SELL - Moderate price decrease expected"
        else:
            suggestion = "Strong SELL - Significant price decrease expected"
        
        prediction_data = {
            'predicted_price': round(predicted_price, 2),
            'current_price': base_price,
            'price_change': round(price_change, 2),
            'confidence': round(confidence, 1),
            'suggestion': suggestion,
            'target_date': target_date
        }
        
        return render_template('predict.html', prediction=prediction_data, analysis_date=analysis_date)
    
    return render_template('predict.html', analysis_date=analysis_date)

@app.route('/portfolio')
def portfolio():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = users.get(session['user_id'])
    if not user:
        session.clear()
        return redirect(url_for('login'))
    
    current_price = 50000
    user_transactions = [t for t in transactions if t['user_id'] == session['user_id']]
    bitcoin_balance = user.get('bitcoin_balance', 0)
    portfolio_value = bitcoin_balance * current_price
    
    return render_template('portfolio.html', 
                         user=user, 
                         current_price=current_price,
                         bitcoin_balance=bitcoin_balance,
                         portfolio_value=portfolio_value,
                         transactions=user_transactions)

@app.route('/buy', methods=['GET', 'POST'])
def buy_bitcoin():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = users.get(session['user_id'])
    if not user:
        session.clear()
        return redirect(url_for('login'))
    
    current_price = 50000
    
    if request.method == 'POST':
        try:
            amount_usd = float(request.form['amount'])
            
            if amount_usd <= 0:
                flash('Please enter a positive amount')
            elif amount_usd > user['balance']:
                flash('Insufficient funds')
            else:
                bitcoin_amount = amount_usd / current_price
                user['balance'] -= amount_usd
                user['bitcoin_balance'] = user.get('bitcoin_balance', 0) + bitcoin_amount
                
                # Save user data
                save_users(users)
                
                # Add transaction
                transaction = {
                    'user_id': session['user_id'],
                    'type': 'buy',
                    'amount_usd': amount_usd,
                    'bitcoin_amount': bitcoin_amount,
                    'price_per_bitcoin': current_price,
                    'timestamp': datetime.now()
                }
                transactions.append(transaction)
                save_transactions(transactions)
                
                flash(f'Successfully bought {bitcoin_amount:.6f} BTC for ${amount_usd}')
                return redirect(url_for('portfolio'))
        except ValueError:
            flash('Invalid amount')
    
    return render_template('buy.html', user=user, current_price=current_price)

@app.route('/sell', methods=['GET', 'POST'])
def sell_bitcoin():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = users.get(session['user_id'])
    if not user:
        session.clear()
        return redirect(url_for('login'))
    
    current_price = 50000
    bitcoin_balance = user.get('bitcoin_balance', 0)
    
    if request.method == 'POST':
        try:
            bitcoin_amount = float(request.form['bitcoin_amount'])
            
            if bitcoin_amount <= 0:
                flash('Please enter a positive amount')
            elif bitcoin_amount > bitcoin_balance:
                flash('Insufficient Bitcoin balance')
            else:
                amount_usd = bitcoin_amount * current_price
                user['balance'] += amount_usd
                user['bitcoin_balance'] -= bitcoin_amount
                
                # Save user data
                save_users(users)
                
                # Add transaction
                transaction = {
                    'user_id': session['user_id'],
                    'type': 'sell',
                    'amount_usd': amount_usd,
                    'bitcoin_amount': bitcoin_amount,
                    'price_per_bitcoin': current_price,
                    'timestamp': datetime.now()
                }
                transactions.append(transaction)
                save_transactions(transactions)
                
                flash(f'Successfully sold {bitcoin_amount:.6f} BTC for ${amount_usd:.2f}')
                return redirect(url_for('portfolio'))
        except ValueError:
            flash('Invalid amount')
    
    return render_template('sell.html', user=user, current_price=current_price, bitcoin_balance=bitcoin_balance)

@app.route('/ai-assistant')
def ai_assistant():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = users.get(session['user_id'])
    if not user:
        session.clear()
        return redirect(url_for('login'))
    
    current_price = 50000
    bitcoin_balance = user.get('bitcoin_balance', 0)
    portfolio_value = bitcoin_balance * current_price
    total_value = user['balance'] + portfolio_value
    
    # Simple portfolio analysis
    btc_allocation = (portfolio_value / total_value * 100) if total_value > 0 else 0
    
    if btc_allocation < 10:
        health_score = 60
        rebalancing = {'message': 'Consider buying more Bitcoin', 'urgency': 'medium'}
    elif btc_allocation > 80:
        health_score = 65
        rebalancing = {'message': 'Consider selling some Bitcoin', 'urgency': 'high'}
    else:
        health_score = 85
        rebalancing = {'message': 'Portfolio is well balanced', 'urgency': 'low'}
    
    portfolio_analysis = {
        'health_score': health_score,
        'btc_allocation': btc_allocation,
        'rebalancing': rebalancing,
        'risk_assessment': {
            'level': 'Medium',
            'color': 'warning',
            'description': 'Balanced risk with moderate Bitcoin exposure'
        },
        'diversification_suggestions': [
            {'asset': 'Ethereum (ETH)', 'allocation': '10-20%', 'reason': 'Second largest cryptocurrency'},
            {'asset': 'Stablecoins (USDC)', 'allocation': '5-15%', 'reason': 'Reduce volatility'},
            {'asset': 'Gold ETF', 'allocation': '5-10%', 'reason': 'Traditional hedge asset'}
        ]
    }
    
    # Simple trading recommendation
    import random
    actions = ['BUY', 'SELL', 'HOLD']
    action = random.choice(actions)
    
    trading_rec = {
        'action': action,
        'strength': 'Moderate',
        'confidence': random.randint(60, 85),
        'reasoning': f'Market analysis suggests {action.lower()}ing opportunity based on current trends',
        'stop_loss': current_price * 0.95 if action == 'BUY' else current_price * 1.05,
        'take_profit': current_price * 1.10 if action == 'BUY' else current_price * 0.90
    }
    
    return render_template('ai_assistant.html', 
                         portfolio_analysis=portfolio_analysis,
                         trading_recommendation=trading_rec,
                         current_price=current_price)

@app.route('/api/chat', methods=['POST'])
def chat_api():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    message = request.json.get('message', '').lower()
    user = users.get(session['user_id'])
    
    # Simple chatbot responses
    if 'balance' in message or 'money' in message:
        response = f"Your current balance is ${user['balance']:.2f} USD and you have {user.get('bitcoin_balance', 0):.6f} BTC."
    elif 'price' in message or 'bitcoin' in message:
        response = "The current Bitcoin price is $50,000 (demo price). This is a simulated trading environment."
    elif 'buy' in message:
        response = "To buy Bitcoin, go to the Buy page and enter the amount you want to purchase. Make sure you have sufficient USD balance."
    elif 'sell' in message:
        response = "To sell Bitcoin, go to the Sell page and enter the amount of BTC you want to sell. You can only sell what you own."
    elif 'portfolio' in message:
        btc_value = user.get('bitcoin_balance', 0) * 50000
        response = f"Your portfolio: ${user['balance']:.2f} USD + {user.get('bitcoin_balance', 0):.6f} BTC (${btc_value:.2f}). Total value: ${user['balance'] + btc_value:.2f}"
    else:
        response = f"I understand you're asking about: '{message}'. I can help with balance, Bitcoin price, buying, selling, and portfolio questions."
    
    return jsonify({
        'response': response,
        'suggestions': ['Check my balance', 'Bitcoin price', 'How to buy Bitcoin', 'Portfolio value'],
        'actions': [
            {'type': 'view_portfolio', 'label': 'View Portfolio'},
            {'type': 'buy_bitcoin', 'label': 'Buy Bitcoin'}
        ]
    })

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully')
    return redirect(url_for('home'))

if __name__ == '__main__':
    print("=" * 50)
    print("Bitcoin Predictor - Final Version")
    print("=" * 50)
    print(f"Database: {len(users)} users, {len(transactions)} transactions")
    print("Access at: http://localhost:5000")
    print("Register to get $1000 demo balance")
    print("All data is saved to files and persists between restarts")
    print("=" * 50)
    
    app.run(debug=True, port=5000)