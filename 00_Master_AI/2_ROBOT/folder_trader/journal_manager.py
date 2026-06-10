import pandas as pd
import numpy as np
import os
import sys
from datetime import datetime, timedelta, timezone
from sqlalchemy import create_engine
import logging

logger = logging.getLogger('ROBOT:trader:journal_manager')

def main(list_of_receive_list):
	engine = create_engine(os.environ['WAY_TO_DB_ROBOT'])

	for i in range(len(list_of_receive_list)):
		try:
			username = list_of_receive_list[i]['username']
			symbol = list_of_receive_list[i]['symbol']
			change_deposite = list_of_receive_list[i]['change_deposite']
			now_datetime = datetime.utcnow()
			luck_get = True

		except Exception as error_body:
			logger.error(error_body)
			luck_get = False

		if (
			(luck_get == True)
			and
			(change_deposite != None)
		):

			data_get = False
			try:
				dfjm = pd.read_sql('journal_manager_' + username, engine)
				dfjm = dfjm.drop(columns=['index'])
				data_get = True

			except:
				data_get = False

			if data_get:

				dfjm.loc[len(dfjm)] = [
					now_datetime,
					symbol,
					change_deposite,
				]

			else:
				data = [[now_datetime, symbol, change_deposite]]

				dfjm = pd.DataFrame(
					data,
					columns=[
						'datetime',
						'symbol',
						'change_deposite',
					]
				)

			dfjm.to_sql('journal_manager_' + username, engine, if_exists='replace', index=True)
