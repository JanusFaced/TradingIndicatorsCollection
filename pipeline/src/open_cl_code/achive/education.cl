__kernel void education(
	__global const float *vector_x_education,
	__global const float *vector_y_education,
	__global float *x_trans,
	__global float *x_t_x,
	__global float *x_t_x_inv,
	__global float *x_t_x_inv_x_t,
	__global float *vector_models,
	const int lenth_x_edu_0,
	const int lenth_x_edu_1,
	const int lenth_x_edu_2,
	const int lenth_y_edu_0,
	const int lenth_y_edu_1
) {
	//Берём индекс глобального цикла
	int gid = get_global_id(0);

	//Проверка на допустимый диапазон
	if (gid >= lenth_x_edu_0 || gid >= lenth_y_edu_0) {
		return;
	}

	//Создаём конверторы в стартовые индексы для каждого из массивов, так как они имею разные размерности в виде тензоров
	int convert_to_start_x_t_x_id = lenth_x_edu_2*lenth_x_edu_2;
	int convert_to_start_xid = lenth_x_edu_1*lenth_x_edu_2;
	int convert_to_start_yid = lenth_y_edu_1;
	int convert_to_start_mid = lenth_x_edu_2;

	//Транспонирование X
	for (int i = 0; i < lenth_x_edu_1; ++i) {
		for (int j = 0; j < lenth_x_edu_2; ++j) {
			x_trans[gid*convert_to_start_xid + j*lenth_x_edu_1 + i] = vector_x_education[gid*convert_to_start_xid + i*lenth_x_edu_2 + j];
		}
	}

	//Перемножаются x_trans и vector_x_education -> создаётся новый массив x_t_x
	for (int i = 0; i < lenth_x_edu_2; ++i) {
		for (int j = 0; j < lenth_x_edu_2; ++j) {
			float sum = 0.0f;
			for (int k = 0; k < lenth_x_edu_1; ++k) {
				sum += x_trans[gid*convert_to_start_xid + i*lenth_x_edu_1 + k]*vector_x_education[gid*convert_to_start_xid + k*lenth_x_edu_2 + j];
			}
			x_t_x[gid*convert_to_start_x_t_x_id + i * lenth_x_edu_2 + j] = sum;
		}
	}

	//Вычисляется из x_t_x обратную матрицу x_t_x_inv
	float* matrix = &x_t_x[gid * convert_to_start_x_t_x_id];
	float* inverse = &x_t_x_inv[gid * convert_to_start_x_t_x_id];
	for (int i = 0; i < lenth_x_edu_2; ++i) {
		for (int j = 0; j < lenth_x_edu_2; ++j) {
			inverse[i * lenth_x_edu_2 + j] = (i == j) ? 1.0f : 0.0f;
		}
	}
	for (int pivot = 0; pivot < lenth_x_edu_2; ++pivot) {
		float pivot_value = matrix[pivot * lenth_x_edu_2 + pivot];
		for (int col = 0; col < lenth_x_edu_2; ++col) {
			matrix[pivot * lenth_x_edu_2 + col] /= pivot_value;
			inverse[pivot * lenth_x_edu_2 + col] /= pivot_value;
		}

		for (int row = 0; row < lenth_x_edu_2; ++row) {
			if (row != pivot) {
				float factor = matrix[row * lenth_x_edu_2 + pivot];
				for (int col = 0; col < lenth_x_edu_2; ++col) {
					matrix[row * lenth_x_edu_2 + col] -= factor * matrix[pivot * lenth_x_edu_2 + col];
					inverse[row * lenth_x_edu_2 + col] -= factor * inverse[pivot * lenth_x_edu_2 + col];
				}
			}
		}
	}

	//перемножаются x_t_x_inv и x_t -> получается в итоге x_t_x_inv_x_t
	for (int i = 0; i < lenth_x_edu_2; ++i) {
		for (int j = 0; j < lenth_x_edu_1; ++j) {
			float sum = 0.0f;
			for (int k = 0; k < lenth_x_edu_2; ++k) {
				sum += x_t_x_inv[gid*convert_to_start_x_t_x_id + i*lenth_x_edu_2 + k] * x_trans[gid*convert_to_start_xid + k*lenth_x_edu_1 + j];
			}
			x_t_x_inv_x_t[gid*convert_to_start_xid + i*lenth_x_edu_1 + j] = sum;
		}
	}

	//перемножается x_t_x_inv_x_t на y -> в итоге получается M
	for (int i = 0; i < lenth_x_edu_2; ++i) {
		float sum = 0.0f;
		for (int j = 0; j < lenth_x_edu_1; ++j) {
			sum += x_t_x_inv_x_t[gid*convert_to_start_xid + i*lenth_x_edu_1 + j] * vector_y_education[gid*convert_to_start_yid + j];
		}
		vector_models[gid*convert_to_start_mid + i] = sum;
	}

}