from algorithms.standard_set import algorithm_STATIC_LR

def algorithm_trading(receive_list, number_algo):
	if (number_algo == 'STATIC_LR'): data_frame = algorithm_STATIC_LR.cooking_data(receive_list)

	return data_frame