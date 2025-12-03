from datetime import datetime
import bcrypt

class DatabaseHelper:
    def __init__(self, users_collection=None, transactions_collection=None):
        self.users_collection = users_collection
        self.transactions_collection = transactions_collection
        self.users_db = {}
        self.transactions_db = []
        self.use_mongodb = users_collection is not None
    
    def find_user_by_email(self, email):
        if self.use_mongodb:
            return self.users_collection.find_one({'email': email})
        else:
            return self.users_db.get(email)
    
    def find_user_by_id(self, user_id):
        if self.use_mongodb:
            from bson import ObjectId
            return self.users_collection.find_one({'_id': ObjectId(user_id)})
        else:
            return self.users_db.get(user_id)
    
    def create_user(self, username, email, password):
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        
        user_data = {
            'username': username,
            'email': email,
            'password': hashed_password,
            'balance': 1000.0,  # Demo balance
            'bitcoin_balance': 0.0,
            'created_at': datetime.now()
        }
        
        if self.use_mongodb:
            result = self.users_collection.insert_one(user_data)
            return str(result.inserted_id)
        else:
            user_data['id'] = email
            self.users_db[email] = user_data
            return email
    
    def update_user_balance(self, user_id, balance, bitcoin_balance):
        if self.use_mongodb:
            from bson import ObjectId
            self.users_collection.update_one(
                {'_id': ObjectId(user_id)},
                {'$set': {'balance': balance, 'bitcoin_balance': bitcoin_balance}}
            )
        else:
            user = self.users_db.get(user_id)
            if user:
                user['balance'] = balance
                user['bitcoin_balance'] = bitcoin_balance
    
    def add_transaction(self, user_id, transaction_type, amount_usd, bitcoin_amount, price_per_bitcoin):
        transaction = {
            'user_id': user_id,
            'type': transaction_type,
            'amount_usd': amount_usd,
            'bitcoin_amount': bitcoin_amount,
            'price_per_bitcoin': price_per_bitcoin,
            'timestamp': datetime.now()
        }
        
        if self.use_mongodb:
            self.transactions_collection.insert_one(transaction)
        else:
            self.transactions_db.append(transaction)
    
    def get_user_transactions(self, user_id):
        if self.use_mongodb:
            return list(self.transactions_collection.find({'user_id': user_id}).sort('timestamp', -1))
        else:
            return [t for t in self.transactions_db if t['user_id'] == user_id][::-1]