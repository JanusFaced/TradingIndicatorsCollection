__kernel void data_converter(
	__global float* sub_outside_input_vector,
	__global float* sub_list_of_TR_MA,
	__global float* sub_list_of_price_vector,
	__global float* sub_outside_input_vector_plus,
	__global float* sub_end_input_vector,
	__global float* matrix_of_data,
	const int input_vector_w,
	const int price_vector_w,
	const int input_vector_plus_w,
	const int matrix_of_data_w,
	const float max_value_norm,
	const float min_value_norm,
	const float shifter,
	const int num_windows
) {
	int gid = get_global_id(0);

	//Проверка на допустимый диапазон
	if (gid >= num_windows) {
		return;
	}

	int convert_input_vector = gid*input_vector_w;
	int convert_price_vector = gid*price_vector_w;
	int convert_input_vector_plus = gid*input_vector_plus_w;
	int convert_matrix_of_data = gid*matrix_of_data_w;

	float start_price = sub_list_of_price_vector[convert_price_vector + price_vector_w - 1];

	for (int i = 0; i < input_vector_w; ++i) {
		sub_outside_input_vector[convert_input_vector + i] = sub_outside_input_vector[convert_input_vector + i]*(max_value_norm - min_value_norm) + min_value_norm;
		sub_outside_input_vector[convert_input_vector + i] = sub_outside_input_vector[convert_input_vector + i] - shifter;
		sub_outside_input_vector[convert_input_vector + i] = sub_outside_input_vector[convert_input_vector + i] + 1;
	}

	sub_list_of_TR_MA[gid] = log(sub_list_of_TR_MA[gid]);

	sub_outside_input_vector_plus[convert_input_vector_plus] = sub_list_of_TR_MA[gid];

	for (int i = 1; i < input_vector_plus_w; ++i) {
		sub_outside_input_vector_plus[convert_input_vector_plus + i] = sub_outside_input_vector[convert_input_vector + i - 1];
	}

	for (int i = 1; i < input_vector_plus_w; ++i) {
		sub_outside_input_vector_plus[convert_input_vector_plus + i] = sub_outside_input_vector_plus[convert_input_vector_plus + i]*sub_outside_input_vector_plus[convert_input_vector_plus + i - 1];
	}

	for (int i = 0; i < input_vector_plus_w; ++i) {
		sub_outside_input_vector_plus[convert_input_vector_plus + i] = exp(sub_outside_input_vector_plus[convert_input_vector_plus + i]);
	}

	for (int i = 0; i < input_vector_w; ++i) {
		sub_end_input_vector[convert_input_vector + i] = sub_outside_input_vector_plus[convert_input_vector_plus + i + 1];
	}

	float max_price = sub_list_of_price_vector[convert_input_vector];
	float min_price = sub_list_of_price_vector[convert_input_vector];
	for (int i = 0; i < price_vector_w; ++i) {
		if (max_price < sub_list_of_price_vector[convert_input_vector + i]) {
			max_price = sub_list_of_price_vector[convert_input_vector + i];
		}
		if (min_price > sub_list_of_price_vector[convert_input_vector + i]) {
			min_price = sub_list_of_price_vector[convert_input_vector + i];
		}
	}

	float price_range = max_price - min_price;
	max_price = max_price + 2*price_range;
	min_price = min_price - 2*price_range;

	for (int i = 0; i < input_vector_w; ++i) {

		float sum = 0.0f;
		for (int j = 0; j < price_vector_w; ++j) {
			sum += sub_list_of_price_vector[convert_price_vector + j];
		}

		float today_price = sub_end_input_vector[convert_input_vector + i]*(price_vector_w + 1) - sum;

		sub_end_input_vector[convert_input_vector + i] = today_price;

		for (int j = 0; j < price_vector_w; ++j) {
			if (j < price_vector_w - 1) {
				sub_list_of_price_vector[convert_price_vector + j] = sub_list_of_price_vector[convert_price_vector + j + 1];
			} else {
				sub_list_of_price_vector[convert_price_vector + j] = today_price;
			}	
		}
	}

	for (int i = 0; i < input_vector_w; ++i) {
		if (sub_end_input_vector[convert_input_vector + i] > max_price) {
			sub_end_input_vector[convert_input_vector + i] = max_price;
		} else if (sub_end_input_vector[convert_input_vector + i] < min_price) {
			sub_end_input_vector[convert_input_vector + i] = min_price;
		}
	}


	max_price = sub_end_input_vector[convert_input_vector];
	min_price = sub_end_input_vector[convert_input_vector];
	for (int i = 0; i < input_vector_w; ++i) {
		if (max_price < sub_end_input_vector[convert_input_vector + i]) {
			max_price = sub_end_input_vector[convert_input_vector + i];
		}
		if (min_price > sub_end_input_vector[convert_input_vector + i]) {
			min_price = sub_end_input_vector[convert_input_vector + i];
		}
	}

	if (max_price > start_price) {
		matrix_of_data[convert_matrix_of_data + 0] = fabs(max_price - start_price)/start_price;
	} else {
		matrix_of_data[convert_matrix_of_data + 0] = 0;
	}

	if (min_price < start_price) {
		matrix_of_data[convert_matrix_of_data + 1] = fabs(min_price - start_price)/start_price;
	} else {
		matrix_of_data[convert_matrix_of_data + 1] = 0;
	}

}