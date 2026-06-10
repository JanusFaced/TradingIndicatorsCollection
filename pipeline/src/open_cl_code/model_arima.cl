__kernel void model_arima(
	__global const float* close_vector,
	__global float* x_edu,
	__global float* y_edu,
	__global float* x_pre,
	__global float* x_trans,
	__global float* x_t_x,
	__global float* ridge_matrix,
	__global float* x_t_x_inv,
	__global float* x_t_x_inv_x_t,
	__global float* models,
	__global float* vector_of_predict_lines,
	const int len_inside_vector_plus,
	const int len_puck_vectors,
	const int future,
	const int num_windows,
	const float ridge_lambda
) {
	int gid = get_global_id(0);

	//Проверка на допустимый диапазон
	if (gid >= num_windows) {
		return;
	}

	int convert_to_x_edu = gid*len_puck_vectors*len_inside_vector_plus;
	int convert_to_y_edu = gid*len_puck_vectors;
	int convert_to_x_pre = gid*len_inside_vector_plus;
	int convert_to_start_x_t_x_id = gid*len_inside_vector_plus*len_inside_vector_plus;
	int convert_to_start_xid = gid*len_puck_vectors*len_inside_vector_plus;
	int convert_to_start_yid = gid*len_puck_vectors;
	int convert_to_start_mid = gid*len_inside_vector_plus;
	int base_index_model = gid*len_inside_vector_plus;
	int base_index_predict_lines = gid*future;

	//Нарезка данных
	for (int i = 0; i < len_puck_vectors; ++i) {
		for (int j = 0; j < len_inside_vector_plus; ++j) {
			if (j == 0) {
				x_edu[convert_to_x_edu + i*len_inside_vector_plus + j] = 1;
			} else if (j == 1) {
				x_edu[convert_to_x_edu + i*len_inside_vector_plus + j] = i+1;
			} else {
				x_edu[convert_to_x_edu + i*len_inside_vector_plus + j] = close_vector[gid + i + j - 1];
			}
		}
		y_edu[convert_to_y_edu + i] = close_vector[gid + i + len_inside_vector_plus];
	}

	for (int j = 0; j < len_inside_vector_plus; ++j) {
		if (j == 0) {
			x_pre[convert_to_x_pre + j] = 1;
		} else if (j == 1) {
			x_pre[convert_to_x_pre + j] = len_puck_vectors+1;
		} else {
			x_pre[convert_to_x_pre + j] = close_vector[gid + len_puck_vectors + j - 1];
		}
	}

	//Транспонирование X
	for (int i = 0; i < len_puck_vectors; ++i) {
		for (int j = 0; j < len_inside_vector_plus; ++j) {
			x_trans[convert_to_start_xid + j*len_puck_vectors + i] = x_edu[convert_to_start_xid + i*len_inside_vector_plus + j];
		}
	}

	//Перемножаются x_trans и x_edu -> создаётся новый массив x_t_x
	for (int i = 0; i < len_inside_vector_plus; ++i) {
		for (int j = 0; j < len_inside_vector_plus; ++j) {
			float sum = 0.0f;
			for (int k = 0; k < len_puck_vectors; ++k) {
				sum += x_trans[convert_to_start_xid + i*len_puck_vectors + k]*x_edu[convert_to_start_xid + k*len_inside_vector_plus + j];
			}
			x_t_x[convert_to_start_x_t_x_id + i*len_inside_vector_plus + j] = sum;
		}
	}

	//Заполняем ридж-матрицу
	for (int i = 0; i < len_inside_vector_plus; ++i) {
		for (int j = 0; j < len_inside_vector_plus; ++j) {
			ridge_matrix[convert_to_start_x_t_x_id + i*len_inside_vector_plus + j] = (i == j) ? 1.0f : 0.0f;
			ridge_matrix[convert_to_start_x_t_x_id + i*len_inside_vector_plus + j] = ridge_lambda*ridge_matrix[convert_to_start_x_t_x_id + i*len_inside_vector_plus + j];
		}
	}

	//Производим ридж-регуляризацию
	for (int i = 0; i < len_inside_vector_plus; ++i) {
		for (int j = 0; j < len_inside_vector_plus; ++j) {
			x_t_x[convert_to_start_x_t_x_id + i*len_inside_vector_plus + j] = x_t_x[convert_to_start_x_t_x_id + i*len_inside_vector_plus + j] + ridge_matrix[convert_to_start_x_t_x_id + i*len_inside_vector_plus + j];
		}
	}

	//Вычисляется из x_t_x обратную матрицу x_t_x_inv
	__global float* matrix = &x_t_x[convert_to_start_x_t_x_id];
	__global float* inverse = &x_t_x_inv[convert_to_start_x_t_x_id];
	for (int i = 0; i < len_inside_vector_plus; ++i) {
		for (int j = 0; j < len_inside_vector_plus; ++j) {
			inverse[i * len_inside_vector_plus + j] = (i == j) ? 1.0f : 0.0f;
		}
	}
	for (int pivot = 0; pivot < len_inside_vector_plus; ++pivot) {
		float pivot_value = matrix[pivot * len_inside_vector_plus + pivot];
		for (int col = 0; col < len_inside_vector_plus; ++col) {
			matrix[pivot * len_inside_vector_plus + col] /= pivot_value;
			inverse[pivot * len_inside_vector_plus + col] /= pivot_value;
		}

		for (int row = 0; row < len_inside_vector_plus; ++row) {
			if (row != pivot) {
				float factor = matrix[row * len_inside_vector_plus + pivot];
				for (int col = 0; col < len_inside_vector_plus; ++col) {
					matrix[row * len_inside_vector_plus + col] -= factor * matrix[pivot * len_inside_vector_plus + col];
					inverse[row * len_inside_vector_plus + col] -= factor * inverse[pivot * len_inside_vector_plus + col];
				}
			}
		}
	}

	//перемножаются x_t_x_inv и x_t -> получается в итоге x_t_x_inv_x_t
	for (int i = 0; i < len_inside_vector_plus; ++i) {
		for (int j = 0; j < len_puck_vectors; ++j) {
			float sum = 0.0f;
			for (int k = 0; k < len_inside_vector_plus; ++k) {
				sum += x_t_x_inv[convert_to_start_x_t_x_id + i*len_inside_vector_plus + k] * x_trans[convert_to_start_xid + k*len_puck_vectors + j];
			}
			x_t_x_inv_x_t[convert_to_start_xid + i*len_puck_vectors + j] = sum;
		}
	}

	//перемножается x_t_x_inv_x_t на y -> в итоге получается M
	for (int i = 0; i < len_inside_vector_plus; ++i) {
		float sum = 0.0f;
		for (int j = 0; j < len_puck_vectors; ++j) {
			sum += x_t_x_inv_x_t[convert_to_start_xid + i*len_puck_vectors + j] * y_edu[convert_to_start_yid + j];
		}
		models[convert_to_start_mid + i] = sum;
	}

	//Предсказание графика
	for (int day = 0; day < future; ++day) {
		float sum = 0.0f;
		for (int j = 0; j < len_inside_vector_plus; ++j) {
			sum += x_pre[base_index_model + j] * models[base_index_model + j];
		}

		for (int k = 0; k < len_inside_vector_plus-1; ++k) {
			if (k == 0) {
				x_pre[base_index_model + k] = 1;
			} else if (k == 1) {
				x_pre[base_index_model + k] = 1 + x_pre[base_index_model + k];
			} else {
				x_pre[base_index_model + k] = x_pre[base_index_model + k + 1];
			}
		}

		x_pre[base_index_model + len_inside_vector_plus - 1] = sum;
		vector_of_predict_lines[base_index_predict_lines + day] = sum;
	}
}