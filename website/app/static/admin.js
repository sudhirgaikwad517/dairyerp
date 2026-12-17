document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-ask]');
  if (b && !confirm(b.dataset.ask)) e.preventDefault();
});
