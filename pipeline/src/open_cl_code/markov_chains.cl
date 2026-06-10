__kernel void markov_chains(
	__global const float* primary_vector,
	__global float* x_edu,
	__global float* y_edu,
	__global float* x_pre,
	__global float* transition_matrix,
	__global float* predict_line,
	__global float* out_matrix,
	const int num_windows,
	const int education,
	const int fragmentation,
	const int amount_lags,
	const int future_variants,
	const int past_variants,
	const int future,
	const int num_matrix_classes
) {
	int gid = get_global_id(0);

	//Проверка на допустимый диапазон
	if (gid >= num_windows) {
		return;
	}

	//Объявление конверторов
	int convert_to_x_edu = gid*education*amount_lags;
	int convert_to_y_edu = gid*education;
	int convert_to_x_pre = gid*amount_lags;
	int convert_to_transition_matrix = gid*past_variants*future_variants;
	int convert_to_predict_line = gid*future;
	int convert_out_matrix = gid*num_matrix_classes;

	//Нарезка данных
	for (int i = 0; i < education; ++i) {
		for (int j = 0; j < amount_lags; ++j) {
			x_edu[convert_to_x_edu + i*amount_lags + j] = primary_vector[gid + i + j];
		}
		y_edu[convert_to_y_edu + i] = primary_vector[gid + i + amount_lags];
	}
	for (int j = 0; j < amount_lags; ++j) {
		x_pre[convert_to_x_pre + j] = primary_vector[gid + education + j];
	}

	//Определение периода
	float sum = 0.0f;
	for (int i = 0; i < education+amount_lags; ++i) {
		float temp_value = primary_vector[gid + i];
		sum = sum + fabs(temp_value);
	}
	float w_channel = 3*sum/(education+amount_lags-1);
	float period = w_channel/fragmentation;
	float central_dot = 0;

	//Обучение моделей маркова
	for (int i = 0; i < education; ++i) {
		int fl_index = 0;
		for (int j = 0; j < amount_lags; ++j) {

			float value = x_edu[convert_to_x_edu + i*amount_lags + j];
			float start_dot = central_dot - period*(fragmentation/2);
			float end_dot = central_dot - period*(fragmentation/2 - 1);

			for (int k = 0; k < fragmentation; ++k) {

				if (k == 0) {
					if (value < end_dot) {
						fl_index = fl_index + pow((float)fragmentation, (float)j)*k;
						break;
					}
				} else if (k == fragmentation - 1) {
					if (start_dot < value) {
						fl_index = fl_index + pow((float)fragmentation, (float)j)*k;
						break;
					}
				} else {
					if (start_dot < value && value < end_dot) {
						fl_index = fl_index + pow((float)fragmentation, (float)j)*k;
						break;
					}
				}

				start_dot = start_dot + period;
				end_dot = end_dot + period;
			}
		}

		float value = y_edu[convert_to_y_edu + i];
		float start_dot = central_dot - period*(fragmentation/2);
		float end_dot = central_dot - period*(fragmentation/2 - 1);

		for (int k = 0; k < fragmentation; ++k) {

			if (k == 0) {
				if (value < end_dot) {
					fl_index = fl_index + k*past_variants;
					break;
				}
			} else if (k == fragmentation - 1) {
				if (start_dot < value) {
					fl_index = fl_index + k*past_variants;
					break;
				}
			} else {
				if (start_dot < value && value < end_dot) {
					fl_index = fl_index + k*past_variants;
					break;
				}
			}

			start_dot = start_dot + period;
			end_dot = end_dot + period;

		}

		transition_matrix[convert_to_transition_matrix + fl_index] = transition_matrix[convert_to_transition_matrix + fl_index] + 1;
	}

	for (int i = 0; i < past_variants; ++i) {
		int full_amount = 0;
		for (int j = 0; j < future_variants; ++j) {
			full_amount = full_amount + transition_matrix[convert_to_transition_matrix + j*past_variants + i];
		}

		for (int j = 0; j < future_variants; ++j) {
			float normal_value;
			if (full_amount == 0) {
				normal_value = -1;
			} else {
				normal_value = transition_matrix[convert_to_transition_matrix + j*past_variants + i]/full_amount;
			}
			transition_matrix[convert_to_transition_matrix + j*past_variants + i] = normal_value;
		}	
	}

	//Предсказание графика с помощью моделей маркова
	for (int i = 0; i < future; ++i) {

		int fl_index = 0;
		for (int j = 0; j < amount_lags; ++j) {

			float value = x_pre[convert_to_x_pre + j];
			float start_dot = central_dot - period*(fragmentation/2);
			float end_dot = central_dot - period*(fragmentation/2 - 1);

			for (int k = 0; k < fragmentation; ++k) {

				if (k == 0) {
					if (value < end_dot) {
						fl_index = fl_index + pow((float)fragmentation, (float)j)*k;
						break;
					}
				} else if (k == fragmentation - 1) {
					if (start_dot < value) {
						fl_index = fl_index + pow((float)fragmentation, (float)j)*k;
						break;
					}
				} else {
					if (start_dot < value && value < end_dot) {
						fl_index = fl_index + pow((float)fragmentation, (float)j)*k;
						break;
					}
				}

				start_dot = start_dot + period;
				end_dot = end_dot + period;
			}
		}

		float max_probability = transition_matrix[convert_to_transition_matrix + fl_index];

		float start_dot = central_dot - period*(fragmentation/2);
		float end_dot = central_dot - period*(fragmentation/2 - 1);

		float final_predict = (start_dot + end_dot)/2;

		for (int k = 0; k < fragmentation; ++k) {

			float value = transition_matrix[convert_to_transition_matrix + fl_index + k*past_variants];

			if (max_probability < value) {
				max_probability = value;
				final_predict = (start_dot + end_dot)/2;
			}

			start_dot = start_dot + period;
			end_dot = end_dot + period;

		}

		predict_line[convert_to_predict_line + i] = final_predict;

		for (int j = 1; j < amount_lags; ++j) {
			if (j < amount_lags - 1) {
				x_pre[convert_to_x_pre + j - 1] = x_pre[convert_to_x_pre + j];
			} else {
				x_pre[convert_to_x_pre + j - 1] = final_predict;
			}
		}
	}

	//Восстановление графика в реальную форму
	float start_price = 1.0f;

	float rolling_integral = start_price;
	for (int i = 0; i < future; ++i) {
		rolling_integral = rolling_integral*(1 + predict_line[convert_to_predict_line + i]);
		predict_line[convert_to_predict_line + i] = rolling_integral;
	}

	//Вычисление индикатора на базе спрогнозированного графика
	float max_price = predict_line[convert_to_predict_line];
	float min_price = predict_line[convert_to_predict_line];

	for (int i = 0; i < future; ++i) {
		if (max_price < predict_line[convert_to_predict_line + i]) {
			max_price = predict_line[convert_to_predict_line + i];
		}
		if (min_price > predict_line[convert_to_predict_line + i]) {
			min_price = predict_line[convert_to_predict_line + i];
		}
	}

	if (max_price > start_price) {
		out_matrix[convert_out_matrix + 0] = fabs(max_price - start_price)/start_price;
	} else {
		out_matrix[convert_out_matrix + 0] = 0;
	}

	if (min_price < start_price) {
		out_matrix[convert_out_matrix + 1] = fabs(min_price - start_price)/start_price;
	} else {
		out_matrix[convert_out_matrix + 1] = 0;
	}

	out_matrix[convert_out_matrix + 2] = (predict_line[convert_to_predict_line + future-1] - start_price)/start_price;

}