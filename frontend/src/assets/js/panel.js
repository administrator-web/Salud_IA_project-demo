document.addEventListener('DOMContentLoaded', function() {
  const hydrationInput = document.getElementById('id_hydration_liters');
  const sleepInput = document.getElementById('id_sleep_hours');
  const moodInput = document.getElementById('id_value');

  const addWater = document.getElementById('add-water');
  if (addWater && hydrationInput) {
    addWater.addEventListener('click', function () {
      const current = parseFloat(hydrationInput.value || '0');
      hydrationInput.value = (current + 0.25).toFixed(2);
    });
  }

  const addSleep = document.getElementById('add-sleep');
  if (addSleep && sleepInput) {
    addSleep.addEventListener('click', function () {
      const current = parseFloat(sleepInput.value || '0');
      sleepInput.value = (current + 0.5).toFixed(1);
    });
  }

  document.querySelectorAll('.mood-btn').forEach(function (btn) {
    btn.addEventListener('click', function () {
      const moodValue = btn.getAttribute('data-mood');
      if (moodInput) moodInput.value = moodValue;
      document.querySelectorAll('.mood-btn').forEach(function (item) {
        item.classList.remove('ring-2', 'ring-primary', 'bg-primary/10');
      });
      btn.classList.add('ring-2', 'ring-primary', 'bg-primary/10');
    });
  });
});
