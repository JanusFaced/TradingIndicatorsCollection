import numpy as np
import pandas as pd
import os
import sys
import requests
import logging

logger = logging.getLogger('ROBOT:trader:api_puck')

def get_api():

	api_key = 'zIHoAY1XPKI5734HeBbOX322S5LJm5689ukV8NhXk0'

	headers = {
		'Authorization': f'Bearer {api_key}',
		'Content-Type': 'application/json'
	}

	response = requests.get('http://localhost:5000/alluserapikeys', headers=headers)

	if response.status_code == 200:
		data = response.json()

		pandas_data = []
		for entry in data:

			id_entry = entry['id']
			username = entry['username']
			exchange = entry['exchange']
			decrypted_api_key_1 = entry['api_key_1']
			decrypted_api_key_2 = entry['api_key_2']
			decrypted_api_key_3 = entry['api_key_3']

			pandas_data.append(
				[
					username,
					exchange,
					decrypted_api_key_1,
					decrypted_api_key_2,
					decrypted_api_key_3
				]
			)

		users_data_frame = pd.DataFrame(
			pandas_data,
			columns=[
				'username',
				'exchange',
				'api_key_1',
				'api_key_2',
				'api_key_3'
			]
		)

	else:
		logger.error("Failed to retrieve data:", response.status_code)

	send_list = {
		'users_data_frame' : users_data_frame
	}

	return send_list