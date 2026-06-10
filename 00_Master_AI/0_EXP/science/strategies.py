import numpy as np
import pandas as pd
import os
import sys
import pandas_ta as pd_ta
import ta
import matplotlib.pyplot as plt
from science import custom_ta
from datetime import datetime, timedelta, timezone
import logging
import make_logger

make_logger.make()
logger = logging.getLogger('strategies')

def trading_strategy(list_of_dataframes, name_strategy, name_gi):
	def downloader(list_of_dataframes):
		number_df = 0
		for dataframe in list_of_dataframes:
			dataframe.set_index('datetime', inplace=True)
			list_of_dataframes[number_df] = dataframe
			number_df += 1
		return list_of_dataframes

	def merger(list_of_dataframes, m_h):
		dataframe = list_of_dataframes[-1].reset_index()
		for i in range(len(list_of_dataframes)-2, -1,-1):
			dataframe = pd.merge_asof(
				dataframe,
				list_of_dataframes[i].reset_index(),
				on='datetime',
				direction='backward'
			)

		return dataframe

	def make_irv_index(dataframe):
		dataframe['h_irv_dc'] = dataframe['high'].rolling(window=window_irv).max()
		dataframe['l_irv_dc'] = dataframe['low'].rolling(window=window_irv).min()
		dataframe['irv_dc'] = (dataframe['h_irv_dc'] - dataframe['l_irv_dc'])/dataframe['l_irv_dc']
		dataframe['IRV'] = 100*dataframe['irv_dc'].rolling(window=window_irv).mean()
		return dataframe

	def make_indicators(dataframe):

		for i in range(local_grid_divided+1):
			window_number_1 = int(5*grid_v_adaptation_number[i])
			window_number_2 = int(2.5*grid_v_adaptation_number[i])
			window_number_3 = int(1*grid_v_adaptation_number[i])

			future_days = 1
			min_votes = 1.00
			education_public = window_number_2

			list_of_models = [
				{'education': education_public, 'lags': 1, 'fragmentation': 2, 'name_value': 'close'},
				{'education': education_public, 'lags': 1, 'fragmentation': 4, 'name_value': 'close'},
				{'education': education_public, 'lags': 1, 'fragmentation': 6, 'name_value': 'close'},
				{'education': education_public, 'lags': 2, 'fragmentation': 2, 'name_value': 'close'},
				{'education': education_public, 'lags': 3, 'fragmentation': 2, 'name_value': 'close'},
				{'education': education_public, 'lags': 4, 'fragmentation': 2, 'name_value': 'close'},
			]

			dataframe['class_buy'] = 0
			dataframe['class_sell'] = 0
			for model_puck in list_of_models:
				
				education = model_puck['education']
				lags = model_puck['lags']
				fragmentation = model_puck['fragmentation']
				name_value = model_puck['name_value']

				dataframe['model_roc'] = custom_ta.markov_chains(
					dataframe,
					name_value=name_value,
					education=education,
					amount_lags=lags,
					fragmentation=fragmentation,
					future=future_days,
					chunk_size=1024,
				)
				
				dataframe['base_roc'] = dataframe[name_value]/dataframe[name_value].shift(future_days) - 1
				dataframe['model_roc'] = dataframe['model_roc'].shift(future_days) - dataframe['base_roc']

				dataframe['class_sell'] = np.select(
						[dataframe['model_roc'] > 0],
						[dataframe['class_sell'] + 1],
						default=dataframe['class_sell']
					)

				dataframe['class_buy'] = np.select(
						[dataframe['model_roc'] < 0],
						[dataframe['class_buy'] + 1],
						default=dataframe['class_buy']
					)

			dataframe['class_buy'] = dataframe['class_buy']/(dataframe['class_buy'] + dataframe['class_sell'])
			dataframe['class_sell'] = dataframe['class_sell']/(dataframe['class_buy'] + dataframe['class_sell'])

			dataframe['BUY'] = dataframe['class_buy'] >= min_votes
			dataframe['SELL'] = dataframe['class_sell'] >= min_votes

			dataframe['primary_long_signal_' + str(i)] = np.select(
				[
					dataframe['BUY'],
					dataframe['SELL']
				],
				[-1, 1], default=0
			)

			dataframe = dataframe.copy()
			logger.info(f' > Made make_trading_signals for sub-dataframe #{i}')

		return dataframe

	def super_extractor(original_dataframe, number_df, lenth_dfs, name_tf):
		list_for_extract = []
		for i in range(local_grid_divided+1):
			list_for_extract.append('primary_long_signal_' + str(i))

		full_columns = []
		selected_columns = original_dataframe[list_for_extract]
		full_columns.append(selected_columns)

		if (number_df == lenth_dfs-1):
			selected_columns = original_dataframe[['IRV', 'open', 'high', 'low', 'close', 'volume']]
			full_columns.append(selected_columns)

		new_dataframe = pd.concat(full_columns, axis=1)
		json_for_rename = {word: ( word + '_' + str(name_tf) ) for word in list_for_extract}
		new_dataframe.rename(columns=json_for_rename, inplace=True)

		return new_dataframe

	def make_merge_indicators(dataframe, list_name_tf):

		list_of_timeframes = ['1d', '12h', '6h', '4h', '2h', '1h', '30m', '15m', '8m', '4m', '2m', '1m']
		number_indicator = 0
		number_tf = 0
		max_number_ind = len(grid_v_adaptation_number)-1

		select_logic = []
		select_out_long_signal = []
		for i in range(1, len(grid_v_adaptation_irv)):
			name_tf = list_of_timeframes[number_tf]

			if (name_tf in list_name_tf):
				select_logic.append( (grid_v_adaptation_irv[i-1] < dataframe['IRV']) & (dataframe['IRV'] < grid_v_adaptation_irv[i]) )
				select_out_long_signal.append(dataframe['primary_long_signal_' + str(number_indicator) + '_' + name_tf])

			if (number_indicator < max_number_ind):
				number_indicator += 1
			
			else:
				number_indicator = 0
				number_tf += 1

		logger.info('START merge signals!')
		dataframe['long_signal'] = np.select(select_logic, select_out_long_signal, default = np.nan)
		logger.info('END merge signals!')

		logger.info('START propagate signals!')
		dataframe['long_signal'] = custom_ta.propagate(dataframe['long_signal'])
		logger.info('END propagate signals!')

		return dataframe

	type_gi = name_gi[0]
	name_ind = name_gi[1]
	mode_history = name_gi[2]
	fees = name_gi[3]

	grid_v_adaptation_number = [28, 26, 24, 22, 20, 18, 16]

	window_irv = 100
	global_grid_divided = 12
	local_grid_divided = 6
	value_grid = global_grid_divided*local_grid_divided - 1

	start_grid_v_adaptation_irv = 0
	adaptation_irv_range = 90
	step_grid_v_adaptation_irv = adaptation_irv_range/value_grid

	grid_v_adaptation_irv = []
	for i in range( value_grid ):
		grid_v_adaptation_irv.append(start_grid_v_adaptation_irv + i*step_grid_v_adaptation_irv)

	list_of_dataframes = downloader(list_of_dataframes)
	
	for i in range(len(list_of_dataframes)):
		if ( i == ( len(list_of_dataframes)-1 ) ):
			list_of_dataframes[i] = make_irv_index(list_of_dataframes[i])
		list_of_dataframes[i] = make_indicators(list_of_dataframes[i])
		logger.info(f'Made make_indicators for dataframe #{i}')

	list_name_tf = mode_history[1:]
	for i in range(len(list_of_dataframes)):
		list_of_dataframes[i] = super_extractor(
			list_of_dataframes[i],
			number_df=i,
			lenth_dfs=len(list_of_dataframes),
			name_tf=list_name_tf[i]
		)
	
	data_frame = merger(list_of_dataframes, mode_history)
	data_frame = make_merge_indicators(data_frame, list_name_tf)

	return data_frame