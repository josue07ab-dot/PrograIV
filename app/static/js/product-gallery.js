/* =========================================================
   TecnoAccesorios - Galería del detalle de producto
   Cambia la foto grande y su crédito al elegir una miniatura.
   Los datos vienen en atributos data-* que genera Jinja2.
   El crédito se arma con textContent (sin innerHTML), así un texto
   de la base de datos nunca se ejecuta como código.
   Responsable: Bianka Martínez Gamboa
   ========================================================= */
document.addEventListener("DOMContentLoaded", () => {
  const gallery = document.getElementById("product-gallery");
  if (!gallery) return;

  const image = document.getElementById("detail-image");
  const credit = document.getElementById("detail-image-credit");
  const buttons = gallery.querySelectorAll(".product-thumb");

  function showCredit(author, url) {
    if (!credit) return;
    const illustrative = credit.dataset.illustrative === "1";
    const link = document.createElement("a");
    link.href = url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = `${author} en Unsplash`;
    credit.replaceChildren(
      "Foto: ", link, " · Licencia Unsplash." +
      (illustrative ? " Imagen ilustrativa: el producto real puede variar." : "")
    );
  }

  buttons.forEach(button => {
    button.addEventListener("click", () => {
      image.src = button.dataset.src;
      image.alt = button.dataset.alt;
      buttons.forEach(b => {
        b.classList.toggle("active", b === button);
        b.setAttribute("aria-pressed", String(b === button));
      });
      showCredit(button.dataset.author, button.dataset.url);
    });
  });
});
