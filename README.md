# Bitcoin Value Predictor

A comprehensive web application that uses AI and machine learning to predict Bitcoin prices with user authentication, portfolio management, and interactive visualizations.

## Features

- **User Authentication**: Secure login/register system with password hashing
- **Dashboard**: Real-time Bitcoin price display and account overview
- **Profile Management**: User information and deposit functionality
- **AI Price Prediction**: Machine learning model for Bitcoin price forecasting
- **Interactive Charts**: Plotly-powered visualizations with prediction graphs
- **MongoDB Integration**: Secure data storage for user accounts and transactions


## Technology Stack

- **Backend**: Flask (Python web framework)
- **Database**: MongoDB with PyMongo
- **AI/ML**: Scikit-learn, Pandas, NumPy
- **Data Source**: Yahoo Finance API (yfinance)
- **Frontend**: Bootstrap 5, HTML5, JavaScript
- **Charts**: Plotly.js for interactive visualizations
- **Security**: bcrypt for password hashing

## Installation

## Installation

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env file with your settings
   ```

## Usage

### Getting Started
1. **Register**: Create a new account on the registration page
2. **Login**: Access your account with email and password
3. **Dashboard**: View current Bitcoin price and account overview
4. **Profile**: Manage account information and deposit funds
5. **Predict**: Use AI to predict Bitcoin prices for future dates

### Making Predictions
1. Navigate to the "Predict" page
2. Select a target date (up to 30 days in the future)
3. Click "Generate Prediction"
4. View the predicted price, confidence score, and AI recommendation
5. Analyze the interactive chart showing historical and predicted prices

## AI Prediction Model

The application uses a Random Forest Regressor with the following features:
- **Technical Indicators**: Moving averages (7-day, 30-day), RSI, volatility
- **Price Features**: Price changes, volume changes, lag features
- **Data Source**: 2 years of historical Bitcoin data from Yahoo Finance
- **Confidence Scoring**: Based on prediction timeframe and model certainty

## API Endpoints

- `GET /` - Home page
- `GET/POST /login` - User authentication
- `GET/POST /register` - User registration
- `GET /dashboard` - User dashboard (requires auth)
- `GET/POST /profile` - Profile management (requires auth)
- `GET/POST /predict` - Price prediction (requires auth)
- `GET /api/prediction/<date>` - API endpoint for predictions
- `GET /logout` - User logout

## Database Schema

### Users Collection
```javascript
{
  "_id": ObjectId,
  "username": String,
  "email": String,
  "password": String (hashed),
  "balance": Number,
  "created_at": Date
}
```

## Security Features

- Password hashing with bcrypt
- Session-based authentication
- Input validation and sanitization
- Environment variable configuration
- CSRF protection through Flask sessions

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## Disclaimer

This application is for educational and demonstration purposes only. The AI predictions should not be considered as financial advice. Cryptocurrency investments are highly volatile and risky. Always do your own research and consult with financial advisors before making investment decisions.

## License

This project is licensed under the MIT License - see the LICENSE file for details.