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

