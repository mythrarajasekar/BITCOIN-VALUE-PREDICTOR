import yfinance as yf
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from datetime import datetime, timedelta
import plotly.graph_objs as go
import plotly.utils
import json
import requests
import logging

logger = logging.getLogger(__name__)

class BitcoinPredictor:
    def __init__(self):
        self.model = RandomForestRegressor(n_estimators=100, random_state=42)
        self.scaler = StandardScaler()
        self.is_trained = False
        self.train_model()
    
    def get_bitcoin_data(self, period="2y"):
        """Fetch Bitcoin historical data"""
        btc = yf.Ticker("BTC-USD")
        data = btc.history(period=period)
        # If yfinance returns empty (sometimes ticker delisted or no data), return empty DataFrame
        if data is None or data.empty:
            logger.warning("yfinance returned no historical data for BTC-USD (period=%s)", period)
            return pd.DataFrame()
        return data
    
    def create_features(self, data):
        """Create features for machine learning model"""
        df = data.copy()
        
        # Technical indicators
        df['MA_7'] = df['Close'].rolling(window=7).mean()
        df['MA_30'] = df['Close'].rolling(window=30).mean()
        df['RSI'] = self.calculate_rsi(df['Close'])
        df['Volatility'] = df['Close'].rolling(window=10).std()
        
        # Price changes
        df['Price_Change'] = df['Close'].pct_change()
        df['Volume_Change'] = df['Volume'].pct_change()
        
        # Lag features
        for i in range(1, 8):
            df[f'Close_lag_{i}'] = df['Close'].shift(i)
        
        return df.dropna()
    
    def calculate_rsi(self, prices, window=14):
        """Calculate Relative Strength Index"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))
    
    def train_model(self):
        """Train the prediction model"""
        try:
            # Try multiple periods if data is missing
            data = self.get_bitcoin_data(period="2y")
            if data.empty:
                data = self.get_bitcoin_data(period="1y")
            if data.empty:
                data = self.get_bitcoin_data(period="6mo")

            if data is None or data.empty:
                raise ValueError("No historical price data available to train model")

            df = self.create_features(data)
            if df is None or df.empty:
                raise ValueError("Not enough data after feature engineering to train model")
            
            # Prepare features and target
            feature_columns = ['MA_7', 'MA_30', 'RSI', 'Volatility', 'Price_Change', 'Volume_Change'] + \
                            [f'Close_lag_{i}' for i in range(1, 8)]
            
            X = df[feature_columns].values
            y = df['Close'].values
            
            # Scale features
            X_scaled = self.scaler.fit_transform(X)
            
            # Train model
            self.model.fit(X_scaled, y)
            self.is_trained = True
            
        except Exception as e:
            logger.exception("Error training model: %s", e)
            self.is_trained = False
    
    def get_current_price(self):
        """Get current Bitcoin price"""
        try:
            btc = yf.Ticker("BTC-USD")
            data = btc.history(period="1d")
            if data is None or data.empty:
                # fallback to CoinGecko simple price API
                try:
                    r = requests.get('https://api.coingecko.com/api/v3/simple/price', params={'ids': 'bitcoin', 'vs_currencies': 'usd'}, timeout=5)
                    r.raise_for_status()
                    price = r.json().get('bitcoin', {}).get('usd')
                    return round(float(price), 2) if price is not None else 0.0
                except Exception:
                    return 0.0
            return round(data['Close'].iloc[-1], 2)
        except Exception as e:
            logger.exception("Error getting current price: %s", e)
            # final fallback: try CoinGecko
            try:
                r = requests.get('https://api.coingecko.com/api/v3/simple/price', params={'ids': 'bitcoin', 'vs_currencies': 'usd'}, timeout=5)
                r.raise_for_status()
                price = r.json().get('bitcoin', {}).get('usd')
                return round(float(price), 2) if price is not None else 0.0
            except Exception:
                return 0.0
    
    def predict_price(self, target_date):
        """Predict Bitcoin price for a given date"""
        if not self.is_trained:
            return {
                'error': 'Model not trained',
                'predicted_price': 0,
                'confidence': 0,
                'suggestion': 'Unable to make prediction'
            }
        
        try:
            # Get recent data
            data = self.get_bitcoin_data(period="3mo")
            df = self.create_features(data)
            
            # Calculate days until target
            target_dt = datetime.strptime(target_date, '%Y-%m-%d')
            days_ahead = (target_dt - datetime.now()).days
            
            if days_ahead < 0:
                return {
                    'error': 'Cannot predict past dates',
                    'predicted_price': 0,
                    'confidence': 0,
                    'suggestion': 'Please select a future date'
                }
            
            # Use latest data for prediction
            latest_data = df.iloc[-1]
            feature_columns = ['MA_7', 'MA_30', 'RSI', 'Volatility', 'Price_Change', 'Volume_Change'] + \
                            [f'Close_lag_{i}' for i in range(1, 8)]
            
            X_pred = latest_data[feature_columns].values.reshape(1, -1)
            X_pred_scaled = self.scaler.transform(X_pred)
            
            # Make prediction
            predicted_price = self.model.predict(X_pred_scaled)[0]
            
            # Adjust prediction based on days ahead (simple trend adjustment)
            current_price = self.get_current_price()
            trend_factor = 1 + (days_ahead * 0.001)  # Small daily trend
            adjusted_price = predicted_price * trend_factor
            
            # Calculate confidence (inverse of days ahead)
            confidence = max(0.3, 1 - (days_ahead * 0.02))
            
            # Generate suggestion
            price_change = ((adjusted_price - current_price) / current_price) * 100
            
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
            
            # Create price chart
            chart_data = self.create_price_chart(data, adjusted_price, target_date)
            
            return {
                'predicted_price': round(adjusted_price, 2),
                'current_price': current_price,
                'price_change': round(price_change, 2),
                'confidence': round(confidence * 100, 1),
                'suggestion': suggestion,
                'target_date': target_date,
                'chart_data': chart_data
            }
            
        except Exception as e:
            return {
                'error': f'Prediction error: {str(e)}',
                'predicted_price': 0,
                'confidence': 0,
                'suggestion': 'Unable to make prediction'
            }
    
    def create_price_chart(self, historical_data, predicted_price, target_date):
        """Create price chart with prediction"""
        try:
            # Prepare historical data
            dates = historical_data.index.tolist()
            prices = historical_data['Close'].tolist()
            
            # Add prediction point
            pred_date = datetime.strptime(target_date, '%Y-%m-%d')
            dates.append(pred_date)
            prices.append(predicted_price)
            
            # Create plotly chart
            fig = go.Figure()
            
            # Historical prices
            fig.add_trace(go.Scatter(
                x=dates[:-1],
                y=prices[:-1],
                mode='lines',
                name='Historical Price',
                line=dict(color='blue')
            ))
            
            # Predicted price
            fig.add_trace(go.Scatter(
                x=[dates[-2], dates[-1]],
                y=[prices[-2], prices[-1]],
                mode='lines+markers',
                name='Predicted Price',
                line=dict(color='red', dash='dash'),
                marker=dict(size=8, color='red')
            ))
            
            fig.update_layout(
                title='Bitcoin Price Prediction',
                xaxis_title='Date',
                yaxis_title='Price (USD)',
                hovermode='x unified'
            )
            
            return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
            
        except Exception as e:
            print(f"Chart creation error: {e}")
            return None