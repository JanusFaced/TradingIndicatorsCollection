let currentPage = 1;
document.getElementById('prev-page').addEventListener('click', function() {
	if (currentPage > 1) {
		currentPage--;
		loadPage(currentPage);
	}
});
document.getElementById('next-page').addEventListener('click', function() {
	currentPage++;
	loadPage(currentPage);
});

document.addEventListener("DOMContentLoaded", function() {
	loadPage(currentPage);
});

function loadPage(page) {
	fetch(`/api/getTrades?page=${page}`)
		.then(response => response.json())
		.then(data => {
			var tableBody = document.getElementById('trades-table').getElementsByTagName('tbody')[0];
			tableBody.innerHTML = '';
			data.forEach(item => {
				var row = tableBody.insertRow();
				row.insertCell(0).innerText = item.datetime;
				row.insertCell(1).innerText = item.symbol;
				row.insertCell(2).innerText = item.change_deposite + ' $';
			});
			document.getElementById('page-number').innerText = page;
		})
		.catch(error => console.error('Error fetching data:', error));
}
