from flask import Flask, render_template, url_for, flash, redirect, request, jsonify, Blueprint, session
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, UserMixin, login_user, current_user, logout_user, login_required
from flask_wtf import FlaskForm
from flask_restful import Api, Resource
from flask_simple_captcha import CAPTCHA
from flask_admin import Admin, AdminIndexView, expose, BaseView, helpers
from flask_admin.actions import action
from flask_admin.contrib.sqla import ModelView
from wtforms import StringField, PasswordField, SubmitField, BooleanField, SelectField
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError
import sys
import os
import pandas as pd
import numpy as np
from dop_puck import set_blockchain
from dop_puck import data_encoder
from dop_puck import make_logger
import logging
import ccxt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text
import hashlib
import gc
import re
from functools import wraps
from waitress import serve
from pathlib import Path

make_logger.make()
logger = logging.getLogger('UMS:main_start')

engine_ums = create_engine(os.environ['WAY_TO_DB_UMS'])
engine_paym = create_engine(os.environ['WAY_TO_DB_PAYM'])
engine_robot = create_engine(os.environ['WAY_TO_DB_ROBOT'])

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ['WAY_TO_DB_UMS']
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'you-will-never-guess'

api = Api(app)

data_base = SQLAlchemy(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

Session_sqlalchemy = sessionmaker(bind=engine_ums)
session_sqla = Session_sqlalchemy()

#_____SAPPORT_DEF______

def hash_data(data):
	sha256_hash = hashlib.sha256()
	sha256_hash.update(data.encode('utf-8'))
	hash_value = sha256_hash.hexdigest()

	return hash_value

#____CAPTCHA____

YOUR_CONFIG = {
	'SECRET_CAPTCHA_KEY': 'LONG_KEY',
	'CAPTCHA_LENGTH': 6,
	'CAPTCHA_DIGITS': False,
	'EXPIRE_SECONDS': 600,
}
SIMPLE_CAPTCHA = CAPTCHA(config=YOUR_CONFIG)
app = SIMPLE_CAPTCHA.init_app(app)

def require_captcha(f):
	@wraps(f)
	def decorated_function(*args, **kwargs):
		if not session.get('captcha_passed'):
			return redirect(url_for('welcom_captcha'))
		return f(*args, **kwargs)
	return decorated_function

#_______API_CLASSES__________

class AllUserAPIKeysResource(Resource):
	def get(self):

		auth_header = request.headers.get('Authorization')
		if auth_header and auth_header.startswith('Bearer '):
			token = auth_header.split(' ')[1]
		else:
			return jsonify({'message': 'Missing or invalid token'})

		token_hash = hash_data(token)

		if (token_hash == os.environ["API_KEY_HASH"]):

			entries = data_base.session.query(UserAPIKeys).all()
			result = []
			for entry in entries:

				entry_user_data = User.query.filter_by(username=entry.username).first()
				if entry_user_data:
					status_blocked = entry_user_data.is_blocked

				else:
					status_blocked = True

				if status_blocked == False:
					result.append({
						'id': entry.id,
						'username': entry.username,
						'exchange': entry.exchange,
						'api_key_1': data_encoder.decrypt_data(entry.api_key_1, os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"]),
						'api_key_2': data_encoder.decrypt_data(entry.api_key_2, os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"]),
						'api_key_3': data_encoder.decrypt_data(entry.api_key_3, os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"]),
					})

			return jsonify(result)

		else:
			return jsonify({'message': 'Invalid key!'})

	def post(self):

		auth_header = request.headers.get('Authorization')
		if auth_header and auth_header.startswith('Bearer '):
			token = auth_header.split(' ')[1]
		else:
			return jsonify({'message': 'Missing or invalid token'})

		token_hash = hash_data(token)

		if (token_hash == os.environ["API_KEY_HASH"]):

			data = request.get_json()

			username = data['username']
			user_debt = data['user_debt']
			balance_datetimes = data['balance_datetimes']
			balance_changes = data['balance_changes']
			price_change_1d = data['price_change_1d']
			price_change_7d = data['price_change_7d']
			price_change_30d = data['price_change_30d']
			annual_yield = data['annual_yield']

			existing_entry = UserDebtInfo.query.filter_by(username=username).first()

			if existing_entry:
				existing_entry.username = username
				existing_entry.user_debt = user_debt
				existing_entry.balance_datetimes = balance_datetimes
				existing_entry.balance_changes = balance_changes
				existing_entry.price_change_1d = price_change_1d
				existing_entry.price_change_7d = price_change_7d
				existing_entry.price_change_30d = price_change_30d
				existing_entry.annual_yield = annual_yield
				data_base.session.commit()

			else:
				new_entry = UserDebtInfo(
					username=username,
					user_debt=user_debt,
					balance_datetimes=balance_datetimes,
					balance_changes=balance_changes,
					price_change_1d=price_change_1d,
					price_change_7d=price_change_7d,
					price_change_30d=price_change_30d,
					annual_yield=annual_yield,
				)
				data_base.session.add(new_entry)
				data_base.session.commit()

			return jsonify({'message': 'New entry added successfully!'})

		else:
			return jsonify({'message': 'Invalid key!'})

class ApiGetDataAccumulated(Resource):
	def post(self):

		auth_header = request.headers.get('Authorization')
		if auth_header and auth_header.startswith('Bearer '):
			token = auth_header.split(' ')[1]
		else:
			return jsonify({'message': 'Missing or invalid token'})

		token_hash = hash_data(token)

		if (token_hash == os.environ["API_KEY_HASH"]):

			data = request.get_json()

			algo_name = data['algo_name']
			geom_mean_profit = data['geom_mean_profit']
			max_drawdawn = data['max_drawdawn']
			sharp_classic = data['sharp_classic']
			stable_index = data['stable_index']
			calmar = data['calmar']
			max_time_reborn = data['max_time_reborn']

			existing_entry = StastInfoAccumulated.query.filter_by(algo_name=algo_name).first()

			if existing_entry:
				existing_entry.algo_name = algo_name
				existing_entry.geom_mean_profit = geom_mean_profit
				existing_entry.max_drawdawn = max_drawdawn
				existing_entry.sharp_classic = sharp_classic
				existing_entry.stable_index = stable_index
				existing_entry.calmar = calmar
				existing_entry.max_time_reborn = max_time_reborn
				data_base.session.commit()

			else:
				new_entry = StastInfoAccumulated(
					algo_name=algo_name,
					geom_mean_profit=geom_mean_profit,
					max_drawdawn=max_drawdawn,
					sharp_classic=sharp_classic,
					stable_index=stable_index,
					calmar=calmar,
					max_time_reborn=max_time_reborn,
				)
				data_base.session.add(new_entry)
				data_base.session.commit()

			return jsonify({'message': 'New entry added successfully!'})

		else:
			return jsonify({'message': 'Invalid key!'})

class ApiGetDataReinvested(Resource):
	def post(self):

		auth_header = request.headers.get('Authorization')
		if auth_header and auth_header.startswith('Bearer '):
			token = auth_header.split(' ')[1]
		else:
			return jsonify({'message': 'Missing or invalid token'})

		token_hash = hash_data(token)

		if (token_hash == os.environ["API_KEY_HASH"]):

			data = request.get_json()

			algo_name = data['algo_name']
			geom_mean_profit = data['geom_mean_profit']
			max_drawdawn = data['max_drawdawn']
			sharp_classic = data['sharp_classic']
			stable_index = data['stable_index']
			calmar = data['calmar']
			max_time_reborn = data['max_time_reborn']

			existing_entry = StastInfoReinvested.query.filter_by(algo_name=algo_name).first()

			if existing_entry:
				existing_entry.algo_name = algo_name
				existing_entry.geom_mean_profit = geom_mean_profit
				existing_entry.max_drawdawn = max_drawdawn
				existing_entry.sharp_classic = sharp_classic
				existing_entry.stable_index = stable_index
				existing_entry.calmar = calmar
				existing_entry.max_time_reborn = max_time_reborn
				data_base.session.commit()

			else:
				new_entry = StastInfoReinvested(
					algo_name=algo_name,
					geom_mean_profit=geom_mean_profit,
					max_drawdawn=max_drawdawn,
					sharp_classic=sharp_classic,
					stable_index=stable_index,
					calmar=calmar,
					max_time_reborn=max_time_reborn,
				)
				data_base.session.add(new_entry)
				data_base.session.commit()

			return jsonify({'message': 'New entry added successfully!'})

		else:
			return jsonify({'message': 'Invalid key!'})

class AllUserRelayWalletKeys(Resource):
	def get(self):

		auth_header = request.headers.get('Authorization')
		if auth_header and auth_header.startswith('Bearer '):
			token = auth_header.split(' ')[1]
		else:
			return jsonify({'message': 'Missing or invalid token'})

		token_hash = hash_data(token)

		if (token_hash == os.environ["API_KEY_HASH"]):

			entries = data_base.session.query(UserRelayWalletKeys).all()
			result = []
			for entry in entries:
				result.append({
					'id': entry.id,
					'username': entry.username,
					'chain': entry.chain,
					'public_key': data_encoder.decrypt_data(entry.public_key, os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"]),
					'private_key': data_encoder.decrypt_data(entry.private_key, os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"])
				})
			return jsonify(result)

		else:
			return jsonify({'message': 'Invalid key!'})

#_________TABLES_________

class User(data_base.Model, UserMixin):
	id = data_base.Column(data_base.Integer, primary_key=True)
	username = data_base.Column(data_base.String(20), unique=True, nullable=False)
	email = data_base.Column(data_base.String(120), unique=True, nullable=False)
	password = data_base.Column(data_base.String(60), nullable=False)
	is_admin = data_base.Column(data_base.Boolean, default=False)
	is_blocked = data_base.Column(data_base.Boolean, default=False)

class UserAPIKeys(data_base.Model):
	id = data_base.Column(data_base.Integer, primary_key=True)
	username = data_base.Column(data_base.String(80), unique=True, nullable=False)
	exchange = data_base.Column(data_base.String(80), nullable=False)
	api_key_1 = data_base.Column(data_base.String(80), nullable=False)
	api_key_2 = data_base.Column(data_base.String(80), nullable=False)
	api_key_3 = data_base.Column(data_base.String(80), nullable=False)

class UserRelayWalletKeys(data_base.Model):
	id = data_base.Column(data_base.Integer, primary_key=True)
	username = data_base.Column(data_base.String(80), unique=True, nullable=False)
	chain = data_base.Column(data_base.String(80), nullable=False)
	public_key = data_base.Column(data_base.String(80), nullable=False)
	private_key = data_base.Column(data_base.String(80), nullable=False)

class UserDebtInfo(data_base.Model):
	id = data_base.Column(data_base.Integer, primary_key=True)
	username = data_base.Column(data_base.String(80), unique=True, nullable=False)
	user_debt = data_base.Column(data_base.Float, nullable=False)
	balance_datetimes = data_base.Column(data_base.PickleType, nullable=False)
	balance_changes = data_base.Column(data_base.PickleType, nullable=False)
	price_change_1d = data_base.Column(data_base.Float, nullable=False)
	price_change_7d = data_base.Column(data_base.Float, nullable=False)
	price_change_30d = data_base.Column(data_base.Float, nullable=False)
	annual_yield = data_base.Column(data_base.Float, nullable=False)

class StastInfoAccumulated(data_base.Model):
	id = data_base.Column(data_base.Integer, primary_key=True)
	algo_name = data_base.Column(data_base.String(80), nullable=False)
	geom_mean_profit = data_base.Column(data_base.Float, nullable=False)
	max_drawdawn = data_base.Column(data_base.Float, nullable=False)
	sharp_classic = data_base.Column(data_base.Float, nullable=False)
	stable_index = data_base.Column(data_base.Float, nullable=False)
	calmar = data_base.Column(data_base.Float, nullable=False)
	max_time_reborn = data_base.Column(data_base.Integer, nullable=False)

class StastInfoReinvested(data_base.Model):
	id = data_base.Column(data_base.Integer, primary_key=True)
	algo_name = data_base.Column(data_base.String(80), nullable=False)
	geom_mean_profit = data_base.Column(data_base.Float, nullable=False)
	max_drawdawn = data_base.Column(data_base.Float, nullable=False)
	sharp_classic = data_base.Column(data_base.Float, nullable=False)
	stable_index = data_base.Column(data_base.Float, nullable=False)
	calmar = data_base.Column(data_base.Float, nullable=False)
	max_time_reborn = data_base.Column(data_base.Integer, nullable=False)

#________API_WAYS_____

api.add_resource(AllUserAPIKeysResource, '/alluserapikeys')
api.add_resource(ApiGetDataAccumulated, '/apigetdataaccumulated')
api.add_resource(ApiGetDataReinvested, '/apigetdatareinvested')
api.add_resource(AllUserRelayWalletKeys, '/alluserrelaywalletkeys' )

#_________FORMS_________

class RegistrationForm(FlaskForm):
	username = StringField('Username', validators=[DataRequired(), Length(min=10, max=64)])
	email = StringField('Email', validators=[DataRequired(), Email()])
	password = PasswordField('Password', validators=[DataRequired()])
	confirm_password = PasswordField('Confirm password', validators=[DataRequired(), EqualTo('password')])
	user_agree = BooleanField('I agree with: ', validators=[DataRequired()])
	submit = SubmitField('Confirm')

	def validate_username(self, username):
		user = User.query.filter_by(username=username.data).first()
		if user:
			raise ValidationError('That username is taken. Please choose a different one.')

	def validate_email(self, email):
		user = User.query.filter_by(email=email.data).first()
		if user:
			raise ValidationError('That email is taken. Please choose a different one.')

class LoginForm(FlaskForm):
	email = StringField('Email', validators=[DataRequired(), Email()])
	password = PasswordField('Password', validators=[DataRequired()])
	remember = BooleanField('Remember me')
	submit = SubmitField('Enter')

	def validate_email(self, email):
		user = User.query.filter_by(email=email.data).first()
		if not user:
			raise ValidationError('This email is not registered. Please register.')

	def validate_password(self, password):
		user = User.query.filter_by(email=self.email.data).first()
		if user and not bcrypt.check_password_hash(user.password, password.data):
			raise ValidationError('Incorrect password. Please try again.')

class WelcomCaptcha(FlaskForm):
	submit = SubmitField('Confirm')

#_______ADMIN____________

class MainAdminIndexView(AdminIndexView):
	def is_accessible(self):
		return current_user.is_authenticated and current_user.is_admin

	def inaccessible_callback(self, name, **kwargs):
		return redirect(url_for('login'))

	@expose('/')
	def index(self):
		return self.render('admin/main_admin_index.html')

#_______ADMIN_USER_______
class UserCreateForm(FlaskForm):
	username = StringField('Username', validators=[DataRequired(), Length(min=7, max=64)])
	email = StringField('Email', validators=[DataRequired(), Email()])
	password = PasswordField('Password', validators=[DataRequired()])
	is_admin = BooleanField('is Admin?')
	is_blocked = BooleanField('is Blocked?')

	def validate_username(self, username):
		user = User.query.filter_by(username=username.data).first()
		if user:
			raise ValidationError('That username is taken. Please choose a different one.')

	def validate_email(self, email):
		user = User.query.filter_by(email=email.data).first()
		if user:
			raise ValidationError('That email is taken. Please choose a different one.')

class UserEditForm(FlaskForm):
	username = StringField('Username')
	email = StringField('Email')
	password = PasswordField('Password')
	is_admin = BooleanField('is Admin?')
	is_blocked = BooleanField('is Blocked?')

class UserAdminBaseView(BaseView):
	def is_accessible(self):
		return current_user.is_authenticated and current_user.is_admin

	def inaccessible_callback(self, name, **kwargs):
		return redirect(url_for('login'))

	@expose('/')
	def index(self):
		users = User.query.all()
		return self.render('admin/user/index.html', users=users)

	@expose('/new/', methods=('GET', 'POST'))
	def create_view(self):
		form = UserCreateForm(obj=None)
		if form.validate_on_submit():
			user = User(
				username=form.username.data,
				email=form.email.data,
				password=bcrypt.generate_password_hash(form.password.data).decode('utf-8'),
				is_admin=form.is_admin.data,
				is_blocked=form.is_blocked.data,
			)
			data_base.session.add(user)
			data_base.session.commit()
			return redirect(url_for('.index'))
		return self.render('admin/user/create_user.html', form=UserCreateForm())

	@expose('/edit/<int:id>/', methods=('GET', 'POST'))
	def edit_view(self, id):
		user = User.query.get_or_404(id)
		form = UserEditForm(obj=user)
		if form.validate_on_submit():
			if form.username.data:
				user.username = form.username.data
			if form.email.data:
				user.email = form.email.data
			if form.password.data:
				user.password = bcrypt.generate_password_hash(form.password.data).decode('utf-8')
			user.is_admin = form.is_admin.data
			user.is_blocked = form.is_blocked.data
			data_base.session.commit()
			return redirect(url_for('.index'))
		return self.render('admin/user/edit_user.html', form=form, user=user)

#_______ADMIN_UserAPIKeys_______

class UserAPIKeysCreateForm(FlaskForm):
	username = StringField('Username', validators=[DataRequired()])
	exchange = StringField('Exchange', validators=[DataRequired()])
	api_key_1 = StringField('First key', validators=[DataRequired()])
	api_key_2 = StringField('Second key', validators=[DataRequired()])
	api_key_3 = StringField('Third key', validators=[DataRequired()])

	def validate_username(self, username):
		user = User.query.filter_by(username=username.data).first()
		if not(user):
			raise ValidationError('There is no such user! Please select an existing one!')

class UserAPIKeysEditForm(FlaskForm):
	username = StringField('Username')
	exchange = StringField('Exchange')
	api_key_1 = StringField('First key')
	api_key_2 = StringField('Second key')
	api_key_3 = StringField('Third key')

class UserAPIKeysAdminBaseView(BaseView):
	def is_accessible(self):
		return current_user.is_authenticated and current_user.is_admin

	def inaccessible_callback(self, name, **kwargs):
		return redirect(url_for('login'))

	@expose('/')
	def index(self):
		users = UserAPIKeys.query.all()
		return self.render('admin/user_api_keys/index.html', users=users)

	@expose('/new/', methods=('GET', 'POST'))
	def create_view(self):
		form = UserAPIKeysCreateForm(obj=None)
		if form.validate_on_submit():
			user = UserAPIKeys(
				username=form.username.data,
				exchange=form.exchange.data,
				api_key_1=data_encoder.encrypt_data(form.api_key_1.data, os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"]),
				api_key_2=data_encoder.encrypt_data(form.api_key_2.data, os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"]),
				api_key_3=data_encoder.encrypt_data(form.api_key_3.data, os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"]),
			)
			data_base.session.add(user)
			data_base.session.commit()
			return redirect(url_for('.index'))
		return self.render('admin/user_api_keys/create_user.html', form=UserAPIKeysCreateForm())

	@expose('/edit/<int:id>/', methods=('GET', 'POST'))
	def edit_view(self, id):
		user = UserAPIKeys.query.get_or_404(id)
		form = UserAPIKeysEditForm(obj=user)
		if form.validate_on_submit():
			if form.username.data:
				user.username = form.username.data
			if form.exchange.data:
				user.exchange = form.exchange.data
			if form.api_key_1.data:
				user.api_key_1 = data_encoder.encrypt_data(form.api_key_1.data, os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"])
			if form.api_key_2.data:
				user.api_key_2 = data_encoder.encrypt_data(form.api_key_2.data, os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"])
			if form.api_key_3.data:
				user.api_key_3 = data_encoder.encrypt_data(form.api_key_3.data, os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"])
			data_base.session.commit()
			return redirect(url_for('.index'))
		return self.render('admin/user_api_keys/edit_user.html', form=form, user=user)

#_______ADMIN_UserRelayWalletKeys_______

class UserRelayWalletKeysCreateForm(FlaskForm):
	username = StringField('Username', validators=[DataRequired()])
	chain = StringField('Exchange', validators=[DataRequired()])
	public_key = StringField('Public key', validators=[DataRequired()])
	private_key = StringField('Private key', validators=[DataRequired()])

	def validate_username(self, username):
		user = User.query.filter_by(username=username.data).first()
		if not(user):
			raise ValidationError('There is no such user! Please select an existing one!')

class UserRelayWalletKeysEditForm(FlaskForm):
	username = StringField('Username')
	chain = StringField('Exchange')
	public_key = StringField('Public key')
	private_key = StringField('Private key')

class UserRelayWalletKeysAdminBaseView(BaseView):
	def is_accessible(self):
		return current_user.is_authenticated and current_user.is_admin

	def inaccessible_callback(self, name, **kwargs):
		return redirect(url_for('login'))

	@expose('/')
	def index(self):
		users = UserRelayWalletKeys.query.all()
		return self.render('admin/user_relay_wallet_keys/index.html', users=users)

	@expose('/new/', methods=('GET', 'POST'))
	def create_view(self):
		form = UserRelayWalletKeysCreateForm(obj=None)
		if form.validate_on_submit():
			user = UserRelayWalletKeys(
				username=form.username.data,
				chain=form.chain.data,
				public_key=data_encoder.encrypt_data(form.public_key.data, os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"]),
				private_key=data_encoder.encrypt_data(form.private_key.data, os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"]),
			)
			data_base.session.add(user)
			data_base.session.commit()
			return redirect(url_for('.index'))
		return self.render('admin/user_relay_wallet_keys/create_user.html', form=UserRelayWalletKeysCreateForm())

	@expose('/edit/<int:id>/', methods=('GET', 'POST'))
	def edit_view(self, id):
		user = UserRelayWalletKeys.query.get_or_404(id)
		form = UserRelayWalletKeysEditForm(obj=user)
		if form.validate_on_submit():
			if form.username.data:
				user.username = form.username.data
			if form.chain.data:
				user.chain = form.chain.data
			if form.public_key.data:
				user.public_key = data_encoder.encrypt_data(form.public_key.data, os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"])
			if form.private_key.data:
				user.private_key = data_encoder.encrypt_data(form.private_key.data, os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"])
			data_base.session.commit()
			return redirect(url_for('.index'))
		return self.render('admin/user_relay_wallet_keys/edit_user.html', form=form, user=user)

#_______ADMIN_ChangeEnvVar_______

class ProjectEnvVarEditForm(FlaskForm):
	name_env = StringField('Variable name')
	value_env = StringField('Variable value')

class ProjectEnvVarAdminBaseView(BaseView):
	def is_accessible(self):
		return current_user.is_authenticated and current_user.is_admin

	def inaccessible_callback(self, name, **kwargs):
		return redirect(url_for('login'))

	@expose('/')
	def index(self):
		data_frame_env_var = pd.read_sql('df_env_var', engine_robot)
		order_to_reoptimization = str(data_frame_env_var.loc[data_frame_env_var['env_var_name'] == 'order_to_reoptimization', 'var_value'].values[0])

		return self.render(
			'admin/project_env_var/index.html',
			registration_mode=os.environ["REGISTRATION_MODE"],
			order_to_reoptimization=order_to_reoptimization,
		)

	@expose('/update', methods=('GET', 'POST'))
	def update(self):
		form = ProjectEnvVarEditForm(obj=None)

		if (str(form.name_env.data) in ['REGISTRATION_MODE']):
			if form.validate_on_submit():
				if form.name_env.data and form.value_env.data:
					os.environ[str(form.name_env.data)] = str(form.value_env.data)
				return redirect(url_for('.index'))

		if (str(form.name_env.data) in ['order_to_reoptimization']):
			if form.validate_on_submit():
				if form.name_env.data and form.value_env.data:
					data_frame_env_var = pd.read_sql('df_env_var', engine_robot)
					data_frame_env_var.loc[data_frame_env_var['env_var_name'] == str(form.name_env.data), 'var_value'] = str(form.value_env.data)
					data_frame_env_var.to_sql('df_env_var', engine_robot, if_exists='replace', index=False)
				return redirect(url_for('.index'))
		return self.render('admin/project_env_var/edit_user.html', form=form)

admin = Admin(app, name='Admin Panel', template_mode='bootstrap3', index_view=MainAdminIndexView())
admin.add_view(UserAdminBaseView(name='UserAdminBaseView', endpoint='useradminbaseview'))
admin.add_view(UserAPIKeysAdminBaseView(name='UserAPIKeysAdminBaseView', endpoint='userapikeysadminbaseview'))
admin.add_view(UserRelayWalletKeysAdminBaseView(name='UserRelayWalletKeysAdminBaseView', endpoint='userrelaywalletkeysadminbaseview'))
admin.add_view(ProjectEnvVarAdminBaseView(name='ProjectEnvVarAdminBaseView', endpoint='projectenvvaradminbaseview'))

#_______INFINITY_FUNCTIONS___________

@login_manager.user_loader
def load_user(user_id):
	username = session_sqla.get(User, int(user_id))
	session_sqla.close()
	return username

#___________START________________

@app.route('/')
@app.route('/home')
@require_captcha
def home():
	if current_user.is_authenticated:
		logged_in = True
		username = str(current_user.username)
		user_is_admin = current_user.is_admin
		user_is_blocked = current_user.is_blocked
	else:
		logged_in = False
		username = 'Guest'
		user_is_admin = False
		user_is_blocked = False

	return render_template(
		'start/index.html',
		logged_in=logged_in,
		user_is_admin=user_is_admin,
		user_is_blocked=user_is_blocked,
		username=username
	)

@app.route('/robots_accumulated')
@require_captcha
def robots_accumulated():
	if current_user.is_authenticated:
		logged_in = True
		username = str(current_user.username)
		user_is_admin = current_user.is_admin
		user_is_blocked = current_user.is_blocked
	else:
		logged_in = False
		username = 'Guest'
		user_is_admin = False
		user_is_blocked = False

	return render_template(
		'start/robots_accumulated.html',
		logged_in=logged_in,
		user_is_admin=user_is_admin,
		user_is_blocked=user_is_blocked,
		username=username
	)

@app.route('/api/getStatsDataAccumulated')
def get_stats_data_accumulated():
	def json_pucker(item):

		json_puck_cell = {
			'algo_name': item.algo_name,
			'geom_mean_profit': item.geom_mean_profit,
			'max_drawdawn': item.max_drawdawn,
			'sharp_classic': item.sharp_classic,
			'stable_index': item.stable_index,
			'calmar': item.calmar,
			'max_time_reborn': item.max_time_reborn,
		}

		return json_puck_cell

	data = StastInfoAccumulated.query.all()
	data_list = [json_pucker(item) for item in data]
	return jsonify(data_list)

@app.route('/robots_reinvested')
@require_captcha
def robots_reinvested():
	if current_user.is_authenticated:
		logged_in = True
		username = str(current_user.username)
		user_is_admin = current_user.is_admin
		user_is_blocked = current_user.is_blocked
	else:
		logged_in = False
		username = 'Guest'
		user_is_admin = False
		user_is_blocked = False

	return render_template(
		'start/robots_reinvested.html',
		logged_in=logged_in,
		user_is_admin=user_is_admin,
		user_is_blocked=user_is_blocked,
		username=username
	)

@app.route('/api/getStatsDataReinvested')
def get_stats_data_reinvested():
	def json_pucker(item):

		json_puck_cell = {
			'algo_name': item.algo_name,
			'geom_mean_profit': item.geom_mean_profit,
			'max_drawdawn': item.max_drawdawn,
			'sharp_classic': item.sharp_classic,
			'stable_index': item.stable_index,
			'calmar': item.calmar,
			'max_time_reborn': item.max_time_reborn,
		}

		return json_puck_cell

	data = StastInfoReinvested.query.all()
	data_list = [json_pucker(item) for item in data]
	return jsonify(data_list)

@app.route('/terms')
@require_captcha
def terms():
	if current_user.is_authenticated:
		logged_in = True
		username = str(current_user.username)
		user_is_admin = current_user.is_admin
		user_is_blocked = current_user.is_blocked
	else:
		logged_in = False
		username = 'Guest'
		user_is_admin = False
		user_is_blocked = False

	return render_template(
		'start/terms.html',
		logged_in=logged_in,
		user_is_admin=user_is_admin,
		user_is_blocked=user_is_blocked,
		username=username
	)

@app.route('/how_start')
@require_captcha
def how_start():
	if current_user.is_authenticated:
		logged_in = True
		username = str(current_user.username)
		user_is_admin = current_user.is_admin
		user_is_blocked = current_user.is_blocked
	else:
		logged_in = False
		username = 'Guest'
		user_is_admin = False
		user_is_blocked = False

	return render_template(
		'start/how_start.html',
		logged_in=logged_in,
		user_is_admin=user_is_admin,
		user_is_blocked=user_is_blocked,
		username=username
	)

@app.route('/contact')
@require_captcha
def contact():
	if current_user.is_authenticated:
		logged_in = True
		username = str(current_user.username)
		user_is_admin = current_user.is_admin
		user_is_blocked = current_user.is_blocked
	else:
		logged_in = False
		username = 'Guest'
		user_is_admin = False
		user_is_blocked = False

	return render_template(
		'start/contact.html',
		logged_in=logged_in,
		user_is_admin=user_is_admin,
		user_is_blocked=user_is_blocked,
		username=username
	)

@app.route('/about')
@require_captcha
def about():
	if current_user.is_authenticated:
		logged_in = True
		username = str(current_user.username)
		user_is_admin = current_user.is_admin
		user_is_blocked = current_user.is_blocked
	else:
		logged_in = False
		username = 'Guest'
		user_is_admin = False
		user_is_blocked = False

	return render_template(
		'start/about.html',
		logged_in=logged_in,
		user_is_admin=user_is_admin,
		user_is_blocked=user_is_blocked,
		username=username
	)

#___________PROFILE________________

@app.route('/profile')
def profile():
	if current_user.is_authenticated:
		logged_in = True
		username = str(current_user.username)
		user_is_admin = current_user.is_admin
		user_is_blocked = current_user.is_blocked
		site = render_template(
			'profile/profile.html',
			username=username,
			user_is_blocked=user_is_blocked
		)

	else:
		logged_in = False
		username = 'Guest'
		user_is_admin = False
		user_is_blocked = False
		site = render_template(
			'start/index.html',
			logged_in=logged_in,
			user_is_admin=user_is_admin,
			user_is_blocked=user_is_blocked,
			username=username
		)

	return site

@app.route('/get_wallet_address/<blockchain>')
def get_wallet_address(blockchain):
	default_msg = {
		'wallet_address': 'Select method of pay!',
		'native': 'Select method of pay!',
		'usd': 'Select method of pay!',
	}

	if ( blockchain != 'NAN' ):
		username = current_user.username
		existing_entry = UserRelayWalletKeys.query.filter_by(username=username).first()

		if existing_entry:
			polygon_wallet_address = data_encoder.decrypt_data(existing_entry.public_key, os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"])

		else:
			reseived_list = set_blockchain.main('make_wallet', None, None)

			chain = 'polygon'
			public_key = data_encoder.encrypt_data(reseived_list['my_address'], os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"])
			private_key = data_encoder.encrypt_data(reseived_list['my_private_key'], os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"])

			new_entry = UserRelayWalletKeys(
				username=username,
				chain=chain,
				public_key=public_key,
				private_key=private_key,
			)
			data_base.session.add(new_entry)
			data_base.session.commit()

			polygon_wallet_address = data_encoder.decrypt_data(public_key, os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"])

		reseived_list = set_blockchain.main('get_gas', None, None)
		polygon_gas = reseived_list['gas']
		price_for_send = 21000
		in_matic = price_for_send*polygon_gas/1e18
		exchange = ccxt.binance()
		ticker = exchange.fetch_ticker('POL/USDT')
		price = ticker['last']
		in_usdt = in_matic*price

		in_matic = "{:.10f}".format(in_matic)
		in_usdt = "{:.10f}".format(in_usdt)

		json_message = {
			'wallet_address': polygon_wallet_address,
			'native': f"In native token MATIC = {in_matic}",
			'usd': f"In USDT = {in_usdt} $",
		}

	else:
		json_message = ''

	wallet_addresses = {
		'POLYGON': json_message,
	}

	address = wallet_addresses.get(blockchain, default_msg)

	return address

@app.route('/profile/pay', methods=['GET', 'POST'])
def pay():
	if current_user.is_authenticated:
		logged_in = True
		username = str(current_user.username)
		user_is_admin = current_user.is_admin
		user_is_blocked = current_user.is_blocked
		debt_info = UserDebtInfo.query.filter_by(username=username).first()
		if debt_info:
			amount_pay = debt_info.user_debt
		else:
			amount_pay = '*Data of debts not found*'

		site = render_template(
			'profile/pay.html',
			amount_pay=amount_pay,
			wallet_address='Select method of pay!',
			username=username,
			user_is_blocked=user_is_blocked,
		)

	else:
		logged_in = False
		username = 'Guest'
		user_is_admin = False
		user_is_blocked = False
		site = render_template(
			'start/index.html',
			logged_in=logged_in,
			user_is_admin=user_is_admin,
			user_is_blocked=user_is_blocked,
			username=username
		)

	return site

@app.route('/profile/api')
def api():
	if current_user.is_authenticated:
		logged_in = True
		username = str(current_user.username)
		user_is_admin = current_user.is_admin
		user_is_blocked = current_user.is_blocked
		site = render_template('profile/api.html', username=username, user_is_blocked=user_is_blocked)

	else:
		logged_in = False
		username = 'Guest'
		user_is_admin = False
		user_is_blocked = False
		site = render_template(
			'start/index.html',
			logged_in=logged_in,
			user_is_admin=user_is_admin,
			user_is_blocked=user_is_blocked,
			username=username
		)

	return site

@app.route('/profile/save_api', methods=['POST'])
def save_api():
	username = current_user.username
	data = request.get_json()
	exchange = data.get('data_exchange')
	api_key_1 = data_encoder.encrypt_data(data.get('data_api_key_1'), os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"])
	api_key_2 = data_encoder.encrypt_data(data.get('data_api_key_2'), os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"])
	api_key_3 = data_encoder.encrypt_data(data.get('data_api_key_3'), os.environ['MASTER_KEY'], os.environ["ENCRYPTED_SECRET_KEY"])

	existing_entry = UserAPIKeys.query.filter_by(username=username).first()

	if existing_entry:
		existing_entry.exchange = exchange
		existing_entry.api_key_1 = api_key_1
		existing_entry.api_key_2 = api_key_2
		existing_entry.api_key_3 = api_key_3
		data_base.session.commit()

	else:
		new_entry = UserAPIKeys(
			username=username,
			exchange=exchange,
			api_key_1=api_key_1,
			api_key_2=api_key_2,
			api_key_3=api_key_3
		)
		data_base.session.add(new_entry)
		data_base.session.commit()

	response_message = 'Your keys have been stored and securely encrypted'
	return jsonify({'message': response_message})

@app.route('/profile/statistics')
def statistics():
	if current_user.is_authenticated:
		logged_in = True
		username = str(current_user.username)
		user_is_admin = current_user.is_admin
		user_is_blocked = current_user.is_blocked
		debt_info = UserDebtInfo.query.filter_by(username=username).first()
		site = render_template(
			'profile/statistics.html',
			username=username,
			debt_info=debt_info,
			user_is_blocked=user_is_blocked
		)

	else:
		logged_in = False
		username = 'Guest'
		user_is_admin = False
		user_is_blocked = False
		site = render_template(
			'start/index.html',
			logged_in=logged_in,
			user_is_admin=user_is_admin,
			user_is_blocked=user_is_blocked,
			username=username
		)

	return site

@app.route('/api/getData')
def get_data():
	username = current_user.username

	debt_info = UserDebtInfo.query.filter_by(username=username).first()

	if debt_info:
		result = {
			'labels': debt_info.balance_datetimes,
			'values': debt_info.balance_changes,
		}

	else:
		result = {
			'labels': ['a', 'b', 'c'],
			'values': [1, 2, 3],
		}

	return jsonify(result)

@app.route('/api/getTrades')
def get_trades():
	username = current_user.username
	number_page = request.args.get('page', 1, type=int)
	standart_pages = 5

	try:
		dfjm = pd.read_sql('journal_manager_' + username, engine_paym)
		dfjm = dfjm.drop(columns=['index'])

		dfjm = dfjm.iloc[::-1].reset_index(drop=True)

		past_index = len(dfjm)-1

		index_start = (number_page - 1)*standart_pages
		index_end = index_start + standart_pages

		if (index_start >= past_index):
			raise ValueError("Went beyond the existing range!")

		if (index_end > past_index):
			index_end = past_index

		data_list = dfjm.iloc[index_start:index_end].apply(
			lambda row: {
				'datetime': row['datetime'],
				'symbol': row['symbol'],
				'change_deposite': round(row['change_deposite'], 2),
			},
			axis=1
		).tolist()

	except Exception as error_body:
		logger.error(error_body)
		data_list = [{
			'datetime': 0,
			'symbol': 0,
			'change_deposite': 0,
		}]

	return jsonify(data_list)

@app.route('/crypto_analyst')
@require_captcha
def crypto_analyst():
	if current_user.is_authenticated:
		logged_in = True
		username = str(current_user.username)
		user_is_admin = current_user.is_admin
		user_is_blocked = current_user.is_blocked
	else:
		logged_in = False
		username = 'Guest'
		user_is_admin = False
		user_is_blocked = False

	return render_template(
		'start/crypto_analyst.html',
		logged_in=logged_in,
		user_is_admin=user_is_admin,
		user_is_blocked=user_is_blocked,
		username=username
	)

@app.route('/api/getDataCryptoIndex')
def get_data_crypto_index():
	try:
		crypto_index_df = pd.read_sql('crypto_index', engine_paym)
		crypto_index_df.drop(columns=['index'], inplace=True)

		crypto_index_df['datetime'] = crypto_index_df['datetime'].astype(str)
		crypto_index_df.set_index('datetime', inplace=True)

		series_crypto_index = crypto_index_df['crypto_index']
		series_crypto_index = series_crypto_index.dropna()
		crypto_index_dataframe = series_crypto_index.to_frame(name='values')
		crypto_index_dataframe.reset_index(inplace=True)

		series_u_line = crypto_index_df['final_predict_u_line']
		series_u_line = series_u_line.dropna()
		u_line_dataframe = series_u_line.to_frame(name='values')
		u_line_dataframe.reset_index(inplace=True)

		series_m_line = crypto_index_df['final_predict_m_line']
		series_m_line = series_m_line.dropna()
		m_line_dataframe = series_m_line.to_frame(name='values')
		m_line_dataframe.reset_index(inplace=True)

		series_d_line = crypto_index_df['final_predict_d_line']
		series_d_line = series_d_line.dropna()
		d_line_dataframe = series_d_line.to_frame(name='values')
		d_line_dataframe.reset_index(inplace=True)

		result = {
			'crypto_index': {
				'labels': list(crypto_index_dataframe['datetime']),
				'values': list(crypto_index_dataframe['values']),
			},
			'final_predict_u_line': {
				'labels': list(u_line_dataframe['datetime']),
				'values': list(u_line_dataframe['values']),
			},
			'final_predict_m_line': {
				'labels': list(m_line_dataframe['datetime']),
				'values': list(m_line_dataframe['values']),
			},
			'final_predict_d_line': {
				'labels': list(d_line_dataframe['datetime']),
				'values': list(d_line_dataframe['values']),
			},
		}

	except Exception as error_body:
		logger.error(error_body)
		result = {
			'crypto_index': {
				'labels': ['a', 'b', 'c'],
				'values': [1, 2, 3],
			},
			'final_predict_u_line': {
				'labels': ['a', 'b', 'c'],
				'values': [1, 2, 3],
			},
			'final_predict_m_line': {
				'labels': ['a', 'b', 'c'],
				'values': [1, 2, 3],
			},
			'final_predict_d_line': {
				'labels': ['a', 'b', 'c'],
				'values': [1, 2, 3],
			},
		}

	return jsonify(result)

@app.route('/api/getTopCoins')
def get_top_coins():
	try:
		crypto_index_df_delta = pd.read_sql('crypto_index_delta', engine_paym)
		crypto_index_df_delta = crypto_index_df_delta.drop(columns=['index'])
		data_list = crypto_index_df_delta.apply(
			lambda row: {
				'symbol': row['symbol'],
				'delta': round(row['delta'], 2),
			},
			axis=1
		).tolist()

	except Exception as error_body:
		logger.error(error_body)
		data_list = [{
			'symbol': 0,
			'delta': 0,
		}]

	return jsonify(data_list)

@app.route("/register", methods=['GET', 'POST'])
@require_captcha
def register():
	if (os.environ["REGISTRATION_MODE"] == 'ON'):
		form = RegistrationForm()
		captcha_result = False
		new_captcha_dict = SIMPLE_CAPTCHA.create()
		if request.method == 'POST':
			c_hash = request.form.get('captcha-hash')
			c_text = request.form.get('captcha-text')
			if SIMPLE_CAPTCHA.verify(c_text, c_hash):
				captcha_result = True
			else:
				captcha_result = False

		if (captcha_result and form.validate_on_submit() and form.user_agree.data):

			hashed_password = bcrypt.generate_password_hash(form.password.data).decode('utf-8')
			user = User(
				username=form.username.data,
				email=form.email.data,
				password=hashed_password
			)
			data_base.session.add(user)
			data_base.session.commit()
			flash('Your account has been created! You are now able to log in', 'success')

			return redirect(url_for('login'))

		return render_template('authorization/register.html', title='Register', form=form, captcha=new_captcha_dict)

	else:
		return 'Access denied!'

@app.route("/user_agreement", methods=['GET', 'POST'])
@require_captcha
def user_agreement():
	return render_template('authorization/user_agreement.html', title='User agreement')

@app.route("/login", methods=['GET', 'POST'])
@require_captcha
def login():
	form = LoginForm()
	captcha_result = False
	new_captcha_dict = SIMPLE_CAPTCHA.create()
	if request.method == 'POST':
		c_hash = request.form.get('captcha-hash')
		c_text = request.form.get('captcha-text')
		if SIMPLE_CAPTCHA.verify(c_text, c_hash):
			captcha_result = True
		else:
			captcha_result = False

	if (captcha_result and form.validate_on_submit()):
		user = User.query.filter_by(email=form.email.data).first()
		if user and bcrypt.check_password_hash(user.password, form.password.data):
			login_user(user, remember=form.remember.data)
			return redirect(url_for('home'))

	return render_template('authorization/login.html', title='Login', form=form, captcha=new_captcha_dict)

@app.route("/logout")
def logout():
	logout_user()
	return redirect(url_for('home'))

@app.route("/welcom_captcha", methods=['GET', 'POST'])
def welcom_captcha():
	form = WelcomCaptcha()
	captcha_result = False
	new_captcha_dict = SIMPLE_CAPTCHA.create()
	if request.method == 'POST':
		c_hash = request.form.get('captcha-hash')
		c_text = request.form.get('captcha-text')
		if SIMPLE_CAPTCHA.verify(c_text, c_hash):
			captcha_result = True
			session['captcha_passed'] = True
			return redirect(url_for('home'))

	return render_template(
		'protected/welcom_captcha.html',
		title='welcom_captcha',
		form=form,
		captcha=new_captcha_dict
	)

with app.app_context():
	data_base.create_all()
	#abc.__table__.drop(data_base.engine)
	#data_base.session.execute(text('ALTER TABLE user ADD COLUMN is_blocked BOOLEAN DEFAULT FALSE'))
	#data_base.session.commit()

if __name__ == '__main__':
	count_work = 0
	while True:
		if count_work == 0:
			logger.info('Start waitress!')
		else:
			logger.info('Restart waitress!')

		try:
			serve(app, host=os.environ['WORK_HOST'], port=5000)
		
		except Exception as error_body:
			logger.error(f'Waitress error!!! | Error: {error_body}')

		count_work += 1