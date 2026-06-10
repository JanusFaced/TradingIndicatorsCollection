import pandas as pd
import numpy as np
from datetime import datetime, timedelta, timezone
import os
import sys
import json
from sqlalchemy import create_engine
import logging

logger = logging.getLogger('ROBOT:trader:save_report')

def main(balance_table):
	engine_paym = create_engine(os.environ['WAY_TO_DB_PAYM'])

	for username, balance in balance_table.items():
		try:
			df_balance = pd.read_sql('balance_' + username, engine_paym)
			df_balance = df_balance.drop(columns=['index'])
		
		except:
			df_balance = pd.DataFrame([], columns=['datetime', 'balance'])

		now_datetime = datetime.utcnow()
		df_balance.loc[len(df_balance)] = [now_datetime, balance]

		df_balance.to_sql('balance_' + username, engine_paym, if_exists='replace')