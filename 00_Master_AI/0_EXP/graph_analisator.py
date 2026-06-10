import numpy as np
import gc
import pandas as pd
import pandas_ta as pd_ta
import ta

def analisator(graph_body_old, graph_cold_old, trads, analisator, start_deposit):

	graph_body_old = np.array(graph_body_old)
	graph_cold_old = np.array(graph_cold_old)

	analisator = analisator.split(' ')
	test_mode = 'cumulative' #analisator[0]
	days = int(analisator[1])
	min_trads = int( len(graph_body_old)/days )
	period = int(analisator[2])
	profit_multiple = int(analisator[3])/period
	value_part = int(len(graph_body_old)/period)
	solid_len = value_part*period

	graph_body = graph_body_old[-solid_len:]
	graph_cold = graph_cold_old[-solid_len:]

	graph_old = graph_body_old + graph_cold_old
	graph = graph_body + graph_cold

	if (test_mode == 'cumulative'):
		arr = np.array(graph_body_old)
		drawdowns = (start_deposit - arr)/start_deposit
		max_drawdown = np.max(drawdowns)
		drawdown_indices = np.where(arr >= start_deposit)[0]
		if (len(drawdown_indices) > 1):
			max_time_drawdown = np.max(np.diff(drawdown_indices))
		else:
			max_time_drawdown = 0

	elif (test_mode == 'reinvestment'):
		arr = np.array(graph_old)
		max_accum = np.maximum.accumulate(arr)
		drawdowns = (max_accum - arr) / max_accum
		max_drawdown = np.max(drawdowns)
		diff = np.diff(max_accum)
		change_indices = np.where(diff != 0)[0]
		change_indices = np.concatenate(([0], change_indices + 1, [len(max_accum)]))
		lengths = np.diff(change_indices)
		max_time_drawdown = np.max(lengths)

	sublists = np.array_split(graph, value_part)
	first_elements = np.array([sublist[0] for sublist in sublists if len(sublist) > 1])
	last_elements = np.array([sublist[-1] for sublist in sublists if len(sublist) > 1])
	rel_diffs_absolute = (last_elements - first_elements)

	sublists = np.array_split(graph_body, value_part)
	first_elements = np.array([sublist[0] for sublist in sublists if len(sublist) > 1])
	rel_diffs_relative = rel_diffs_absolute/first_elements

	sigma = np.std(rel_diffs_relative)
	mean_profit = np.mean(rel_diffs_relative)

	test_part_profit = (graph_old[-1] - graph_old[0])/graph_old[0]
	mean_uno_profit = ( 1 + test_part_profit )**(1/len(graph_old))
	ideal_graph = graph_old[0] * mean_uno_profit ** np.arange(len(graph_old))

	vector_graph_old = np.array(graph_old  )
	vector_ideal_graph = np.array(ideal_graph)

	vector_delta = abs( vector_graph_old - vector_ideal_graph )/vector_graph_old

	mean_delta = np.mean(vector_delta)

	if (sigma > 0):
		sharp = mean_profit/sigma
	
	else:
		sharp = -999

	if (test_mode == 'cumulative'):
		year_profit = profit_multiple*mean_profit

	elif (test_mode == 'reinvestment'):
		mean_profit = (1 + (graph[-1] - graph[0])/graph[0])**(1/solid_len)
		year_profit = mean_profit**(period*profit_multiple) - 1

	if ( year_profit == 0 ): year_profit = -1

	if (max_drawdown > 0):
		calmar = year_profit/max_drawdown
	
	else:
		calmar = -999

	if (mean_delta > 0):
		stable_index = 1/mean_delta
	
	else:
		stable_index = -999

	send_list = {
		'max_time_reborn': int(max_time_drawdown),
		'geom_mean_profit': float(round(100*year_profit, 2)),
		'max_drawdawn': float(round(-100*max_drawdown, 2)),
		'sharp_classic': float(round(sharp, 2)),
		'stable_index': float(round(stable_index, 2)),
		'calmar': float(round(calmar, 2)),
		'optimization_index': 0,
	}

	return send_list