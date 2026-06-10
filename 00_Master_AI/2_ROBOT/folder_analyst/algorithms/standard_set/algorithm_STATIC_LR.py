import numpy as np
import pandas as pd
import os
import sys
from sqlalchemy import create_engine
from science import strategies
import logging

logger = logging.getLogger('robot:analyst:algorithm')

def cooking_data(receive_list):
	symbol = receive_list['symbol']
	mode_history = receive_list['mode_history']
	fees = receive_list['fees']

	engine = create_engine(os.environ['WAY_TO_DB_ROBOT'])

	list_of_dataframes = []
	list_of_intervals = mode_history[1:]
	number_df = 0
	for interval in list_of_intervals:
		data_base_name = symbol + '_' + interval
		data_frame_var = pd.read_sql(data_base_name, engine)
		logger.info(data_base_name)
		list_of_dataframes.append(data_frame_var)
		number_df += 1

	name_strategy = 'STANDART_1.0'
	name_gi = ['STANDART', 'STATIC_LR', mode_history, fees]
	data_frame = strategies.trading_strategy(list_of_dataframes, name_strategy, name_gi)

	return data_frame
