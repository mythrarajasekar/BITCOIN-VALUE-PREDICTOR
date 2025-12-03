from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from flask_socketio import SocketIO, emit
import bcrypt
import os
from datetime import datetime, timedelta
import json
import threading
import time
from ai_predictor import BitcoinPredictor
from portfolio_ai import PortfolioAI
from trading_ai import TradingAI
from chatbot_ai import ChatbotAI
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'your-secret-key-here')
socketio = SocketIO(app, cors_allowed_origins="*")

# In-memory database for demo (replace with MongoDB when connection works)
users_db = {}
transactions_db = []

# Initialize AI agents
predictor = BitcoinPredictor()
portfolio_ai = PortfolioAI()
trading_ai = TradingAI()
chatbot_ai = ChatbotAI()

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        user = users_db.get(email)
        if user and bcrypt.checkpw(password.encode('utf-8'), user['password']):
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        if email in users_db:
            flash('Email already exists')
            return render_template('register.html')
        
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        
        user_data = {
            'id': email,
            'username': username,
            'email': email,
            'password': hashed_password,
            'balance': 1000.0,  # Start with $1000 for demo
            'bitcoin_balance': 0.0,
            'created_at': datetime.now()
        }
        
        users_db[email] = user_data
        flash('Registration successful! You start with $1000 demo balance.')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = users_db.get(session['user_id'])
    current_price = predictor.get_current_price()
    current_time = datetime.now().strftime('%B %d, %Y at %I:%M %p')
    bitcoin_balance = user.get('bitcoin_balance', 0)
    portfolio_value = bitcoin_balance * current_price
    
    return render_template('dashboard.html', 
                         user=user, 
                         current_price=current_price, 
                         current_time=current_time,
                         bitcoin_balance=bitcoin_balance,
                         portfolio_value=portfolio_value)

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = users_db.get(session['user_id'])
    
    if request.method == 'POST':
        deposit_amount = float(request.form['deposit_amount'])
        user['balance'] += deposit_amount
        
        flash(f'Successfully deposited ${deposit_amount}')
        return redirect(url_for('profile'))
    
    return render_template('profile.html', user=user)

@app.route('/predict', methods=['GET', 'POST'])
def predict():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    analysis_date = datetime.now().strftime('%Y-%m-%d')
    
    if request.method == 'POST':
        target_date = request.form['target_date']
        prediction_data = predictor.predict_price(target_date)
        return render_template('predict.html', prediction=prediction_data, analysis_date=analysis_date)
    
    return render_template('predict.html', analysis_date=analysis_date)

@app.route('/portfolio')
def portfolio():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = users_db.get(session['user_id'])
    current_price = predictor.get_current_price()
    
    # Get user transactions
    user_transactions = [t for t in transactions_db if t['user_id'] == session['user_id']]
    
    # Calculate portfolio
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
    
    user = users_db.get(session['user_id'])
    current_price = predictor.get_current_price()
    
    if request.method == 'POST':
        amount_usd = float(request.form['amount'])
        
        if amount_usd > user['balance']:
            flash('Insufficient funds')
            return redirect(url_for('buy_bitcoin'))
        
        bitcoin_amount = amount_usd / current_price
        
        # Update user balance and bitcoin holdings
        user['balance'] -= amount_usd
        user['bitcoin_balance'] = user.get('bitcoin_balance', 0) + bitcoin_amount
        
        # Record transaction
        transaction = {
            'user_id': session['user_id'],
            'type': 'buy',
            'amount_usd': amount_usd,
            'bitcoin_amount': bitcoin_amount,
            'price_per_bitcoin': current_price,
            'timestamp': datetime.now()
        }
        transactions_db.append(transaction)
        
        flash(f'Successfully bought {bitcoin_amount:.6f} BTC for ${amount_usd}')
        return redirect(url_for('portfolio'))
    
    return render_template('buy.html', user=user, current_price=current_price)

@app.route('/sell', methods=['GET', 'POST'])
def sell_bitcoin():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = users_db.get(session['user_id'])
    current_price = predictor.get_current_price()
    bitcoin_balance = user.get('bitcoin_balance', 0)
    
    if request.method == 'POST':
        bitcoin_amount = float(request.form['bitcoin_amount'])
        
        if bitcoin_amount > bitcoin_balance:
            flash('Insufficient Bitcoin balance')
            return redirect(url_for('sell_bitcoin'))
        
        amount_usd = bitcoin_amount * current_price
        
        # Update user balance and bitcoin holdings
        user['balance'] += amount_usd
        user['bitcoin_balance'] -= bitcoin_amount
        
        # Record transaction
        transaction = {
            'user_id': session['user_id'],
            'type': 'sell',
            'amount_usd': amount_usd,
            'bitcoin_amount': bitcoin_amount,
            'price_per_bitcoin': current_price,
            'timestamp': datetime.now()
        }
        transactions_db.append(transaction)
        
        flash(f'Successfully sold {bitcoin_amount:.6f} BTC for ${amount_usd:.2f}')
        return redirect(url_for('portfolio'))
    
    return render_template('sell.html', user=user, current_price=current_price, bitcoin_balance=bitcoin_balance)

@app.route('/api/prediction/<date>')
def api_prediction(date):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    prediction_data = predictor.predict_price(date)
    return jsonify(prediction_data)

@app.route('/api/current-price')
def api_current_price():
    current_price = predictor.get_current_price()
    return jsonify({'price': current_price, 'timestamp': datetime.now().isoformat()})

@app.route('/api/portfolio-data')
def api_portfolio_data():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    user = users_db.get(session['user_id'])
    current_price = predictor.get_current_price()
    bitcoin_balance = user.get('bitcoin_balance', 0)
    portfolio_value = bitcoin_balance * current_price
    
    return jsonify({
        'usd_balance': user['balance'],
        'bitcoin_balance': bitcoin_balance,
        'portfolio_value': portfolio_value,
        'current_price': current_price,
        'total_assets': user['balance'] + portfolio_value
    })

@app.route('/ai-assistant')
def ai_assistant():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = users_db.get(session['user_id'])
    current_price = predictor.get_current_price()
    
    # Portfolio analysis
    portfolio_analysis = portfolio_ai.analyze_portfolio(
        user['balance'], 
        user.get('bitcoin_balance', 0), 
        current_price
    )
    
    # Trading recommendation
    trading_rec = trading_ai.get_trading_recommendation(current_price)
    
    return render_template('ai_assistant.html', 
                         portfolio_analysis=portfolio_analysis,
                         trading_recommendation=trading_rec,
                         current_price=current_price)

@app.route('/api/chat', methods=['POST'])
def chat_api():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    message = request.json.get('message', '')
    user = users_db.get(session['user_id'])
    current_price = predictor.get_current_price()
    
    # Prepare context for chatbot
    context = {
        'usd_balance': user['balance'],
        'btc_balance': user.get('bitcoin_balance', 0),
        'current_price': current_price
    }
    
    response = chatbot_ai.process_message(message, context)
    return jsonify(response)

@app.route('/api/portfolio-analysis')
def api_portfolio_analysis():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    user = users_db.get(session['user_id'])
    current_price = predictor.get_current_price()
    
    analysis = portfolio_ai.analyze_portfolio(
        user['balance'], 
        user.get('bitcoin_balance', 0), 
        current_price
    )
    
    return jsonify(analysis)

@app.route('/api/trading-recommendation')
def api_trading_recommendation():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    current_price = predictor.get_current_price()
    recommendation = trading_ai.get_trading_recommendation(current_price)
    
    return jsonify(recommendation)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

def broadcast_price_updates():
    """Background task to broadcast price updates"""
    while True:
        try:
            current_price = predictor.get_current_price()
            socketio.emit('price_update', {
                'price': current_price,
                'timestamp': datetime.now().isoformat()
            })
            time.sleep(30)  # Update every 30 seconds
        except Exception as e:
            print(f"Price update error: {e}")
            time.sleep(60)

if __name__ == '__main__':
    # Start background price updates
    price_thread = threading.Thread(target=broadcast_price_updates, daemon=True)
    price_thread.start()
    
    print("Bitcoin Predictor starting...")
    print("Using in-memory database (demo mode)")
    print("Access at: http://localhost:5000")
    
    socketio.run(app, debug=True, host='0.0.0.0', port=5000, allow_unsafe_werkzeug=True)