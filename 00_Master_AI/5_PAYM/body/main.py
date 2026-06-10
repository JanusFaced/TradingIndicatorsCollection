import pandas as pd
import numpy as np
from datetime import datetime, timedelta, timezone
import os
import sys
import json
import requests
from sqlalchemy import create_engine
from dop_puck import set_blockchain
from dop_puck import make_logger
from dop_puck import custom_ta
import ccxt
import logging

make_logger.make()
logger = logging.getLogger('PAYM:body')

engine = create_engine(os.environ['WAY_TO_DB_PAYM'])
engine_robot = create_engine(os.environ['WAY_TO_DB_ROBOT'])

def get_users_list():

	api_key = 'zIHoAY1XPKI5734HeBbOX322S5LJm5689ukV8NhXk0'

	headers = {
		'Authorization': f'Bearer {api_key}',
		'Content-Type': 'application/json'
	}

	response = requests.get('http://localhost:5000/alluserapikeys', headers=headers)

	users_list = []
	if response.status_code == 200:
		data = response.json()
		pandas_data = []
		for entry in data:
			username = entry['username']
			users_list.append(username)

	else:
		logger.error("Failed to retrieve data:", response.status_code)
		users_list = None

	return users_list

def sender(users_list):
	def super_round(local_df, timeforce):
		def round_to_infinity(dt):
			return dt.round(timeforce)

		local_df['datetime'] = pd.to_datetime(local_df['datetime'])
		local_df['datetime'] = local_df['datetime'].apply(round_to_infinity)
		local_df.set_index('datetime', inplace=True)
		local_df = local_df[~local_df.index.duplicated(keep='first')]
		full_index = pd.date_range(start=local_df.index.min(), end=local_df.index.max(), freq=timeforce)
		local_df = local_df.reindex(full_index).ffill()
		local_df = local_df.reset_index()
		local_df.rename(columns={'index': 'datetime'}, inplace=True)

		return local_df

	dfpa = pd.read_sql('payments_accumulation', engine)
	dfpa = dfpa.drop(columns=['index'])

	for username in users_list:

		try:
			dfjm = pd.read_sql('journal_manager_' + username, engine_robot)
			dfjm = dfjm.drop(columns=['index'])
			dfjm.to_sql('journal_manager_' + username, engine, if_exists='replace', index=True)
			download_table = True

		except:
			download_table = False

		if download_table:

			payments_accum = dfpa.loc[dfpa['username'] == username, 'payments_accum'].values[0]

			now = datetime.now()
			current_year = now.year
			current_month = now.month

			full_change = float(np.sum(np.array(dfjm['change_deposite'])))

			board_datetime = datetime(current_year, current_month, 1, 0, 0, 0)
			dfjm = dfjm[(dfjm['datetime'] <= board_datetime)]

			fees_for_work = 0.40

			vector_change_deposite = np.array(dfjm['change_deposite'])
			vector_change_deposite_positive = vector_change_deposite[vector_change_deposite > 0]
			full_change_positive = float(np.sum(vector_change_deposite_positive))
			false_user_debt = -full_change_positive*fees_for_work
			user_debt = false_user_debt + payments_accum
			user_debt = round(user_debt, 2)

			if (len(dfjm)>1):
				start_datetime = dfjm['datetime'].iloc[0]
				end_datetime = dfjm['datetime'].iloc[-1]
				delta_datetime = timedelta(days=1)

				intervals_count = (end_datetime - start_datetime) // delta_datetime

				if (intervals_count > 0):
					price_change_1d = round(1*full_change/intervals_count, 2)
					price_change_7d = round(7*full_change/intervals_count, 2)
					price_change_30d = round(30*full_change/intervals_count, 2)
					annual_yield = round(365*full_change/intervals_count, 2)

				else:
					price_change_1d = 0
					price_change_7d = 0
					price_change_30d = 0
					annual_yield = 0

			else:
				price_change_1d = 0
				price_change_7d = 0
				price_change_30d = 0
				annual_yield = 0

		else:
			user_debt = 0
			price_change_1d = 0
			price_change_7d = 0
			price_change_30d = 0
			annual_yield = 0

		try:
			df_balance = pd.read_sql('balance_' + username, engine)
			df_balance = df_balance.drop(columns=['index'])
			download_table = True

		except:
			download_table = False

		if download_table:

			df_balance = super_round(df_balance, '15min')
			df_balance.to_sql('balance_' + username, engine, if_exists='replace', index=True)

			if (len(df_balance) > 100): spetial_tf = '30min'
			if (len(df_balance) > 200): spetial_tf = '1h'
			if (len(df_balance) > 400): spetial_tf = '2h'
			if (len(df_balance) > 800): spetial_tf = '4h'
			if (len(df_balance) > 1600): spetial_tf = '6h'
			if (len(df_balance) > 3200): spetial_tf = '12h'
			if (len(df_balance) > 6400): spetial_tf = '1d'

			spetial_dfb = super_round(df_balance, spetial_tf)

			balance_datetimes = list(spetial_dfb['datetime'].dt.strftime('%Y.%m.%d'))
			vector_balance = list(spetial_dfb['balance'])

		else:
			balance_datetimes = ['a','b','c']
			vector_balance = [0,0,0]

		url = 'http://localhost:5000/alluserapikeys'

		data = {
			'username': str(username),
			'user_debt': user_debt,
			'balance_datetimes': balance_datetimes,
			'balance_changes': vector_balance,
			'price_change_1d': price_change_1d,
			'price_change_7d': price_change_7d,
			'price_change_30d': price_change_30d,
			'annual_yield': annual_yield,
		}

		api_key = 'zIHoAY1XPKI5734HeBbOX322S5LJm5689ukV8NhXk0'

		headers = {
			'Authorization': f'Bearer {api_key}',
			'Content-Type': 'application/json'
		}

		response = requests.post(
									url,
									data=json.dumps(data),
									headers=headers
								)

def get_keys():

	api_key = 'zIHoAY1XPKI5734HeBbOX322S5LJm5689ukV8NhXk0'

	headers = {
		'Authorization': f'Bearer {api_key}',
		'Content-Type': 'application/json'
	}

	response = requests.get('http://localhost:5000/alluserrelaywalletkeys', headers=headers)

	if response.status_code == 200:

		data = response.json()

		pandas_data = []
		for entry in data:
			id_entry = entry['id']
			username = entry['username']
			chain = entry['chain']
			public_key = entry['public_key']
			private_key = entry['private_key']

			pandas_data.append(
				[
					username,
					chain,
					public_key,
					private_key,
				]
			)

		users_data_frame = pd.DataFrame(
			pandas_data,
			columns=[
				'username',
				'chain',
				'public_key',
				'private_key',
			]
		)

		logger.info('Successfully received API keys!')

	else:
		logger.error(f'Failed to retrieve data. Code: {response.status_code}')

	return users_data_frame

def wallet_checker():
	users_data_frame = get_keys()
	data_list = users_data_frame.apply(
		lambda row: {
			'username': row['username'],
			'chain': row['chain'],
			'public_key': row['public_key'],
			'private_key': row['private_key'],
		},
		axis=1
		).tolist()

	result_list_1 = {cell['username']: set_blockchain.main('get_balance', cell['public_key'], None) for cell in data_list}
	result_list_2 = {cell['username']: {'public_key': cell['public_key'], 'private_key': cell['private_key']} for cell in data_list}

	return result_list_1, result_list_2

def check_sender(reseived_list_1, reseived_list_2):

	engine = create_engine(os.environ['WAY_TO_DB_PAYM'])

	try:
		exchange = ccxt.binance()
		ticker = exchange.fetch_ticker('POL/USDT')
		price_matic = ticker['last']

		prices_of_symbols = {
			'MATIC': price_matic,
			'USDT': 1,
			'USDC': 1,
			'BUSD': 1,
			'DAI': 1,
		}
		get_price = True

	except:
		get_price = False

	if get_price:
		try:
			dfpa = pd.read_sql('payments_accumulation', engine)
			dfpa = dfpa.drop(columns=['index'])
			data_get = True

		except:
			data_get = False

		for username, value in reseived_list_1.items():
			keys = reseived_list_2[username]
			public_key = keys['public_key']
			private_key = keys['private_key']

			try:
				payments_accum = dfpa.loc[dfpa['username'] == username, 'payments_accum'].values[0]
				get_payments_accum = True

			except Exception as error_body:
				payments_accum = 0
				get_payments_accum = False

			for symbol, deposite in value.items():
				min_volume_money = 1
				if (deposite > min_volume_money):
					withdraw_deposite = deposite - min_volume_money
					make_transaction_report = set_blockchain.main('make_transaction ' + str(withdraw_deposite), public_key, private_key)
					if make_transaction_report:
						payments_accum += withdraw_deposite*prices_of_symbols[symbol]

			if data_get:

				if get_payments_accum:
					dfpa.loc[dfpa['username'] == username, 'payments_accum'] = payments_accum

				else:
					dfpa.loc[len(dfpa)] = [
						username,
						payments_accum,
					]

			else:
				data = [[username, payments_accum]]

				dfpa = pd.DataFrame(
					data,
					columns=[
						'username',
						'payments_accum',
					]
				)

				data_get = True

		dfpa.to_sql('payments_accumulation', engine, if_exists='replace', index=True)

def make_crypto_index(list_of_primary):
	spetial_df = pd.concat(list_of_primary, axis=1)
	list_of_primary_old = [x.shift(1) for x in list_of_primary]
	list_of_primary_momentum = [(1 + (v_new - v_old)/(v_old)) for v_old, v_new in zip(list_of_primary_old, list_of_primary)]
	super_spetial_df = pd.concat(list_of_primary_momentum, axis=1)
	super_spetial_df['proto_crypto_index'] = super_spetial_df.mean(axis=1)
	vector_proto_crypto_index = np.array(super_spetial_df['proto_crypto_index'])
	vector_proto_crypto_index[:1] = 1
	vector_crypto_index = np.array(
		[np.prod(vector_proto_crypto_index[0:index]) for index in range(len(vector_proto_crypto_index))]
	)
	super_spetial_df['crypto_index'] = vector_crypto_index
	return super_spetial_df['crypto_index']

def make_diff(input_series, window_diff):
	input_series_old = input_series.shift(window_diff)
	output_series = (input_series - input_series_old)/input_series_old
	return output_series

def module_make_crypto_index():

	list_exchange = {
		'BINANCE': [
			'ADA',
			'AVAX',
			'BCH',
			'BNB',
			'BTC',
			'DOGE',
			'DOT',
			'ETH',
			'LINK',
			'LTC',
			'OP',
			'SHIB',
			'SOL',
			'TRX',
			'UNI',
			'XLM',
			'XRP',
		],
	}

	base_timeframe = '1d'
	exchange_name = 'BINANCE'
	common_list_symbols = list_exchange[exchange_name]
	window_diff = 90

	list_of_primary = []
	json_of_primary = {}
	for key in common_list_symbols:
		data_base_name = key + '_' + exchange_name + '_' + base_timeframe
		df = pd.read_sql(data_base_name, engine_robot)
		df[f'close_{key}'] = df['close']
		list_of_primary.append(df[f'close_{key}'])
		temp_json = {key: df[f'close_{key}']}
		json_of_primary = {**json_of_primary, **temp_json}
		if (key == common_list_symbols[-1]):
			datetimes_series = df['datetime']

	crypto_index_df = pd.DataFrame()
	crypto_index_df['datetime'] = datetimes_series
	crypto_index_df['crypto_index'] = make_crypto_index(list_of_primary)

	output_window = 30
	past_step = 0
	end_point = crypto_index_df.index[-1] - int(past_step*output_window)

	list_of_paramets = [
		{'input_w': 222, 'deg': 30, 'w_ma': 20, 'EP':  0, 'TYPE_M': 'R_DINAMIC_TIME', 'NUMBER': '1', 'CELL': 0, 'n_layer': 0},
		{'input_w': 222, 'deg': 30, 'w_ma': 20, 'EP':  0, 'TYPE_M':  'R_STATIC_TIME', 'NUMBER': '1', 'CELL': 0, 'n_layer': 0},
		{'input_w': 222, 'deg': 30, 'w_ma': 20, 'EP':  0, 'TYPE_M': 'R_DINAMIC_AUTO', 'NUMBER': '1', 'CELL': 0, 'n_layer': 0},
		{'input_w': 222, 'deg': 30, 'w_ma': 20, 'EP':  0, 'TYPE_M':  'R_STATIC_AUTO', 'NUMBER': '1', 'CELL': 0, 'n_layer': 0},
		{'input_w': 222, 'deg': 30, 'w_ma': 20, 'EP':  0, 'TYPE_M':          'ARIMA', 'NUMBER': '1', 'CELL': 0, 'n_layer': 0},
	]

	json_of_predict_output_data = {}
	for puck_of_pars in list_of_paramets:

		input_window = puck_of_pars['input_w']
		degree = puck_of_pars['deg']
		window_ma = puck_of_pars['w_ma']
		mode_1 = 'STATIC'
		epochs = puck_of_pars['EP']
		type_model = puck_of_pars['TYPE_M']
		number_model = puck_of_pars['NUMBER']
		cell_size = puck_of_pars['CELL']
		n_layer = puck_of_pars['n_layer']

		plt_name = f'{type_model}_#{number_model}_I{input_window}_D{degree}_MA{window_ma}_E{epochs}_C{cell_size}_L{n_layer}'
		logger.info(f'Start model {plt_name}')

		input_crypto_index_df = (crypto_index_df[:end_point]).copy()

		if type_model in ['R_DINAMIC_TIME', 'R_STATIC_TIME', 'R_DINAMIC_AUTO', 'R_STATIC_AUTO']:
			output_data = custom_ta.Regression(
				input_crypto_index_df,
				window = input_window,
				n_lenth = degree,
				name_values = 'crypto_index',
				future=output_window,
				tr_ma = window_ma,
				mode_1 = mode_1,
				epochs = epochs,
				cell_size = cell_size,
				n_layer = n_layer,
				type_model = type_model,
			)

		elif type_model == 'ARIMA':
			output_data = custom_ta.ARIMA(
				input_crypto_index_df,
				window = input_window,
				n_lenth = degree,
				name_values = 'crypto_index',
				future=output_window,
				tr_ma = window_ma,
				mode_1 = mode_1,
				epochs = epochs,
				cell_size = cell_size,
				n_layer = n_layer,
				type_model = type_model,
			)

		max_value = np.max(np.array(input_crypto_index_df['crypto_index']))*2
		min_value = np.min(np.array(input_crypto_index_df['crypto_index']))/2

		sub_crypto_index_df = pd.DataFrame(data={'output_data': output_data})
		sub_crypto_index_df.index = np.array(list(range(end_point+1, end_point+1+output_window)))
		sub_crypto_index_df['output_data'] = sub_crypto_index_df['output_data'].apply(lambda x: min(max(x, min_value), max_value))

		temp_json = {
			plt_name: sub_crypto_index_df,
		}

		json_of_predict_output_data = {**json_of_predict_output_data, **temp_json}

	crypto_index_df = crypto_index_df.set_index('datetime')
	future_dates = pd.date_range(start=crypto_index_df.index[-1], periods=output_window + 1, inclusive='right')
	future_df = pd.DataFrame(index=future_dates, columns=crypto_index_df.columns)
	extended_df = pd.concat([crypto_index_df, future_df])
	crypto_index_df = extended_df.reset_index()

	list_of_names = []
	for key, data in json_of_predict_output_data.items():
		crypto_index_df[key] = data['output_data']
		list_of_names.append(key)

	crypto_index_df['final_predict_u_line'] = np.nan #crypto_index_df[list_of_names].max(axis=1)
	crypto_index_df['final_predict_m_line'] = crypto_index_df[list_of_names].mean(axis=1)
	crypto_index_df['final_predict_d_line'] = np.nan #crypto_index_df[list_of_names].min(axis=1)

	crypto_index_df.rename(columns={'index': 'datetime'}, inplace=True)

	crypto_index_df.to_sql('crypto_index', engine, if_exists='replace', index=True)
	logger.info(f'crypto_index is saved!')
	crypto_index_diff = make_diff(crypto_index_df['crypto_index'], window_diff)
	return_of_crypto_index = crypto_index_diff.iloc[end_point]

	list_of_primary = []
	for key, series in json_of_primary.items():
		crypto_index_coin = make_crypto_index([series])
		crypto_index_coin_diff = make_diff(crypto_index_coin, window_diff)
		return_of_crypto_index_base = crypto_index_coin_diff.iloc[end_point]
		delta = 100*(return_of_crypto_index_base - return_of_crypto_index)
		list_of_primary.append([key, delta])

	sorted_data = sorted(list_of_primary, key=lambda x: x[1], reverse=True)
	crypto_index_df_delta = pd.DataFrame(sorted_data, columns=['symbol', 'delta'])
	crypto_index_df_delta.to_sql('crypto_index_delta', engine, if_exists='replace', index=True)
	logger.info(f'crypto_index_df_delta is saved!')

def main():
	reseived_list_1, reseived_list_2 = wallet_checker()
	logger.info("End checking coins/tokens balance on wallets!")

	check_sender(reseived_list_1, reseived_list_2)
	logger.info("End calculation balance of users and get pays!")

	users_list = get_users_list()
	logger.info("Successfully get user_list!")

	sender(users_list)
	logger.info("Make report of debt and statistics of deposite!")

	module_make_crypto_index()
	logger.info("Make crypto indexes!")

try:
	main()

except Exception as error_body:
	logger.critical('Critical error!!!', exc_info=True)
