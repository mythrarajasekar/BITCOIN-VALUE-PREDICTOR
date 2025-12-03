from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from flask_socketio import SocketIO, emit  # type: ignore
from pymongo import MongoClient  # type: ignore
from bson import ObjectId  # type: ignore
import bcrypt
import os
import requests
from datetime import datetime, timedelta
from ai_predictor import BitcoinPredictor
from typing import Optional, Any
import time
import threading
import smtplib
from email.message import EmailMessage

from dotenv import load_dotenv

load_dotenv()
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import logging
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import io
import base64
from send_to_n8n import send_bitcoin_prediction


def chart_data_uri_from_prediction(prediction: dict) -> Optional[str]:
    """Create a PNG data URI from prediction['chart_data'] (plotly JSON) if available.

    Returns a data:image/png;base64,... string or None on failure.
    """
    if not prediction:
        return None
    chart_json = prediction.get('chart_data')
    if not chart_json:
        return None
    try:
        parsed = json.loads(chart_json)
        traces = parsed.get('data', [])
        hist = None
        pred = None
        for t in traces:
            name = (t.get('name') or '').lower()
            if 'histor' in name or t.get('mode') == 'lines':
                # pick the first long lines trace as historical
                if hist is None:
                    hist = t
            if 'pred' in name or 'predict' in name:
                pred = t

        if hist is None:
            return None

        xh = hist.get('x', [])
        yh = hist.get('y', [])
        xp = pred.get('x', []) if pred else []
        yp = pred.get('y', []) if pred else []

        def to_dt(s):
            try:
                return datetime.fromisoformat(s)
            except Exception:
                try:
                    return datetime.strptime(s.split('T')[0], '%Y-%m-%d')
                except Exception:
                    return None

        xh_dt = [to_dt(s) for s in xh if s]
        xp_dt = [to_dt(s) for s in xp if s]

        plt.figure(figsize=(6, 3))
        if xh_dt and yh:
            plt.plot(xh_dt, yh, color='blue', label='Historical')
        if xp_dt and yp:
            plt.plot(xp_dt, yp, color='red', linestyle='--', marker='o', label='Predicted')
        plt.xlabel('Date')
        plt.ylabel('Price (USD)')
        plt.tight_layout()
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100)
        plt.close()
        buf.seek(0)
        b64 = base64.b64encode(buf.read()).decode('ascii')
        return f"data:image/png;base64,{b64}"
    except Exception:
        logger.exception('Failed to create chart image from prediction')
        return None

logger = logging.getLogger(__name__)

# Track last email send result for diagnostics (None / True / False)
last_email_send_result: Optional[bool] = None


def _mask(val: Optional[str]) -> Optional[str]:
    """Mask sensitive values for diagnostics (show only first/last chars)."""
    if val is None:
        return None
    s = str(val)
    if len(s) <= 6:
        return "*****"
    return s[:3] + "..." + s[-2:]

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'your-secret-key-here')
socketio = SocketIO(app, cors_allowed_origins="*")

# MongoDB connection with SSL fix
try:
    client = MongoClient(
        os.getenv('MONGODB_URI', 'mongodb://localhost:27017/'),
        tlsAllowInvalidCertificates=True,
        serverSelectionTimeoutMS=5000
    )
    client.admin.command('ping')
    print("MongoDB connected successfully")
except Exception as e:
    print(f"MongoDB connection failed: {e}")
    print("Starting without database - registration/login disabled")
    client = None

if client:
    db = client['bitcoin_predictor']
    users_collection = db['users']
    transactions_collection = db['transactions']
    alerts_collection = db['alerts']
else:
    # Try to provide an in-memory mock MongoDB for development when the real
    # MongoDB Atlas connection fails. This allows registration/login to work
    # locally without requiring Docker or a remote DB. mongomock is optional;
    # if it's not installed we fall back to disabling DB features.
    try:
        import mongomock  # type: ignore
        mock_client = mongomock.MongoClient()
        db = mock_client['bitcoin_predictor']
        users_collection = db['users']
        transactions_collection = db['transactions']
        alerts_collection = db['alerts']

        # Seed a demo user if none exists to make local testing easier
        if users_collection.count_documents({}) == 0:
            demo_user = {
                'username': 'demo',
                'email': 'demo@example.com',
                'password': bcrypt.hashpw('demo'.encode('utf-8'), bcrypt.gensalt()),
                'balance': 1000.0,
                'bitcoin_balance': 0.0,
                'created_at': datetime.now()
            }
            users_collection.insert_one(demo_user)
            print('Seeded demo user: demo@example.com / demo')
    except Exception:
        users_collection = None
        transactions_collection = None
        alerts_collection = None

# Initialize Bitcoin predictor
predictor = BitcoinPredictor()

@app.route('/')
def home():
    return render_template('home.html')







@app.route('/login', methods=['GET', 'POST'])
def login():
    if users_collection is None:
        flash('Database not available')
        return render_template('login.html')
        
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        user = users_collection.find_one({'email': email})
        if user and bcrypt.checkpw(password.encode('utf-8'), user['password']):
            user_id = str(user['_id'])
            session['user_id'] = user_id
            session['username'] = user['username']
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials')

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if users_collection is None:
        flash('Database not available')
        return render_template('register.html')
        
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        if users_collection.find_one({'email': email}):
            flash('Email already exists')
            return render_template('register.html')
        
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        users_collection.insert_one({
            'username': username,
            'email': email,
            'password': hashed_password,
            'balance': 1000.0,
            'bitcoin_balance': 0.0,
            'created_at': datetime.now()
        })
        flash('Registration successful! You start with $1000 demo balance.')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if users_collection is None:
        flash('Database not available')
        return redirect(url_for('home'))
        
    user = users_collection.find_one({'_id': ObjectId(session['user_id'])})
    if user is None:
        flash('User not found')
        return redirect(url_for('login'))
    
    current_price = predictor.get_current_price()
    current_time = datetime.now().strftime('%B %d, %Y at %I:%M %p')
    bitcoin_balance = user.get('bitcoin_balance', 0)
    portfolio_value = bitcoin_balance * current_price
    # Show any triggered alerts (unacknowledged) as flash messages
    try:
        if alerts_collection is not None:
            pending_alerts = list(alerts_collection.find({'user_id': ObjectId(session['user_id']), 'triggered': True, 'acknowledged': False}))
            for a in pending_alerts:
                flash(f"Price alert: {a.get('direction','') } {a.get('target_price')} triggered at {a.get('triggered_at')}")
    except Exception:
        # ignore alert errors on dashboard render
        pass
    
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
    
    if users_collection is None:
        flash('Database not available')
        return redirect(url_for('home'))
        
    user = users_collection.find_one({'_id': ObjectId(session['user_id'])})
    if user is None:
        flash('User not found')
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        deposit_amount = float(request.form['deposit_amount'])
        new_balance = user['balance'] + deposit_amount
        
        users_collection.update_one(
            {'_id': ObjectId(session['user_id'])},
            {'$set': {'balance': new_balance}}
        )
        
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
        print(f"DEBUG: Making prediction for date: {target_date}")
        prediction_data = predictor.predict_price(target_date)
        print(f"DEBUG: Prediction result type: {type(prediction_data)}, success: {isinstance(prediction_data, dict)}")
        # If prediction succeeded and user is logged in, email details to the user
        try:
            if 'user_id' in session and users_collection is not None and isinstance(prediction_data, dict):
                try:
                    user = users_collection.find_one({'_id': ObjectId(session['user_id'])})
                except Exception:
                    user = None

                if user and user.get('email'):
                    # Use predicted price when available; otherwise fall back to current price
                    predicted_price = prediction_data.get('predicted_price') or predictor.get_current_price()
                    current_price = prediction_data.get('current_price') or predictor.get_current_price()
                    # User balances
                    usd_balance = user.get('balance', 0.0)
                    user_btc = user.get('bitcoin_balance', 0.0)
                    # How many BTC they could buy with their USD balance at predicted price
                    btc_with_balance = 0.0
                    try:
                        if predicted_price and predicted_price > 0:
                            btc_with_balance = float(usd_balance) / float(predicted_price)
                    except Exception:
                        btc_with_balance = 0.0

                    subject = f"Bitcoin prediction for {target_date} — ${predicted_price:.2f}"
                    body_lines = [
                        f"Hello {user.get('username','')},",
                        "\nHere is the prediction you requested:",
                        f"Target date: {target_date}",
                        f"Predicted BTC price: ${predicted_price:.2f}",
                        f"Current BTC price: ${current_price:.2f}",
                        "\nYour account summary:",
                        f"USD balance: ${usd_balance:.2f}",
                        f"Current BTC holdings: {user_btc:.6f} BTC",
                        f"If you used your USD balance to buy at the predicted price, you could buy: {btc_with_balance:.6f} BTC",
                        "\nThis message was sent by your Bitcoin Predictor app.",
                    ]
                    body = "\n".join(body_lines)
                    # send email (best-effort)
                    try:
                        # Render a nicer HTML email using a Jinja2 template
                        try:
                            chart_img = chart_data_uri_from_prediction(prediction_data)
                            html_body = render_template('email/prediction_email.html',
                                                        username=user.get('username',''),
                                                        target_date=target_date,
                                                        predicted_price=predicted_price,
                                                        current_price=current_price,
                                                        usd_balance=usd_balance,
                                                        user_btc=user_btc,
                                                        btc_with_balance=btc_with_balance,
                                                        chart_img=chart_img,
                                                        url_root=request.url_root)
                        except Exception:
                            html_body = None

                        sent = send_email_alert(user.get('email'), subject, body, html_body=html_body)
                        if sent:
                            flash('Prediction emailed to your account email')
                        else:
                            flash('Prediction generated but email could not be sent (check SMTP settings)')
                    except Exception:
                        logger.exception('Failed to send prediction email')
                        flash('Prediction generated but email send failed')
                    
                    # Send data to n8n webhook for AI agent processing
                    try:
                        print(f"DEBUG: Sending to n8n - Email: {user.get('email')}, Price: {predicted_price}")
                        n8n_result = send_bitcoin_prediction(
                            user_email=user.get('email'),
                            predicted_value=predicted_price,
                            prediction_date=target_date,
                            current_savings=usd_balance,
                            bitcoin_holdings=user_btc,
                            account_balance=usd_balance
                        )
                        print(f"DEBUG: N8N result: {n8n_result}")
                        if n8n_result['success']:
                            flash('AI investment report will be sent to your email shortly')
                        else:
                            logger.warning('N8N webhook failed: %s', n8n_result.get('error'))
                            flash('AI report failed to send')
                    except Exception as e:
                        logger.exception('Failed to send data to n8n: %s', e)
                        flash('AI report error occurred')
        except Exception:
            # don't block the response on email errors
            logger.exception('Error while preparing/sending prediction email')
        return render_template('predict.html', prediction=prediction_data, analysis_date=analysis_date)
    
    return render_template('predict.html', analysis_date=analysis_date)

@app.route('/api/prediction/<date>')
def api_prediction(date):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    prediction_data = predictor.predict_price(date)
    return jsonify(prediction_data)

@app.route('/portfolio')
def portfolio():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if users_collection is None:
        flash('Database not available')
        return redirect(url_for('home'))
        
    user = users_collection.find_one({'_id': ObjectId(session['user_id'])})
    current_price = predictor.get_current_price()
    
    # Get user transactions
    if transactions_collection is not None:
        transactions = list(transactions_collection.find({'user_id': session['user_id']}).sort('timestamp', -1))
    else:
        transactions = []
    
    # Calculate portfolio
    bitcoin_balance = user.get('bitcoin_balance', 0)
    portfolio_value = bitcoin_balance * current_price
    
    return render_template('portfolio.html', 
                         user=user, 
                         current_price=current_price, 
                         bitcoin_balance=bitcoin_balance,
                         portfolio_value=portfolio_value,
                         transactions=transactions)

@app.route('/buy', methods=['GET', 'POST'])
def buy_bitcoin():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if users_collection is None:
        flash('Database not available')
        return redirect(url_for('home'))
        
    user = users_collection.find_one({'_id': ObjectId(session['user_id'])})
    if user is None:
        flash('User not found')
        return redirect(url_for('login'))
    current_price = predictor.get_current_price()
    
    if request.method == 'POST':
        # Validate submitted amount
        amount_str = (request.form.get('amount') or '').strip()
        try:
            amount_usd = float(amount_str)
        except (ValueError, TypeError):
            flash('Please enter a valid amount to buy')
            return redirect(url_for('buy_bitcoin'))

        if amount_usd <= 0:
            flash('Please enter an amount greater than zero')
            return redirect(url_for('buy_bitcoin'))

        if amount_usd > user.get('balance', 0):
            flash('Insufficient funds')
            return redirect(url_for('buy_bitcoin'))

        bitcoin_amount = amount_usd / current_price
        
        # Update user balance
        new_balance = user['balance'] - amount_usd
        new_bitcoin_balance = user.get('bitcoin_balance', 0) + bitcoin_amount
        
        users_collection.update_one(
            {'_id': ObjectId(session['user_id'])},
            {'$set': {'balance': new_balance, 'bitcoin_balance': new_bitcoin_balance}}
        )
        if transactions_collection is not None:
            transactions_collection.insert_one({
            'user_id': session['user_id'],
            'type': 'buy',
            'amount_usd': amount_usd,
            'bitcoin_amount': bitcoin_amount,
            'price_per_bitcoin': current_price,
            'timestamp': datetime.now()
            })
        
        flash(f'Successfully bought {bitcoin_amount:.6f} BTC for ${amount_usd}')
        return redirect(url_for('portfolio'))
    
    return render_template('buy.html', user=user, current_price=current_price)

@app.route('/sell', methods=['GET', 'POST'])
def sell_bitcoin():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if users_collection is None:
        flash('Database not available')
        return redirect(url_for('home'))
        
    user = users_collection.find_one({'_id': ObjectId(session['user_id'])})
    if user is None:
        flash('User not found')
        return redirect(url_for('login'))
    current_price = predictor.get_current_price()
    bitcoin_balance = user.get('bitcoin_balance', 0)
    
    if request.method == 'POST':
        # Validate submitted bitcoin amount
        bitcoin_amount_str = (request.form.get('bitcoin_amount') or '').strip()
        try:
            bitcoin_amount = float(bitcoin_amount_str)
        except (ValueError, TypeError):
            flash('Please enter a valid bitcoin amount to sell')
            return redirect(url_for('sell_bitcoin'))

        if bitcoin_amount <= 0:
            flash('Please enter an amount greater than zero')
            return redirect(url_for('sell_bitcoin'))

        if bitcoin_amount > bitcoin_balance:
            flash('Insufficient Bitcoin balance')
            return redirect(url_for('sell_bitcoin'))

        amount_usd = bitcoin_amount * current_price
        
        # Update user balance
        new_balance = user['balance'] + amount_usd
        new_bitcoin_balance = bitcoin_balance - bitcoin_amount
        
        users_collection.update_one(
            {'_id': ObjectId(session['user_id'])},
            {'$set': {'balance': new_balance, 'bitcoin_balance': new_bitcoin_balance}}
        )
        if transactions_collection is not None:
            transactions_collection.insert_one({
            'user_id': session['user_id'],
            'type': 'sell',
            'amount_usd': amount_usd,
            'bitcoin_amount': bitcoin_amount,
            'price_per_bitcoin': current_price,
            'timestamp': datetime.now()
            })
        
        flash(f'Successfully sold {bitcoin_amount:.6f} BTC for ${amount_usd:.2f}')
        return redirect(url_for('portfolio'))
    
    return render_template('sell.html', user=user, current_price=current_price, bitcoin_balance=bitcoin_balance)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))


@app.route('/quick_deposit', methods=['POST'])
def quick_deposit():
    """Handle a small quick deposit from the dashboard quick actions.

    Expects form field `amount`. Validates, updates user balance, inserts a
    transaction record if available, and redirects back to the dashboard.
    """
    if 'user_id' not in session:
        flash('You must be logged in to deposit')
        return redirect(url_for('login'))

    if users_collection is None:
        flash('Database not available')
        return redirect(url_for('dashboard'))

    amount_str = (request.form.get('amount') or '').strip()
    try:
        amount = float(amount_str)
    except (ValueError, TypeError):
        flash('Please enter a valid amount')
        return redirect(url_for('dashboard'))

    if amount <= 0:
        flash('Please enter an amount greater than zero')
        return redirect(url_for('dashboard'))

    try:
        user = users_collection.find_one({'_id': ObjectId(session['user_id'])})
    except Exception:
        user = None

    if not user:
        flash('User not found')
        return redirect(url_for('login'))

    new_balance = user.get('balance', 0.0) + amount
    users_collection.update_one({'_id': ObjectId(session['user_id'])}, {'$set': {'balance': new_balance}})

    if transactions_collection is not None:
        transactions_collection.insert_one({
            'user_id': session['user_id'],
            'type': 'deposit',
            'amount_usd': amount,
            'timestamp': datetime.now()
        })

    flash(f'Successfully deposited ${amount:.2f}')
    return redirect(url_for('dashboard'))

@app.route('/api/current-price')
def api_current_price():
    current_price = predictor.get_current_price()
    return jsonify({'price': current_price, 'timestamp': datetime.now().isoformat()})

@app.route('/api/portfolio-data')
def api_portfolio_data():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    if users_collection is None:
        return jsonify({'error': 'Database not available'}), 503
        
    user = users_collection.find_one({'_id': ObjectId(session['user_id'])})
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


def send_email_alert(to_email: str, subject: str, body: str, html_body: Optional[str] = None) -> bool:
    """Send an email alert if SMTP settings are configured. Returns True on success.

    Accepts optional `html_body` for richer multipart HTML emails. If `html_body`
    is provided the message will be sent as multipart/alternative (plain text + HTML).
    """
    smtp_server = os.getenv('SMTP_SERVER')
    if not smtp_server:
        logger.info('SMTP not configured; skipping email send')
        # record diagnostic state without using `global` to avoid declaration ordering issues
        globals()['last_email_send_result'] = False
        return False

    try:
        msg = EmailMessage()
        msg['Subject'] = subject
        # Prefer explicit FROM, fall back to SMTP_USER
        msg['From'] = os.getenv('SMTP_FROM') or os.getenv('SMTP_USER') or smtp_server
        msg['To'] = to_email
        # Attach plain-text body first
        msg.set_content(body)
        # Optionally attach HTML alternative
        if html_body:
            # EmailMessage.add_alternative will handle Content-Type correctly
            msg.add_alternative(html_body, subtype='html')

        smtp_port = int(os.getenv('SMTP_PORT', 25))
        server = smtplib.SMTP(smtp_server, smtp_port, timeout=10)
        server.ehlo()
        if os.getenv('SMTP_STARTTLS', 'false').lower() in ('1', 'true', 'yes'):
            server.starttls()
            server.ehlo()
        smtp_user = os.getenv('SMTP_USER')
        smtp_pass = os.getenv('SMTP_PASS')
        if smtp_user and smtp_pass:
            server.login(smtp_user, smtp_pass)
        server.send_message(msg)
        server.quit()
        logger.info('Email sent to %s (subject=%s)', to_email, subject)
        # record diagnostic state without using `global` to avoid declaration ordering issues
        globals()['last_email_send_result'] = True
        return True
    except Exception as e:
        logger.exception('Failed to send email alert: %s', e)
        # record diagnostic state
        try:
            globals()['last_email_send_result'] = False
        except Exception:
            pass
        return False


@app.route('/diag/smtp')
def diag_smtp():
    """Diagnostic endpoint that returns masked SMTP env values and last send status.

    This is safe to expose locally for debugging but should not be left open on
    a public-facing server.
    """
    masked = {
        'SMTP_SERVER': _mask(os.getenv('SMTP_SERVER')),
        'SMTP_PORT': _mask(os.getenv('SMTP_PORT')),
        'SMTP_STARTTLS': _mask(os.getenv('SMTP_STARTTLS')),
        'SMTP_USER': _mask(os.getenv('SMTP_USER')),
        'SMTP_FROM': _mask(os.getenv('SMTP_FROM')),
        'last_email_send_result': last_email_send_result
    }
    return jsonify(masked)


@app.route('/alerts', methods=['GET', 'POST'])
def alerts():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if users_collection is None or alerts_collection is None:
        flash('Database not available')
        return redirect(url_for('dashboard'))

    user = users_collection.find_one({'_id': ObjectId(session['user_id'])})
    if user is None:
        flash('User not found')
        return redirect(url_for('login'))

    if request.method == 'POST':
        target_price_str = (request.form.get('target_price') or '').strip()
        direction = request.form.get('direction', 'above')
        try:
            target_price = float(target_price_str)
        except (ValueError, TypeError):
            flash('Please enter a valid target price')
            return redirect(url_for('alerts'))

        alert_doc = {
            'user_id': ObjectId(session['user_id']),
            'target_price': target_price,
            'direction': direction,
            'created_at': datetime.now(),
            'triggered': False,
            'acknowledged': False
        }
        alerts_collection.insert_one(alert_doc)
        flash('Price alert created')
        return redirect(url_for('alerts'))

    user_alerts = list(alerts_collection.find({'user_id': ObjectId(session['user_id'])}))
    return render_template('alerts.html', alerts=user_alerts)


@app.route('/alerts/ack/<alert_id>', methods=['POST'])
def acknowledge_alert(alert_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if alerts_collection is None:
        return redirect(url_for('dashboard'))

    try:
        alerts_collection.update_one({'_id': ObjectId(alert_id), 'user_id': ObjectId(session['user_id'])}, {'$set': {'acknowledged': True}})
    except Exception:
        pass
    return redirect(url_for('alerts'))


def check_price_alerts():
    """Background task: check for alerts and mark them triggered when conditions meet."""
    while True:
        try:
            if alerts_collection is None:
                time.sleep(30)
                continue

            current_price = predictor.get_current_price()
            pending = list(alerts_collection.find({'triggered': False}))
            for a in pending:
                try:
                    target = float(a.get('target_price', 0))
                    direction = a.get('direction', 'above')
                    triggered = False
                    if direction == 'above' and current_price >= target:
                        triggered = True
                    if direction == 'below' and current_price <= target:
                        triggered = True

                    if triggered:
                        alerts_collection.update_one({'_id': a['_id']}, {'$set': {'triggered': True, 'triggered_at': datetime.now()}})
                        # notify via console and email (if configured)
                        try:
                            # a['user_id'] may already be an ObjectId or a string; normalize
                            uid = a.get('user_id')
                            try:
                                uid = ObjectId(uid) if isinstance(uid, str) else uid
                            except Exception:
                                # fallback: leave uid as-is
                                pass
                            user_doc = users_collection.find_one({'_id': uid}) if users_collection is not None else None
                            username = user_doc.get('username') if user_doc else a['user_id']
                            msg = f"Price alert for {username}: {direction} {target} triggered (current {current_price})"
                            print(msg)
                            if user_doc and user_doc.get('email'):
                                send_email_alert(user_doc.get('email'), 'Bitcoin price alert', msg)
                        except Exception as e:
                            print('Error notifying user for alert', e)
                except Exception:
                    continue

            time.sleep(30)
        except Exception as e:
            print('Alert checker error:', e)
            time.sleep(60)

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
    # Start background alert checker
    alert_thread = threading.Thread(target=check_price_alerts, daemon=True)
    alert_thread.start()
    
    socketio.run(app, debug=True, host='0.0.0.0', port=5000, allow_unsafe_werkzeug=True)