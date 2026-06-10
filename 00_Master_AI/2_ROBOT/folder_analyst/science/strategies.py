import numpy as np
import pandas as pd
import os
import sys
import pandas_ta as pd_ta
import ta
from datetime import datetime, timedelta, timezone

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
		def make_trading_signals(row):
			if (
					(row['trend_old'] != row['trend'])
					and
					not(row['trend'] in [-2, -1, 2])
				):
				signal = -1

			elif (row['trend'] == -2):
				if ( row['indicator_class_t'] == -1 ):
					signal = -1
				elif ( row['indicator_class_t'] == 1):
					signal = 1
				else:
					signal = 0

			elif (row['trend'] == -1):
				if ( row['indicator_class_f'] == -1 ):
					signal = -1
				elif ( row['indicator_class_f'] == 1):
					signal = 1
				else:
					signal = 0

			elif (row['trend'] == 2):
				if ( row['indicator_class_c'] == -1 ):
					signal = -1
				elif ( row['indicator_class_c'] == 1):
					signal = 1
				else:
					signal = 0

			else:
				signal = 0

			return signal

		for i in range(local_grid_divided+1):
			window_number_1 = int(10*grid_v_adaptation_number[i])
			window_number_2 = int(5*grid_v_adaptation_number[i])
			window_number_4 = int(2.5*grid_v_adaptation_number[i])
			window_number_5 = int(1*grid_v_adaptation_number[i])

			dataframe['g_trend_ma_1'] = dataframe['close'].rolling(window=window_number_2).mean()
			dataframe['g_trend_ma_2'] = dataframe['close'].rolling(window=window_number_1).mean()
			dataframe['ADX_tfc'] = ta.trend.adx(dataframe['high'], dataframe['low'], dataframe['close'], window=window_number_4)
			dataframe['ADX_Pos'] = ta.trend.adx_pos(dataframe['high'], dataframe['low'], dataframe['close'], window=window_number_4)
			dataframe['ADX_Neg'] = ta.trend.adx_neg(dataframe['high'], dataframe['low'], dataframe['close'], window=window_number_4)
			dataframe['ADX_tfc_old'] = dataframe['ADX_tfc'].shift(1)

			dataframe['trend'] = np.select(
				[
					(dataframe['g_trend_ma_1'] > dataframe['g_trend_ma_2']) & (dataframe['ADX_tfc_old'] < dataframe['ADX_tfc']) & (dataframe['ADX_Pos'] > dataframe['ADX_Neg']),
					(dataframe['g_trend_ma_1'] > dataframe['g_trend_ma_2']) & (dataframe['ADX_tfc_old'] > dataframe['ADX_tfc']) & (dataframe['ADX_Pos'] > dataframe['ADX_Neg']),
					(dataframe['g_trend_ma_1'] > dataframe['g_trend_ma_2']) & (dataframe['ADX_tfc_old'] < dataframe['ADX_tfc']) & (dataframe['ADX_Pos'] < dataframe['ADX_Neg']),
				],
				[-2, -1, 2], default=0
			)

			dataframe['trend_old'] = dataframe['trend'].shift(1)
			dataframe['high_old'] = dataframe['high'].shift(1)
			dataframe['low_old'] = dataframe['low'].shift(1)
			dataframe['close_old'] = dataframe['close'].shift(1)

			dataframe['ma_class_t'] = dataframe['close'].rolling(window=window_number_4).mean()
			dataframe['ma_class_c'] = dataframe['close'].rolling(window=window_number_2).mean()

			dataframe['diff_close'] = (dataframe['close'] - dataframe['close_old'])/dataframe['close_old']
			dataframe['adc'] = dataframe['diff_close'].rolling(window=window_number_5).mean()
			dataframe['sadc'] = dataframe['close_old']*(1 + dataframe['adc'])

			dataframe['typical_price'] = (dataframe['open'] + dataframe['high'] + dataframe['low'] + dataframe['close'])/4
			dataframe['typical_price_old'] = dataframe['typical_price'].shift(1)

			dataframe['buy_sadc'] = dataframe['close'] > dataframe['sadc']
			dataframe['sell_sadc'] = dataframe['close'] < dataframe['sadc']

			dataframe['buy_filter'] = dataframe['typical_price_old'] < dataframe['close']
			dataframe['sell_filter'] = dataframe['typical_price_old'] > dataframe['close']

			dataframe['indicator_class_t'] = np.select(
				[
					(dataframe['buy_sadc'] & dataframe['buy_filter']) & (dataframe['close'] > dataframe['ma_class_t']),
					(dataframe['sell_sadc'] & dataframe['sell_filter']) | (dataframe['close'] < dataframe['ma_class_t'])
				],
				[-1, 1], default=0
			)

			dataframe['indicator_class_f'] = np.select(
				[
					(dataframe['buy_sadc'] & dataframe['buy_filter']),
					(dataframe['sell_sadc'] & dataframe['sell_filter'])
				],
				[-1, 1], default=0
			)

			dataframe['indicator_class_c'] = np.select(
				[
					(dataframe['buy_sadc'] & dataframe['buy_filter']) & (dataframe['close'] < dataframe['ma_class_c']),
					(dataframe['sell_sadc'] & dataframe['sell_filter']) | (dataframe['close'] > dataframe['ma_class_c'])
				],
				[-1, 1], default=0
			)

			dataframe['primary_long_signal_' + str(i)] = dataframe.apply(make_trading_signals, axis=1)

			dataframe = dataframe.copy()

		return dataframe

	def super_extractor(original_dataframe, number_df, lenth_dfs, name_tf):
		list_for_extract = []
		for i in range(local_grid_divided+1):
			list_for_extract.append('primary_long_signal_' + str(i))

		full_columns = []
		selected_columns = original_dataframe[list_for_extract]
		full_columns.append(selected_columns)

		if (number_df == lenth_dfs-1):
			selected_columns = original_dataframe[['IRV', 'open', 'high', 'low', 'close']]
			full_columns.append(selected_columns)

		new_dataframe = pd.concat(full_columns, axis=1)
		json_for_rename = {word: ( word + '_' + str(name_tf) ) for word in list_for_extract}
		new_dataframe.rename(columns=json_for_rename, inplace=True)

		return new_dataframe

	def make_merge_indicators(dataframe, list_name_tf):
		def propagate(arr):
			arr = arr.copy()
			one_indices = np.where(arr == 1)[0]
			minus_one_indices = np.where(arr == -1)[0]
			for i in range(len(one_indices)):
				start = one_indices[i]
				end = next((idx for idx in minus_one_indices if idx > start), len(arr))
				arr[start:end] = 1
			return arr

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

		dataframe['long_signal'] = np.select(select_logic, select_out_long_signal, default = np.nan)
		dataframe['long_signal'] = propagate(dataframe['long_signal'])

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