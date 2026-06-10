import pandas as pd
import numpy as np
import os
import sys
import json
import api_connector
from sqlalchemy import create_engine
import logging
import make_logger
from pathlib import Path

make_logger.make()
logger = logging.getLogger('ROBOT:trader:sub_connector')

def main():

	file_name = str(Path(os.environ['WAY_ZERO'])/'temp_files'/'send_data.json')

	with open(file_name, 'r') as file:
		receive_list = json.load(file)

	return_msg_list = {'number_tread' : 'reseived'}

	while True:
		try:
			with open(file_name, 'w') as file:
				json.dump(return_msg_list, file)
			break
		except:
			logger.error('Error send json!')
			pass

	number_tread = receive_list['number_tread']

	logger.info('Start thread № ' + str(number_tread) + '!')

	output_list = api_connector.main(receive_list)

	file_name = str(Path(os.environ['WAY_ZERO'])/'temp_files'/f'send_data_{number_tread}.json')

	with open(file_name, 'w') as file:
		json.dump(output_list, file)

	logger.info('End thread № ' + str(number_tread) + '!')

try:
	main()

except Exception as error_body:
	logger.critical(error_body)
