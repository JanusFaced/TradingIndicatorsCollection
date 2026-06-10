__kernel void generate_vectors(
	__global const float* data,
	__global float* first_vector,
	__global float* second_vector,
	__global float* third_vector,
	const int len_inside_vector,
	const int len_puck_vectors
) {
	int gid = get_global_id(0);

	for (int i = 0; i < len_puck_vectors; ++i) {
		for (int j = 0; j < len_inside_vector; ++j) {
			int first_index = gid*len_puck_vectors*len_inside_vector + i*len_inside_vector + j;
			first_vector[first_index] = data[gid + i + j];
		}

		int second_index = gid*len_puck_vectors + i;
		second_vector[second_index] = data[gid + i + len_inside_vector];
	}

	for (int j = 0; j < len_inside_vector; ++j) {
		int third_index = gid*len_inside_vector + j;
		third_vector[third_index] = data[gid + len_puck_vectors + j];
	}

}