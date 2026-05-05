document.addEventListener('DOMContentLoaded', function() {
  const btnActivar = document.getElementById('btn-activar-edicion');
  const btnCancelar = document.getElementById('btn-cancelar');
  const modoVista = document.getElementById('modo-vista');
  const modoEdicion = document.getElementById('modo-edicion');

  if (!btnActivar || !btnCancelar || !modoVista || !modoEdicion) return;

  modoVista.classList.remove('hidden');
  modoEdicion.classList.add('hidden');
  btnActivar.style.display = 'flex';

  const formErrors = modoEdicion.querySelectorAll('.text-danger');
  if (formErrors.length > 0) {
    abrirFormulario();
  }

  btnActivar.addEventListener('click', abrirFormulario);
  btnCancelar.addEventListener('click', function() {
    modoVista.classList.remove('hidden');
    modoEdicion.classList.add('hidden');
    btnActivar.style.display = 'flex';
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });

  function abrirFormulario() {
    modoVista.classList.add('hidden');
    modoEdicion.classList.remove('hidden');
    btnActivar.style.display = 'none';
  }
});
