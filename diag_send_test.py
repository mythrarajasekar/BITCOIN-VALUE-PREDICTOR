import app
from datetime import datetime, timedelta
import json

def run():
    print('predictor.is_trained =', getattr(app.predictor, 'is_trained', False))
    target = (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d')
    print('target_date =', target)
    pred = app.predictor.predict_price(target)
    print('prediction =', json.dumps(pred) if isinstance(pred, dict) else str(pred))

    u = None
    if getattr(app, 'users_collection', None) is not None:
        u = app.users_collection.find_one({'email': 'mythra.rajasekar@gmail.com'}) or app.users_collection.find_one({})
    print('found_user =', bool(u))
    if u:
        email = u.get('email')
        usd_balance = u.get('balance', 0.0)
        btc_holdings = u.get('bitcoin_balance', 0.0)
        predicted_price = pred.get('predicted_price') if isinstance(pred, dict) else None
        btc_with_balance = None
        try:
            btc_with_balance = float(usd_balance) / float(predicted_price) if predicted_price else None
        except Exception as e:
            btc_with_balance = None
        print('usd_balance =', usd_balance, 'btc_holdings =', btc_holdings, 'predicted_price =', predicted_price, 'btc_with_balance =', btc_with_balance)
        if predicted_price:
            subj = f"Prediction for {target}: ${predicted_price:.2f}"
            body = (
                f"Hello {u.get('username','')},\n\n"
                "Here is the prediction you requested:\n"
                f"Target date: {target}\n"
                f"Predicted BTC price: ${predicted_price:.2f}\n"
                f"Current BTC price: ${pred.get('current_price',0):.2f}\n\n"
                "Your account:\n"
                f"USD balance: ${usd_balance:.2f}\n"
                f"Current BTC holdings: {btc_holdings:.6f} BTC\n"
                f"BTC you could buy with your USD balance at predicted price: {btc_with_balance:.6f} BTC\n"
            )
            print('attempting email send to', email)
            # Render HTML version using the app templates when available
            try:
                # Generate inline chart image from the prediction data if available
                chart_img = None
                try:
                    chart_img = app.chart_data_uri_from_prediction(pred)
                except Exception:
                    chart_img = None

                current_price = pred.get('current_price', 0) if isinstance(pred, dict) else 0
                html = app.render_template('email/prediction_email.html',
                                           username=u.get('username',''),
                                           target_date=target,
                                           predicted_price=predicted_price,
                                           current_price=current_price,
                                           usd_balance=usd_balance,
                                           user_btc=btc_holdings,
                                           btc_with_balance=btc_with_balance,
                                           chart_img=chart_img,
                                           url_root='http://127.0.0.1:5000/')
            except Exception:
                html = None
            res = app.send_email_alert(email, subj, body, html_body=html)
            print('email_send_result =', res)
        else:
            print('no predicted_price available; skipping email send')

if __name__ == '__main__':
    run()
