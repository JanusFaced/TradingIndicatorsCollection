__kernel void predicator(
	__global const float *models,
	__global float *x_pre,
	__global float *vector_of_predict_lines,
	const int future,
	const int lenth_models_1,
	const int lenth_x_pre_1
) {
	int gid = get_global_id(0);

	int base_index_model = gid * lenth_models_1;
	int base_index_x_pre = gid * lenth_x_pre_1;
	int base_index_vector_of_predict_lines = gid * future;

	for (int day = 0; day < future; ++day) {
		float sum = 0.0f;
		for (int j = 0; j < lenth_models_1; ++j) {
			sum += x_pre[base_index_x_pre + j] * models[base_index_model + j];
		}

		// Обновляем x_pre
		for (int k = 1; k < lenth_x_pre_1; ++k) {
			x_pre[base_index_x_pre + k - 1] = x_pre[base_index_x_pre + k];
		}
		x_pre[base_index_x_pre + lenth_x_pre_1 - 1] = sum;

		// Обновляем последнее значение
		vector_of_predict_lines[base_index_vector_of_predict_lines + day] = sum;
	}
}
