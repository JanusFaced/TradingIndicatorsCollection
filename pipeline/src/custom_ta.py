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
import pyopencl as cl

logger = logging.getLogger('Fortuna_Teller:custom_ta')

def get_best_platform():
	platforms = cl.get_platforms()
	best_platform = None
	max_devices = 0
	
	for platform in platforms:
		devices = platform.get_devices(device_type=cl.device_type.GPU)
		if len(devices) > max_devices:
			max_devices = len(devices)
			best_platform = platform
	
	return best_platform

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

'''
def ARIMA_CL(data_frame, window, n_lenth, name_values, future, tr_ma, chunk_size, shifter, ridge_lambda):
	def cook_data():
		data_frame['TR_MA'] = data_frame[name_values].rolling(window=tr_ma).mean()
		data_frame['bc'] = np.log(data_frame['TR_MA'])
		data_frame['bc_old'] = data_frame['bc'].shift(1)
		data_frame['bc_diff'] = (data_frame['bc'] - data_frame['bc_old'])/data_frame['bc_old']
		data_frame['base_series'] = data_frame['bc_diff'] + shifter
		max_value_norm = data_frame['base_series'].max()
		min_value_norm = data_frame['base_series'].min()
		data_frame['base_series'] = (data_frame['base_series'] - min_value_norm)/(max_value_norm - min_value_norm)
		a_array = np.array(data_frame['base_series'])
		list_of_TR_MA = np.lib.stride_tricks.sliding_window_view(data_frame['TR_MA'], window_shape=window)
		list_of_TR_MA = np.array([x[-1] for x in list_of_TR_MA])
		list_of_price_vector = np.lib.stride_tricks.sliding_window_view(data_frame[name_values], window_shape=window)
		list_of_price_vector = np.array([x[-(tr_ma-1):] for x in list_of_price_vector])
		return a_array, list_of_TR_MA, list_of_price_vector, max_value_norm, min_value_norm

	def model_arima():
		file_path = str(Path(os.environ['WAY_TO_OPENCL_CODE']) / 'model_arima.cl')
		with open(file_path, "r") as kernel_file:
			kernel_code = kernel_file.read()
		program = cl.Program(context, kernel_code).build()

		full_close_vector = np.array(a_array, dtype=np.float32)

		list_of_vector_of_predict_lines = []
		step = 0
		end_msg = False

		while True:
			start_id = step*step_size
			end_id = (step + 1)*step_size

			if ( end_id < len(full_close_vector)):
				pass
			else:
				end_msg = True
				end_id = len(full_close_vector)-1

			if start_id < end_id:
				pass
			else:
				break

			close_vector = full_close_vector[start_id:end_id].copy()

			len_inside_vector_plus = len_inside_vector + 2

			len_close_vector = len(close_vector)
			num_windows = len_close_vector - len_inside_vector_plus - len_puck_vectors + 1

			x_edu_shape = (num_windows, len_puck_vectors, len_inside_vector_plus)
			x_edu = np.zeros(np.prod(x_edu_shape), dtype=np.float32)

			y_edu_shape = (num_windows, len_puck_vectors)
			y_edu = np.zeros(np.prod(y_edu_shape), dtype=np.float32)

			x_pre_shape = (num_windows, 1, len_inside_vector_plus)
			x_pre = np.zeros(np.prod(x_pre_shape), dtype=np.float32)

			x_trans_shape = (num_windows, len_inside_vector_plus, len_puck_vectors)
			x_trans = np.zeros(np.prod(x_trans_shape), dtype=np.float32)

			x_t_x_shape = (num_windows, len_inside_vector_plus, len_inside_vector_plus)
			x_t_x = np.zeros(np.prod(x_t_x_shape), dtype=np.float32)

			ridge_matrix_shape = (num_windows, len_inside_vector_plus, len_inside_vector_plus)
			ridge_matrix = np.zeros(np.prod(ridge_matrix_shape), dtype=np.float32)

			x_t_x_inv_shape = (num_windows, len_inside_vector_plus, len_inside_vector_plus)
			x_t_x_inv = np.zeros(np.prod(x_t_x_inv_shape), dtype=np.float32)

			x_t_x_inv_x_t_shape = (num_windows, len_inside_vector_plus, len_puck_vectors)
			x_t_x_inv_x_t = np.zeros(np.prod(x_t_x_inv_x_t_shape), dtype=np.float32)

			models_shape = (num_windows, len_inside_vector_plus)
			models = np.zeros(np.prod(models_shape), dtype=np.float32)

			vector_of_predict_lines_shape = (num_windows, future)
			vector_of_predict_lines = np.zeros(np.prod(vector_of_predict_lines_shape), dtype=np.float32)

			mf = cl.mem_flags

			close_vector_buf = cl.Buffer(context, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=close_vector)
			x_edu_buf = cl.Buffer(context, mf.READ_WRITE, x_edu.nbytes)
			y_edu_buf = cl.Buffer(context, mf.READ_WRITE, y_edu.nbytes)
			x_pre_buf = cl.Buffer(context, mf.READ_WRITE, x_pre.nbytes)
			x_trans_buf = cl.Buffer(context, mf.READ_WRITE, x_trans.nbytes)
			x_t_x_buf = cl.Buffer(context, mf.READ_WRITE, x_t_x.nbytes)
			ridge_matrix_buf = cl.Buffer(context, mf.READ_WRITE, ridge_matrix.nbytes)
			x_t_x_inv_buf = cl.Buffer(context, mf.READ_WRITE, x_t_x_inv.nbytes)
			x_t_x_inv_x_t_buf = cl.Buffer(context, mf.READ_WRITE, x_t_x_inv_x_t.nbytes)
			models_buf = cl.Buffer(context, mf.READ_WRITE, models.nbytes)
			vector_of_predict_lines_buf = cl.Buffer(context, mf.READ_WRITE, vector_of_predict_lines.nbytes)

			kernel = program.model_arima
			kernel.set_args(
				close_vector_buf,
				x_edu_buf,
				y_edu_buf,
				x_pre_buf,
				x_trans_buf,
				x_t_x_buf,
				ridge_matrix_buf,
				x_t_x_inv_buf,
				x_t_x_inv_x_t_buf,
				models_buf,
				vector_of_predict_lines_buf,
				np.int32(len_inside_vector_plus),
				np.int32(len_puck_vectors),
				np.int32(future),
				np.int32(num_windows),
				np.float32(ridge_lambda)
			)
			global_size = (num_windows,)
			cl.enqueue_nd_range_kernel(queue, kernel, global_size, None)
			queue.finish()
			step += 1
			
			cl.enqueue_copy(queue, vector_of_predict_lines, vector_of_predict_lines_buf)
			vector_of_predict_lines = vector_of_predict_lines.reshape(vector_of_predict_lines_shape)
			list_of_vector_of_predict_lines.append(vector_of_predict_lines)

			if end_msg:
				break

		merge_vector_of_predict_lines = np.vstack(list_of_vector_of_predict_lines)

		return merge_vector_of_predict_lines

	def data_converter():
		file_path = str(Path(os.environ['WAY_TO_OPENCL_CODE']) / 'data_converter.cl')
		with open(file_path, "r") as kernel_file:
			kernel_code = kernel_file.read()
		program = cl.Program(context, kernel_code).build()

		full_outside_input_vector = np.array(outside_input_vector, dtype=np.float32)
		full_list_of_TR_MA = np.array(list_of_TR_MA, dtype=np.float32)
		full_list_of_price_vector = np.array(list_of_price_vector, dtype=np.float32)

		list_of_matrix_of_data = []
		step = 0
		end_msg = False

		while True:

			start_id = step*step_size
			end_id = (step + 1)*step_size

			if ( end_id < len(full_outside_input_vector)):
				pass
			else:
				end_msg = True
				end_id = len(full_outside_input_vector)-1

			if start_id < end_id:
				pass
			else:
				break

			sub_outside_input_vector = full_outside_input_vector[start_id:end_id].copy()
			sub_outside_input_vector_shape = sub_outside_input_vector.shape

			sub_list_of_TR_MA = full_list_of_TR_MA[start_id:end_id].copy()
			sub_list_of_TR_MA_shape = sub_list_of_TR_MA.shape

			sub_list_of_price_vector = full_list_of_price_vector[start_id:end_id].copy()
			sub_list_of_price_vector_shape = sub_list_of_price_vector.shape

			num_windows = len(sub_outside_input_vector)
			input_vector_w = len(sub_outside_input_vector[0])
			price_vector_w = len(sub_list_of_price_vector[0])
			input_vector_plus_w = len(sub_outside_input_vector[0])+1
			matrix_of_data_w = 3

			sub_outside_input_vector_plus_shape = (num_windows, input_vector_plus_w)
			sub_outside_input_vector_plus = np.zeros(np.prod(sub_outside_input_vector_plus_shape), dtype=np.float32)

			sub_end_input_vector_shape = (num_windows, input_vector_w)
			sub_end_input_vector = np.zeros(np.prod(sub_end_input_vector_shape), dtype=np.float32)

			matrix_of_data_shape = (num_windows, matrix_of_data_w)
			matrix_of_data = np.zeros(np.prod(matrix_of_data_shape), dtype=np.float32)

			mf = cl.mem_flags

			sub_outside_input_vector_buf = cl.Buffer(context, mf.READ_WRITE | mf.COPY_HOST_PTR, hostbuf=sub_outside_input_vector.flatten())
			sub_list_of_TR_MA_buf = cl.Buffer(context, mf.READ_WRITE | mf.COPY_HOST_PTR, hostbuf=sub_list_of_TR_MA.flatten())
			sub_list_of_price_vector_buf = cl.Buffer(context, mf.READ_WRITE | mf.COPY_HOST_PTR, hostbuf=sub_list_of_price_vector.flatten())
			sub_outside_input_vector_plus_buf = cl.Buffer(context, mf.READ_WRITE, sub_outside_input_vector_plus.nbytes)
			sub_end_input_vector_buf = cl.Buffer(context, mf.READ_WRITE, sub_end_input_vector.nbytes)
			matrix_of_data_buf = cl.Buffer(context, mf.READ_WRITE, matrix_of_data.nbytes)

			kernel = program.data_converter
			kernel.set_args(
				sub_outside_input_vector_buf,
				sub_list_of_TR_MA_buf,
				sub_list_of_price_vector_buf,
				sub_outside_input_vector_plus_buf,
				sub_end_input_vector_buf,
				matrix_of_data_buf,
				np.int32(input_vector_w),
				np.int32(price_vector_w),
				np.int32(input_vector_plus_w),
				np.int32(matrix_of_data_w),
				np.float32(max_value_norm),
				np.float32(min_value_norm),
				np.float32(shifter),
				np.int32(num_windows)
			)
			global_size = (num_windows,)
			cl.enqueue_nd_range_kernel(queue, kernel, global_size, None)
			queue.finish()
			step += 1
			
			cl.enqueue_copy(queue, matrix_of_data, matrix_of_data_buf)
			matrix_of_data = matrix_of_data.reshape(matrix_of_data_shape)
			list_of_matrix_of_data.append(matrix_of_data)

			if end_msg:
				break

		merge_matrix_of_data = np.vstack(list_of_matrix_of_data)

		return merge_matrix_of_data

	step_size = chunk_size
	len_puck_vectors = window
	len_inside_vector = n_lenth

	a_array, list_of_TR_MA, list_of_price_vector, max_value_norm, min_value_norm = cook_data()
	outside_input_vector = model_arima()

	shorted_lenth = min( [(outside_input_vector.shape)[0], (list_of_TR_MA.shape)[0]] )
	outside_input_vector = outside_input_vector[-shorted_lenth:]
	list_of_TR_MA = list_of_TR_MA[-shorted_lenth:]
	list_of_price_vector = list_of_price_vector[-shorted_lenth:]

	matrix_of_data = data_converter()

	matrix_of_data = matrix_of_data.T

	final_indicator = np.full(len(a_array), np.nan)
	final_indicator[-len(matrix_of_data[2]):] = matrix_of_data[2]

	return final_indicator

def markov_chains(data_frame, name_value, education, amount_lags, fragmentation, future, chunk_size):

	platform = get_best_platform()
	if not platform:
		logger.error("❌ Нет платформы с GPU устройствами")
		return
	
	logger.info(f"✅ Использую платформу: {platform.name}")
	logger.info(f"   Vendor: {platform.vendor}")
	logger.info(f"   Version: {platform.version}")
	
	devices = platform.get_devices(device_type=cl.device_type.GPU)
	logger.info(f"   Найдено GPU устройств: {len(devices)}")
	
	for i, device in enumerate(devices):
		logger.info(f"   🖥️  [{i}] {device.name}")
		logger.info(f"       Глобальная память: {device.global_mem_size // (1024**3)} GB")
		logger.info(f"       Вычислительных блоков: {device.max_compute_units}")
	
	device = devices[0]
	context = cl.Context([device])
	queue = cl.CommandQueue(context)

	file_path = str(Path(os.environ['WAY_TO_OPENCL_CODE']) / 'markov_chains.cl')
	with open(file_path, "r") as kernel_file:
		kernel_code = kernel_file.read()
	program = cl.Program(context, kernel_code).build()

	data_frame[f'{name_value}_old'] = data_frame[name_value].shift(1)
	data_frame[f'{name_value}_diff'] = (data_frame[name_value] - data_frame[f'{name_value}_old'])/data_frame[f'{name_value}_old']

	time_series = np.array(data_frame[f'{name_value}_diff'], dtype=np.float32)

	list_of_out_matrix = []
	step = 0
	end_msg = False

	while True:

		start_id = step*chunk_size
		end_id = (step + 1)*chunk_size

		if ( end_id < len(time_series)):
			pass
		else:
			end_msg = True
			end_id = len(time_series)-1

		if start_id < end_id:
			pass
		else:
			break

		primary_vector = time_series[start_id:end_id].copy()
		primary_vector_shape = primary_vector.shape

		lenth_primary_vector = len(primary_vector)
		num_windows = lenth_primary_vector - amount_lags - education + 1

		x_edu_shape = (num_windows, education, amount_lags)
		x_edu = np.zeros(np.prod(x_edu_shape), dtype=np.float32)

		y_edu_shape = (num_windows, education)
		y_edu = np.zeros(np.prod(y_edu_shape), dtype=np.float32)

		x_pre_shape = (num_windows, 1, amount_lags)
		x_pre = np.zeros(np.prod(x_pre_shape), dtype=np.float32)

		future_variants = fragmentation
		past_variants = fragmentation*amount_lags

		transition_matrix_shape = (num_windows, future_variants, past_variants)
		transition_matrix = np.zeros(np.prod(transition_matrix_shape), dtype=np.float32)

		predict_line_shape = (num_windows, future)
		predict_line = np.zeros(np.prod(predict_line_shape), dtype=np.float32)

		num_matrix_classes = 3
		out_matrix_shape = (num_windows, num_matrix_classes)
		out_matrix = np.zeros(np.prod(out_matrix_shape), dtype=np.float32)

		mf = cl.mem_flags

		primary_vector_buf = cl.Buffer(context, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=primary_vector)
		x_edu_buf = cl.Buffer(context, mf.READ_WRITE, x_edu.nbytes)
		y_edu_buf = cl.Buffer(context, mf.READ_WRITE, y_edu.nbytes)
		x_pre_buf = cl.Buffer(context, mf.READ_WRITE, x_pre.nbytes)
		transition_matrix_buf = cl.Buffer(context, mf.READ_WRITE, transition_matrix.nbytes)
		predict_line_buf = cl.Buffer(context, mf.READ_WRITE, predict_line.nbytes)
		out_matrix_buf = cl.Buffer(context, mf.READ_WRITE, out_matrix.nbytes) 

		kernel = program.markov_chains
		kernel.set_args(
			primary_vector_buf,
			x_edu_buf,
			y_edu_buf,
			x_pre_buf,
			transition_matrix_buf,
			predict_line_buf,
			out_matrix_buf,
			np.int32(num_windows),
			np.int32(education),
			np.int32(fragmentation),
			np.int32(amount_lags),
			np.int32(future_variants),
			np.int32(past_variants),
			np.int32(future),
			np.int32(num_matrix_classes),
		)
		global_size = (num_windows,)
		cl.enqueue_nd_range_kernel(queue, kernel, global_size, None)
		queue.finish()
		step += 1

		cl.enqueue_copy(queue, out_matrix, out_matrix_buf)
		out_matrix = out_matrix.reshape(out_matrix_shape)

		list_of_out_matrix.append(out_matrix)

		if end_msg:
			break

	merge_out_matrix = np.vstack(list_of_out_matrix)
	merge_out_matrix = merge_out_matrix.T

	final_indicator = np.full(len(data_frame), np.nan)
	final_indicator[-len(merge_out_matrix[2]):] = merge_out_matrix[2]

	return final_indicator

def propagate(input_vector):

	file_path = str(Path(os.environ['WAY_TO_OPENCL_CODE']) / 'propagate.cl')
	with open(file_path, "r") as kernel_file:
		kernel_code = kernel_file.read()
	program = cl.Program(context, kernel_code).build()

	signal_vector = np.array(input_vector, dtype=np.float32)
	signal_vector_shape = signal_vector.shape

	len_history = len(input_vector)

	mf = cl.mem_flags

	signal_vector_buf = cl.Buffer(context, mf.READ_WRITE | mf.COPY_HOST_PTR, hostbuf=signal_vector.flatten())

	kernel = program.propagate
	kernel.set_args(
		signal_vector_buf,
		np.int32(len_history),
	)
	global_size = (1,)
	cl.enqueue_nd_range_kernel(queue, kernel, global_size, None)
	queue.finish()
	
	cl.enqueue_copy(queue, signal_vector, signal_vector_buf)
	output_vector = signal_vector.reshape(signal_vector_shape)

	return output_vector

def hidden_markov_models(data_frame, name_value, ma_par, education, processes, fragmentation, max_epochs, min_delta_P, reg_lambda, reg_epsilon, chunk_size):

	file_path = str(Path(os.environ['WAY_TO_OPENCL_CODE']) / 'hidden_markov_models.cl')
	with open(file_path, "r") as kernel_file:
		kernel_code = kernel_file.read()
	program = cl.Program(context, kernel_code).build()

	data_frame['TR_MA'] = data_frame[name_value].rolling(window=ma_par).mean()
	data_frame['bc'] = np.log(data_frame['TR_MA'])
	data_frame['bc_old'] = data_frame['bc'].shift(1)
	data_frame['bc_diff'] = (data_frame['bc'] - data_frame['bc_old'])/data_frame['bc_old']
	data_frame['base_series'] = data_frame['bc_diff'] + 0.5
	max_value_norm = data_frame['base_series'].max()
	min_value_norm = data_frame['base_series'].min()
	data_frame['base_series'] = (data_frame['base_series'] - min_value_norm)/(max_value_norm - min_value_norm)
	time_series = np.array(data_frame['base_series'], dtype=np.float32)

	list_of_out_matrix = []
	step = 0
	end_msg = False

	while True:

		start_id = step*chunk_size
		end_id = (step + 1)*chunk_size

		if ( end_id < len(time_series)):
			pass
		else:
			end_msg = True
			end_id = len(time_series)-1

		if start_id < end_id:
			pass
		else:
			break

		primary_vector = time_series[start_id:end_id].copy()
		primary_vector_shape = primary_vector.shape

		lenth_primary_vector = len(primary_vector)
		num_windows = lenth_primary_vector - education

		x_edu_shape = (num_windows, education)
		x_edu = np.zeros(np.prod(x_edu_shape), dtype=np.float32)

		vector_pi_shape = (num_windows, processes)
		vector_pi = np.random.dirichlet(np.ones(processes), size=num_windows).astype(np.float32)

		matrix_a_shape = (num_windows, processes, processes)
		matrix_a = np.random.dirichlet(np.ones(processes), size=(num_windows, processes)).astype(np.float32)

		matrix_b_shape = (num_windows, processes, fragmentation)
		matrix_b = np.random.dirichlet(np.ones(fragmentation), size=(num_windows, processes)).astype(np.float32)

		matrix_alfa_shape = (num_windows, education, processes)
		matrix_alfa = np.zeros(np.prod(matrix_alfa_shape), dtype=np.float32)

		matrix_betta_shape = (num_windows, education, processes)
		matrix_betta = np.zeros(np.prod(matrix_betta_shape), dtype=np.float32)

		matrix_gamma_shape = (num_windows, education, processes)
		matrix_gamma = np.zeros(np.prod(matrix_gamma_shape), dtype=np.float32)

		tensor_ksi_shape = (num_windows, education-1, processes, processes)
		tensor_ksi = np.zeros(np.prod(tensor_ksi_shape), dtype=np.float32)

		matrix_delta_shape = (num_windows, education, processes)
		matrix_delta = np.zeros(np.prod(matrix_delta_shape), dtype=np.float32)

		matrix_psi_shape = (num_windows, education, processes)
		matrix_psi = np.zeros(np.prod(matrix_psi_shape), dtype=np.float32)

		vector_q_shape = (num_windows, education)
		vector_q = np.zeros(np.prod(vector_q_shape), dtype=np.float32)

		out_matrix_shape = (num_windows, 1)
		out_matrix = np.zeros(np.prod(out_matrix_shape), dtype=np.float32)

		mf = cl.mem_flags

		primary_vector_buf = cl.Buffer(context, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=primary_vector)
		x_edu_buf = cl.Buffer(context, mf.READ_WRITE, x_edu.nbytes)
		vector_pi_buf = cl.Buffer(context, mf.READ_WRITE | mf.COPY_HOST_PTR, hostbuf=vector_pi.flatten())
		matrix_a_buf = cl.Buffer(context, mf.READ_WRITE | mf.COPY_HOST_PTR, hostbuf=matrix_a.flatten())
		matrix_b_buf = cl.Buffer(context, mf.READ_WRITE | mf.COPY_HOST_PTR, hostbuf=matrix_b.flatten())
		matrix_alfa_buf = cl.Buffer(context, mf.READ_WRITE, matrix_alfa.nbytes)
		matrix_betta_buf = cl.Buffer(context, mf.READ_WRITE, matrix_betta.nbytes)
		matrix_gamma_buf = cl.Buffer(context, mf.READ_WRITE, matrix_gamma.nbytes)
		tensor_ksi_buf = cl.Buffer(context, mf.READ_WRITE, tensor_ksi.nbytes)
		matrix_delta_buf = cl.Buffer(context, mf.READ_WRITE, matrix_delta.nbytes)
		matrix_psi_buf = cl.Buffer(context, mf.READ_WRITE, matrix_psi.nbytes)
		vector_q_buf = cl.Buffer(context, mf.READ_WRITE, vector_q.nbytes)
		out_matrix_buf = cl.Buffer(context, mf.READ_WRITE, out_matrix.nbytes) 

		kernel = program.hidden_markov_models
		kernel.set_args(
			primary_vector_buf,
			x_edu_buf,
			vector_pi_buf,
			matrix_a_buf,
			matrix_b_buf,
			matrix_alfa_buf,
			matrix_betta_buf,
			matrix_gamma_buf,
			tensor_ksi_buf,
			matrix_delta_buf,
			matrix_psi_buf,
			vector_q_buf,
			out_matrix_buf,
			np.int32(num_windows),
			np.int32(processes),
			np.int32(fragmentation),
			np.int32(education),
			np.int32(max_epochs),
			np.float32(min_delta_P),
			np.float32(reg_lambda),
			np.float32(reg_epsilon),
		)
		global_size = (num_windows,)
		cl.enqueue_nd_range_kernel(queue, kernel, global_size, None)
		queue.finish()
		step += 1

		cl.enqueue_copy(queue, x_edu, x_edu_buf)
		x_edu = x_edu.reshape(x_edu_shape)

		cl.enqueue_copy(queue, vector_pi, vector_pi_buf)
		vector_pi = vector_pi.reshape(vector_pi_shape)
		
		cl.enqueue_copy(queue, matrix_a, matrix_a_buf)
		matrix_a = matrix_a.reshape(matrix_a_shape)
		
		cl.enqueue_copy(queue, matrix_b, matrix_b_buf)
		matrix_b = matrix_b.reshape(matrix_b_shape)
		
		cl.enqueue_copy(queue, matrix_alfa, matrix_alfa_buf)
		matrix_alfa = matrix_alfa.reshape(matrix_alfa_shape)
		
		cl.enqueue_copy(queue, matrix_betta, matrix_betta_buf)
		matrix_betta = matrix_betta.reshape(matrix_betta_shape)
		
		cl.enqueue_copy(queue, matrix_gamma, matrix_gamma_buf)
		matrix_gamma = matrix_gamma.reshape(matrix_gamma_shape)
		
		cl.enqueue_copy(queue, tensor_ksi, tensor_ksi_buf)
		tensor_ksi = tensor_ksi.reshape(tensor_ksi_shape)
		
		cl.enqueue_copy(queue, matrix_delta, matrix_delta_buf)
		matrix_delta = matrix_delta.reshape(matrix_delta_shape)
		
		cl.enqueue_copy(queue, matrix_psi, matrix_psi_buf)
		matrix_psi = matrix_psi.reshape(matrix_psi_shape)

		cl.enqueue_copy(queue, vector_q, vector_q_buf)
		vector_q = vector_q.reshape(vector_q_shape)

		cl.enqueue_copy(queue, out_matrix, out_matrix_buf)
		out_matrix = out_matrix.reshape(out_matrix_shape)


		logger.info(f'x_edu\n{x_edu[-1]}')
		logger.info(f'vector_pi\n{vector_pi[-1]}')
		logger.info(f'matrix_a\n{matrix_a[-1]}')
		logger.info(f'matrix_b\n{matrix_b[-1]}')
		logger.info(f'matrix_alfa\n{matrix_alfa[-1]}')
		logger.info(f'matrix_betta\n{matrix_betta[-1]}')
		logger.info(f'matrix_gamma\n{matrix_gamma[-1]}')
		logger.info(f'tensor_ksi\n{tensor_ksi[-1]}')
		logger.info(f'matrix_delta\n{matrix_delta[-1]}')
		logger.info(f'matrix_psi\n{matrix_psi[-1]}')
		logger.info(f'vector_q\n{vector_q[-1]}')
		logger.info(f'out_matrix\n{out_matrix[-1]}')

		for sub_x_edu, sub_vector_q in zip(x_edu, vector_q):
			plt.plot(sub_x_edu)
			plt.plot(0.25*sub_vector_q)
			plt.show()


		list_of_out_matrix.append(out_matrix)

		if end_msg:
			break

	merge_out_matrix = np.vstack(list_of_out_matrix)
	merge_out_matrix = merge_out_matrix.T

	final_indicator = np.full(len(data_frame), np.nan)
	final_indicator[-len(merge_out_matrix[0]):] = merge_out_matrix[0]

	return final_indicator
'''