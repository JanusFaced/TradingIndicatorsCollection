__kernel void propagate(
	__global float* signal_vector,
	const int len_history
) {
	int gid = get_global_id(0);

	if (gid == 0) {

		float mode = 0;
		for (int i = 0; i < len_history; ++i) {
			if (signal_vector[i] == 1) {
				mode = 1;
			}

			if (signal_vector[i] == -1) {
				mode = 0;
			}

			if (mode == 1) {
				signal_vector[i] = 1;
			}
		}
	}
}