from flask import Flask
from flask_cors import CORS
from .extensions import db     
from .routes import app_routes 

app = Flask(__name__)  # <-- 'app' é definido AQUI
CORS(app)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///junior_games.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = "uma_chave_secreta_long_e_segura"


db.init_app(app)

app.register_blueprint(app_routes)