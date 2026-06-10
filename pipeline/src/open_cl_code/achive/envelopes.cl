__kernel void envelopes(
	__global const float *vector_close,
	__global float *up_line,
	__global float *mean_line,
	__global float *down_line,
	const int window_size
) {
	int gid = get_global_id(0);

	float delta;

	float sum = 0.0f;
	for (int i = 0; i < window_size; i++) {
		if (gid - i >= 0) {
			sum += vector_close[gid - i];
		}
	}

	if (gid < get_global_size(0)) {
		mean_line[gid] = sum / window_size;
	}

	float sum_delta = 0.0f;
	for (int i = 0; i < window_size; i++) {
		if (gid - i >= 0) {
			sum_delta += fabs(vector_close[gid - i] - mean_line[gid - i]);
		}
	}

	if (gid < get_global_size(0)) {
		delta = sum_delta/window_size;
		up_line[gid] = mean_line[gid] + delta;
		down_line[gid] = mean_line[gid] - delta;
	}

}