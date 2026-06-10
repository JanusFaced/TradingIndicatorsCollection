import pandas as pd
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
import itertools
import os
import sys
import logging
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Input
from tensorflow.keras.layers import Dense
from tensorflow.keras.layers import Conv1D
from tensorflow.keras.layers import MaxPooling1D
from tensorflow.keras.layers import Conv2D
from tensorflow.keras.layers import MaxPooling2D
from tensorflow.keras.layers import Flatten
from tensorflow.keras.layers import LSTM
from tensorflow.keras.layers import Layer
from tensorflow.keras.layers import Dropout
from keras import backend as K

logger = logging.getLogger('Fortuna_Teller:custom_ta')

def Regression(data_frame, window, n_lenth, name_values, future, tr_ma, mode_1, epochs, cell_size, n_layer, type_model):
	def custom_degree_time(vector):
		result = [np.power(vector, d_var) for d_var in range(1, degree + 1)]		
		return result

	def custom_degree_auto(vector, local_degree):
		result = [vector.astype(float)**d_var for d_var in range(1, local_degree + 1)]
		return result

	def pre_fun(rolling_window):
		x_output_ones = [np.ones(window+1)]

		if (mode_2 == 'TIME'):
			y_output = (rolling_window.T)[0]
			x_output_time = [custom_degree_time(np.arange(window+1))]
			x_output_time = list(itertools.chain(*x_output_time))

		elif (mode_2 == 'AUTO'):
			y_output = (rolling_window.T)[0][1:]
			x_output_time = []
			for i in range(auto_window-1):
				x_output_time_v = [custom_degree_auto((rolling_window.T)[i+1], 1)]
				x_output_time_v = list(itertools.chain(*x_output_time_v))
				x_output_time += x_output_time_v

		x_output = x_output_ones + x_output_time
		x_output = np.array(x_output)
		x_output = np.vstack(x_output).T
		x_output_education = x_output[:-1]
		x_output_predict = x_output[-1:]
		theta = np.linalg.inv(x_output_education.T @ x_output_education) @ x_output_education.T @ y_output
		predict_y = x_output_predict @ theta
		return predict_y[0]

	def data_converter(crude_vector, start_dot_pl, start_vector_price):
		start_dot_pl = np.log(start_dot_pl)
		predict_line = crude_vector[-(future+1):]
		predict_line = predict_line + 1
		predict_line = np.array([start_dot_pl] + list(predict_line))
		predict_line = [np.prod(predict_line[:i]) for i in range(1, len(predict_line))]
		predict_line = np.exp(predict_line)
		predict_line = predict_line[1:]
		predict_line = ma_to_orig(predict_line, start_vector_price)
		return predict_line

	def ma_to_orig(predict_line, start_vector_price):
		new_predict_line = []
		for ma_value in predict_line:
			start_vector_price = start_vector_price[-(tr_ma-1):]
			price_value = ma_value * (len(start_vector_price) + 1) - np.sum(start_vector_price)
			new_predict_line.append(price_value)
			start_vector_price = np.append(start_vector_price, price_value)
		predict_line = new_predict_line
		return predict_line

	degree = n_lenth
	puck_modes = type_model.split('_')
	mode_1 = puck_modes[1]
	mode_2 = puck_modes[2]

	if (mode_1 == 'STATIC'):
		data_frame['TR_MA'] = data_frame[name_values].rolling(window=tr_ma).mean()
		data_frame['bc'] = np.log(data_frame['TR_MA'])
		data_frame['bc_old'] = data_frame['bc'].shift(1)
		data_frame['bc_diff'] = (data_frame['bc_old'] - data_frame['bc'])/data_frame['bc_old']
		shifter = 0.5
		data_frame['base_series'] = data_frame['bc_diff'] + shifter
		min_value_norm = data_frame['base_series'].min()
		max_value_norm = data_frame['base_series'].max()
		data_frame['base_series'] = (data_frame['base_series'] - min_value_norm)/(max_value_norm - min_value_norm)

	elif (mode_1 == 'DINAMIC'):
		data_frame['base_series'] = data_frame[name_values].rolling(window=tr_ma).mean()

	if (mode_2 == 'TIME'):
		input_vector = np.array(data_frame['base_series'])[-window:]
		for i in range(future):
			input_data = np.array([input_vector[-window:]]).T
			output_value = pre_fun(input_data)
			input_vector = np.append(input_vector, output_value)

	elif (mode_2 == 'AUTO'):
		auto_window = degree
		input_vector = []
		for shift in range(auto_window):
			sub_vector = np.array(data_frame['base_series'].shift(shift))[-(window+1):]
			input_vector.append(sub_vector)

		for i in range(future):
			input_data = np.array([sub[-(window+1):] for sub in input_vector]).T
			output_value = pre_fun(input_data)
			
			for i in range(auto_window-1):
				if i == 0:
					input_vector[i] = np.append(input_vector[i], output_value)

				else:
					input_vector[i] = np.append(input_vector[i], input_vector[i-1][-1])

		input_vector = input_vector[0]

	if (mode_1 == 'STATIC'):
		final_vector = input_vector
		start_dot_pl = np.array(data_frame['TR_MA'])[-1]
		start_vector_price = np.array(data_frame[name_values])
		final_vector = final_vector*(max_value_norm - min_value_norm) + min_value_norm
		final_vector = final_vector - shifter
		predict_line = data_converter(final_vector, start_dot_pl, start_vector_price)

	elif (mode_1 == 'DINAMIC'):
		predict_line = input_vector[-future:]
		start_vector_price = np.array(data_frame[name_values])
		predict_line = ma_to_orig(predict_line, start_vector_price)

	return predict_line

def ARIMA(data_frame, window, n_lenth, name_values, future, tr_ma, mode_1, epochs, cell_size, n_layer, type_model):
	def custom_degree_time(vector):
		result = [np.power(vector, d_var) for d_var in range(1, n_lenth + 1)]		
		return result

	def custom_degree_auto(vector, local_degree):
		result = [vector.astype(float)**d_var for d_var in range(1, local_degree + 1)]
		return result

	def pre_fun(rolling_window):
		x_output_ones = [np.ones(window+1)]
		y_output = (rolling_window.T)[0][1:]
		x_output_time = []
		for i in range(auto_window-1):
			x_output_time_v = [custom_degree_auto((rolling_window.T)[i+1], 1)]
			x_output_time_v = list(itertools.chain(*x_output_time_v))
			x_output_time += x_output_time_v
		x_output = x_output_ones + x_output_time
		x_output = np.array(x_output)
		x_output = np.vstack(x_output).T
		x_output_education = x_output[:-1]
		x_output_predict = x_output[-1:]
		theta = np.linalg.inv(x_output_education.T @ x_output_education) @ x_output_education.T @ y_output
		predict_y = x_output_predict @ theta
		return predict_y[0]

	def data_converter(crude_vector, start_dot_pl, start_vector_price):
		start_dot_pl = np.log(start_dot_pl)
		predict_line = crude_vector[-(future+1):]
		predict_line = predict_line + 1
		predict_line = np.array([start_dot_pl] + list(predict_line))
		predict_line = [np.prod(predict_line[:i]) for i in range(1, len(predict_line))]
		predict_line = np.exp(predict_line)
		predict_line = predict_line[1:]
		new_predict_line = []
		for ma_value in predict_line:
			start_vector_price = start_vector_price[-(tr_ma-1):]
			price_value = ma_value * (len(start_vector_price) + 1) - np.sum(start_vector_price)
			new_predict_line.append(price_value)
			start_vector_price = np.append(start_vector_price, price_value)
		predict_line = new_predict_line
		return predict_line

	data_frame['TR_MA'] = data_frame[name_values].rolling(window=tr_ma).mean()
	data_frame['bc'] = np.log(data_frame['TR_MA'])
	data_frame['bc_old'] = data_frame['bc'].shift(1)
	data_frame['bc_diff'] = (data_frame['bc_old'] - data_frame['bc'])/data_frame['bc_old']
	shifter = 0.5
	data_frame['base_series'] = data_frame['bc_diff'] + shifter

	auto_window = n_lenth
	input_vector = []
	for shift in range(auto_window):
		sub_vector = np.array(data_frame['base_series'].shift(shift))[-(window+1):]
		min_value_norm = sub_vector.min()
		max_value_norm = sub_vector.max()
		sub_vector = (sub_vector - min_value_norm)/(max_value_norm - min_value_norm)
		input_vector.append(sub_vector)

	for j in range(future+1):
		input_data = np.array([sub[-(window+1):] for sub in input_vector]).T
		output_value = pre_fun(input_data)
		for i in range(auto_window-1):
			if i == 0:
				input_vector[i] = np.append(input_vector[i], output_value)
			else:
				input_vector[i] = np.append(input_vector[i], input_vector[i-1][-1])

	final_vector = input_vector[0]
	start_dot_pl = np.array(data_frame['TR_MA'])[-1]
	start_vector_price = np.array(data_frame[name_values])
	final_vector = final_vector*(max_value_norm - min_value_norm) + min_value_norm
	final_vector = final_vector - shifter
	predict_line = data_converter(final_vector, start_dot_pl, start_vector_price)

	return predict_line

def one_D_models(data_frame, window, n_lenth, name_values, future, tr_ma, mode_1, epochs, cell_size, n_layer, type_model):
	def create_model_DNN():
		hidden = 64
		v_dropout = 0.2
		model = Sequential()
		model.add(Input(shape=(n_lenth,)))
		for layer in range(n_layer):
			model.add(Dense(hidden, activation='relu'))
			model.add(Dropout(v_dropout))
		model.add(Dense(1, activation='sigmoid'))
		model.compile(loss='mse', optimizer='adam')
		return model

	def create_model_CNN_1D():
		filters = 32
		hidden = 32
		kernel = 2
		v_dropout = 0.2
		model = Sequential()
		model.add(Input(shape=(n_lenth, 1)))
		for layer in range(n_layer):
			model.add(Conv1D(filters=filters, kernel_size=kernel, activation='relu', padding='same'))
			model.add(MaxPooling1D(pool_size=kernel))
		model.add(Flatten())
		model.add(Dropout(v_dropout))
		model.add(Dense(hidden, activation='relu'))
		model.add(Dropout(v_dropout))
		model.add(Dense(1, activation='sigmoid'))
		model.compile(loss='mse', optimizer='adam')
		return model

	def pre_fun(list_of_rolling_window, day):
		if day == 0:
			y_output = list_of_rolling_window[0]
			x_output_education = list_of_rolling_window[1][:-1]
		x_output_predict = list_of_rolling_window[1][-1:]
		if day == 0:
			model.set_weights(default_weights)
			model.fit(x_output_education, y_output, epochs=epochs, batch_size=4)
		predict_y = model.predict(x_output_predict)
		predict_y = float(predict_y[0][0])
		K.clear_session()
		logger.info(f'day = {day} | predict_y = {predict_y}')
		return predict_y

	def data_converter(crude_vector, start_dot_pl, start_vector_price):
		start_dot_pl = np.log(start_dot_pl)
		predict_line = crude_vector[-(future+1):]
		predict_line = predict_line + 1
		predict_line = np.array([start_dot_pl] + list(predict_line))
		predict_line = [np.prod(predict_line[:i]) for i in range(1, len(predict_line))]
		predict_line = np.exp(predict_line)
		predict_line = predict_line[1:]
		new_predict_line = []
		for ma_value in predict_line:
			start_vector_price = start_vector_price[-(tr_ma-1):]
			price_value = ma_value * (len(start_vector_price) + 1) - np.sum(start_vector_price)
			new_predict_line.append(price_value)
			start_vector_price = np.append(start_vector_price, price_value)
		predict_line = new_predict_line
		return predict_line

	if type_model == 'DNN':
		model = create_model_DNN()
	elif type_model == 'CNN_1D':
		model = create_model_CNN_1D()
	default_weights = model.get_weights()

	data_frame['TR_MA'] = data_frame[name_values].rolling(window=tr_ma).mean()
	data_frame['bc'] = np.log(data_frame['TR_MA'])
	data_frame['bc_old'] = data_frame['bc'].shift(1)
	data_frame['bc_diff'] = (data_frame['bc_old'] - data_frame['bc'])/data_frame['bc_old']
	shifter = 0.5
	data_frame['base_series'] = data_frame['bc_diff'] + shifter
	base_cut = -(window + n_lenth)
	full_array = np.array(data_frame['base_series'])[base_cut:]
	min_value_norm = full_array.min()
	max_value_norm = full_array.max()
	full_array = (full_array - min_value_norm)/(max_value_norm - min_value_norm)

	for day in range(future+1):
		full_array = full_array[base_cut:]
		sliding_input_data = np.lib.stride_tricks.sliding_window_view(full_array, window_shape=n_lenth)
		sliding_output_data = sliding_input_data[:, -1:]
		sliding_output_data = sliding_output_data[-len(sliding_input_data)+1:]
		list_of_input_vector = [
			sliding_output_data[-(window-1):],
			sliding_input_data[-window:]
		]

		output_value = pre_fun(list_of_input_vector, day)
		full_array = np.append(full_array, output_value)

	final_vector = full_array[-(window+1):]
	start_dot_pl = np.array(data_frame['TR_MA'])[-1]
	start_vector_price = np.array(data_frame[name_values])
	final_vector = final_vector*(max_value_norm - min_value_norm) + min_value_norm
	final_vector = final_vector - shifter
	predict_line = data_converter(final_vector, start_dot_pl, start_vector_price)

	return predict_line

def two_D_models(data_frame, window, n_lenth, name_values, future, tr_ma, mode_1, epochs, cell_size, n_layer, type_model):
	def create_model_CNN_2D():
		filters = 32
		hidden = 64
		kernel = 2
		v_dropout = 0.2
		model = Sequential()
		model.add(Input(shape=(n_lenth, cell_size, 1)))
		for layer in range(n_layer):
			model.add(Conv2D(filters=filters, kernel_size=(kernel, kernel), activation='relu', padding='same'))
			model.add(MaxPooling2D(pool_size=(kernel, kernel)))
		model.add(Flatten())
		model.add(Dropout(v_dropout))
		model.add(Dense(hidden, activation='relu'))
		model.add(Dropout(v_dropout))
		model.add(Dense(1, activation='sigmoid'))
		model.compile(optimizer='adam', loss='mse')
		return model

	def create_model_LSTM():
		hidden = 64
		v_dropout = 0.2
		shape_value = n_lenth-1
		model = Sequential()
		model.add(Input(shape=(shape_value, cell_size)))
		for layer in range(n_layer):
			if layer == n_layer-1:
				R_S = False
			else:
				R_S = True
			model.add(LSTM(units=hidden, return_sequences=R_S, activation='relu'))
			model.add(Dropout(v_dropout))
		model.add(Dense(1, activation='sigmoid'))
		model.compile(loss='mse', optimizer='adam')
		return model

	def pre_fun(list_of_rolling_window, day):
		if day == 0:
			y_output = list_of_rolling_window[0]
			x_output_education = list_of_rolling_window[1][:-1]
		x_output_predict = list_of_rolling_window[1][-1:]
		if day == 0:
			model.set_weights(default_weights)
			model.fit(x_output_education, y_output, epochs=epochs, batch_size=4)
		predict_y = model.predict(x_output_predict)
		predict_y = float(predict_y[0][0])
		K.clear_session()
		logger.info(f'day = {day} | predict_y = {predict_y}')
		return predict_y

	def data_converter(crude_vector, start_dot_pl, start_vector_price):
		start_dot_pl = np.log(start_dot_pl)
		predict_line = crude_vector[-(future+1):]
		predict_line = predict_line + 1
		predict_line = np.array([start_dot_pl] + list(predict_line))
		predict_line = [np.prod(predict_line[:i]) for i in range(1, len(predict_line))]
		predict_line = np.exp(predict_line)
		predict_line = predict_line[1:]
		new_predict_line = []
		for ma_value in predict_line:
			start_vector_price = start_vector_price[-(tr_ma-1):]
			price_value = ma_value * (len(start_vector_price) + 1) - np.sum(start_vector_price)
			new_predict_line.append(price_value)
			start_vector_price = np.append(start_vector_price, price_value)
		predict_line = new_predict_line
		return predict_line

	if type_model == 'CNN_2D':
		model = create_model_CNN_2D()
	elif type_model == 'LSTM':
		model = create_model_LSTM()
	default_weights = model.get_weights()

	data_frame['TR_MA'] = data_frame[name_values].rolling(window=tr_ma).mean()
	data_frame['bc'] = np.log(data_frame['TR_MA'])
	data_frame['bc_old'] = data_frame['bc'].shift(1)
	data_frame['bc_diff'] = (data_frame['bc_old'] - data_frame['bc'])/data_frame['bc_old']
	shifter = 0.5
	data_frame['base_series'] = data_frame['bc_diff'] + shifter
	base_cut = -(window + n_lenth - 2 + (cell_size - 1))
	full_array = np.array(data_frame['base_series'])[base_cut:]
	min_value_norm = full_array.min()
	max_value_norm = full_array.max()
	full_array = (full_array - min_value_norm)/(max_value_norm - min_value_norm)

	for day in range(future+1):
		full_array = full_array[base_cut:]
		sliding_input_data = np.lib.stride_tricks.sliding_window_view(full_array, window_shape=cell_size)
		sliding_output_data = sliding_input_data[:, -1:]
		sliding_input_data = np.array([sliding_input_data[i-n_lenth:i] for i in range(n_lenth, len(sliding_input_data)+1)])
		sliding_output_data = sliding_output_data[-len(sliding_input_data)+1:]
		list_of_input_vector = [
			sliding_output_data[-(window-1):],
			sliding_input_data[-window:]
		]

		output_value = pre_fun(list_of_input_vector, day)
		full_array = np.append(full_array, output_value)

	final_vector = full_array[-(window+1):]
	start_dot_pl = np.array(data_frame['TR_MA'])[-1]
	start_vector_price = np.array(data_frame[name_values])
	final_vector = final_vector*(max_value_norm - min_value_norm) + min_value_norm
	final_vector = final_vector - shifter
	predict_line = data_converter(final_vector, start_dot_pl, start_vector_price)

	return predict_line