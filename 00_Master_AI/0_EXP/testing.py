import data_spliter
import analyst
import squad_analyst
import make_plot
import graph_analisator
import numpy as np
import os
import sys
import logging
import send_stats
from pathlib import Path

logger = logging.getLogger('DATA_ANALYST:testing')

def main(send_list):

	start_deposit = send_list['start_deposit']
	test_mode = send_list['test_mode']

	file_name = str(Path(os.environ['WAY_ZERO'])/'test_result'/'___report_stats_algos.txt')

	data_spliter.comparer(send_list)

	logger.info('Start testing!')

	reseived_list_analyst = analyst.main(send_list)

	plot_graph_body = reseived_list_analyst['plot_graph_body']
	plot_graph_cold = reseived_list_analyst['plot_graph_cold']
	plot_graph_names = reseived_list_analyst['plot_graph_names']
	analisator = reseived_list_analyst['analisator']

	reseived_list_squad_analyst = squad_analyst.result_analyst(reseived_list_analyst, len(plot_graph_names)*start_deposit)

	walk_forward_graph = reseived_list_squad_analyst['squad_profit_chart']

	list_plot_body = []
	for i in range( len(plot_graph_body) ):
		list_plot_body.append(np.array(plot_graph_body[i]))
	max_length = max(len(lst) for lst in list_plot_body)
	for i in range(len(list_plot_body)):
		lst = list_plot_body[i]
		delta_lenth = max_length - len(lst)
		vector = np.full(delta_lenth, lst[0])
		list_plot_body[i] = np.concatenate((vector, lst))
	walk_forward_graph_body = np.sum( list_plot_body, axis=0 )

	list_plot_cold = []
	for i in range( len(plot_graph_cold) ):
		list_plot_cold.append(np.array(plot_graph_cold[i]))
	max_length = max(len(lst) for lst in list_plot_cold)
	for i in range(len(list_plot_cold)):
		lst = list_plot_cold[i]
		delta_lenth = max_length - len(lst)
		vector = np.full(delta_lenth, lst[0])
		list_plot_cold[i] = np.concatenate((vector, lst))
	walk_forward_graph_cold = np.sum( list_plot_cold, axis=0 )

	list_plot = [np.array(wfgb)+np.array(wfgc) for wfgb, wfgc in zip(list_plot_body, list_plot_cold)]

	picture_name = '__walk_forward_graph__'

	try:
		make_plot.make_plot(
			[
				[walk_forward_graph]
			],
			'gray',
			[
				['black']
			],
			'save',
			None,
			[ 600, 250, 7, 5 ],
			picture_name
		)
	except:
		logger.info('Failed to save image!')

	report_stats = []

	report_stats_text = 'Stats:\n'

	report_graph_analisator = graph_analisator.analisator(walk_forward_graph_body, walk_forward_graph_cold, None, analisator, len(plot_graph_names)*start_deposit)
	
	geom_mean_profit = report_graph_analisator['geom_mean_profit']
	max_drawdawn = report_graph_analisator['max_drawdawn']
	sharp_classic = report_graph_analisator['sharp_classic']
	stable_index = report_graph_analisator['stable_index']
	calmar = report_graph_analisator['calmar']
	max_time_reborn = report_graph_analisator['max_time_reborn']

	report_stats_text += (
		' > walk_forward_graph: ' +
		str(geom_mean_profit) + ' % | ' +
		str(max_drawdawn)     + ' % | ' +
		str(sharp_classic)    +   ' | ' +
		str(stable_index)     +   ' | ' +
		str(calmar)           +   ' | ' +
		str(max_time_reborn)  +   '\n'
	)

	for i in range( len(list_plot) ):

		algo_name = plot_graph_names[i]
		sub_list_plot = list_plot[i]
		sub_list_plot_body = list_plot_body[i]
		sub_list_plot_cold = list_plot_cold[i]

		picture_name = '_forward_multi_graph_' + algo_name

		try:
			make_plot.make_plot(
				[
					[sub_list_plot]
				],
				'gray',
				[
					['black']
				],
				'save',
				None,
				[ 600, 250, 7, 5 ],
				picture_name
			)
		except:
			logger.info('Failed to save image!')

		report_graph_analisator = graph_analisator.analisator(sub_list_plot_body, sub_list_plot_cold, None, analisator, start_deposit)
		
		geom_mean_profit = report_graph_analisator['geom_mean_profit']
		max_drawdawn = report_graph_analisator['max_drawdawn']
		sharp_classic = report_graph_analisator['sharp_classic']
		stable_index = report_graph_analisator['stable_index']
		calmar = report_graph_analisator['calmar']
		max_time_reborn = report_graph_analisator['max_time_reborn']

		report_stats_text += (
			' > ' + algo_name + ': ' +
			str(geom_mean_profit) + ' % | ' +
			str(max_drawdawn)     + ' % | ' +
			str(sharp_classic)    +   ' | ' +
			str(stable_index)     +   ' | ' +
			str(calmar)           +   ' | ' +
			str(max_time_reborn)  +   '\n'
		)

		report_stats.append(
			{
				'algo_name': algo_name.split('_')[2],
				'geom_mean_profit': float(geom_mean_profit),
				'max_drawdawn': float(max_drawdawn),
				'sharp_classic': float(sharp_classic),
				'stable_index': float(stable_index),
				'calmar': float(calmar),
				'max_time_reborn': int(round(max_time_reborn/96, 0)),
			}
		)

	picture_name = '_forward_multi_graph'

	try:
		make_plot.make_plot(
			[
				list_plot
			],
			'gray',
			[
				len(list_plot)*['black']
			],
			'save',
			None,
			[ 600, 250, 7, 5 ],
			picture_name
		)
	except:
		logger.info('Failed to save image!')

	with open(file_name, 'w') as file:
		file.write(report_stats_text)

	#send_stats.main(report_stats, test_mode)

	print('Testing end!')

		