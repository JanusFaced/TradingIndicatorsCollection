import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import style 
import os
import sys
from pathlib import Path

def make_plot(massive_data, b_color, g_color, mode_plot, window, place_coord, picture_name):

	x = place_coord[0]
	y = place_coord[1]
	w = place_coord[2]
	h = place_coord[3]
	
	style_list = plt.style.available
	
	plt.style.use( style_list[5] )

	if (len(massive_data) > 1):
		fig, ax = plt.subplots( len(massive_data), 1 , figsize=(w, h))
		for j in range( len(massive_data) ):
			ax[j].set(facecolor = b_color)
			ax[j].tick_params(axis = 'both', colors = 'black')
			for k in range(len(massive_data[j])):
				ax[j].plot(massive_data[j][k], color = g_color[j][k])
   
	elif (len(massive_data) == 1):
		fig, ax = plt.subplots( figsize=(w, h) )
		ax.set(facecolor = b_color)
		ax.tick_params(axis = 'both', colors = 'black')
		for k in range(len(massive_data[0])):
			ax.plot(massive_data[0][k], color = g_color[0][k])

	file_path = str(Path(os.environ['WAY_ZERO'])/'test_result'/f'{picture_name}.png')

	plt.savefig(file_path)
	plt.close()

	