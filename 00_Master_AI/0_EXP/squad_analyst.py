import numpy as np
import pandas as pd
import make_plot
import graph_analisator
import logging

logger = logging.getLogger('DATA_ANALYST:squad_analyst')

def result_analyst(receive_list, start_deposit):
	plot_graph_body = receive_list['plot_graph_body']
	plot_graph_cold = receive_list['plot_graph_cold']
	list_star_algo = receive_list['list_star_algo']
	names_algo = receive_list['names_algo']
	analisator = receive_list['analisator']

	max_length_index = max( range( len(plot_graph_body) ), key = lambda i: len(plot_graph_body[i]) )
	start_balance = plot_graph_body[max_length_index][0]
	max_length = max( len(lst) for lst in plot_graph_body )
	aligned_graph = np.array( [ ([start_balance]*(max_length - len(lst)) + lst) for lst in plot_graph_body ] )
	squad_profit_chart_body = np.sum(aligned_graph, axis=0)

	max_length_index = max( range( len(plot_graph_cold) ), key = lambda i: len(plot_graph_cold[i]) )
	start_balance = plot_graph_cold[max_length_index][0]
	max_length = max( len(lst) for lst in plot_graph_cold )
	aligned_graph = np.array( [ ([start_balance]*(max_length - len(lst)) + lst) for lst in plot_graph_cold ] )
	squad_profit_chart_cold = np.sum(aligned_graph, axis=0)

	report_graph_analisator = graph_analisator.analisator(squad_profit_chart_body, squad_profit_chart_cold, None, analisator, start_deposit)
	amount_algos = len(names_algo)
	
	max_time_reborn = report_graph_analisator['max_time_reborn']
	geom_mean_profit = report_graph_analisator['geom_mean_profit']
	max_drawdawn = report_graph_analisator['max_drawdawn']
	sharp_classic = report_graph_analisator['sharp_classic']
	stable_index = report_graph_analisator['stable_index']
	calmar = report_graph_analisator['calmar']

	squad_profit_chart = squad_profit_chart_body + squad_profit_chart_cold

	logger.info('\n'+
		''                                                            + '\n'
		'Squad amount algos      : ' + str( amount_algos     )        + '\n'
		'Squad max time drawdown : ' + str( max_time_reborn  )        + '\n'
		'Squad year profit       : ' + str( geom_mean_profit ) + ' %' + '\n'
		'Squad max drawdown      : ' + str( max_drawdawn     ) + ' %' + '\n'
		'Squad sharp             : ' + str( sharp_classic    )        + '\n'
		'Squad stable index      : ' + str( stable_index     )        + '\n'
		'Squad calmar            : ' + str( calmar           )        + '\n'
	)

	picture_name = '_squad_result'

	make_plot.make_plot(
		[
			[squad_profit_chart]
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

	send_list = {
		'max_time_reborn': report_graph_analisator['max_time_reborn'],
		'geom_mean_profit': report_graph_analisator['geom_mean_profit'],
		'max_drawdawn': report_graph_analisator['max_drawdawn'],
		'sharp_classic': report_graph_analisator['sharp_classic'],
		'stable_index': report_graph_analisator['stable_index'],
		'calmar': report_graph_analisator['calmar'],
		'squad_profit_chart': squad_profit_chart,
	}

	return send_list