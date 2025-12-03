from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import bcrypt
from datetime import datetime
try:
    from ai_predictor import BitcoinPredictor
    from portfolio_ai import PortfolioAI
    from trading_ai import TradingAI
    from chatbot_ai import ChatbotAI
    AI_AVAILABLE = True
except ImportError:
    AI_AVAILABLE = False
    print("AI modules not available - using demo mode")

app = Flask(__name__)
app.secret_key = 'bitcoin-secret-key'

# Simple database
users = {}
transactions = []

# Initialize AI agents if available
if AI_AVAILABLE:
    try:
        predictor = BitcoinPredictor()
        portfolio_ai = PortfolioAI()
        trading_ai = TradingAI()
        chatbot_ai = ChatbotAI()
        print("AI agents initialized successfully")
    except Exception as e:
        print(f"AI initialization failed: {e}")
        AI_AVAILABLE = False
else:
    predictor = None
    portfolio_ai = None
    trading_ai = None
    chatbot_ai = None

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
            flash('Invalid credentials')
    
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
            flash('Registration successful! You start with $1000 demo balance.')
            return redirect(url_for('login'))
    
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
    
    # Get current price from AI or use demo price
    try:
        current_price = predictor.get_current_price() if predictor else 50000
    except:
        current_price = 50000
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
            user['balance'] += deposit_amount
            flash(f'Successfully deposited ${deposit_amount}')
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
        
        if predictor:
            try:
                prediction_data = predictor.predict_price(target_date)
            except Exception as e:
                flash(f'Prediction error: {str(e)}')
                prediction_data = {
                    'predicted_price': 52000,
                    'current_price': 50000,
                    'price_change': 4.0,
                    'confidence': 75,
                    'suggestion': 'BUY - Moderate price increase expected (Demo Mode)',
                    'target_date': target_date
                }
        else:
            prediction_data = {
                'predicted_price': 52000,
                'current_price': 50000,
                'price_change': 4.0,
                'confidence': 75,
                'suggestion': 'BUY - Moderate price increase expected (Demo Mode)',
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
            
            if amount_usd > user['balance']:
                flash('Insufficient funds')
            else:
                bitcoin_amount = amount_usd / current_price
                user['balance'] -= amount_usd
                user['bitcoin_balance'] = user.get('bitcoin_balance', 0) + bitcoin_amount
                
                transactions.append({
                    'user_id': session['user_id'],
                    'type': 'buy',
                    'amount_usd': amount_usd,
                    'bitcoin_amount': bitcoin_amount,
                    'price_per_bitcoin': current_price,
                    'timestamp': datetime.now()
                })
                
                flash(f'Successfully bought {bitcoin_amount:.6f} BTC')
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
            
            if bitcoin_amount > bitcoin_balance:
                flash('Insufficient Bitcoin balance')
            else:
                amount_usd = bitcoin_amount * current_price
                user['balance'] += amount_usd
                user['bitcoin_balance'] -= bitcoin_amount
                
                transactions.append({
                    'user_id': session['user_id'],
                    'type': 'sell',
                    'amount_usd': amount_usd,
                    'bitcoin_amount': bitcoin_amount,
                    'price_per_bitcoin': current_price,
                    'timestamp': datetime.now()
                })
                
                flash(f'Successfully sold {bitcoin_amount:.6f} BTC')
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
    
    try:
        current_price = predictor.get_current_price() if predictor else 50000
    except:
        current_price = 50000
    
    # Portfolio analysis
    if portfolio_ai:
        try:
            portfolio_analysis = portfolio_ai.analyze_portfolio(
                user['balance'], 
                user.get('bitcoin_balance', 0), 
                current_price
            )
        except:
            portfolio_analysis = {
                'health_score': 75,
                'btc_allocation': 20,
                'rebalancing': {'message': 'Portfolio looks balanced', 'urgency': 'low'},
                'risk_assessment': {'level': 'Medium', 'color': 'warning', 'description': 'Moderate risk portfolio'},
                'diversification_suggestions': [
                    {'asset': 'Ethereum (ETH)', 'allocation': '10-20%', 'reason': 'Second largest cryptocurrency'},
                    {'asset': 'Stablecoins (USDC)', 'allocation': '5-15%', 'reason': 'Reduce volatility'}
                ]
            }
    else:
        portfolio_analysis = {
            'health_score': 75,
            'btc_allocation': 20,
            'rebalancing': {'message': 'Portfolio looks balanced', 'urgency': 'low'},
            'risk_assessment': {'level': 'Medium', 'color': 'warning', 'description': 'Moderate risk portfolio'},
            'diversification_suggestions': [
                {'asset': 'Ethereum (ETH)', 'allocation': '10-20%', 'reason': 'Second largest cryptocurrency'},
                {'asset': 'Stablecoins (USDC)', 'allocation': '5-15%', 'reason': 'Reduce volatility'}
            ]
        }
    
    # Trading recommendation
    if trading_ai:
        try:
            trading_rec = trading_ai.get_trading_recommendation(current_price)
        except:
            trading_rec = {
                'action': 'BUY',
                'strength': 'Moderate',
                'confidence': 75,
                'reasoning': 'Market conditions suggest moderate buying opportunity',
                'stop_loss': current_price * 0.95,
                'take_profit': current_price * 1.10
            }
    else:
        trading_rec = {
            'action': 'BUY',
            'strength': 'Moderate',
            'confidence': 75,
            'reasoning': 'Market conditions suggest moderate buying opportunity',
            'stop_loss': current_price * 0.95,
            'take_profit': current_price * 1.10
        }
    
    return render_template('ai_assistant.html', 
                         portfolio_analysis=portfolio_analysis,
                         trading_recommendation=trading_rec,
                         current_price=current_price)

@app.route('/api/chat', methods=['POST'])
def chat_api():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    message = request.json.get('message', '')
    user = users.get(session['user_id'])
    
    try:
        current_price = predictor.get_current_price() if predictor else 50000
    except:
        current_price = 50000
    
    # Prepare context for chatbot
    context = {
        'usd_balance': user['balance'],
        'btc_balance': user.get('bitcoin_balance', 0),
        'current_price': current_price
    }
    
    if chatbot_ai:
        try:
            response = chatbot_ai.process_message(message, context)
        except:
            response = {
                'response': f"I understand you're asking about: {message}. Currently running in demo mode. Your balance is ${user['balance']:.2f} and you have {user.get('bitcoin_balance', 0):.6f} BTC.",
                'suggestions': ['Check portfolio', 'Buy Bitcoin', 'Get prediction'],
                'actions': []
            }
    else:
        response = {
            'response': f"I understand you're asking about: {message}. Currently running in demo mode. Your balance is ${user['balance']:.2f} and you have {user.get('bitcoin_balance', 0):.6f} BTC.",
            'suggestions': ['Check portfolio', 'Buy Bitcoin', 'Get prediction'],
            'actions': []
        }
    
    return jsonify(response)

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully')
    return redirect(url_for('home'))

if __name__ == '__main__':
    print("Bitcoin Predictor Starting...")
    print("Access at: http://localhost:5000")
    print("Register with any email to get $1000 demo balance")
    app.run(debug=True, port=5000)