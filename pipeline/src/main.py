from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
import ccxt
import logging
import make_logger
import os
import custom_ta

current_file_path = Path(__file__).resolve()
current_dir = current_file_path.parent

os.environ['LEVEL_CONFIG'] = 'INFO'
os.environ['WAY_ZERO'] = str(current_dir)
os.environ['WAY_TO_LOG_JOURNAL'] = str(current_dir/'logs'/'log_journal.log')
os.environ['WAY_EXTRACT_FILES'] = str(current_dir/'extract_files')
os.environ['WAY_TO_OPENCL_CODE'] = str(current_dir/'open_cl_code')

make_logger.make()
logger = logging.getLogger('Fortuna_Teller:main')

def main():

	exchange = ccxt.binance()
	exchange.enableRateLimit = True

	symbol = "BTC/USDT"
	interval = "1d"
	limit=1000

	ohlcv = exchange.fetch_ohlcv(symbol, timeframe=interval, limit=limit)
	data_frame = pd.DataFrame(ohlcv, columns=['datetime', 'open', 'high', 'low', 'close', 'volume'])
	data_frame['datetime'] = pd.to_datetime(data_frame['datetime'], unit='ms')

	output_window = 30
	past_step = 0
	end_point = data_frame.index[-1] - int(past_step*output_window)
	view_window = 365

	list_of_paramets = [
		{'input_w': 500, 'deg': 5, 'w_ma': 20, 'EP':  0, 'TYPE_M': 'R_DINAMIC_TIME', 'NUMBER': '1', 'CELL': 0, 'n_layer': 0},
		{'input_w': 500, 'deg': 5, 'w_ma': 20, 'EP':  0, 'TYPE_M':  'R_STATIC_TIME', 'NUMBER': '1', 'CELL': 0, 'n_layer': 0},
		{'input_w': 500, 'deg': 5, 'w_ma': 20, 'EP':  0, 'TYPE_M': 'R_DINAMIC_AUTO', 'NUMBER': '1', 'CELL': 0, 'n_layer': 0},
		{'input_w': 500, 'deg': 5, 'w_ma': 20, 'EP':  0, 'TYPE_M':  'R_STATIC_AUTO', 'NUMBER': '1', 'CELL': 0, 'n_layer': 0},
		{'input_w': 500, 'deg': 5, 'w_ma': 20, 'EP':  0, 'TYPE_M':          'ARIMA', 'NUMBER': '1', 'CELL': 0, 'n_layer': 0},
		{'input_w': 500, 'deg': 5, 'w_ma': 20, 'EP': 30, 'TYPE_M':            'DNN', 'NUMBER': '1', 'CELL': 0, 'n_layer': 2},
		{'input_w': 500, 'deg': 5, 'w_ma': 20, 'EP': 30, 'TYPE_M':         'CNN_1D', 'NUMBER': '1', 'CELL': 0, 'n_layer': 2},
		{'input_w': 500, 'deg': 5, 'w_ma': 20, 'EP': 30, 'TYPE_M':         'CNN_2D', 'NUMBER': '1', 'CELL': 8, 'n_layer': 2},
		{'input_w': 500, 'deg': 5, 'w_ma': 20, 'EP': 30, 'TYPE_M':           'LSTM', 'NUMBER': '1', 'CELL': 8, 'n_layer': 2},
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

		input_data_frame = (data_frame[:end_point]).copy()

		if type_model in ['R_DINAMIC_TIME', 'R_STATIC_TIME', 'R_DINAMIC_AUTO', 'R_STATIC_AUTO']:
			output_data = custom_ta.Regression(
				input_data_frame,
				window = input_window,
				n_lenth = degree,
				name_values = 'close',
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
				input_data_frame,
				window = input_window,
				n_lenth = degree,
				name_values = 'close',
				future=output_window,
				tr_ma = window_ma,
				mode_1 = mode_1,
				epochs = epochs,
				cell_size = cell_size,
				n_layer = n_layer,
				type_model = type_model,
			)

		elif type_model in ['DNN', 'CNN_1D']:
			output_data = custom_ta.one_D_models(
				input_data_frame,
				window = input_window,
				n_lenth = degree,
				name_values = 'close',
				future=output_window,
				tr_ma = window_ma,
				mode_1 = mode_1,
				epochs = epochs,
				cell_size = cell_size,
				n_layer = n_layer,
				type_model = type_model,
			)

		elif type_model in ['CNN_2D', 'LSTM']:
			output_data = custom_ta.two_D_models(
				input_data_frame,
				window = input_window,
				n_lenth = degree,
				name_values = 'close',
				future=output_window,
				tr_ma = window_ma,
				mode_1 = mode_1,
				epochs = epochs,
				cell_size = cell_size,
				n_layer = n_layer,
				type_model = type_model,
			)

		max_value = np.max(np.array(input_data_frame['close']))*2
		min_value = np.min(np.array(input_data_frame['close']))/2

		sub_data_frame = pd.DataFrame(data={'output_data': output_data})
		sub_data_frame.index = np.array(list(range(end_point+1, end_point+1+output_window)))
		sub_data_frame['output_data'] = sub_data_frame['output_data'].apply(lambda x: min(max(x, min_value), max_value))

		temp_json = {
			plt_name: sub_data_frame,
		}

		json_of_predict_output_data = {**json_of_predict_output_data, **temp_json}

	data_frame = data_frame.set_index('datetime')
	future_dates = pd.date_range(start=data_frame.index[-1], periods=output_window + 1, inclusive='right')
	future_df = pd.DataFrame(index=future_dates, columns=data_frame.columns)
	extended_df = pd.concat([data_frame, future_df])
	data_frame = extended_df.reset_index()

	plt.plot(data_frame['close'][-view_window:], label=symbol)
	list_of_names = []
	for key, data in json_of_predict_output_data.items():
		data_frame[key] = data['output_data']
		data_frame.loc[end_point, key] = data_frame['close'].iloc[end_point]
		plt.plot(data_frame[key][-view_window:], label=key)
		list_of_names.append(key)
	plt.legend()
	plt.savefig(str(os.environ['WAY_EXTRACT_FILES'] + '/my_plot_1.png'))
	plt.close()

	plt.plot(data_frame['close'][-view_window:], label=symbol)
	data_frame['final_predict_u_line'] = data_frame[list_of_names].max(axis=1)
	data_frame['final_predict_m_line'] = data_frame[list_of_names].mean(axis=1)
	data_frame['final_predict_d_line'] = data_frame[list_of_names].min(axis=1)
	plt.plot(data_frame['final_predict_u_line'][-view_window:], label='final_predict_u_line', color='green')
	plt.plot(data_frame['final_predict_m_line'][-view_window:], label='final_predict_m_line', color='orange')
	plt.plot(data_frame['final_predict_d_line'][-view_window:], label='final_predict_d_line', color='red')
	plt.legend()
	plt.savefig(str(os.environ['WAY_EXTRACT_FILES'] + '/my_plot_2.png'))
	plt.close()

def main_2():

	exchange = ccxt.binance()
	exchange.enableRateLimit = True

	symbol = "BTC/USDT"
	interval = "1d"
	limit=1000

	ohlcv = exchange.fetch_ohlcv(symbol, timeframe=interval, limit=limit)
	data_frame = pd.DataFrame(ohlcv, columns=['datetime', 'open', 'high', 'low', 'close', 'volume'])
	data_frame['datetime'] = pd.to_datetime(data_frame['datetime'], unit='ms')

	future_days = 1
	min_votes = 1.00
	education_public = 20

	list_of_models = [
		{'TYPE_M': 'markov_chains', 'education': education_public, 'lags': 1, 'fragmentation': 2, 'name_value': 'close'},
	]

	for model_puck in list_of_models:
		
		type_model = model_puck['TYPE_M']
		education = model_puck['education']
		lags = model_puck['lags']
		fragmentation = model_puck['fragmentation']
		name_value = model_puck['name_value']

		if type_model in ['markov_chains']:

			data_frame['model_roc'] = custom_ta.markov_chains(
				data_frame,
				name_value=name_value,
				education=education,
				amount_lags=lags,
				fragmentation=fragmentation,
				future=future_days,
				chunk_size=1024,
			)

	plt.plot(data_frame['model_roc'])
	plt.legend()
	plt.savefig(str(os.environ['WAY_EXTRACT_FILES'] + '/my_plot_3.png'))
	plt.close()

main()
