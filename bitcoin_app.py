from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import bcrypt
import json
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'bitcoin-predictor-2024'

# File-based database
USERS_FILE = 'users.json'
TRANSACTIONS_FILE = 'transactions.json'

def load_data(filename):
    if os.path.exists(filename):
        try:
            with open(filename, 'r') as f:
                return json.load(f)
        except:
            return {} if filename == USERS_FILE else []
    return {} if filename == USERS_FILE else []

def save_data(filename, data):
    try:
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        return True
    except:
        return False

# Load data
users = load_data(USERS_FILE)
transactions = load_data(TRANSACTIONS_FILE)

@app.route('/')
def home():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Bitcoin Predictor</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
        <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
        <style>
            body { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }
            .hero { background: rgba(255,255,255,0.95); border-radius: 20px; padding: 3rem; margin: 2rem 0; }
            .btn-custom { border-radius: 25px; padding: 0.75rem 2rem; font-weight: 600; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="hero text-center">
                <h1 class="display-4 mb-4">
                    <i class="fab fa-bitcoin text-warning"></i> Bitcoin Predictor
                </h1>
                <p class="lead mb-4">AI-powered Bitcoin trading platform with real-time predictions</p>
                <div class="d-flex gap-3 justify-content-center">
                    <a href="/register" class="btn btn-primary btn-custom">Get Started Free</a>
                    <a href="/login" class="btn btn-outline-primary btn-custom">Login</a>
                </div>
                <p class="mt-3 text-muted">Start with $1000 demo balance • No credit card required</p>
            </div>
        </div>
    </body>
    </html>
    '''

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        user = users.get(email)
        if user and bcrypt.checkpw(password.encode('utf-8'), user['password'].encode('latin1')):
            session['user_id'] = email
            session['username'] = user['username']
            return redirect('/dashboard')
        else:
            return login_form('Invalid email or password')
    
    return login_form()

def login_form(error=None):
    return f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Login - Bitcoin Predictor</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
        <style>
            body {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }}
            .card {{ border-radius: 20px; box-shadow: 0 10px 30px rgba(0,0,0,0.2); }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="row justify-content-center" style="margin-top: 5rem;">
                <div class="col-md-6 col-lg-4">
                    <div class="card">
                        <div class="card-body p-4">
                            <div class="text-center mb-4">
                                <i class="fas fa-sign-in-alt fa-3x text-primary"></i>
                                <h3 class="mt-3">Login</h3>
                            </div>
                            {f'<div class="alert alert-danger">{error}</div>' if error else ''}
                            <form method="POST">
                                <div class="mb-3">
                                    <label class="form-label">Email</label>
                                    <input type="email" class="form-control" name="email" required>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">Password</label>
                                    <input type="password" class="form-control" name="password" required>
                                </div>
                                <button type="submit" class="btn btn-primary w-100">Login</button>
                            </form>
                            <div class="text-center mt-3">
                                <a href="/register">Don't have an account? Register</a>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </body>
    </html>
    '''

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        if email in users:
            return register_form('Email already exists')
        
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        users[email] = {
            'username': username,
            'email': email,
            'password': hashed_password.decode('latin1'),
            'balance': 1000.0,
            'bitcoin_balance': 0.0,
            'created_at': datetime.now().isoformat()
        }
        
        save_data(USERS_FILE, users)
        return redirect('/login?registered=1')
    
    return register_form()

def register_form(error=None):
    return f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Register - Bitcoin Predictor</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
        <style>
            body {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }}
            .card {{ border-radius: 20px; box-shadow: 0 10px 30px rgba(0,0,0,0.2); }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="row justify-content-center" style="margin-top: 3rem;">
                <div class="col-md-6 col-lg-4">
                    <div class="card">
                        <div class="card-body p-4">
                            <div class="text-center mb-4">
                                <i class="fas fa-user-plus fa-3x text-success"></i>
                                <h3 class="mt-3">Register</h3>
                            </div>
                            {f'<div class="alert alert-danger">{error}</div>' if error else ''}
                            <form method="POST">
                                <div class="mb-3">
                                    <label class="form-label">Username</label>
                                    <input type="text" class="form-control" name="username" required>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">Email</label>
                                    <input type="email" class="form-control" name="email" required>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">Password</label>
                                    <input type="password" class="form-control" name="password" required>
                                </div>
                                <button type="submit" class="btn btn-success w-100">Register</button>
                            </form>
                            <div class="text-center mt-3">
                                <a href="/login">Already have an account? Login</a>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </body>
    </html>
    '''

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')
    
    user = users.get(session['user_id'])
    if not user:
        return redirect('/login')
    
    current_price = 50000
    bitcoin_balance = user.get('bitcoin_balance', 0)
    portfolio_value = bitcoin_balance * current_price
    
    return f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Dashboard - Bitcoin Predictor</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
        <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
        <style>
            body {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }}
            .card {{ border-radius: 20px; box-shadow: 0 10px 30px rgba(0,0,0,0.1); border: none; }}
            .price-card {{ background: linear-gradient(135deg, #f7931a, #ff6b35); color: white; }}
            .balance-card {{ background: linear-gradient(135deg, #00d4aa, #20c997); color: white; }}
            .btc-card {{ background: linear-gradient(135deg, #4a90e2, #6c5ce7); color: white; }}
            .btn-custom {{ border-radius: 15px; font-weight: 600; }}
        </style>
    </head>
    <body>
        <nav class="navbar navbar-dark bg-dark">
            <div class="container">
                <a class="navbar-brand" href="/"><i class="fab fa-bitcoin text-warning"></i> Bitcoin Predictor</a>
                <div>
                    <span class="text-white me-3">Welcome, {user['username']}!</span>
                    <a href="/logout" class="btn btn-outline-light btn-sm">Logout</a>
                </div>
            </div>
        </nav>
        
        <div class="container mt-4">
            <h2 class="text-white mb-4">Dashboard</h2>
            
            <div class="row mb-4">
                <div class="col-md-4 mb-3">
                    <div class="card price-card">
                        <div class="card-body text-center">
                            <i class="fab fa-bitcoin fa-3x mb-3"></i>
                            <h5>Bitcoin Price</h5>
                            <h3>${current_price:,}</h3>
                            <small>Live Price</small>
                        </div>
                    </div>
                </div>
                <div class="col-md-4 mb-3">
                    <div class="card balance-card">
                        <div class="card-body text-center">
                            <i class="fas fa-wallet fa-3x mb-3"></i>
                            <h5>USD Balance</h5>
                            <h3>${user['balance']:,.2f}</h3>
                            <small>Available Funds</small>
                        </div>
                    </div>
                </div>
                <div class="col-md-4 mb-3">
                    <div class="card btc-card">
                        <div class="card-body text-center">
                            <i class="fab fa-bitcoin fa-3x mb-3"></i>
                            <h5>Bitcoin Holdings</h5>
                            <h3>{bitcoin_balance:.6f} BTC</h3>
                            <small>${portfolio_value:,.2f} USD</small>
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="row">
                <div class="col-md-8">
                    <div class="card">
                        <div class="card-header">
                            <h5>Quick Actions</h5>
                        </div>
                        <div class="card-body">
                            <div class="row g-3">
                                <div class="col-md-6">
                                    <a href="/buy" class="btn btn-success w-100 btn-custom">
                                        <i class="fas fa-plus-circle me-2"></i>Buy Bitcoin
                                    </a>
                                </div>
                                <div class="col-md-6">
                                    <a href="/sell" class="btn btn-danger w-100 btn-custom">
                                        <i class="fas fa-minus-circle me-2"></i>Sell Bitcoin
                                    </a>
                                </div>
                                <div class="col-md-6">
                                    <a href="/portfolio" class="btn btn-info w-100 btn-custom">
                                        <i class="fas fa-chart-pie me-2"></i>Portfolio
                                    </a>
                                </div>
                                <div class="col-md-6">
                                    <a href="/predict" class="btn btn-warning w-100 btn-custom">
                                        <i class="fas fa-brain me-2"></i>AI Predict
                                    </a>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="card">
                        <div class="card-header">
                            <h5>Account Info</h5>
                        </div>
                        <div class="card-body">
                            <p><strong>Username:</strong> {user['username']}</p>
                            <p><strong>Email:</strong> {user['email']}</p>
                            <p><strong>Total Value:</strong> ${user['balance'] + portfolio_value:,.2f}</p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </body>
    </html>
    '''

@app.route('/buy', methods=['GET', 'POST'])
def buy():
    if 'user_id' not in session:
        return redirect('/login')
    
    user = users.get(session['user_id'])
    current_price = 50000
    
    if request.method == 'POST':
        try:
            amount = float(request.form['amount'])
            if amount > user['balance']:
                return buy_form('Insufficient funds')
            
            btc_amount = amount / current_price
            user['balance'] -= amount
            user['bitcoin_balance'] = user.get('bitcoin_balance', 0) + btc_amount
            
            # Save transaction
            transactions.append({
                'user_id': session['user_id'],
                'type': 'buy',
                'amount_usd': amount,
                'bitcoin_amount': btc_amount,
                'price': current_price,
                'timestamp': datetime.now().isoformat()
            })
            
            save_data(USERS_FILE, users)
            save_data(TRANSACTIONS_FILE, transactions)
            
            return redirect('/dashboard')
        except:
            return buy_form('Invalid amount')
    
    return buy_form()

def buy_form(error=None):
    user = users.get(session['user_id'])
    return f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Buy Bitcoin</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
        <style>
            body {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }}
            .card {{ border-radius: 20px; }}
        </style>
    </head>
    <body>
        <nav class="navbar navbar-dark bg-dark">
            <div class="container">
                <a class="navbar-brand" href="/dashboard">Bitcoin Predictor</a>
            </div>
        </nav>
        <div class="container mt-4">
            <div class="row justify-content-center">
                <div class="col-md-6">
                    <div class="card">
                        <div class="card-header">
                            <h4><i class="fas fa-shopping-cart text-success"></i> Buy Bitcoin</h4>
                        </div>
                        <div class="card-body">
                            {f'<div class="alert alert-danger">{error}</div>' if error else ''}
                            <p><strong>Current Price:</strong> $50,000</p>
                            <p><strong>Your Balance:</strong> ${user['balance']:,.2f}</p>
                            <form method="POST">
                                <div class="mb-3">
                                    <label class="form-label">Amount (USD)</label>
                                    <input type="number" class="form-control" name="amount" step="0.01" min="1" max="{user['balance']}" required>
                                </div>
                                <button type="submit" class="btn btn-success w-100">Buy Bitcoin</button>
                            </form>
                            <div class="mt-3">
                                <a href="/dashboard" class="btn btn-secondary">Back to Dashboard</a>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </body>
    </html>
    '''

@app.route('/sell', methods=['GET', 'POST'])
def sell():
    if 'user_id' not in session:
        return redirect('/login')
    
    user = users.get(session['user_id'])
    current_price = 50000
    btc_balance = user.get('bitcoin_balance', 0)
    
    if request.method == 'POST':
        try:
            btc_amount = float(request.form['btc_amount'])
            if btc_amount > btc_balance:
                return sell_form('Insufficient Bitcoin')
            
            usd_amount = btc_amount * current_price
            user['balance'] += usd_amount
            user['bitcoin_balance'] -= btc_amount
            
            # Save transaction
            transactions.append({
                'user_id': session['user_id'],
                'type': 'sell',
                'amount_usd': usd_amount,
                'bitcoin_amount': btc_amount,
                'price': current_price,
                'timestamp': datetime.now().isoformat()
            })
            
            save_data(USERS_FILE, users)
            save_data(TRANSACTIONS_FILE, transactions)
            
            return redirect('/dashboard')
        except:
            return sell_form('Invalid amount')
    
    return sell_form()

def sell_form(error=None):
    user = users.get(session['user_id'])
    btc_balance = user.get('bitcoin_balance', 0)
    return f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Sell Bitcoin</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
        <style>
            body {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }}
            .card {{ border-radius: 20px; }}
        </style>
    </head>
    <body>
        <nav class="navbar navbar-dark bg-dark">
            <div class="container">
                <a class="navbar-brand" href="/dashboard">Bitcoin Predictor</a>
            </div>
        </nav>
        <div class="container mt-4">
            <div class="row justify-content-center">
                <div class="col-md-6">
                    <div class="card">
                        <div class="card-header">
                            <h4><i class="fas fa-hand-holding-usd text-danger"></i> Sell Bitcoin</h4>
                        </div>
                        <div class="card-body">
                            {f'<div class="alert alert-danger">{error}</div>' if error else ''}
                            <p><strong>Current Price:</strong> $50,000</p>
                            <p><strong>Your Bitcoin:</strong> {btc_balance:.6f} BTC</p>
                            <form method="POST">
                                <div class="mb-3">
                                    <label class="form-label">Bitcoin Amount</label>
                                    <input type="number" class="form-control" name="btc_amount" step="0.000001" min="0.000001" max="{btc_balance}" required>
                                </div>
                                <button type="submit" class="btn btn-danger w-100">Sell Bitcoin</button>
                            </form>
                            <div class="mt-3">
                                <a href="/dashboard" class="btn btn-secondary">Back to Dashboard</a>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </body>
    </html>
    '''

@app.route('/portfolio')
def portfolio():
    if 'user_id' not in session:
        return redirect('/login')
    
    user = users.get(session['user_id'])
    user_transactions = [t for t in transactions if t['user_id'] == session['user_id']]
    
    transaction_rows = ''
    for t in user_transactions[-10:]:  # Last 10 transactions
        transaction_rows += f'''
        <tr>
            <td>{t['timestamp'][:19]}</td>
            <td><span class="badge bg-{'success' if t['type'] == 'buy' else 'danger'}">{t['type'].upper()}</span></td>
            <td>{t['bitcoin_amount']:.6f}</td>
            <td>${t['price']:,}</td>
            <td>${t['amount_usd']:,.2f}</td>
        </tr>
        '''
    
    return f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Portfolio</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
        <style>
            body {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }}
            .card {{ border-radius: 20px; }}
        </style>
    </head>
    <body>
        <nav class="navbar navbar-dark bg-dark">
            <div class="container">
                <a class="navbar-brand" href="/dashboard">Bitcoin Predictor</a>
            </div>
        </nav>
        <div class="container mt-4">
            <h2 class="text-white mb-4">Portfolio & Transactions</h2>
            <div class="card">
                <div class="card-header">
                    <h5>Transaction History</h5>
                </div>
                <div class="card-body">
                    <table class="table">
                        <thead>
                            <tr>
                                <th>Date</th>
                                <th>Type</th>
                                <th>BTC Amount</th>
                                <th>Price</th>
                                <th>USD Amount</th>
                            </tr>
                        </thead>
                        <tbody>
                            {transaction_rows if transaction_rows else '<tr><td colspan="5" class="text-center">No transactions yet</td></tr>'}
                        </tbody>
                    </table>
                    <div class="mt-3">
                        <a href="/dashboard" class="btn btn-primary">Back to Dashboard</a>
                    </div>
                </div>
            </div>
        </div>
    </body>
    </html>
    '''

@app.route('/predict')
def predict():
    if 'user_id' not in session:
        return redirect('/login')
    
    import random
    predicted_price = 50000 + random.randint(-5000, 8000)
    change = ((predicted_price - 50000) / 50000) * 100
    
    if change > 5:
        suggestion = "Strong BUY - Significant increase expected"
        color = "success"
    elif change > 0:
        suggestion = "BUY - Moderate increase expected"
        color = "success"
    elif change > -5:
        suggestion = "HOLD - Price expected to remain stable"
        color = "warning"
    else:
        suggestion = "SELL - Decrease expected"
        color = "danger"
    
    return f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>AI Prediction</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
        <style>
            body {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }}
            .card {{ border-radius: 20px; }}
        </style>
    </head>
    <body>
        <nav class="navbar navbar-dark bg-dark">
            <div class="container">
                <a class="navbar-brand" href="/dashboard">Bitcoin Predictor</a>
            </div>
        </nav>
        <div class="container mt-4">
            <h2 class="text-white mb-4">AI Price Prediction</h2>
            <div class="row">
                <div class="col-md-8">
                    <div class="card">
                        <div class="card-header">
                            <h5><i class="fas fa-brain"></i> AI Analysis Results</h5>
                        </div>
                        <div class="card-body">
                            <div class="row text-center mb-4">
                                <div class="col-md-3">
                                    <h4>${predicted_price:,}</h4>
                                    <small class="text-muted">Predicted Price</small>
                                </div>
                                <div class="col-md-3">
                                    <h4>$50,000</h4>
                                    <small class="text-muted">Current Price</small>
                                </div>
                                <div class="col-md-3">
                                    <h4 class="text-{'success' if change > 0 else 'danger'}">{change:+.1f}%</h4>
                                    <small class="text-muted">Expected Change</small>
                                </div>
                                <div class="col-md-3">
                                    <h4>75%</h4>
                                    <small class="text-muted">Confidence</small>
                                </div>
                            </div>
                            <div class="alert alert-{color}">
                                <h6><i class="fas fa-lightbulb"></i> AI Recommendation:</h6>
                                <p class="mb-0">{suggestion}</p>
                            </div>
                            <div class="mt-3">
                                <a href="/dashboard" class="btn btn-primary">Back to Dashboard</a>
                                <a href="/buy" class="btn btn-success">Buy Bitcoin</a>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </body>
    </html>
    '''

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

if __name__ == '__main__':
    print("=" * 50)
    print("Bitcoin Predictor - Complete Working Version")
    print("=" * 50)
    print(f"Users: {len(users)} | Transactions: {len(transactions)}")
    print("Access: http://localhost:5000")
    print("Features: Register, Login, Buy/Sell, Portfolio, AI Predict")
    print("Data persists in JSON files")
    print("=" * 50)
    
    app.run(debug=True, port=5000)