from flask import Flask, render_template, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = 'test-key'

users = {}

@app.route('/')
def home():
    return '''
    <h1>Bitcoin Predictor</h1>
    <p><a href="/login">Login</a> | <a href="/register">Register</a></p>
    '''

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        if email in users and users[email]['password'] == password:
            session['user_id'] = email
            session['username'] = users[email]['username']
            return redirect('/dashboard')
        else:
            return 'Invalid credentials <a href="/login">Try again</a>'
    
    return '''
    <h2>Login</h2>
    <form method="post">
        <p>Email: <input type="email" name="email" required></p>
        <p>Password: <input type="password" name="password" required></p>
        <p><input type="submit" value="Login"></p>
    </form>
    <p><a href="/register">Register</a></p>
    '''

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        if email in users:
            return 'Email exists <a href="/register">Try again</a>'
        
        users[email] = {
            'username': username,
            'email': email,
            'password': password,
            'balance': 1000.0,
            'bitcoin_balance': 0.0
        }
        return 'Registration successful! <a href="/login">Login</a>'
    
    return '''
    <h2>Register</h2>
    <form method="post">
        <p>Username: <input type="text" name="username" required></p>
        <p>Email: <input type="email" name="email" required></p>
        <p>Password: <input type="password" name="password" required></p>
        <p><input type="submit" value="Register"></p>
    </form>
    <p><a href="/login">Login</a></p>
    '''

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')
    
    user = users.get(session['user_id'])
    return f'''
    <h2>Dashboard - Welcome {user["username"]}!</h2>
    <p>Balance: ${user["balance"]}</p>
    <p>Bitcoin: {user["bitcoin_balance"]} BTC</p>
    <p><a href="/buy">Buy Bitcoin</a> | <a href="/sell">Sell Bitcoin</a> | <a href="/logout">Logout</a></p>
    '''

@app.route('/buy', methods=['GET', 'POST'])
def buy():
    if 'user_id' not in session:
        return redirect('/login')
    
    if request.method == 'POST':
        amount = float(request.form['amount'])
        user = users[session['user_id']]
        
        if amount <= user['balance']:
            btc_amount = amount / 50000  # $50k per BTC
            user['balance'] -= amount
            user['bitcoin_balance'] += btc_amount
            return f'Bought {btc_amount:.6f} BTC! <a href="/dashboard">Dashboard</a>'
        else:
            return 'Insufficient funds! <a href="/buy">Try again</a>'
    
    return '''
    <h2>Buy Bitcoin</h2>
    <form method="post">
        <p>Amount (USD): <input type="number" name="amount" step="0.01" required></p>
        <p><input type="submit" value="Buy"></p>
    </form>
    <p><a href="/dashboard">Back to Dashboard</a></p>
    '''

@app.route('/sell', methods=['GET', 'POST'])
def sell():
    if 'user_id' not in session:
        return redirect('/login')
    
    user = users[session['user_id']]
    
    if request.method == 'POST':
        btc_amount = float(request.form['btc_amount'])
        
        if btc_amount <= user['bitcoin_balance']:
            usd_amount = btc_amount * 50000  # $50k per BTC
            user['balance'] += usd_amount
            user['bitcoin_balance'] -= btc_amount
            return f'Sold {btc_amount:.6f} BTC for ${usd_amount}! <a href="/dashboard">Dashboard</a>'
        else:
            return 'Insufficient Bitcoin! <a href="/sell">Try again</a>'
    
    return f'''
    <h2>Sell Bitcoin</h2>
    <p>Available: {user["bitcoin_balance"]:.6f} BTC</p>
    <form method="post">
        <p>BTC Amount: <input type="number" name="btc_amount" step="0.000001" required></p>
        <p><input type="submit" value="Sell"></p>
    </form>
    <p><a href="/dashboard">Back to Dashboard</a></p>
    '''

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

if __name__ == '__main__':
    print("Test app running on http://localhost:5000")
    app.run(debug=True, port=5000)