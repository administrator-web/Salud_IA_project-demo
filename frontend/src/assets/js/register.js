document.addEventListener('DOMContentLoaded', function() {
  const passInput = document.querySelector('input[name="password"]');
  const passConfirmInput = document.querySelector('input[name="password2"]');
  const btnGenerar = document.getElementById('btn-generar-pass');
  const ruleLength = document.getElementById('rule-length');
  const ruleNumber = document.getElementById('rule-number');
  const ruleUpper = document.getElementById('rule-upper');
  const matchMsg = document.getElementById('match-msg');

  if (!passInput || !passConfirmInput || !btnGenerar || !ruleLength || !ruleNumber || !ruleUpper || !matchMsg) {
    return;
  }

  function toggleRule(element, isValid) {
    const dot = element.querySelector('.rule-dot');
    if (!dot) return;
    if (isValid) {
      element.classList.remove('text-slate-500');
      element.classList.add('text-success');
      dot.classList.remove('bg-slate-300');
      dot.classList.add('bg-success');
    } else {
      element.classList.add('text-slate-500');
      element.classList.remove('text-success');
      dot.classList.add('bg-slate-300');
      dot.classList.remove('bg-success');
    }
  }

  function checkMatch() {
    if (passConfirmInput.value.length > 0) {
      matchMsg.classList.remove('hidden');
      if (passInput.value === passConfirmInput.value) {
        matchMsg.textContent = "✓ Las contraseñas coinciden";
        matchMsg.className = "mt-2 text-xs font-semibold text-success";
      } else {
        matchMsg.textContent = "✕ Las contraseñas no coinciden";
        matchMsg.className = "mt-2 text-xs font-semibold text-danger";
      }
    } else {
      matchMsg.classList.add('hidden');
    }
  }

  function validatePassword() {
    const val = passInput.value;
    toggleRule(ruleLength, val.length >= 8);
    toggleRule(ruleNumber, /[0-9]/.test(val));
    toggleRule(ruleUpper, /[A-Z]/.test(val));
    checkMatch();
  }

  passInput.addEventListener('input', validatePassword);
  passConfirmInput.addEventListener('input', checkMatch);

  btnGenerar.addEventListener('click', function() {
    const uppercase = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
    const lowercase = "abcdefghijklmnopqrstuvwxyz";
    const numbers = "0123456789";
    const symbols = "!@#$%^&*";

    let password = "";
    password += uppercase[Math.floor(Math.random() * uppercase.length)];
    password += lowercase[Math.floor(Math.random() * lowercase.length)];
    password += numbers[Math.floor(Math.random() * numbers.length)];
    password += symbols[Math.floor(Math.random() * symbols.length)];

    const allChars = uppercase + lowercase + numbers + symbols;
    for (let i = 0; i < 8; i++) {
      password += allChars[Math.floor(Math.random() * allChars.length)];
    }

    password = password.split('').sort(function(){return 0.5 - Math.random()}).join('');

    passInput.type = "text";
    passConfirmInput.type = "text";
    passInput.value = password;
    passConfirmInput.value = password;

    validatePassword();

    alert("Tu contraseña segura ha sido generada:\n\n" + password + "\n\nCópiala y guárdala en un lugar seguro. Los campos se ocultarán en 10 segundos.");

    setTimeout(() => {
      passInput.type = "password";
      passConfirmInput.type = "password";
    }, 10000);
  });
});
