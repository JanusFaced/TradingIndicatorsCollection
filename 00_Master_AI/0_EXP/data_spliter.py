from datetime import datetime, timedelta, timezone
import numpy as np
import pandas as pd
import os
import sys
import time
import logging
import json
import requests

logger = logging.getLogger('DATA_ANALYST:data_spliter')

def get_df(data_base_name):
	url = 'http://localhost:6000/getlargetable'
	data = {
		'command': 'get_data',
		'data_base_name': data_base_name,
	}
	headers = {
		'Content-Type': 'application/json'
	}
	response = requests.post(
		url,
		data=json.dumps(data),
		headers=headers
	)
	json_data = response.json()
	result = json_data['report']
	if result == True:
		try:
			data = json.loads(json_data['data'])
			df = pd.DataFrame(data)
			df['datetime'] = pd.to_datetime(df['datetime'], unit='ms')
			df = df.drop(['index'], axis=1)
			logger.info(f'Successful get data for {data_base_name}!')
			return [True, df]
		except Exception as error_body:
			logger.error(f'Error in get data for {data_base_name}. Error: {error_body}')
			return [False, None]
	else:
		return [False, None]

def post_df(data_base_name, resampled_df):
	resampled_data = resampled_df.to_json(orient='records')
	url = 'http://localhost:6000/getlargetable'
	data = {
		'command': 'post_data',
		'data_base_name': data_base_name,
		'resampled_data': resampled_data,
	}
	headers = {
		'Content-Type': 'application/json'
	}
	response = requests.post(
		url,
		data=json.dumps(data),
		headers=headers
	)
	json_data = response.json()
	return json_data['report']

def comparer(reseived_list):

	list_symbols_for_data_spliter = reseived_list['list_symbols_for_data_spliter']
	list_symbols = reseived_list['list_symbols']
	mode_history = reseived_list['mode_history']
	backtest_mode = reseived_list['backtest_mode']

	start_datetime = datetime(1111, 7, 7, 7, 7, 7)
	end_datetime = datetime(3000, 7, 7, 7, 7, 7)

	for symbol in list_symbols_for_data_spliter:
		interval = mode_history[-1]
		data_base_name = f'{symbol}_{interval}'
		data_get_df = get_df(data_base_name=data_base_name)
		work_report = data_get_df[0]
		df = data_get_df[1]

		start_datetime_df = df['datetime'][0]
		end_datetime_df = df['datetime'][len(df)-1]

		logger.info(f' > {symbol} from {start_datetime_df} to {end_datetime_df}')

		if ( start_datetime < start_datetime_df ):
			start_datetime = start_datetime_df

		if ( end_datetime > end_datetime_df ):
			end_datetime = end_datetime_df

	for symbol in list_symbols_for_data_spliter:
		list_of_intervals = mode_history[1:]
		number_df = 0

		for interval in list_of_intervals:
			data_base_name = f'{symbol}_{interval}'
			data_get_df = get_df(data_base_name=data_base_name)
			work_report = data_get_df[0]
			df = data_get_df[1]

			if (backtest_mode == 'YY'):
				df_forward = df[(df['datetime'] >= start_datetime) & (df['datetime'] <= end_datetime)]
			elif (backtest_mode == 'NY'):
				df_forward = df[(df['datetime'] <= end_datetime)]
			else:
				df_forward = df.copy()

			df_forward = df_forward.reset_index(drop=True)
			data_base_name = 'history_data_walk_forward_' + symbol + '_' + str(number_df)
			report = post_df(data_base_name, df_forward)

			if report:
				logger.info('Successful POST df_forward to Data-Master!')
			else:
				logger.error(f'Unsuccesful POST df_forward. Error: {report}')

			start_datetime_df = df_forward['datetime'][0]
			end_datetime_df = df_forward['datetime'][len(df_forward)-1]
			number_df += 1
			logger.info(f' * {symbol}_{interval} was compared!')