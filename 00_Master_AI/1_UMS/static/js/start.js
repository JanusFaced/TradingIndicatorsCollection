document.addEventListener("DOMContentLoaded", function() {
	fetch('/api/getStatsDataAccumulated')
		.then(response => response.json())
		.then(data => {
			var tableBody = document.getElementById('data-table-accumulated').getElementsByTagName('tbody')[0];
			data.forEach(item => {
				var row = tableBody.insertRow();
				row.insertCell(0).innerText = item.algo_name;
				row.insertCell(1).innerText = item.geom_mean_profit + ' %';
				row.insertCell(2).innerText = item.max_drawdawn + ' %';
				row.insertCell(3).innerText = item.sharp_classic;
				row.insertCell(4).innerText = item.stable_index;
				row.insertCell(5).innerText = item.calmar;
				row.insertCell(6).innerText = item.max_time_reborn + ' days';
			});
		})
		.catch(error => console.error('Error fetching data:', error));
});

document.addEventListener("DOMContentLoaded", function() {
	fetch('/api/getStatsDataReinvested')
		.then(response => response.json())
		.then(data => {
			var tableBody = document.getElementById('data-table-reinvested').getElementsByTagName('tbody')[0];
			data.forEach(item => {
				var row = tableBody.insertRow();
				row.insertCell(0).innerText = item.algo_name;
				row.insertCell(1).innerText = item.geom_mean_profit + ' %';
				row.insertCell(2).innerText = item.max_drawdawn + ' %';
				row.insertCell(3).innerText = item.sharp_classic;
				row.insertCell(4).innerText = item.stable_index;
				row.insertCell(5).innerText = item.calmar;
				row.insertCell(6).innerText = item.max_time_reborn + ' days';
			});
		})
		.catch(error => console.error('Error fetching data:', error));
});

const themeToggle = document.getElementById('theme-toggle');
const body = document.body;

window.addEventListener('load', () => {
  const savedTheme = localStorage.getItem('theme');
  if (savedTheme) {
	body.classList.add(savedTheme + '-theme');
  } else {
	body.classList.add('light-theme');
  }
});

themeToggle.addEventListener('click', () => {
  body.classList.toggle('dark-theme');
  if (body.classList.contains('dark-theme')) {
	localStorage.setItem('theme', 'dark');
	body.classList.remove('light-theme');
  } else {
	localStorage.setItem('theme', 'light');
	body.classList.add('light-theme');
  }
});


document.addEventListener("DOMContentLoaded", function() {
	fetch('/api/getDataCryptoIndex')
		.then(response => response.json())
		.then(data => {
			var cryptoIndexData = data.crypto_index.values;
			var cryptoIndexLabels = data.crypto_index.labels;

			var pridictUlineData = data.final_predict_u_line.values;
			var pridictUlineLabels = data.final_predict_u_line.labels;

			var pridictMlineData = data.final_predict_m_line.values;
			var pridictMlineLabels = data.final_predict_m_line.labels;

			var pridictDlineData = data.final_predict_d_line.values;
			var pridictDlineLabels = data.final_predict_d_line.labels;

			var combinedLabels = cryptoIndexLabels.concat(pridictMlineLabels);

			var ctx = document.getElementById('cryptoIndexChart').getContext('2d');
			var combinedChart = new Chart(ctx, {
				type: 'line',
				data: {
					labels: combinedLabels,
					datasets: [
						{
							label: 'Index of cryptocurrency market',
							data: [...cryptoIndexData, ...Array(pridictMlineData.length).fill(null)],
							backgroundColor: 'rgba(0, 128, 0, 0.2)',
							borderColor: 'rgba(0, 128, 0, 1)',
							borderWidth: 1
						},
						{
							label: 'Predict U-line',
							data: [...Array(cryptoIndexData.length).fill(null), ...pridictUlineData],
							backgroundColor: 'rgba(0, 50, 200, 0.1)',
							borderColor: 'rgba(0, 50, 200, 0.6)',
							borderWidth: 1
						},
						{
							label: 'Predict M-line',
							data: [...Array(cryptoIndexData.length).fill(null), ...pridictMlineData],
							backgroundColor: 'rgba(255, 165, 0, 0.2)',
							borderColor: 'rgba(255, 165, 0, 1)',
							borderWidth: 1
						},
						{
							label: 'Predict D-line',
							data: [...Array(cryptoIndexData.length).fill(null), ...pridictDlineData],
							backgroundColor: 'rgba(200, 0, 0, 0.2)',
							borderColor: 'rgba(200, 0, 0, 1)',
							borderWidth: 1
						}
					]
				},
				options: {
					scales: {
						y: {
							beginAtZero: false,
						}
					}
				}
			});
		})
		.catch(error => console.error('Error fetching data:', error));
});

document.addEventListener("DOMContentLoaded", function() {
	fetch('/api/getTopCoins')
		.then(response => response.json())
		.then(data => {
			var tableBody = document.getElementById('data-table-delta').getElementsByTagName('tbody')[0];
			data.forEach(item => {
				var row = tableBody.insertRow();
				row.insertCell(0).innerText = item.symbol;
				row.insertCell(1).innerText = item.delta + ' %';
			});
		})
		.catch(error => console.error('Error fetching data:', error));
});
