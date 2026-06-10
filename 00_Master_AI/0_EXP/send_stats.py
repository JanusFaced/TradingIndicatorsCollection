import pandas as pd
import numpy as np
import os
import sys
import json
import requests

def main(report_stats, test_mode):

	if (test_mode == 'cumulative'):
		
		url = 'http://localhost:5000/apigetdataaccumulated'
		api_key = 'zIHoAY1XPKI5734HeBbOX322S5LJm5689ukV8NhXk0'
		headers = {
			'Authorization': f'Bearer {api_key}',
			'Content-Type': 'application/json'
		}

		for cell in report_stats:
			response = requests.post(
										url,
										data=json.dumps(cell),
										headers=headers
									)

	elif (test_mode == 'reinvestment'):

		url = 'http://localhost:5000/apigetdatareinvested'
		api_key = 'zIHoAY1XPKI5734HeBbOX322S5LJm5689ukV8NhXk0'
		headers = {
			'Authorization': f'Bearer {api_key}',
			'Content-Type': 'application/json'
		}

		for cell in report_stats:
			response = requests.post(
										url,
										data=json.dumps(cell),
										headers=headers
									)