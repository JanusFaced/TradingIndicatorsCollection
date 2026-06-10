from datetime import datetime, timedelta, timezone
import numpy as np
import pandas as pd
import os
import sys
from science import strategies
import time
import logging
import json
import requests

logger = logging.getLogger('DATA_ANALYST:algorithm')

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

def cooking_data(receive_list):
	symbol = receive_list['symbol']
	mode_history = receive_list['mode_history']
	fees = receive_list['fees']

	list_of_dataframes = []
	list_of_intervals = mode_history[1:]
	number_df = 0
	for interval in list_of_intervals:
		base_timeframe = str(number_df)
		data_base_name = f'history_data_walk_forward_{symbol}_{base_timeframe}'
		data_get_df = get_df(data_base_name=data_base_name)

		work_report = data_get_df[0]
		data_frame_var = data_get_df[1]
		list_of_dataframes.append(data_frame_var)
		number_df += 1

	name_strategy = 'STANDART_1.0'
	name_gi = ['STANDART', 'STATIC_LR', mode_history, fees]

	data_frame = strategies.trading_strategy(list_of_dataframes, name_strategy, name_gi)

	return data_frame