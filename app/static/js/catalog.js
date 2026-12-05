/* =========================================================
   TecnoAccesorios - Catálogo
   Mejora opcional: al cambiar la categoría se envía el formulario
   (la búsqueda la hace el servidor con GET /catalog?q=&category=).
   Sin JavaScript, el botón Buscar hace lo mismo.
   Responsable: Bianka Martínez Gamboa
   ========================================================= */
document.addEventListener("DOMContentLoaded", () => {
  const select = document.getElementById("category-filter");
  if (select) select.addEventListener("change", () => select.form.submit());
});
