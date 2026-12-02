document.addEventListener("DOMContentLoaded", () => {
    const fundo = document.querySelector(".bg-interativo");

    if (!fundo) {
        return;
    }

    // Não tenta acompanhar o movimento em telas sensíveis ao toque.
    window.addEventListener(
        "pointermove",
        (event) => {
            if (event.pointerType === "touch") {
                return;
            }

            fundo.style.setProperty("--mouse-x", `${event.clientX}px`);
            fundo.style.setProperty("--mouse-y", `${event.clientY}px`);
        },
        { passive: true }
    );
});
