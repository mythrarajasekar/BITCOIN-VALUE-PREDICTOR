from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import bcrypt
from datetime import datetime
from ai_agent import AIAgent

app = Flask(__name__)
app.secret_key = 'bitcoin-secret-key'

# Simple database
users = {}
transactions = []
ai_agent = AIAgent()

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
            flash('Registration successful!')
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
    
    current_price = 50000  # Fixed price for demo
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
        deposit_amount = float(request.form['deposit_amount'])
        user['balance'] += deposit_amount
        flash(f'Successfully deposited ${deposit_amount}')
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
        # Simple prediction for demo
        prediction_data = {
            'predicted_price': 52000,
            'current_price': 50000,
            'price_change': 4.0,
            'confidence': 75,
            'suggestion': 'BUY - Moderate price increase expected',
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
    
    return render_template('sell.html', user=user, current_price=current_price, bitcoin_balance=bitcoin_balance)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

@app.route('/ai_chat', methods=['GET', 'POST'])
def ai_chat():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        user_message = request.form.get('message', '').strip()
        if user_message:
            user = users.get(session['user_id'])
            user_data = {
                'balance': user.get('balance', 0),
                'bitcoin_balance': user.get('bitcoin_balance', 0),
                'current_price': 50000
            }
            
            ai_response = ai_agent.chat_response(user_message, user_data)
            
            return jsonify({
                'success': True,
                'response': ai_response,
                'timestamp': datetime.now().strftime('%H:%M')
            })
        
        return jsonify({'success': False, 'error': 'No message provided'})
    
    return render_template('ai_chat.html')

if __name__ == '__main__':
    print("Bitcoin Predictor Starting...")
    print("Access at: http://localhost:5000")
    app.run(debug=True, port=5000)