from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
import bcrypt
import os
from datetime import datetime
from ai_predictor import BitcoinPredictor

app = Flask(__name__)
app.secret_key = 'bitcoin-predictor-secret-key'

# Simple in-memory database
users_db = {}
transactions_db = []

# Initialize Bitcoin predictor
try:
    predictor = BitcoinPredictor()
    print("[OK] Bitcoin predictor initialized")
except Exception as e:
    print(f"[ERROR] Predictor error: {e}")
    predictor = None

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
        
        if email in users_db:
            flash('Email already exists')
            return render_template('register.html')
        
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        
        user_data = {
            'id': email,
            'username': username,
            'email': email,
            'password': hashed_password,
            'balance': 1000.0,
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
    if not user:
        return redirect(url_for('login'))
    
    try:
        current_price = predictor.get_current_price() if predictor else 50000
    except:
        current_price = 50000
    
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
    
    analysis_date = datetime.now().strftime('%Y-%m-%d')
    
    if request.method == 'POST':
        target_date = request.form['target_date']
        try:
            if predictor:
                prediction_data = predictor.predict_price(target_date)
            else:
                prediction_data = {
                    'predicted_price': 52000,
                    'current_price': 50000,
                    'price_change': 4.0,
                    'confidence': 75,
                    'suggestion': 'BUY - Moderate price increase expected',
                    'target_date': target_date
                }
            return render_template('predict.html', prediction=prediction_data, analysis_date=analysis_date)
        except Exception as e:
            flash(f'Prediction error: {str(e)}')
    
    return render_template('predict.html', analysis_date=analysis_date)

@app.route('/portfolio')
def portfolio():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = users_db.get(session['user_id'])
    try:
        current_price = predictor.get_current_price() if predictor else 50000
    except:
        current_price = 50000
    
    user_transactions = [t for t in transactions_db if t['user_id'] == session['user_id']]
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
    try:
        current_price = predictor.get_current_price() if predictor else 50000
    except:
        current_price = 50000
    
    if request.method == 'POST':
        try:
            amount_usd = float(request.form['amount'])
            
            if amount_usd > user['balance']:
                flash('Insufficient funds')
                return redirect(url_for('buy_bitcoin'))
            
            bitcoin_amount = amount_usd / current_price
            
            user['balance'] -= amount_usd
            user['bitcoin_balance'] = user.get('bitcoin_balance', 0) + bitcoin_amount
            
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
        except ValueError:
            flash('Invalid amount')
    
    return render_template('buy.html', user=user, current_price=current_price)

@app.route('/sell', methods=['GET', 'POST'])
def sell_bitcoin():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = users_db.get(session['user_id'])
    try:
        current_price = predictor.get_current_price() if predictor else 50000
    except:
        current_price = 50000
    
    bitcoin_balance = user.get('bitcoin_balance', 0)
    
    if request.method == 'POST':
        try:
            bitcoin_amount = float(request.form['bitcoin_amount'])
            
            if bitcoin_amount > bitcoin_balance:
                flash('Insufficient Bitcoin balance')
                return redirect(url_for('sell_bitcoin'))
            
            amount_usd = bitcoin_amount * current_price
            
            user['balance'] += amount_usd
            user['bitcoin_balance'] -= bitcoin_amount
            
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
        except ValueError:
            flash('Invalid amount')
    
    return render_template('sell.html', user=user, current_price=current_price, bitcoin_balance=bitcoin_balance)

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully')
    return redirect(url_for('home'))

if __name__ == '__main__':
    print("Bitcoin Predictor Starting...")
    print("Demo Mode - In-Memory Database")
    print("Access at: http://localhost:5000")
    print("Register with any email to get $1000 demo balance")
    
    app.run(debug=True, host='0.0.0.0', port=5000)