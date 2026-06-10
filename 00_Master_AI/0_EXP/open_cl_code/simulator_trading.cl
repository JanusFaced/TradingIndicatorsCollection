__kernel void simulator_trading(
	__global const float* signal_vector,
	__global const float* high_vector,
	__global const float* low_vector,
	__global const float* close_vector,
	__global int* win_loss,
	__global float* balance_body,
	__global float* balance_cold,
	__global float* float_out,
	__global int* int_out,
	const float start_fiat,
	const float fees,
	const float spred_0,
	const float spred_1,
	const int test_mode,
	const int len_history
) {
	int gid = get_global_id(0);

	if (gid == 0) {

		float fiat = start_fiat;
		float fiat_cold = 0.0f;
		float active = 0.0f;
		int point_open_pos = 0;
		
		int positive_amount_trads = 0;
		float positive_max = -999.0f;
		float positive_trads_sum = 0.0f;
		float positive_min = 999.0f;
		int positive_lenth_trads_sum = 0;

		int negative_amount_trads = 0;
		float negative_max = -999.0f;
		float negative_trads_sum = 0.0f;
		float negative_min = 999.0f;
		int negative_lenth_trads_sum = 0;

		int trads_lenth_max = 0;
		int trads_lenth_min = len_history;

		int wins = 0;
		int losses = 0;

		int amount_stop_loss = 0;
		int amount_take_profit = 0;
		int amount_loss_signal = 0;
		int amount_profit_signal = 0;

		float amount_position = 0.0f;

		for (int i = 0; i < len_history; ++i) {
			float long_signal = signal_vector[i];
			float high = high_vector[i];
			float low = low_vector[i];
			float close = close_vector[i];

			if (long_signal == -1 && fiat > 0 && active == 0) {

				float fine = spred_0*(fiat/spred_1);
				active = fiat/( close*(1+fine) )*(1 - fees);
				fiat = 0;
				amount_position = fiat + active*close;
				point_open_pos = i;

			} else if (long_signal == 1 && fiat == 0 && active > 0) {

				float fine = spred_0*(active*close/spred_1);
				float amount_profit_loss_trade = (fiat + active*close - amount_position)/amount_position;
				int delta_amount_trads = i - point_open_pos;
				point_open_pos = 0;

				if (trads_lenth_max < delta_amount_trads) {
					trads_lenth_max = delta_amount_trads;
				}

				if (trads_lenth_min > delta_amount_trads) {
					trads_lenth_min = delta_amount_trads;
				}
				

				if (amount_profit_loss_trade >= 0) {

					wins = wins + 1;
					amount_profit_signal = amount_profit_signal + 1;

					if (positive_max < amount_profit_loss_trade) {
						positive_max = amount_profit_loss_trade;
					}

					if (positive_min > amount_profit_loss_trade) {
						positive_min = amount_profit_loss_trade;
					}

					positive_amount_trads = positive_amount_trads + 1;
					positive_trads_sum = positive_trads_sum + amount_profit_loss_trade;
					positive_lenth_trads_sum = positive_lenth_trads_sum + delta_amount_trads;

				} else if (amount_profit_loss_trade < 0) {

					losses = losses + 1;
					amount_loss_signal = amount_loss_signal + 1;

					if (negative_max < amount_profit_loss_trade) {
						negative_max = amount_profit_loss_trade;
					}

					if (negative_min > amount_profit_loss_trade) {
						negative_min = amount_profit_loss_trade;
					}

					negative_amount_trads = negative_amount_trads + 1;
					negative_trads_sum = negative_trads_sum + amount_profit_loss_trade;
					negative_lenth_trads_sum = negative_lenth_trads_sum + delta_amount_trads;

				}

				if (test_mode == 0) {
					float full_profit = active*close*(1-fine)*(1 - fees);
					if ( full_profit >= start_fiat ) {
						fiat = start_fiat;
						active = 0;
						float fiat_cold = fiat_cold + full_profit - start_fiat;
					} else {
						fiat = full_profit;
						active = 0;
					}
				} else if (test_mode == 1) {
					fiat = active*close*(1-fine)*(1 - fees);
					active = 0;
				}

				amount_position = 0;

			}

			balance_body[i] = fiat + active*close;
			balance_cold[i] = fiat_cold;
		}

		win_loss[0] = wins;
		win_loss[1] = losses;

		if (positive_amount_trads + negative_amount_trads > 0) {
			float_out[0] = len_history/(positive_amount_trads + negative_amount_trads);
			float_out[1] = (positive_lenth_trads_sum + negative_lenth_trads_sum)/(positive_amount_trads + negative_amount_trads);
			float_out[2] = positive_trads_sum/positive_amount_trads;
			float_out[3] = positive_max;
			float_out[4] = negative_trads_sum/negative_amount_trads;
			float_out[5] = negative_max;
		} else {
			float_out[0] = 0.0f;
			float_out[1] = 0.0f;
			float_out[2] = 0.0f;
			float_out[3] = 0.0f;
			float_out[4] = 0.0f;
			float_out[5] = 0.0f;
		}

		int_out[0] = positive_amount_trads + negative_amount_trads;
		int_out[1] = trads_lenth_max;
		int_out[2] = trads_lenth_min;
		int_out[3] = amount_stop_loss;
		int_out[4] = amount_take_profit;
		int_out[5] = amount_loss_signal;
		int_out[6] = amount_profit_signal;

	}
}