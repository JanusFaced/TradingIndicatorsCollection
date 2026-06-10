document.addEventListener('DOMContentLoaded', function() {
	document.getElementById('blockchain').addEventListener('change', function() {
		const selectedBlockchain = this.value;
		document.getElementById('walletAddress').textContent = 'Загрузка...';
		document.getElementById('gas_native').textContent = 'Загрузка...';
		document.getElementById('gas_usd').textContent = 'Загрузка...';
		fetch(`/get_wallet_address/${selectedBlockchain}`)
			.then(response => response.json())
			.then(data => {
				document.getElementById('walletAddress').textContent = data.wallet_address;
				document.getElementById('gas_native').textContent = data.native;
				document.getElementById('gas_usd').textContent = data.usd;
			});
	});
});

document.addEventListener('DOMContentLoaded', function() {
	document.getElementById('blockchain').addEventListener('change', function() {
		const selectedBlockchain = this.value;
		fetch(`/get_gas/${selectedBlockchain}`)
			.then(response => response.json())
			.then(data => {
				document.getElementById('gas_native').textContent = data.native;
				document.getElementById('gas_usd').textContent = data.usd;
			});
	});
});

function sendData_api(event) {
	event.preventDefault();
	const exchange = document.getElementById('exchange').value;
	const api_key_1 = document.getElementById('api_key_1').value;
	const api_key_2 = document.getElementById('api_key_2').value;
	const api_key_3 = document.getElementById('api_key_3').value;

	fetch('/profile/save_api', {
		method: 'POST',
		headers: {
			'Content-Type': 'application/json',
		},
		body: JSON.stringify({
			data_exchange: exchange,
			data_api_key_1: api_key_1,
			data_api_key_2: api_key_2,
			data_api_key_3: api_key_3
		})
	})
	.then(response => response.json())
	.then(data => {
		document.getElementById('responseText').innerText = data.message;
	})
	.catch((error) => {
		console.error('Error:', error);
	});
}

document.addEventListener("DOMContentLoaded", function() {
	fetch('/api/getData')
		.then(response => response.json())
		.then(data => {
			var dataFromDatabase = data.values;
			var labelsFromDatabase = data.labels;

			var ctx = document.getElementById('myChart').getContext('2d');
			var myChart = new Chart(ctx, {
				type: 'line',
				data: {
					labels: labelsFromDatabase,
					datasets: [{
						label: 'Your account deposit chart for all time',
						data: dataFromDatabase,
						backgroundColor: 'rgba(0, 128, 0, 0.2)',
						borderColor: 'rgba(0, 128, 0, 1)',
						borderWidth: 1
					}]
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

function copyToClipboard() {
    var textToCopy = document.getElementById("walletAddress").innerText;
    var tempElement = document.createElement("textarea");

    tempElement.value = textToCopy;
    document.body.appendChild(tempElement);

    tempElement.select();
    document.execCommand("copy");

    document.body.removeChild(tempElement);

    alert("Data copied to clipboard: " + textToCopy);
}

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
