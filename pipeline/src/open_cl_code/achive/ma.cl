__kernel void ma(
	__global const float *data,
	__global float *result,
	const int window_size
) {
	int gid = get_global_id(0);
	float sum = 0.0f;
	for (int i = 0; i < window_size; i++) {
		if (gid - i >= 0) {
			sum += data[gid - i];
		}
	}
	if (gid < get_global_size(0)) {
		result[gid] = sum / window_size;
	}
}